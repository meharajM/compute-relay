"""Relay-only OpenSSH identity enrollment for Compute Relay Workers."""

from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path
import re
import shutil
import selectors
import stat
import subprocess
import tempfile
import time
import uuid

from app.config_io import atomic_write_json, config_lock, read_json_object
from app.bounded_process import run_bounded_process
from app.platform_paths import ssh_directory as platform_ssh_directory
from app.windows_security import secure_user_private_path


MANAGED_MARKER = "compute-relay:"
HOST_IDENTITY_NAME = "host-ed25519"


def _openssh_tool(name: str, *, windows: bool | None = None) -> str:
    windows = os.name == "nt" if windows is None else windows
    executable = name + (".exe" if windows else "")
    if windows:
        root = os.environ.get("SystemRoot", r"C:\Windows")
        candidate = Path(root) / "System32" / "OpenSSH" / executable
        if candidate.is_file():
            return str(candidate)
    found = shutil.which(executable) or shutil.which(name)
    if found:
        return found
    return executable if windows else f"/usr/bin/{name}"


SSH_CLIENT = _openssh_tool("ssh")
SSH_KEYGEN = _openssh_tool("ssh-keygen")
SSH_KEYSCAN = _openssh_tool("ssh-keyscan")
_HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
_FINGERPRINT = re.compile(r"SHA256:[A-Za-z0-9+/]{20,50}\Z")
KEYSCAN_OUTPUT_BYTES = 16 * 1024


class WorkerSSHUnavailable(ValueError):
    """The advertised Worker could not provide an SSH host key."""


def ssh_directory(home: Path | None = None) -> Path:
    if os.name == "nt":
        if home is None:
            directory = platform_ssh_directory()
        else:
            directory = Path(home) / "AppData" / "Local" / "Compute Relay" / "ssh"
        for path in (directory.parent, directory):
            if path.is_symlink():
                raise ValueError(f"Relay SSH storage contains a reparse point: {path}")
            path.mkdir(parents=True, exist_ok=True)
            secure_user_private_path(path, directory=True)
        return directory
    home = Path(home or Path.home())
    directory = home / ".local" / "share" / "compute-relay" / "ssh"
    current = home
    parts = directory.relative_to(home).parts
    for index, part in enumerate(parts):
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Relay SSH storage contains a symlink: {current}")
        current.mkdir(mode=0o700, exist_ok=True)
        info = current.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError(f"Relay SSH storage parent must be a directory owned by this account: {current}")
        if info.st_mode & 0o022:
            raise ValueError(f"Relay SSH storage parent is group/world-writable: {current}")
        if index >= len(parts) - 2 and info.st_mode & 0o077:
            os.chmod(current, 0o700)
    return current


def _private_file(path: Path) -> None:
    if path.is_symlink():
        raise ValueError(f"Refusing to use a symlink for Relay SSH identity: {path}")
    if os.name == "nt" and path.exists():
        secure_user_private_path(path)
        return
    if path.exists():
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError(f"Relay SSH identity is not a regular file owned by this account: {path}")
        if info.st_mode & 0o077:
            os.chmod(path, 0o600)


def _atomic_private_text(path: Path, content: str) -> None:
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name != "nt":
            os.chmod(temporary, 0o600)
        else:
            secure_user_private_path(temporary)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _fingerprint(key_line: str) -> str:
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as stream:
        stream.write(key_line + "\n")
        stream.flush()
        result = subprocess.run([SSH_KEYGEN, "-lf", stream.name], capture_output=True, text=True,
                                timeout=5, check=False)
    if result.returncode:
        raise ValueError("OpenSSH could not read an ed25519 public key.")
    fields = result.stdout.split()
    if len(fields) < 2 or not _FINGERPRINT.fullmatch(fields[1]):
        raise ValueError("OpenSSH returned an invalid key fingerprint.")
    return fields[1]


def _validated_public_line(value: str) -> str:
    fields = value.strip().split()
    if len(fields) < 2 or fields[0] != "ssh-ed25519":
        raise ValueError("Relay host identity must be an ed25519 key.")
    return " ".join(fields[:2])


