"""Private Linux service transport for authenticated forced-command dispatchers."""

import errno
import json
import os
from pathlib import Path
import socket
import stat
import struct
import threading
import time
import uuid

SOCKET = Path("/run/compute-relay-worker/tasks.sock")
MAX_FRAME = 512 * 1024
TIMEOUT = 5
SERVICE_CGROUP = "0::/system.slice/compute-relay-worker.service/manager"
_UPDATE_PREPARE = b"COMPUTE_RELAY_UPDATE_PREPARE 1\n"
_UPDATE_ABORT = b"COMPUTE_RELAY_UPDATE_ABORT 1\n"


def _peer(sock):
    return struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))


def _receive(sock):
    data = bytearray()
    deadline = time.monotonic() + TIMEOUT
    while len(data) <= MAX_FRAME:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Task socket response timed out.")
        sock.settimeout(remaining)
        chunk = sock.recv(min(65536, MAX_FRAME + 1 - len(data)))
        if not chunk:
            return bytes(data)
        data.extend(chunk)
    raise ValueError("Task socket frame exceeds limit.")


def _encode(value):
    frame = json.dumps(value, separators=(",", ":")).encode() + b"\n"
    if len(frame) > MAX_FRAME:
        raise ValueError("Task socket frame exceeds limit.")
    return frame


def _directory(path, uid):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != uid or stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError("Worker runtime directory has unexpected permissions.")


def request_task_service(request, credential_id):
    import pwd
    uid = pwd.getpwnam("compute-relay").pw_uid
    _directory(SOCKET.parent, uid)
    info = SOCKET.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != uid or stat.S_IMODE(info.st_mode) != 0o600:
        raise RuntimeError("Worker task socket has unexpected ownership, type or permissions.")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(TIMEOUT)
        sock.connect(str(SOCKET))
        pid, peer_uid, _ = _peer(sock)
        if peer_uid != uid or SERVICE_CGROUP not in Path(f"/proc/{pid}/cgroup").read_text().splitlines():
            raise RuntimeError("Unexpected Worker service identity.")
        sock.sendall(credential_id.encode("ascii") + b"\n" + _encode(request))
        sock.shutdown(socket.SHUT_WR)
        response = json.loads(_receive(sock))
    if (not isinstance(response, dict) or response.get("request_id") != request["request_id"] or
        type(response.get("protocol_version")) is not int or response["protocol_version"] != 1 or
        type(response.get("ok")) is not bool):
        raise ValueError("Invalid task service response.")
    return response


class TaskSocketServer:
    def __init__(self, service):
        self.service = service
        self.listener = None
        self.thread = None
        self.stop = threading.Event()
        self.failed = threading.Event()
        self.slots = threading.BoundedSemaphore(12)
        self.clients = set()
        self.lock = threading.Lock()

    def start(self):
        from app.sandbox_runtime import CgroupRoot
        CgroupRoot.for_current_service()
        _directory(SOCKET.parent, os.geteuid())
        try:
            stale = SOCKET.lstat()
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISSOCK(stale.st_mode) or stale.st_uid != os.geteuid():
                raise RuntimeError("Worker task socket path has unexpected ownership or type.")
            probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            probe.settimeout(0.2)
            try:
                probe.connect(str(SOCKET))
            except ConnectionRefusedError:
                pass
            except OSError as error:
                raise RuntimeError("Worker task socket is not safely replaceable.") from error
            else:
                raise RuntimeError("Worker task service is already listening.")
            finally:
                probe.close()
            if not os.path.samestat(stale, SOCKET.lstat()):
                raise RuntimeError("Worker task socket changed during startup.")
            SOCKET.unlink()
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            listener.bind(str(SOCKET))
            os.chmod(SOCKET, 0o600)
            self.socket_info = SOCKET.lstat()
            listener.listen(12)
            listener.settimeout(0.2)
        except BaseException:
            listener.close()
            raise
        self.listener = listener
        self.thread = threading.Thread(target=self._accept, daemon=True, name="relay-task-socket")
        try:
            self.thread.start()
        except RuntimeError:
            self.thread = None
            listener.close()
            self.listener = None
            if os.path.samestat(self.socket_info, SOCKET.lstat()):
                SOCKET.unlink()
            raise

    def _accept(self):
        while not self.stop.is_set():
            try:
                sock, _ = self.listener.accept()
            except socket.timeout:
                continue
            except OSError as error:
                if self.stop.is_set():
                    return
                if error.errno in (errno.EINTR, errno.EAGAIN, errno.ECONNABORTED):
                    self.stop.wait(0.05)
                    continue
                self.failed.set()
                return
            if not self.slots.acquire(False):
                sock.close()
                continue
            client = threading.Thread(target=self._handle, args=(sock,), daemon=True)
            with self.lock:
                self.clients.add(client)
            try:
                client.start()
            except RuntimeError:
                with self.lock:
                    self.clients.discard(client)
                sock.close()
                self.slots.release()
                self.failed.set()
                return

    def _handle(self, sock):
        from app.worker_protocol import _error_response, parse_request_frame, ProtocolError
        try:
            with sock:
                peer_uid = _peer(sock)[1]
                if peer_uid == 0:
                    command = _receive(sock)
                    if command == _UPDATE_PREPARE:
                        sock.sendall(b"ready\n" if self.service.prepare_for_update() else b"busy\n")
                    elif command == _UPDATE_ABORT:
                        self.service.cancel_update()
                        sock.sendall(b"aborted\n")
                    return
                if peer_uid != os.geteuid():
                    return
                request_id = None
                try:
                    credential, separator, frame = _receive(sock).partition(b"\n")
                    if not separator or len(credential) != 36:
                        return
                    credential_id = credential.decode("ascii")
                    if str(uuid.UUID(credential_id, version=4)) != credential_id:
                        return
                    request = parse_request_frame(frame)
                    request_id = request["request_id"]
                    result = self.service.handle(request, credential_id)
                    response = {"protocol_version": 1, "ok": True, "request_id": request_id, "result": result}
                except ProtocolError as error:
                    response = _error_response(error.code, error.message, request_id)
                sock.settimeout(TIMEOUT)
                sock.sendall(_encode(response))
        except (ValueError, OSError, RuntimeError):
            pass
        finally:
            self.slots.release()
            with self.lock:
                self.clients.discard(threading.current_thread())

    def close(self):
        self.stop.set()
        if self.listener is not None:
            self.listener.close()
            self.thread.join()
            try:
                if os.path.samestat(self.socket_info, SOCKET.lstat()):
                    SOCKET.unlink(missing_ok=True)
            except FileNotFoundError:
                pass
        self.service.close()
        with self.lock:
            clients = list(self.clients)
        for client in clients:
            client.join()
