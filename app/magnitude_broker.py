"""Owner-session Magnitude broker with a private Linux network namespace.

The host abstract socket accepts only the Relay service UID. The worker checks
its peer against the root-owned owner binding before sending any text.
"""
import array
import contextlib
import http.client
import http.server
import json
import os
from pathlib import Path
import pwd
import socket
import stat
import struct
import subprocess
import sys
import threading
import time

OWNER_FILE = Path("/etc/compute-relay/runtime-owner.json")
PREFIX = "compute-relay-magnitude-v1-"
RUNTIME = "/usr/lib/magnitude-desktop/resources/magnitude"
MAX_BODY = 48 * 1024


def _peer_uid(sock):
    return struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))[1]


def owner_uid():
    fd = os.open(OWNER_FILE, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o027
                or info.st_size > 256):
            raise RuntimeError("Unsafe runtime owner binding.")
        value = json.loads(os.read(fd, 257))
    finally:
        os.close(fd)
    if not isinstance(value, dict) or set(value) != {"uid"} or type(value["uid"]) is not int or value["uid"] < 1000:
        raise RuntimeError("Invalid runtime owner binding.")
    return value["uid"]


def connect_verified():
    uid = owner_uid()
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        sock.settimeout(3)
        sock.connect("\0" + PREFIX + str(uid))
        if _peer_uid(sock) != uid:
            raise RuntimeError("Runtime broker identity does not match the approved owner.")
        return sock
    except BaseException:
        sock.close()
        raise


def _receive_fd(channel):
    data, ancillary, flags, _ = channel.recvmsg(1, socket.CMSG_SPACE(array.array("i").itemsize))
    if not data or flags & socket.MSG_CTRUNC:
        raise RuntimeError("Runtime broker channel closed.")
    for level, kind, value in ancillary:
        if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
            fds = array.array("i")
            fds.frombytes(value[:fds.itemsize])
            return fds[0]
    raise RuntimeError("Missing broker connection.")


class _Forward(http.server.BaseHTTPRequestHandler):
    """Forward only bounded inference requests inside the isolated namespace."""
    protocol_version = "HTTP/1.0"

    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path != "/inference/v1/models":
            self.send_error(404)
            return
        self._forward("GET", None)

    def do_POST(self):
        if self.path != "/inference/v1/chat/completions" or self.headers.get("Transfer-Encoding"):
            self.send_error(400)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY:
                raise ValueError()
            self.connection.settimeout(10)
            body = self.rfile.read(size)
            if len(body) != size:
                raise ValueError()
            value = json.loads(body)
            if (not isinstance(value, dict) or set(value) != {"model", "messages", "max_tokens", "stream"}
                    or not isinstance(value["model"], str) or not 0 < len(value["model"].encode()) <= 256
                    or type(value["max_tokens"]) is not int or not 1 <= value["max_tokens"] <= 1024
                    or value["stream"] is not True or not isinstance(value["messages"], list)
                    or len(value["messages"]) != 1 or not isinstance(value["messages"][0], dict)
                    or set(value["messages"][0]) != {"role", "content"}
                    or value["messages"][0]["role"] != "user"
                    or not isinstance(value["messages"][0]["content"], str)
                    or not 0 < len(value["messages"][0]["content"].encode()) <= 16384):
                raise ValueError()
        except (ValueError, UnicodeError, OSError, RecursionError):
            self.send_error(400)
            return
        self._forward("POST", body)

    def _forward(self, method, body):
        try:
            with contextlib.closing(http.client.HTTPConnection("127.0.0.1", 10100, timeout=300)) as upstream:
                headers = {"Content-Type": "application/json", "Accept": "text/event-stream" if body else "application/json"}
                upstream.request(method, self.path, body=body, headers=headers)
                with upstream.getresponse() as response:
                    if response.status != 200:
                        self.send_error(502)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream" if body else "application/json")
                    self.end_headers()
                    remaining = 512 * 1024
                    while chunk := response.read1(min(8192, remaining + 1)):
                        remaining -= len(chunk)
                        if remaining < 0:
                            return
                        self.wfile.write(chunk)
                        self.wfile.flush()
        except (OSError, http.client.HTTPException):
            return


def _handle_fd(fd):
    with socket.socket(fileno=fd) as connection:
        connection.settimeout(10)
        _Forward(connection, ("local", 0), None)


def _loopback_up():
    # The new network namespace initially contains only a down loopback device.
    import fcntl
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        request = struct.pack("16sh", b"lo", 0)
        flags = fcntl.ioctl(sock.fileno(), 0x8913, request)
        old = struct.unpack_from("h", flags, 16)[0]
        fcntl.ioctl(sock.fileno(), 0x8914, struct.pack("16sh", b"lo", old | 1))


def _inside(fd, parent_namespace):
    if os.stat("/proc/self/ns/net").st_ino == int(parent_namespace):
        raise RuntimeError("Private network namespace was not created.")
    _loopback_up()
    with socket.socket(fileno=fd) as channel:
        runtime = subprocess.Popen([RUNTIME, "serve"], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline and runtime.poll() is None:
                try:
                    with socket.create_connection(("127.0.0.1", 10100), timeout=1):
                        break
                except OSError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Private Magnitude runtime did not start.")
            channel.sendall(b"R")
            slots = threading.BoundedSemaphore(12)
            while runtime.poll() is None:
                fd = _receive_fd(channel)
                if not slots.acquire(False):
                    os.close(fd)
                    continue
                def handle(fd):
                    try:
                        _handle_fd(fd)
                    finally:
                        slots.release()
                threading.Thread(target=handle, args=(fd,), daemon=True).start()
        finally:
            runtime.terminate()
            try:
                runtime.wait(timeout=5)
            except subprocess.TimeoutExpired:
                runtime.kill()
                runtime.wait()


def serve():
    if sys.platform != "linux" or os.getuid() == 0:
        raise RuntimeError("Start the broker in the non-root Linux owner session.")
    if owner_uid() != os.getuid():
        raise RuntimeError("This session is not the approved runtime owner.")
    worker_uid = pwd.getpwnam("compute-relay").pw_uid
    namespace = os.stat("/proc/self/ns/net").st_ino
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener, \
         contextlib.ExitStack() as stack:
        listener.bind("\0" + PREFIX + str(os.getuid()))
        listener.listen(12)
        host, child = socket.socketpair()
        stack.enter_context(host)
        stack.enter_context(child)
        proc = subprocess.Popen(
            ["/usr/bin/unshare", "--user", "--map-root-user", "--net", "--",
             sys.executable, "-B", "-m", "app.magnitude_broker", "_inside", str(child.fileno()), str(namespace)],
            pass_fds=(child.fileno(),), stdin=subprocess.DEVNULL,
        )
        child.close()
        try:
            host.settimeout(65)
            if host.recv(1) != b"R":
                raise RuntimeError("Private namespace startup failed. Check user namespace policy and runtime.")
            host.settimeout(None)
            while proc.poll() is None:
                listener.settimeout(1)
                try:
                    client, _ = listener.accept()
                except socket.timeout:
                    continue
                with client:
                    if _peer_uid(client) != worker_uid:
                        continue
                    host.sendmsg([b"C"], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [client.fileno()]))])
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["serve"]:
            serve()
        elif len(sys.argv) == 4 and sys.argv[1] == "_inside":
            _inside(int(sys.argv[2]), sys.argv[3])
        else:
            raise RuntimeError("Expected broker serve.")
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        print(f"Compute Relay runtime broker: {error}", file=sys.stderr)
        sys.exit(1)
