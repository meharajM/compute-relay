"""Managed OpenSSH pairing for Compute Relay workers."""

from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import stat
import subprocess
import tempfile
import threading
import time
import uuid


MANAGED_MARKER = "compute-relay:"
_TARGET = re.compile(r"(?:(?P<user>[A-Za-z_][A-Za-z0-9_.-]{0,31})@)?(?P<host>[A-Za-z0-9.-]{1,253})\Z")
_HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
_FINGERPRINT = re.compile(r"SHA256:[A-Za-z0-9+/]{20,50}\Z")
_KEY_ID = re.compile(r"[0-9a-f-]{36}\Z")


def ssh_directory(home: Path | None = None) -> Path:
    home = Path(home or Path.home())
    directory = home / ".local" / "share" / "compute-relay" / "ssh"
    current = home
    for part in directory.relative_to(home).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Relay SSH storage contains a symlink: {current}")
        current.mkdir(mode=0o700, exist_ok=True)
    if not current.is_dir() or current.stat().st_uid != os.getuid():
        raise ValueError("Relay SSH storage must be a directory owned by this account.")
    os.chmod(current, 0o700)
    return current


def _private_file(path: Path) -> None:
    if path.is_symlink():
        raise ValueError(f"Refusing to use a symlink for Relay SSH identity: {path}")
    if path.exists():
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError(f"Relay SSH identity is not a regular file owned by this account: {path}")
        if info.st_mode & 0o077:
            os.chmod(path, 0o600)


def _fingerprint(key_line: str) -> str:
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as stream:
        stream.write(key_line + "\n")
        stream.flush()
        result = subprocess.run(["ssh-keygen", "-lf", stream.name], capture_output=True, text=True, timeout=5, check=False)
    if result.returncode:
        raise ValueError("OpenSSH could not read the Worker’s host key.")
    parts = result.stdout.split()
    return parts[1] if len(parts) > 1 else ""


def _scan_host_key(host: str, port: int, expected: str) -> str:
    result = subprocess.run(
        ["ssh-keyscan", "-T", "5", "-p", str(port), "-t", "ed25519", host],
        capture_output=True, text=True, timeout=10, check=False,
    )
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) != 3 or fields[1] != "ssh-ed25519":
            continue
        if hmac.compare_digest(_fingerprint(" ".join(fields[1:])), expected):
            host_field = host if port == 22 else f"[{host}]:{port}"
            return f"{host_field} {fields[1]} {fields[2]}"
    raise ValueError("The SSH fingerprint does not match the value shown on the Worker. Check the address and compare it again.")


def _target_parts(target: str) -> tuple[str, str]:
    match = _TARGET.fullmatch(target)
    if not match or not match.group("user"):
        raise ValueError("Pairing needs a Worker address in user@host format.")
    host = match.group("host")
    if any(not _HOST_LABEL.fullmatch(label) for label in host.split(".")):
        raise ValueError("Worker pairing needs a valid DNS name or IPv4 address.")
    return match.group("user"), host


def _askpass_environment(temporary: str, socket_path: str) -> dict[str, str]:
    askpass = Path(temporary) / "askpass"
    helper = "import os,socket,sys;s=socket.socket(socket.AF_UNIX);s.connect(os.environ['COMPUTE_RELAY_ASKPASS_SOCKET']);sys.stdout.buffer.write(s.recv(4096));s.close()"
    script = "#!/bin/sh\nexec " + shlex.join([os.path.realpath(os.sys.executable), "-c", helper]) + "\n"
    askpass.write_text(script, encoding="utf-8")
    os.chmod(askpass, 0o700)
    return {
        "SSH_ASKPASS": str(askpass),
        "SSH_ASKPASS_REQUIRE": "force",
        "DISPLAY": "compute-relay:0",
        "COMPUTE_RELAY_ASKPASS_SOCKET": socket_path,
    }


