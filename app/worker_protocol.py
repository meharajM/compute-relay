#!/usr/bin/env python3
"""Validate Worker protocol frames and route credential-authorized operations."""

from __future__ import annotations

import json
import math
import os
import pathlib
import platform
import re
import selectors
import shutil
import stat
import sys
import types
import uuid
import time
from typing import Any, BinaryIO, TextIO


MAX_REQUEST_BYTES = 16 * 1024 * 1024
MAX_RESPONSE_BYTES = 16 * 1024 * 1024
REQUEST_READ_TIMEOUT_SECONDS = 15
MAX_DEPTH = 32
MAX_OBJECT_MEMBERS = 128
MAX_ARRAY_ITEMS = 256
MAX_TEXT_BYTES = 2 * 1024 * 1024

OPERATIONS = {
    "worker.capabilities",
    "worker.status",
    "models.list",
    "task.submit",
    "task.get",
    "task.cancel",
    "task.lookup",
    "task.artifact.read",
}
TASK_ID_OPERATIONS = {"task.get", "task.cancel", "task.artifact.read"}
TASK_ID_RE = re.compile(r"^[0-9a-f]{32}$")


class ProtocolError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message[:200]


def _object_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError("invalid_request", "Duplicate JSON object key.")
        result[key] = value
    return result


def _reject_constant(_: str) -> None:
    raise ProtocolError("invalid_request", "Non-finite JSON number.")


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ProtocolError("invalid_request", "Non-finite JSON number.")
    return number


def _text_size(value: str) -> int:
    try:
        encoded = value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as error:
        raise ProtocolError("invalid_request", "JSON text contains invalid Unicode.") from error
    return len(encoded)


def _check_raw_depth(data: bytes) -> None:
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
        elif byte in (0x7B, 0x5B):  # { [
            depth += 1
            if depth > MAX_DEPTH:
                raise ProtocolError("invalid_request", "JSON nesting limit exceeded.")
        elif byte in (0x7D, 0x5D):  # } ]
            depth -= 1


def _check_structure(root: Any) -> None:
    stack: list[tuple[Any, int]] = [(root, 1)]
    while stack:
        value, depth = stack.pop()
        if depth > MAX_DEPTH:
            raise ProtocolError("invalid_request", "JSON nesting limit exceeded.")
        if isinstance(value, dict):
            if len(value) > MAX_OBJECT_MEMBERS:
                raise ProtocolError("invalid_request", "JSON object member limit exceeded.")
            for key, child in value.items():
                if _text_size(key) > MAX_TEXT_BYTES:
                    raise ProtocolError("invalid_request", "JSON text limit exceeded.")
                stack.append((child, depth + 1))
        elif isinstance(value, list):
            if len(value) > MAX_ARRAY_ITEMS:
                raise ProtocolError("invalid_request", "JSON array item limit exceeded.")
            stack.extend((child, depth + 1) for child in value)
        elif isinstance(value, str) and _text_size(value) > MAX_TEXT_BYTES:
            raise ProtocolError("invalid_request", "JSON text limit exceeded.")


def _is_uuid4(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 36:
        return False
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError):
        return False
    return str(parsed) == value and parsed.version == 4 and parsed.variant == uuid.RFC_4122