def ensure_host_identity(home: Path | None = None) -> dict[str, str]:
    directory = ssh_directory(home)
    identity = directory / HOST_IDENTITY_NAME
    public_path = Path(str(identity) + ".pub")
    with config_lock(identity):
        _private_file(identity)
        _private_file(public_path)
        if not identity.exists() and public_path.exists():
            raise ValueError("Relay host public key exists without its private key; it was left unchanged.")
        if not identity.exists():
            generated = subprocess.run(
                [SSH_KEYGEN, "-q", "-t", "ed25519", "-N", "", "-C", "compute-relay-host", "-f", str(identity)],
                capture_output=True, text=True, timeout=10, check=False,
            )
            if generated.returncode:
                raise ValueError(generated.stderr.strip() or "Could not create a Relay-only Host identity.")
            if os.name != "nt":
                os.chmod(identity, 0o600)
                os.chmod(public_path, 0o600)
            else:
                secure_user_private_path(identity)
                secure_user_private_path(public_path)
        derived = subprocess.run([SSH_KEYGEN, "-y", "-f", str(identity)],
                                 capture_output=True, text=True, timeout=10, check=False)
        if derived.returncode:
            raise ValueError(derived.stderr.strip() or "Could not read the Relay-only Host identity.")
        derived_line = _validated_public_line(derived.stdout)
        if public_path.exists():
            saved_line = _validated_public_line(public_path.read_text(encoding="utf-8"))
            if saved_line != derived_line:
                raise ValueError("Relay Host public and private keys do not match; files were left unchanged.")
        else:
            _atomic_private_text(public_path, derived_line + " compute-relay-host\n")
        public_line = public_path.read_text(encoding="utf-8").strip()
        return {
            "identity_file": str(identity),
            "public_key": public_line,
            "fingerprint": _fingerprint(derived_line),
        }


def current_host_identity(home: Path | None = None) -> dict[str, str]:
    directory = ssh_directory(home)
    identity = directory / HOST_IDENTITY_NAME
    if not identity.exists() and not identity.is_symlink():
        raise ValueError("No Relay Host key is prepared yet.")
    return ensure_host_identity(home)


def _host_name(host: object) -> str:
    if not isinstance(host, str) or len(host) > 253 or "@" in host or host.startswith("-"):
        raise ValueError("Enter a Worker hostname or IP address without a user name.")
    if not all(_HOST_LABEL.fullmatch(label) for label in host.rstrip(".").split(".")):
        raise ValueError("Enter a valid Worker hostname or IPv4 address.")
    return host.rstrip(".")


def _scan_host_key(host: str, port: int, expected: str) -> str:
    command = [SSH_KEYSCAN, "-T", "5", "-p", str(port), "-t", "ed25519", host]
    if os.name != "nt":
        return _scan_host_key_posix(command, host, port, expected)
    result = run_bounded_process(
        command, input_bytes=None, timeout=10,
        stdout_limit=KEYSCAN_OUTPUT_BYTES, stderr_limit=KEYSCAN_OUTPUT_BYTES,
    )
    if result.timed_out:
        raise WorkerSSHUnavailable(
            f"SSH at {host}:{port} did not respond. Check that the Worker is running and reachable from this Host."
        )
    if result.oversized:
        raise ValueError("Worker host-key scan exceeded its output limit.")
    if result.error:
        raise ValueError("Could not safely read the Worker's SSH host key.")
    return_code = result.returncode
    stdout = result.stdout.decode("utf-8", errors="replace")
    if return_code:
        raise WorkerSSHUnavailable(
            f"Could not read the Worker's Ed25519 SSH key at {host}:{port}. "
            "Check the Worker address, SSH service and firewall, and ensure both machines "
            "are reachable over the same LAN or VPN."
        )
    found_key = False
    for line in stdout.splitlines():
        fields = line.split()
        if len(fields) != 3 or fields[1] != "ssh-ed25519":
            continue
        found_key = True
        if hmac.compare_digest(_fingerprint(" ".join(fields[1:])), expected):
            host_field = host if port == 22 else f"[{host}]:{port}"
            return f"{host_field} {fields[1]} {fields[2]}"
    if not found_key:
        raise WorkerSSHUnavailable(f"SSH at {host}:{port} did not return an Ed25519 host key. Check the Worker SSH service.")
    raise ValueError("The Worker SSH fingerprint does not match its screen. Check the address and compare again.")