def _serve_askpass(listener: socket.socket, password: str, finished: threading.Event) -> None:
    listener.settimeout(0.25)
    while not finished.is_set():
        try:
            connection, _ = listener.accept()
        except TimeoutError:
            continue
        with connection:
            connection.sendall(password.encode("utf-8") + b"\n")
        return


def _ssh_options(port: int, known_hosts: Path, identity: Path | None = None) -> list[str]:
    options = [
        "-F", "/dev/null", "-T", "-p", str(port),
        "-o", "ConnectTimeout=8", "-o", "StrictHostKeyChecking=yes",
        "-o", f"UserKnownHostsFile={known_hosts}", "-o", "GlobalKnownHostsFile=/dev/null",
    ]
    if identity:
        options.extend(["-i", str(identity), "-o", "IdentitiesOnly=yes"])
    return options


_INSTALL_SCRIPT = r'''set -eu
IFS= read -r relay_key
case "$relay_key" in
  restrict\ ssh-ed25519\ *\ compute-relay:*) ;;
  *) echo "Relay key format is invalid." >&2; exit 2 ;;
esac
ssh_dir="$HOME/.ssh"
if [ -L "$ssh_dir" ]; then echo "Refusing a symlinked SSH directory." >&2; exit 3; fi
if [ ! -d "$ssh_dir" ]; then (umask 077; mkdir "$ssh_dir"); fi
owner_of() { stat -c %u "$1" 2>/dev/null || stat -f %u "$1"; }
account_uid=$(id -u)
if [ "$(owner_of "$ssh_dir")" != "$account_uid" ]; then echo "The SSH directory is not owned by this account." >&2; exit 3; fi
authorized="$ssh_dir/authorized_keys"
if [ -L "$authorized" ]; then echo "Refusing a symlinked authorized_keys file." >&2; exit 3; fi
if [ -e "$authorized" ] && [ ! -f "$authorized" ]; then echo "authorized_keys is not a regular file." >&2; exit 3; fi
if [ -f "$authorized" ] && [ "$(owner_of "$authorized")" != "$account_uid" ]; then echo "authorized_keys is not owned by this account." >&2; exit 3; fi
lock="$ssh_dir/.authorized_keys.compute-relay.lockdir"
if ! mkdir "$lock" 2>/dev/null; then
  lock_time=$(stat -c %Y "$lock" 2>/dev/null || stat -f %m "$lock" 2>/dev/null || echo 0)
  now=$(date +%s)
  if [ "$lock_time" -gt 0 ] && [ $((now - lock_time)) -gt 300 ]; then
    rmdir "$lock" 2>/dev/null || true
  fi
  if ! mkdir "$lock" 2>/dev/null; then echo "Relay is already updating authorized_keys; retry in a moment." >&2; exit 4; fi
fi
temporary=""
cleanup() { [ -z "$temporary" ] || rm -f "$temporary"; rmdir "$lock" 2>/dev/null || true; }
trap cleanup EXIT HUP INT TERM
temporary=$(mktemp "$ssh_dir/.authorized_keys.compute-relay.XXXXXX")
if [ -f "$authorized" ]; then cat "$authorized" > "$temporary"; fi
added=0
if ! grep -F -x -q "$relay_key" "$temporary"; then
  if [ -s "$temporary" ] && [ "$(tail -c 1 "$temporary" | od -An -t u1 | tr -d ' ')" != 10 ]; then printf '\n' >> "$temporary"; fi
  printf '%s\n' "$relay_key" >> "$temporary"
  added=1
fi
chmod 600 "$temporary"
mv -f "$temporary" "$authorized"
temporary=""
printf 'COMPUTE_RELAY_ADDED=%s\n' "$added"
'''