def parse_request_frame(frame: bytes) -> dict[str, Any]:
    """Parse exactly one bounded UTF-8 JSON line and validate the v1 envelope."""
    if not isinstance(frame, bytes):
        raise ProtocolError("invalid_request", "Request frame must be bytes.")
    if len(frame) > MAX_REQUEST_BYTES:
        raise ProtocolError("request_too_large", "Request frame exceeds 16 MiB.")
    if not frame.endswith(b"\n") or b"\r" in frame[:-1]:
        raise ProtocolError("invalid_request", "Request must end with one LF followed by EOF.")
    body = frame[:-1]
    if b"\n" in body:
        raise ProtocolError("invalid_request", "Request must contain exactly one JSON line.")
    try:
        text = body.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise ProtocolError("invalid_request", "Request is not valid UTF-8.") from error

    _check_raw_depth(body)
    try:
        request = json.loads(
            text,
            object_pairs_hook=_object_no_duplicates,
            parse_constant=_reject_constant,
            parse_float=_finite_float,
        )
    except ProtocolError:
        raise
    except (json.JSONDecodeError, RecursionError, ValueError) as error:
        raise ProtocolError("invalid_request", "Request is not one valid JSON value.") from error
    if not isinstance(request, dict):
        raise ProtocolError("invalid_request", "Request root must be an object.")
    _check_structure(request)

    required = {"protocol_version", "request_id", "operation", "payload"}
    allowed = required | {"task_id"}
    if not required.issubset(request) or not set(request).issubset(allowed):
        raise ProtocolError("invalid_request", "Request envelope fields are invalid.")
    version = request["protocol_version"]
    if isinstance(version, bool) or not isinstance(version, int):
        raise ProtocolError("invalid_request", "Protocol version must be an integer.")
    if version != 1:
        raise ProtocolError("unsupported_version", "Protocol version is not supported.")
    if not _is_uuid4(request["request_id"]):
        raise ProtocolError("invalid_request", "request_id must be a canonical UUIDv4.")
    operation = request["operation"]
    if not isinstance(operation, str) or operation not in OPERATIONS:
        raise ProtocolError("invalid_request", "Unknown protocol operation.")
    payload = request["payload"]
    if not isinstance(payload, dict):
        raise ProtocolError("invalid_request", "Invalid operation payload.")
    if operation == "task.get":
        if set(payload) - {"after"} or type(payload.get("after", 0)) is not int or payload.get("after", 0) < 0:
            raise ProtocolError("invalid_request", "Invalid progress offset.")
    elif operation == "task.lookup":
        if (set(payload) != {"submission_id", "digest"} or not _is_uuid4(payload.get("submission_id"))
                or not isinstance(payload.get("digest"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", payload["digest"])):
            raise ProtocolError("invalid_request", "Invalid task receipt lookup.")
    elif operation != "task.submit" and payload:
        raise ProtocolError("invalid_request", "Operation takes no payload.")
    if operation != "worker.status" and len(frame) > 128 * 1024:
        raise ProtocolError("request_too_large", "Task request exceeds size limit.")

    has_task_id = "task_id" in request
    if operation in TASK_ID_OPERATIONS:
        task_id = request.get("task_id")
        if not isinstance(task_id, str) or not TASK_ID_RE.fullmatch(task_id):
            raise ProtocolError("invalid_request", "task_id must be a 128-bit lowercase hex ID.")
    elif has_task_id:
        raise ProtocolError("invalid_request", "task_id is not allowed for this operation.")
    return request


def _unauthorized(request_id: str | None) -> dict[str, Any]:
    return _error_response("unauthorized", "Credential is unknown, revoked, or not authorized.", request_id)


def dispatch_request(request: dict[str, Any], credential: dict[str, Any] | None, *,
                     credential_id: str | None = None) -> dict[str, Any]:
    """Serve aggregate status locally and forward granted inference calls to the service."""
    grants = credential.get("grants") if isinstance(credential, dict) else None
    grant = "task.get" if request["operation"] == "task.lookup" else request["operation"]
    if not isinstance(grants, list) or grant not in grants:
        return _unauthorized(request["request_id"])
    if request["operation"] == "worker.status":
        return {
            "protocol_version": 1,
            "request_id": request["request_id"],
            "ok": True,
            "result": {"status": _sample_worker_status()},
        }
    if (_is_uuid4(credential_id) and "inference" in grants and
            request["operation"] in {"worker.capabilities", "models.list", "task.submit", "task.get", "task.cancel", "task.lookup"}):
        try:
            transport = _load_trusted_module(pathlib.Path(__file__).parent, "task_socket.py")
            return transport.request_task_service(request, credential_id)
        except (OSError, ImportError, KeyError, ValueError, RuntimeError):
            return _error_response("capability_unavailable", "Worker task service is unavailable.", request["request_id"])
    return {
        "protocol_version": 1,
        "request_id": request["request_id"],
        "ok": False,
        "error": {
            "code": "capability_unavailable",
            "message": "This Worker protocol capability is not enabled.",
            "retryable": False,
        },
    }


def _sample_worker_status() -> dict[str, Any]:
    """Return bounded aggregate host resources; never inspect processes or owner paths."""
    memory: dict[str, int] = {}
    try:
        with open("/proc/meminfo", "r", encoding="ascii") as stream:
            for line in stream:
                name, separator, value = line.partition(":")
                if separator and name in {"MemTotal", "MemAvailable", "SwapFree"}:
                    fields = value.split()
                    if fields and fields[0].isdigit():
                        memory[name] = int(fields[0]) * 1024
    except (OSError, UnicodeError):
        pass
    try:
        load = [round(value, 2) for value in os.getloadavg()]
    except (AttributeError, OSError):
        load = None
    try:
        disk_free_gib = round(shutil.disk_usage("/").free / (1024 ** 3), 2)
    except OSError:
        disk_free_gib = None
    return {
        "platform": platform.system(),
        "cpu_count": os.cpu_count() or 1,
        "load": load,
        "memory_total_mib": round(memory.get("MemTotal", 0) / 1048576),
        "memory_available_mib": round(memory.get("MemAvailable", 0) / 1048576),
        "swap_free_mib": round(memory.get("SwapFree", 0) / 1048576),
        "disk_free_gib": disk_free_gib,
        "battery": None,
        "sampled_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def _error_response(code: str, message: str, request_id: str | None = None) -> dict[str, Any]:
    return {
        "protocol_version": 1,
        "request_id": request_id,
        "ok": False,
        "error": {"code": code, "message": message[:200], "retryable": False},
    }


def _write_response(response: dict[str, Any], stdout: BinaryIO) -> None:
    encoded = json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    if len(encoded) > MAX_RESPONSE_BYTES:
        encoded = json.dumps(
            _error_response("internal_error", "Response exceeds protocol limit.", response.get("request_id")),
            separators=(",", ":"),
        ).encode("utf-8") + b"\n"
    stdout.write(encoded)
    stdout.flush()


def _credential_id_from_argv(argv: list[str]) -> str | None:
    if len(argv) != 2 or argv[0] != "--credential-id":
        return None
    value = argv[1]
    if not isinstance(value, str) or len(value) != 36:
        return None
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        return None
    if str(parsed) != value or parsed.version != 4 or parsed.variant != uuid.RFC_4122:
        return None
    return value


def _load_worker_credentials(app_dir: pathlib.Path, *, owner_uid: int = 0):
    return _load_trusted_module(app_dir, "worker_credentials.py", owner_uid=owner_uid)


def _load_trusted_module(app_dir: pathlib.Path, name: str, *, owner_uid: int = 0):
    app_dir = pathlib.Path(app_dir)
    install_root = app_dir.parent
    paths = ((install_root, True), (app_dir, True),
             (app_dir / "worker_protocol.py", False), (app_dir / name, False))
    for path, directory in paths:
        info = path.lstat()
        if (stat.S_ISLNK(info.st_mode) or info.st_uid != owner_uid or info.st_mode & 0o022 or
                (directory and not stat.S_ISDIR(info.st_mode)) or
                (not directory and not stat.S_ISREG(info.st_mode))):
            raise RuntimeError("Worker credential source is not trusted.")
    source_path = app_dir / name
    fd = os.open(source_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != owner_uid or info.st_mode & 0o022:
            raise RuntimeError("Worker credential source is not trusted.")
        chunks = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(fd)
    module = types.ModuleType("_compute_relay_" + source_path.stem)
    module.__file__ = str(source_path)
    module.__package__ = ""
    exec(compile(b"".join(chunks), str(source_path), "exec"), module.__dict__)
    return module


def _load_credential(credential_id: str | None, *, owner_uid: int = 0) -> dict[str, Any] | None:
    if credential_id is None:
        return None
    try:
        import grp
        import pwd
        group = grp.getgrnam("compute-relay")
        user = pwd.getpwnam("compute-relay")
        if (user.pw_uid <= 0 or user.pw_gid != group.gr_gid or os.geteuid() != user.pw_uid):
            return None
        credentials = _load_worker_credentials(pathlib.Path(__file__).parent, owner_uid=owner_uid)
        CredentialStore = credentials.CredentialStore
        store = CredentialStore(root="/", root_uid=0, root_gid=0, service_gid=group.gr_gid)
        store.validate_identity_marker(user.pw_uid, group.gr_gid)
        return store.load_credential(credential_id)
    except (ImportError, KeyError, OSError, ValueError, RuntimeError):
        return None


def _read_request_frame(stdin: BinaryIO) -> bytes:
    try:
        descriptor = stdin.fileno()
    except (AttributeError, OSError, ValueError) as error:
        raise ProtocolError("invalid_request", "Request stream must support deadline reads.") from error
    if not isinstance(descriptor, int) or descriptor < 0:
        raise ProtocolError("invalid_request", "Request stream must support deadline reads.")

    deadline = time.monotonic() + REQUEST_READ_TIMEOUT_SECONDS
    frame = bytearray()
    with selectors.DefaultSelector() as selector:
        try:
            selector.register(descriptor, selectors.EVENT_READ)
        except (OSError, ValueError) as error:
            raise ProtocolError("invalid_request", "Request stream must support deadline reads.") from error
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ProtocolError("request_timeout", "Request frame timed out.")
            try:
                ready = selector.select(remaining)
            except InterruptedError:
                continue
            if not ready:
                continue
            try:
                chunk = os.read(descriptor, min(65536, MAX_REQUEST_BYTES + 1 - len(frame)))
            except InterruptedError:
                continue
            if not chunk:
                return bytes(frame)
            frame.extend(chunk)
            if len(frame) > MAX_REQUEST_BYTES:
                raise ProtocolError("request_too_large", "Request frame exceeds 16 MiB.")


def main(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None,
         stderr: TextIO | None = None, *, credential_id: str | None = None,
         credential_loader=None) -> int:
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    stderr = stderr or sys.stderr
    try:
        frame = _read_request_frame(stdin)
        request = parse_request_frame(frame)
        if credential_id is None:
            credential_id = _credential_id_from_argv(sys.argv[1:])
        loader = credential_loader or _load_credential
        credential = loader(credential_id)
        response = dispatch_request(request, credential, credential_id=credential_id)
    except ProtocolError as error:
        response = _error_response(error.code, error.message)
        stderr.write("worker protocol request rejected\n")
    except Exception:
        response = _error_response("internal_error", "Worker protocol request failed.")
        stderr.write("worker protocol request failed\n")
    _write_response(response, stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
