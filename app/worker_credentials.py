"""Root-managed Linux Worker identity and forced-command credential state."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import pathlib
import re
import shlex
import stat
import struct
import uuid
import fcntl
from contextlib import contextmanager
from typing import Any


SERVICE_NAME = "compute-relay"
SERVICE_HOME = pathlib.Path("/var/lib/compute-relay")
SSH_DIR = SERVICE_HOME / ".ssh"
AUTHORIZED_KEYS = SSH_DIR / "authorized_keys"
CONFIG_DIR = pathlib.Path("/etc/compute-relay")
CREDENTIALS_FILE = CONFIG_DIR / "credentials.json"
LOCK_FILE = CONFIG_DIR / "credentials.lock"
IDENTITY_FILE = CONFIG_DIR / "identity.json"
MAX_HELPER_FRAME = 16 * 1024
MAX_HELPER_DEPTH = 32
MAX_CREDENTIALS_BYTES = 1024 * 1024
MAX_PUBLIC_KEY_BYTES = 8192
AUTHORIZED_KEYS_MODE = 0o640
INITIAL_GRANTS = ["worker.status"]
INFERENCE_GRANTS = [*INITIAL_GRANTS, "inference", "worker.capabilities", "models.list",
                    "task.submit", "task.get", "task.cancel"]
_UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
_BASE64_RE = re.compile(r"^[A-Za-z0-9+/]+={0,2}$")


class CredentialError(RuntimeError):
    pass


def canonical_uuid(value: Any) -> bool:
    return isinstance(value, str) and bool(_UUID_RE.fullmatch(value))


def parse_helper_frame(frame: bytes) -> dict[str, Any]:
    if not isinstance(frame, bytes) or not frame or len(frame) > MAX_HELPER_FRAME:
        raise CredentialError("Invalid helper request size.")
    if not frame.endswith(b"\n") or b"\n" in frame[:-1] or b"\r" in frame:
        raise CredentialError("Helper request must be one UTF-8 JSON line followed by EOF.")
    try:
        text = frame[:-1].decode("utf-8", errors="strict")
        _check_helper_depth(frame[:-1])
        pairs = json.loads(text, object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as error:
        raise CredentialError("Malformed helper request.") from error
    if not isinstance(pairs, dict):
        raise CredentialError("Helper request must be an object.")
    if pairs.get("action") == "credential-add":
        if set(pairs) != {"action", "public_key"}:
            raise CredentialError("Invalid credential-add fields.")
        key = pairs["public_key"]
        if not isinstance(key, str) or _utf8_size(key) > MAX_PUBLIC_KEY_BYTES:
            raise CredentialError("Invalid public key size.")
    elif pairs.get("action") == "credential-inference":
        if (set(pairs) != {"action", "credential_id", "fingerprint", "enabled"} or
                not canonical_uuid(pairs.get("credential_id")) or type(pairs.get("enabled")) is not bool or
                not isinstance(pairs.get("fingerprint"), str) or
                not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", pairs["fingerprint"])):
            raise CredentialError("Invalid credential-inference fields.")
    elif pairs.get("action") == "credential-revoke":
        if set(pairs) != {"action", "credential_id"} or not canonical_uuid(pairs.get("credential_id")):
            raise CredentialError("Invalid credential-revoke fields.")
    else:
        raise CredentialError("Unsupported credential action.")
    return pairs


def _check_helper_depth(data: bytes) -> None:
    depth = 0
    in_string = False
    escaped = False
    for byte in data:
        if in_string:
            if escaped:
                escaped = False
            elif byte == 0x5C:
                escaped = True
            elif byte == 0x22:
                in_string = False
        elif byte == 0x22:
            in_string = True
        elif byte in (0x7B, 0x5B):
            depth += 1
            if depth > MAX_HELPER_DEPTH:
                raise CredentialError("Helper request nesting limit exceeded.")
        elif byte in (0x7D, 0x5D):
            depth -= 1


def _utf8_size(value: str) -> int:
    try:
        return len(value.encode("utf-8", errors="strict"))
    except UnicodeEncodeError as error:
        raise CredentialError("Helper text contains invalid Unicode.") from error


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise CredentialError("Duplicate helper request field.")
        result[key] = value
    return result


def validate_ed25519_public_key(public_key: str) -> tuple[str, str]:
    if not isinstance(public_key, str) or _utf8_size(public_key) > MAX_PUBLIC_KEY_BYTES:
        raise CredentialError("Invalid public key size.")
    fields = public_key.split()
    if len(fields) != 2 or fields[0] != "ssh-ed25519" or not _BASE64_RE.fullmatch(fields[1]):
        raise CredentialError("Only one ssh-ed25519 public key is accepted.")
    try:
        blob = base64.b64decode(fields[1], validate=True)
    except (ValueError, base64.binascii.Error) as error:
        raise CredentialError("Malformed ssh-ed25519 key data.") from error
    if len(blob) != 4 + 11 + 4 + 32:
        raise CredentialError("Malformed ssh-ed25519 key data.")
    alg_len = struct.unpack(">I", blob[:4])[0]
    alg = blob[4:4 + alg_len]
    offset = 4 + alg_len
    key_len = struct.unpack(">I", blob[offset:offset + 4])[0]
    key = blob[offset + 4:]
    if alg_len != 11 or alg != b"ssh-ed25519" or key_len != 32 or len(key) != 32:
        raise CredentialError("Malformed ssh-ed25519 key data.")
    normalized = "ssh-ed25519 " + base64.b64encode(blob).decode("ascii")
    fingerprint = "SHA256:" + base64.b64encode(hashlib.sha256(blob).digest()).decode("ascii").rstrip("=")
    return normalized, fingerprint


def _safe_options_value(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def forced_key_line(public_key: str, credential_id: str, runtime: str,
                    dispatcher: str) -> str:
    if not canonical_uuid(credential_id):
        raise CredentialError("Invalid server-issued credential ID.")
    normalized, _ = validate_ed25519_public_key(public_key)
    command = " ".join((shlex.quote(runtime), "-B", shlex.quote(dispatcher),
                        "--credential-id", credential_id))
    return ("restrict,command=\"" + _safe_options_value(command) + "\" " +
            normalized + " compute-relay:" + credential_id)


class CredentialStore:
    """Testable root-owned store; production paths are fixed and callers cannot override them."""

    def __init__(self, root: str | os.PathLike[str] = "/", *, root_uid: int = 0,
                 root_gid: int = 0, service_gid: int = 0):
        self.root = pathlib.Path(root)
        self.root_uid = root_uid
        self.root_gid = root_gid
        self.service_gid = service_gid
        self.home = self.root / SERVICE_HOME.relative_to("/")
        self.ssh_dir = self.home / ".ssh"
        self.authorized_keys = self.ssh_dir / "authorized_keys"
        self.config_dir = self.root / CONFIG_DIR.relative_to("/")
        self.credentials_file = self.config_dir / "credentials.json"
        self.lock_file = self.config_dir / "credentials.lock"
        self.identity_file = self.config_dir / "identity.json"

    def _lstat(self, path: pathlib.Path):
        try:
            return path.lstat()
        except FileNotFoundError:
            return None

    def _check_parent_chain(self, path: pathlib.Path) -> None:
        relative_parent = path.parent.relative_to(self.root)
        current = self.root
        root_info = current.lstat()
        if not stat.S_ISDIR(root_info.st_mode) or root_info.st_uid != self.root_uid or root_info.st_mode & 0o022:
            raise CredentialError("Untrusted Relay state root.")
        for part in relative_parent.parts:
            current = current / part
            info = self._lstat(current)
            if info is None or not stat.S_ISDIR(info.st_mode) or info.st_uid != self.root_uid or info.st_mode & 0o022:
                raise CredentialError("Untrusted Relay state directory.")

    def _check_directory(self, path: pathlib.Path, *, gid: int, mode: int) -> None:
        self._check_parent_chain(path / "entry")
        info = self._lstat(path)
        if (info is None or stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode) or
                info.st_uid != self.root_uid or info.st_gid != gid or stat.S_IMODE(info.st_mode) != mode):
            raise CredentialError("Relay state directory ownership or mode is unsafe.")

    def _check_file(self, path: pathlib.Path, *, gid: int, mode: int,
                    max_bytes: int) -> bytes:
        self._check_parent_chain(path)
        parent = path.parent
        parent_info = parent.lstat()
        expected_parent = ((self.root_uid, self.service_gid, 0o750) if parent == self.config_dir else
                           (self.root_uid, self.service_gid, 0o710) if parent == self.ssh_dir else
                           (self.root_uid, self.root_gid, 0o700))
        if (parent_info.st_uid, parent_info.st_gid, stat.S_IMODE(parent_info.st_mode)) != expected_parent:
            raise CredentialError("Relay state directory ownership or mode is unsafe.")
        dir_fd = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
        try:
            fd = os.open(path.name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=dir_fd)
            try:
                info = os.fstat(fd)
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != self.root_uid or info.st_gid != gid or
                        stat.S_IMODE(info.st_mode) != mode or info.st_size > max_bytes):
                    raise CredentialError("Relay state file ownership or mode is unsafe.")
                chunks = []
                remaining = max_bytes + 1
                while remaining:
                    chunk = os.read(fd, min(65536, remaining))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    remaining -= len(chunk)
                data = b"".join(chunks)
                if len(data) > max_bytes:
                    raise CredentialError("Relay state file exceeds its size limit.")
                return data
            finally:
                os.close(fd)
        finally:
            os.close(dir_fd)

    def _check_file_metadata(self, path: pathlib.Path, *, gid: int, mode: int,
                              max_bytes: int) -> None:
        self._check_parent_chain(path)
        parent = path.parent
        parent_info = parent.lstat()
        expected_parent = ((self.root_uid, self.service_gid, 0o750) if parent == self.config_dir else
                           (self.root_uid, self.service_gid, 0o710) if parent == self.ssh_dir else
                           (self.root_uid, self.root_gid, 0o700))
        if (parent_info.st_uid, parent_info.st_gid, stat.S_IMODE(parent_info.st_mode)) != expected_parent:
            raise CredentialError("Relay state directory ownership or mode is unsafe.")
        info = self._lstat(path)
        if (info is None or stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or
                info.st_uid != self.root_uid or info.st_gid != gid or
                stat.S_IMODE(info.st_mode) != mode or info.st_size > max_bytes):
            raise CredentialError("Relay state file ownership or mode is unsafe.")

    def _atomic_write(self, path: pathlib.Path, data: bytes, *, gid: int, mode: int,
                      parent_gid: int, parent_mode: int) -> None:
        self._check_parent_chain(path)
        parent = path.parent
        parent_info = parent.lstat()
        if (parent_info.st_uid, parent_info.st_gid, stat.S_IMODE(parent_info.st_mode)) != (
                self.root_uid, parent_gid, parent_mode):
            raise CredentialError("Relay state directory ownership or mode is unsafe.")
        dir_fd = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
        temporary = "." + path.name + "." + uuid.uuid4().hex + ".tmp"
        try:
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                         mode, dir_fd=dir_fd)
            try:
                if os.geteuid() == 0:
                    os.fchown(fd, self.root_uid, gid)
                elif (self.root_uid, gid) != (os.geteuid(), os.getegid()):
                    raise CredentialError("Cannot create root-managed Relay state.")
                os.fchmod(fd, mode)
                view = memoryview(data)
                while view:
                    written = os.write(fd, view)
                    view = view[written:]
                os.fsync(fd)
            finally:
                os.close(fd)
            os.replace(temporary, path.name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
            os.fsync(dir_fd)
        finally:
            try:
                os.unlink(temporary, dir_fd=dir_fd)
            except FileNotFoundError:
                pass
            os.close(dir_fd)

    def initialize_layout(self) -> None:
        self.assert_clean()
        self._create_dir(self.root / "var", self.root_uid, self.root_gid, 0o755)
        self._create_dir(self.root / "var/lib", self.root_uid, self.root_gid, 0o755)
        self._create_dir(self.home, self.root_uid, self.service_gid, 0o750)
        self._create_dir(self.ssh_dir, self.root_uid, self.service_gid, 0o710)
        self._create_dir(self.root / "etc", self.root_uid, self.root_gid, 0o755)
        self._create_dir(self.config_dir, self.root_uid, self.service_gid, 0o750)
        self._create_file_if_missing(self.authorized_keys, b"", gid=self.service_gid, mode=AUTHORIZED_KEYS_MODE,
                                     parent_gid=self.service_gid, parent_mode=0o710)
        self._create_file_if_missing(self.credentials_file, b'{"version":1,"credentials":{}}\n',
                                     gid=self.service_gid, mode=0o640,
                                     parent_gid=self.service_gid, parent_mode=0o750)
        self._create_file_if_missing(self.lock_file, b"", gid=self.root_gid, mode=0o600,
                                     parent_gid=self.service_gid, parent_mode=0o750)

    def assert_clean(self) -> None:
        if self._lstat(self.home) is not None or self._lstat(self.config_dir) is not None:
            raise CredentialError("Unmarked Relay state already exists; initialization refused.")

    def validate_identity_marker(self, service_uid: int, service_gid: int) -> None:
        raw = self._check_file(self.identity_file, gid=self.service_gid, mode=0o640, max_bytes=4096)
        try:
            marker = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=_unique_object)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise CredentialError("Relay identity marker is malformed.") from error
        if (not isinstance(marker, dict) or set(marker) != {"version", "uid", "gid"} or
                isinstance(marker.get("version"), bool) or marker.get("version") != 1 or
                isinstance(marker.get("uid"), bool) or marker.get("uid") != service_uid or
                isinstance(marker.get("gid"), bool) or marker.get("gid") != service_gid):
            raise CredentialError("Relay identity marker does not match the service account.")

    def create_identity_marker(self, service_uid: int, service_gid: int) -> None:
        if self._lstat(self.identity_file) is not None:
            self.validate_identity_marker(service_uid, service_gid)
            return
        data = json.dumps({"version": 1, "uid": service_uid, "gid": service_gid},
                          separators=(",", ":"), sort_keys=True).encode("utf-8") + b"\n"
        self._atomic_write(self.identity_file, data, gid=self.service_gid, mode=0o640,
                           parent_gid=self.service_gid, parent_mode=0o750)

    def _create_dir(self, path: pathlib.Path, uid: int, gid: int, mode: int) -> None:
        info = self._lstat(path)
        if info is None:
            parent_info = path.parent.lstat()
            if not stat.S_ISDIR(parent_info.st_mode) or parent_info.st_uid != self.root_uid or parent_info.st_mode & 0o022:
                raise CredentialError("Untrusted Relay state parent.")
            os.mkdir(path, mode)
            if os.geteuid() == 0:
                os.chown(path, uid, gid)
            elif (uid, gid) != (os.geteuid(), os.getegid()):
                raise CredentialError("Cannot create root-managed Relay state.")
            os.chmod(path, mode)
            info = path.lstat()
        if (stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode) or info.st_uid != uid or
                info.st_gid != gid or stat.S_IMODE(info.st_mode) != mode):
            raise CredentialError("Relay state directory ownership or mode is unsafe.")

    def _create_file_if_missing(self, path: pathlib.Path, data: bytes, *, gid: int,
                                mode: int, parent_gid: int, parent_mode: int) -> None:
        if self._lstat(path) is not None:
            # Refuse unsafe pre-existing files; never repair or follow them.
            self._check_file(path, gid=gid, mode=mode, max_bytes=MAX_CREDENTIALS_BYTES)
            return
        self._atomic_write(path, data, gid=gid, mode=mode,
                           parent_gid=parent_gid, parent_mode=parent_mode)

    def validate_layout(self) -> None:
        self._check_directory(self.home, gid=self.service_gid, mode=0o750)
        self._check_directory(self.ssh_dir, gid=self.service_gid, mode=0o710)
        self._check_directory(self.config_dir, gid=self.service_gid, mode=0o750)
        # OpenSSH reads this public-key list as the target user. Only root may write it.
        self._check_file_metadata(self.authorized_keys, gid=self.service_gid, mode=AUTHORIZED_KEYS_MODE,
                                  max_bytes=MAX_CREDENTIALS_BYTES)
        self._check_file(self.credentials_file, gid=self.service_gid, mode=0o640,
                         max_bytes=MAX_CREDENTIALS_BYTES)
        self._check_file_metadata(self.lock_file, gid=self.root_gid, mode=0o600, max_bytes=0)
        self._check_file_metadata(self.identity_file, gid=self.service_gid, mode=0o640, max_bytes=4096)

    @contextmanager
    def _mutation_lock(self):
        self._check_directory(self.config_dir, gid=self.service_gid, mode=0o750)
        self._check_file(self.lock_file, gid=self.root_gid, mode=0o600, max_bytes=0)
        dir_fd = os.open(self.config_dir, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) |
                         getattr(os, "O_NOFOLLOW", 0))
        try:
            fd = os.open(self.lock_file.name, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), dir_fd=dir_fd)
            try:
                info = os.fstat(fd)
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != self.root_uid or
                        info.st_gid != self.root_gid or stat.S_IMODE(info.st_mode) != 0o600):
                    raise CredentialError("Credential lock ownership or mode is unsafe.")
                fcntl.flock(fd, fcntl.LOCK_EX)
                yield
            finally:
                if fd >= 0:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                    os.close(fd)
        finally:
            os.close(dir_fd)

    def _read_registry(self) -> dict[str, Any]:
        self.validate_layout()
        raw = self._check_file(self.credentials_file, gid=self.service_gid, mode=0o640,
                               max_bytes=MAX_CREDENTIALS_BYTES)
        try:
            registry = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=_unique_object)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise CredentialError("Credential registry is malformed.") from error
        version = registry.get("version") if isinstance(registry, dict) else None
        if (not isinstance(registry, dict) or set(registry) != {"version", "credentials"} or
                isinstance(version, bool) or version != 1):
            raise CredentialError("Credential registry schema is invalid.")
        credentials = registry.get("credentials")
        if not isinstance(credentials, dict):
            raise CredentialError("Credential registry schema is invalid.")
        for credential_id, record in credentials.items():
            if not canonical_uuid(credential_id) or not isinstance(record, dict):
                raise CredentialError("Credential registry record is invalid.")
            if (set(record) not in ({"host_id", "fingerprint", "public_key", "grants"},
                                        {"host_id", "fingerprint", "public_key", "grants", "inference_epoch"}) or
                    ("inference_epoch" in record and not canonical_uuid(record["inference_epoch"])) or
                    not canonical_uuid(record.get("host_id")) or
                    not isinstance(record.get("fingerprint"), str) or
                    not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", record["fingerprint"]) or
                    not isinstance(record.get("public_key"), str) or
                    not isinstance(record.get("grants"), list) or
                    record["grants"] not in (INITIAL_GRANTS, INFERENCE_GRANTS)):
                raise CredentialError("Credential registry record is invalid.")
            normalized, fingerprint = validate_ed25519_public_key(record["public_key"])
            if normalized != record["public_key"] or fingerprint != record["fingerprint"]:
                raise CredentialError("Credential registry key fingerprint is invalid.")
        return registry

    def load_credential(self, credential_id: str) -> dict[str, Any] | None:
        if not canonical_uuid(credential_id):
            return None
        return self._read_registry()["credentials"].get(credential_id)

    def validate_key_bindings(self, *, runtime: str, dispatcher: str) -> None:
        registry = self._read_registry()
        keys = self._read_keys()
        self._assert_keys_match_registry(keys, registry, runtime, dispatcher)

    def _read_keys(self) -> list[str]:
        data = self._check_file(self.authorized_keys, gid=self.service_gid, mode=AUTHORIZED_KEYS_MODE,
                                max_bytes=MAX_CREDENTIALS_BYTES)
        try:
            text = data.decode("utf-8", errors="strict")
        except UnicodeDecodeError as error:
            raise CredentialError("Relay authorized_keys is malformed.") from error
        return [line for line in text.splitlines() if line]

    def _assert_keys_match_registry(self, keys: list[str], registry: dict[str, Any],
                                    runtime: str, dispatcher: str,
                                    allow_missing_id: str | None = None) -> None:
        expected = {
            forced_key_line(record["public_key"], credential_id, runtime, dispatcher)
            for credential_id, record in registry["credentials"].items()
        }
        missing = expected - set(keys)
        allowed_missing = set()
        if allow_missing_id in registry["credentials"]:
            record = registry["credentials"][allow_missing_id]
            allowed_missing.add(forced_key_line(record["public_key"], allow_missing_id, runtime, dispatcher))
        if len(keys) != len(set(keys)) or set(keys) - expected or missing - allowed_missing:
            raise CredentialError("Relay authorized_keys does not match its credential registry.")

    def add_credential(self, public_key: str, *, runtime: str, dispatcher: str) -> dict[str, Any]:
        normalized, fingerprint = validate_ed25519_public_key(public_key)
        self.validate_layout()
        with self._mutation_lock():
            return self._add_locked(normalized, fingerprint, runtime, dispatcher)

    def _add_locked(self, normalized: str, fingerprint: str, runtime: str,
                    dispatcher: str) -> dict[str, Any]:
        registry = self._read_registry()
        keys = self._read_keys()
        for existing_id, existing in registry["credentials"].items():
            if existing["fingerprint"] == fingerprint:
                expected = forced_key_line(existing["public_key"], existing_id, runtime, dispatcher)
                if normalized != existing["public_key"]:
                    raise CredentialError("Public key conflicts with existing Relay credential state.")
                self._assert_keys_match_registry(keys, registry, runtime, dispatcher,
                                                 allow_missing_id=existing_id)
                if expected not in keys:
                    self._write_keys([*keys, expected])
                return {"credential_id": existing_id, "host_id": existing["host_id"],
                        "fingerprint": fingerprint, "grants": existing["grants"], "created": False}
        self._assert_keys_match_registry(keys, registry, runtime, dispatcher)
        credential_id = str(uuid.uuid4())
        host_id = str(uuid.uuid4())
        if (credential_id in registry["credentials"] or
                any(record["host_id"] == host_id for record in registry["credentials"].values())):
            raise CredentialError("Credential ID collision.")
        line = forced_key_line(normalized, credential_id, runtime, dispatcher)
        if line in keys:
            raise CredentialError("Public key collision in Relay authorization state.")
        record = {"host_id": host_id, "fingerprint": fingerprint,
                  "public_key": normalized, "grants": list(INITIAL_GRANTS)}
        old_registry = self._registry_bytes(registry)
        new_registry = dict(registry)
        new_registry["credentials"] = dict(registry["credentials"])
        new_registry["credentials"][credential_id] = record
        new_bytes = self._registry_bytes(new_registry)
        new_keys = [*keys, line]
        keys_bytes = self._keys_bytes(new_keys)
        # Registry first: a key is never usable unless its server-issued ID exists.
        self._atomic_write(self.credentials_file, new_bytes, gid=self.service_gid, mode=0o640,
                           parent_gid=self.service_gid, parent_mode=0o750)
        try:
            self._atomic_write(self.authorized_keys, keys_bytes, gid=self.service_gid, mode=AUTHORIZED_KEYS_MODE,
                               parent_gid=self.service_gid, parent_mode=0o710)
        except Exception:
            self._atomic_write(self.credentials_file, old_registry, gid=self.service_gid, mode=0o640,
                               parent_gid=self.service_gid, parent_mode=0o750)
            raise
        return {"credential_id": credential_id, "host_id": host_id,
                "fingerprint": fingerprint, "grants": list(INITIAL_GRANTS), "created": True}

    def _write_keys(self, keys: list[str]) -> None:
        data = self._keys_bytes(keys)
        self._atomic_write(self.authorized_keys, data, gid=self.service_gid, mode=AUTHORIZED_KEYS_MODE,
                           parent_gid=self.service_gid, parent_mode=0o710)

    @staticmethod
    def _keys_bytes(keys: list[str]) -> bytes:
        data = ("\n".join(keys) + ("\n" if keys else "")).encode("utf-8")
        if len(data) > MAX_CREDENTIALS_BYTES:
            raise CredentialError("Relay authorized_keys exceeds its size limit.")
        return data

    @staticmethod
    def _registry_bytes(registry: dict[str, Any]) -> bytes:
        data = json.dumps(registry, separators=(",", ":"), sort_keys=True).encode("utf-8") + b"\n"
        if len(data) > MAX_CREDENTIALS_BYTES:
            raise CredentialError("Credential registry exceeds its size limit.")
        return data

    def set_inference(self, credential_id: str, fingerprint: str, enabled: bool, *,
                      runtime: str, dispatcher: str) -> dict[str, Any]:
        if not canonical_uuid(credential_id) or type(enabled) is not bool:
            raise CredentialError("Invalid credential inference request.")
        with self._mutation_lock():
            registry = self._read_registry()
            record = registry["credentials"].get(credential_id)
            if record is None or record["fingerprint"] != fingerprint:
                raise CredentialError("The selected Host credential does not match the Worker registry.")
            if enabled:
                self._assert_keys_match_registry(self._read_keys(), registry, runtime, dispatcher)
            grants = INFERENCE_GRANTS if enabled else INITIAL_GRANTS
            if record["grants"] != grants:
                record["grants"] = list(grants)
                record["inference_epoch"] = str(uuid.uuid4())
                self._atomic_write(self.credentials_file, self._registry_bytes(registry), gid=self.service_gid,
                                   mode=0o640, parent_gid=self.service_gid, parent_mode=0o750)
            return {"credential_id": credential_id, "grants": list(grants)}

    def revoke_credential(self, credential_id: str, *, runtime: str,
                          dispatcher: str) -> dict[str, Any]:
        if not canonical_uuid(credential_id):
            raise CredentialError("Invalid server-issued credential ID.")
        with self._mutation_lock():
            return self._revoke_locked(credential_id, runtime, dispatcher)

    def _revoke_locked(self, credential_id: str, runtime: str,
                       dispatcher: str) -> dict[str, Any]:
        registry = self._read_registry()
        record = registry["credentials"].get(credential_id)
        keys = self._read_keys()
        if record is None:
            orphan = [line for line in keys if credential_id in line]
            if orphan:
                key_match = (re.search(r" ssh-ed25519 ([A-Za-z0-9+/]+={0,2}) compute-relay:" +
                                       re.escape(credential_id) + r"\Z", orphan[0])
                             if len(orphan) == 1 else None)
                try:
                    orphan_key, fingerprint = validate_ed25519_public_key("ssh-ed25519 " + key_match.group(1)) if key_match else (None, None)
                except CredentialError:
                    orphan_key, fingerprint = None, None
                if (len(orphan) != 1 or orphan_key is None or
                        any(record["fingerprint"] == fingerprint for record in registry["credentials"].values()) or
                        orphan[0] != forced_key_line(orphan_key, credential_id, runtime, dispatcher)):
                    raise CredentialError("Orphaned credential key is malformed; revoke refused.")
                remaining = [line for line in keys if line != orphan[0]]
                self._assert_keys_match_registry(remaining, registry, runtime, dispatcher)
                self._write_keys(remaining)
                return {"credential_id": credential_id, "revoked": True}
            self._assert_keys_match_registry(keys, registry, runtime, dispatcher)
            return {"credential_id": credential_id, "revoked": False}
        self._assert_keys_match_registry(keys, registry, runtime, dispatcher, allow_missing_id=credential_id)
        marker = "compute-relay:" + credential_id
        matching = [line for line in keys if line.split()[-1] == marker]
        if len(matching) > 1:
            raise CredentialError("Credential key collision; revoke refused.")
        # Registry first: active sessions are denied even if key-file cleanup then fails.
        updated = dict(registry)
        updated["credentials"] = dict(registry["credentials"])
        del updated["credentials"][credential_id]
        data = self._registry_bytes(updated)
        self._atomic_write(self.credentials_file, data, gid=self.service_gid, mode=0o640,
                           parent_gid=self.service_gid, parent_mode=0o750)
        if matching:
            self._write_keys([line for line in keys if line.split()[-1] != marker])
        return {"credential_id": credential_id, "revoked": True}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise CredentialError("Duplicate JSON object field.")
        result[key] = value
    return result