_REMOVE_SCRIPT = r'''set -eu
marker="$1"
key_blob="$2"
ssh_dir="$HOME/.ssh"
authorized="$ssh_dir/authorized_keys"
[ ! -L "$ssh_dir" ] && [ ! -L "$authorized" ] || exit 3
[ -f "$authorized" ] || exit 0
owner_of() { stat -c %u "$1" 2>/dev/null || stat -f %u "$1"; }
account_uid=$(id -u)
[ "$(owner_of "$ssh_dir")" = "$account_uid" ] && [ "$(owner_of "$authorized")" = "$account_uid" ] || exit 3
lock="$ssh_dir/.authorized_keys.compute-relay.lockdir"
if ! mkdir "$lock" 2>/dev/null; then
  lock_time=$(stat -c %Y "$lock" 2>/dev/null || stat -f %m "$lock" 2>/dev/null || echo 0)
  now=$(date +%s)
  if [ "$lock_time" -gt 0 ] && [ $((now - lock_time)) -gt 300 ]; then
    rmdir "$lock" 2>/dev/null || true
  fi
  if ! mkdir "$lock" 2>/dev/null; then echo "Relay is already updating authorized_keys; retry in a moment." >&2; exit 4; fi
fi
temporary=""
cleanup() { [ -z "$temporary" ] || rm -f "$temporary"; rmdir "$lock" 2>/dev/null || true; }
trap cleanup EXIT HUP INT TERM
temporary=$(mktemp "$ssh_dir/.authorized_keys.compute-relay.XXXXXX")
awk -v marker="$marker" -v key_blob="$key_blob" 'NF == 4 && $1 == "restrict" && $2 == "ssh-ed25519" && $3 == key_blob && $4 == marker { next } { print }' "$authorized" > "$temporary"
chmod 600 "$temporary"
mv -f "$temporary" "$authorized"
temporary=""
'''


def _run_ssh(target: str, port: int, known_hosts: Path, remote_command: str, public_key: str | None = None,
             password: str = "", identity: Path | None = None) -> subprocess.CompletedProcess[str]:
    base = ["ssh", *_ssh_options(port, known_hosts, identity)]
    if identity:
        base.extend(["-o", "BatchMode=yes"])
        return subprocess.run([*base, target, remote_command], input=public_key, capture_output=True, text=True, timeout=20, check=False)

    first = subprocess.run([*base, "-o", "BatchMode=yes", target, remote_command], input=public_key,
                           capture_output=True, text=True, timeout=20, check=False)
    if first.returncode == 0 or not password or "Permission denied" not in first.stderr:
        return first
    with tempfile.TemporaryDirectory(prefix="relay-a-", dir=tempfile.gettempdir()) as directory:
        socket_path = f"/tmp/cr-{uuid.uuid4().hex}"
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            finished = threading.Event()
            server = None
            try:
                listener.bind(socket_path)
                os.chmod(socket_path, 0o600)
                listener.listen(1)
                askpass = _askpass_environment(directory, socket_path)
                environment = {**os.environ, **askpass}
                server = threading.Thread(target=_serve_askpass, args=(listener, password, finished), daemon=True)
                server.start()
                return subprocess.run(
                    [*base, "-o", "BatchMode=no", "-o", "PubkeyAuthentication=no",
                     "-o", "PreferredAuthentications=password", target, remote_command],
                    input=public_key, capture_output=True, text=True, timeout=30, check=False,
                    env=environment,
                )
            finally:
                finished.set()
                if server is not None:
                    server.join(timeout=1)
                Path(socket_path).unlink(missing_ok=True)