def _scan_host_key_posix(command: list[str], host: str, port: int, expected: str) -> str:
    try:
        selector = selectors.DefaultSelector()
    except (OSError, RuntimeError) as error:
        raise ValueError(f"Could not prepare Worker SSH host-key scan: {error}") from error
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    except OSError:
        selector.close()
        raise
    output = {process.stdout: bytearray(), process.stderr: bytearray()}
    total = 0
    deadline = time.monotonic() + 10

    def stop() -> None:
        try:
            os.killpg(process.pid, 9)
        except ProcessLookupError:
            pass
        except OSError:
            process.kill()

    try:
        for stream in output:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ)
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                stop()
                process.wait()
                raise WorkerSSHUnavailable(
                    f"SSH at {host}:{port} did not respond. Check that the Worker is running and reachable from this Host."
                )
            for key, _ in selector.select(remaining):
                try:
                    chunk = os.read(key.fileobj.fileno(), 4096)
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                total += len(chunk)
                if total > KEYSCAN_OUTPUT_BYTES:
                    stop()
                    process.wait()
                    raise ValueError("Worker host-key scan exceeded its output limit.")
                output[key.fileobj].extend(chunk)
        try:
            return_code = process.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired as error:
            raise WorkerSSHUnavailable(
                f"SSH at {host}:{port} did not respond. Check that the Worker is running and reachable from this Host."
            ) from error
    except BaseException:
        if process.poll() is None:
            stop()
            process.wait()
        raise
    finally:
        selector.close()
        for stream in output:
            if not stream.closed:
                stream.close()
    stdout = bytes(output[process.stdout]).decode("utf-8", errors="replace")
    if return_code:
        raise WorkerSSHUnavailable(
            f"Could not read the Worker's Ed25519 SSH key at {host}:{port}. "
            "Check the Worker address, SSH service and firewall, and ensure both machines "
            "are reachable over the same LAN or VPN."
        )
    found_key = False
    for line in stdout.splitlines():
        fields = line.split()
        if len(fields) != 3 or fields[1] != "ssh-ed25519":
            continue
        found_key = True
        if hmac.compare_digest(_fingerprint(" ".join(fields[1:])), expected):
            host_field = host if port == 22 else f"[{host}]:{port}"
            return f"{host_field} {fields[1]} {fields[2]}"
    if not found_key:
        raise WorkerSSHUnavailable(f"SSH at {host}:{port} did not return an Ed25519 host key. Check the Worker SSH service.")
    raise ValueError("The Worker SSH fingerprint does not match its screen. Check the address and compare again.")


def _pin_host_key(host: str, port: int, key_line: str, home: Path | None = None) -> Path:
    directory = ssh_directory(home)
    peer = hashlib.sha256(f"{host}:{port}".encode()).hexdigest()[:24]
    digest = hashlib.sha256(key_line.encode()).hexdigest()[:12]
    path = directory / f"known-host-{peer}-{digest}"
    _private_file(path)
    _atomic_private_text(path, key_line + "\n")
    return path


def _ssh_options(port: int, known_hosts: Path, identity: Path) -> list[str]:
    return [
        "-F", os.devnull, "-T", "-p", str(port),
        "-o", "BatchMode=yes", "-o", "ConnectTimeout=7",
        "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
        "-o", "StrictHostKeyChecking=yes", "-o", f"UserKnownHostsFile={known_hosts}",
        "-o", f"GlobalKnownHostsFile={os.devnull}", "-o", "IdentityAgent=none",
        "-o", "IdentityFile=none", "-o", "IdentitiesOnly=yes",
        "-o", "PreferredAuthentications=publickey", "-o", "PasswordAuthentication=no",
        "-o", "KbdInteractiveAuthentication=no", "-i", str(identity),
    ]


def _pairing_snapshot(config: dict) -> list[object]:
    return [config.get(name) for name in (
        "managed_pairing", "ssh_host", "target", "ssh_port", "identity_file", "known_hosts_file",
    )]