def pair_worker(target: str, port: int, expected_fingerprint: str, confirmed: bool, password: str = "",
                config_path: Path | None = None) -> tuple[bool, str]:
    if not isinstance(target, str) or len(target) > 300:
        return False, "Worker address must be in user@host format."
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        return False, "SSH port must be an integer from 1 to 65535."
    if not isinstance(expected_fingerprint, str) or not _FINGERPRINT.fullmatch(expected_fingerprint):
        return False, "The Worker fingerprint is missing or invalid."
    if confirmed is not True:
        return False, "Compare the fingerprint with the Worker screen and confirm before pairing."
    if not isinstance(password, str) or len(password) > 1024 or any(char in password for char in "\x00\r\n"):
        return False, "The account password is invalid."
    installed = False
    created_identity = False
    created_known_path = False
    key_id = ""
    key_blob = ""
    known_path: Path | None = None
    identity: Path | None = None
    existing_config: dict = {}
    try:
        user, host = _target_parts(target)
        key_line = _scan_host_key(host, port, expected_fingerprint)
        if config_path is not None:
            from app.config_io import read_json_object
            existing_config = read_json_object(config_path)
        directory = ssh_directory()
        peer = hashlib.sha256(f"{user}@{host}:{port}".encode()).hexdigest()[:24]
        identity = directory / f"worker-{peer}"
        public_path = Path(str(identity) + ".pub")
        _private_file(identity)
        _private_file(public_path)
        if not identity.exists():
            created_identity = True
            key_id = str(uuid.uuid4())
            generated = subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", f"compute-relay:{key_id}", "-f", str(identity)],
                capture_output=True, text=True, timeout=10, check=False,
            )
            if generated.returncode:
                raise ValueError(generated.stderr.strip() or "Could not create a Relay SSH identity.")
            os.chmod(identity, 0o600)
            os.chmod(public_path, 0o600)
        public_fields = public_path.read_text(encoding="utf-8").split()
        if len(public_fields) < 3 or public_fields[0] != "ssh-ed25519":
            raise ValueError("The saved Relay SSH public key is invalid.")
        key_id = public_fields[2].removeprefix(MANAGED_MARKER)
        if not _KEY_ID.fullmatch(key_id):
            raise ValueError("The saved Relay SSH key is missing its Relay identity label.")
        managed_line = f"restrict {public_fields[0]} {public_fields[1]} {MANAGED_MARKER}{key_id}"
        key_blob = public_fields[1]
        known_digest = hashlib.sha256(key_line.encode("utf-8")).hexdigest()[:12]
        known_path = directory / f"known-host-{peer}-{known_digest}"
        _private_file(known_path)
        known_existed = known_path.exists()
        known_tmp = directory / f".known-host-{peer}-{os.getpid()}-{uuid.uuid4().hex}.tmp"
        known_tmp.write_text(key_line + "\n", encoding="utf-8")
        os.chmod(known_tmp, 0o600)
        os.replace(known_tmp, known_path)
        created_known_path = not known_existed
        bootstrap = _run_ssh(
            target, port, known_path, "sh -c " + shlex.quote(_INSTALL_SCRIPT),
            public_key=managed_line + "\n", password=password,
        )
        if bootstrap.returncode:
            detail = (bootstrap.stderr or bootstrap.stdout).strip()
            if "Permission denied" in detail:
                detail = "Worker account authentication failed. Check the account name and password, or confirm SSH key access."
            raise ValueError(detail or "The Worker did not accept the Relay key.")
        installed = "COMPUTE_RELAY_ADDED=1" in bootstrap.stdout.splitlines()
        verify = _run_ssh(target, port, known_path, "true", identity=identity)
        if verify.returncode:
            raise ValueError((verify.stderr or "The Relay key was installed but could not be verified.").strip())
        config = {
            **existing_config,
            "ssh_host": target,
            "target": target,
            "ssh_port": port,
            "remote_workdir": existing_config.get("remote_workdir") or "~/compute-handoff-work",
            "identity_file": str(identity),
            "known_hosts_file": str(known_path),
            "managed_pairing": True,
        }
        from compute_handoff import request_worker
        try:
            response = request_worker(config, {"op": "status"})
        except SystemExit as error:
            raise ValueError(f"Worker status check failed: {error}") from error
        if response.get("ok") is not True:
            raise ValueError("Relay access is paired, but the Worker service could not report status: " + str(response.get("error") or "check Worker setup"))
        if config_path is not None:
            from app.config_io import atomic_write_json, config_lock
            with config_lock(config_path):
                # Retain concurrent settings, but refuse to overwrite a different active target.
                from app.config_io import read_json_object
                current = read_json_object(config_path)
                before = (existing_config.get("ssh_host") or existing_config.get("target") or "", existing_config.get("ssh_port", 22))
                now = (current.get("ssh_host") or current.get("target") or "", current.get("ssh_port", 22))
                if now != before:
                    raise ValueError("The saved Worker changed during pairing. Review it and retry.")
                current.update(config)
                atomic_write_json(config_path, current, mode=0o600)
        return True, f"Paired with {target}. The Worker fingerprint and Relay status were verified."
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        cleanup_note = ""
        if installed and known_path is not None and identity is not None and key_id and key_blob:
            try:
                removed = _run_ssh(
                    target, port, known_path,
                    "sh -c " + shlex.quote(_REMOVE_SCRIPT) + " sh " + shlex.quote(MANAGED_MARKER + key_id) + " " + shlex.quote(key_blob),
                    identity=identity,
                )
                if removed.returncode:
                    cleanup_note = " Relay access may remain until Worker is stopped."
            except (OSError, subprocess.SubprocessError):
                cleanup_note = " Relay access may remain until Worker is stopped."
        if created_known_path and known_path is not None:
            try:
                known_path.unlink(missing_ok=True)
            except OSError:
                pass
        if created_identity and identity is not None:
            for path in (identity, Path(str(identity) + ".pub")):
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
        return False, (str(error) or "Could not pair with this Worker.") + cleanup_note


def remove_managed_authorized_keys(home: Path, uid: int, gid: int) -> tuple[bool, str]:
    """Remove only Relay-labeled keys from an account's existing authorized_keys."""
    ssh_dir = Path(home) / ".ssh"
    authorized = ssh_dir / "authorized_keys"
    if ssh_dir.is_symlink():
        return False, "Relay found a symlinked SSH directory; no authorized keys were changed."
    if authorized.is_symlink():
        return False, "Relay found a symlinked authorized_keys file; no SSH entries were changed."
    if not authorized.exists():
        return True, ""
    try:
        directory_info = ssh_dir.stat()
        if not stat.S_ISDIR(directory_info.st_mode) or directory_info.st_uid != uid or directory_info.st_mode & 0o022:
            return False, "The SSH directory is not safely owned by this account; authorized keys were left unchanged."
        lock_path = ssh_dir / ".authorized_keys.compute-relay.lockdir"
        try:
            lock_path.mkdir(mode=0o700)
        except FileExistsError:
            lock_info = lock_path.lstat()
            if (not stat.S_ISDIR(lock_info.st_mode) or lock_info.st_uid != uid or
                    time.time() - lock_info.st_mtime <= 300):
                return False, "Relay is already updating SSH authorized keys; retry in a moment."
            lock_path.rmdir()
            lock_path.mkdir(mode=0o700)
        try:
            if authorized.is_symlink():
                raise ValueError("Relay found a symlinked authorized_keys file; no SSH entries were changed.")
            if not authorized.exists():
                return True, ""
            info = authorized.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != uid:
                return False, "The SSH authorized_keys file is not a regular file owned by this account; it was left unchanged."
            fd = os.open(authorized, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "r", encoding="utf-8") as stream:
                original = stream.readlines()
            managed = re.compile(r"restrict ssh-ed25519 [A-Za-z0-9+/=]+ compute-relay:[0-9a-f-]{36}(?:\r?\n)?")
            kept = [line for line in original if not managed.fullmatch(line)]
            if len(kept) == len(original):
                return True, ""
            temporary_fd, temporary = tempfile.mkstemp(prefix=".authorized_keys.compute-relay.", dir=ssh_dir)
            try:
                with os.fdopen(temporary_fd, "w", encoding="utf-8") as stream:
                    stream.writelines(kept)
                    stream.flush()
                    os.fsync(stream.fileno())
                if os.geteuid() != uid:
                    os.chown(temporary, uid, gid)
                os.chmod(temporary, stat.S_IMODE(info.st_mode))
                if authorized.is_symlink():
                    raise ValueError("SSH authorized_keys changed to a symlink during cleanup.")
                os.replace(temporary, authorized)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        finally:
            lock_path.rmdir()
    except (OSError, UnicodeError, ValueError) as error:
        return False, f"Relay could not remove its SSH key safely: {error}"
    return True, ""