def prepare_worker_pairing(host: str, port: int, expected_fingerprint: str, confirmed: bool,
                           worker_platform: str, config_path: Path | None = None) -> tuple[bool, dict | str]:
    if config_path is None:
        return False, "Host configuration is required to prepare a Relay pairing."
    try:
        host = _host_name(host)
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("SSH port must be an integer from 1 to 65535.")
        if not isinstance(expected_fingerprint, str) or not _FINGERPRINT.fullmatch(expected_fingerprint):
            raise ValueError("The Worker fingerprint is missing or invalid.")
        if confirmed is not True:
            raise ValueError("Compare the Worker fingerprint with its screen and confirm before pairing.")
        if worker_platform != "Linux":
            raise ValueError("Only Linux Workers are available for this status-only pairing flow; Mac and Termux Workers are not supported yet.")
        with config_lock(config_path):
            original = read_json_object(config_path)
            snapshot = _pairing_snapshot(original)
        host_identity = ensure_host_identity()
        host_key = _scan_host_key(host, port, expected_fingerprint)
        known_hosts = _pin_host_key(host, port, host_key)
        pending = {
            "host": host,
            "ssh_port": port,
            "fingerprint": expected_fingerprint,
            "identity_file": host_identity["identity_file"],
            "known_hosts_file": str(known_hosts),
            "active_snapshot": snapshot,
        }
        with config_lock(config_path):
            current = read_json_object(config_path)
            if _pairing_snapshot(current) != snapshot:
                raise ValueError("Saved Worker settings changed during preparation. Review them and retry.")
            current["relay_pairing_pending"] = pending
            atomic_write_json(config_path, current, mode=0o600)
        return True, {**host_identity, "host_fingerprint": host_identity["fingerprint"],
                      "host": host, "ssh_port": port, "fingerprint": expected_fingerprint}
    except WorkerSSHUnavailable as error:
        return False, {"error": str(error), "code": "worker_ssh_unavailable"}
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return False, str(error) or "Could not prepare a Relay pairing."


def verify_worker_pairing(confirmed: bool, config_path: Path | None = None) -> tuple[bool, str]:
    if config_path is None:
        return False, "Host configuration is required to verify a Relay pairing."
    if confirmed is not True:
        return False, "Confirm that this Relay public key was approved on the Worker first."
    try:
        with config_lock(config_path):
            original = read_json_object(config_path)
        pending = original.get("relay_pairing_pending")
        required = {"host", "ssh_port", "fingerprint", "identity_file", "known_hosts_file", "active_snapshot"}
        if not isinstance(pending, dict) or set(pending) != required:
            raise ValueError("Prepare the Host key and pin the Worker fingerprint before verification.")
        host = _host_name(pending.get("host"))
        port = pending.get("ssh_port")
        fingerprint = pending.get("fingerprint")
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("Pending Worker SSH port is invalid; prepare the pairing again.")
        if not isinstance(fingerprint, str) or not _FINGERPRINT.fullmatch(fingerprint):
            raise ValueError("Pending Worker fingerprint is invalid; prepare the pairing again.")
        if pending.get("active_snapshot") != _pairing_snapshot(original):
            raise ValueError("Active Worker settings changed after preparation. Prepare the pairing again.")
        pairing_fields = {
            "target": host,
            "ssh_host": host,
            "ssh_port": port,
            "identity_file": pending["identity_file"],
            "known_hosts_file": pending["known_hosts_file"],
            "worker_host_fingerprint": fingerprint,
            "managed_pairing": True,
            "pairing_protocol": 1,
        }
        from compute_handoff import request_worker
        try:
            response = request_worker(pairing_fields, {"op": "status"})
        except SystemExit as error:
            raise ValueError(f"Relay key verification failed: {error}") from error
        if not isinstance(response, dict) or response.get("ok") is not True or not isinstance(response.get("status"), dict):
            detail = response.get("error", "The Worker did not authenticate this Relay key.") if isinstance(response, dict) else "The Worker returned invalid protocol data."
            raise ValueError(str(detail))
        if response["status"].get("platform") != "Linux":
            raise ValueError("Only Linux Workers are available for this status-only pairing flow.")
        with config_lock(config_path):
            current = read_json_object(config_path)
            if current.get("relay_pairing_pending") != pending or _pairing_snapshot(current) != pending["active_snapshot"]:
                raise ValueError("Saved Worker settings changed during verification. Review them and retry.")
            current.update(pairing_fields)
            current.pop("relay_pairing_pending", None)
            atomic_write_json(config_path, current, mode=0o600)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return False, str(error) or "Could not pair with this Worker."
    return True, (
        f"Relay identity verified and worker.status received from {host}. "
        "Task capabilities are not ready. Keep the Compute Relay app running in Host mode to use MCP worker.status."
    )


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
