"""Short-lived LAN transfer for a Relay Host public key."""

from __future__ import annotations

import http.client
import http.server
import ipaddress
import json
import re
import secrets
import socket
import threading
import time
from typing import Any

from app.worker_credentials import CredentialError, validate_ed25519_public_key


SHARE_TTL_SECONDS = 120
MAX_SHARE_RESPONSE_BYTES = 4096
_MAX_SHARE_CONNECTIONS = 4
_SHARE_CONNECTION_SECONDS = 4
_CODE_RE = re.compile(r"^[0-9]{8}$")
_TRANSFER_NETWORKS = tuple(map(ipaddress.ip_network, (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10",
)))


def _local_transfer_address(host: str) -> str:
    if not isinstance(host, str) or not host:
        raise ValueError("Enter the Host's private LAN or VPN IP address.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError as error:
        raise ValueError("Enter the Host's private LAN or VPN IP address.") from error
    if address.version != 4 or not any(address in network for network in _TRANSFER_NETWORKS):
        raise ValueError("Key transfer is limited to a private IPv4 LAN or VPN address.")
    return str(address)


class HostKeyShare:
    """Serve one public key once, for two minutes, after a short local code is entered."""

    def __init__(self, ttl_seconds: int = SHARE_TTL_SECONDS):
        self._ttl_seconds = ttl_seconds
        self._lock = threading.RLock()
        self._server = None
        self._thread = None
        self._timer = None

    def start(self, public_key: str, fingerprint: str, host: str) -> dict[str, Any]:
        try:
            fields = public_key.strip().split()
            normalized_key, computed_fingerprint = validate_ed25519_public_key(" ".join(fields[:2]))
        except (CredentialError, TypeError, AttributeError) as error:
            raise ValueError("Relay Host public key is invalid.") from error
        if len(fields) < 2 or computed_fingerprint != fingerprint:
            raise ValueError("Relay Host public-key fingerprint does not match.")
        bind_host = _local_transfer_address(host)
        with self._lock:
            self.stop()
            code = f"{secrets.randbelow(100_000_000):08d}"
            share = _ShareHTTPServer((bind_host, 0), normalized_key, fingerprint, code,
                                     time.monotonic() + self._ttl_seconds, self)
            thread = threading.Thread(target=share.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
            timer = threading.Timer(self._ttl_seconds, self.stop, args=(share,))
            timer.daemon = True
            try:
                self._server, self._thread, self._timer = share, thread, timer
                thread.start()
                timer.start()
            except Exception:
                self.stop(share)
                raise
        return {
            "host": bind_host,
            "port": int(share.server_address[1]),
            "code": code,
            "fingerprint": fingerprint,
            "expires_in": self._ttl_seconds,
        }

    def stop(self, expected_server=None) -> None:
        with self._lock:
            server, thread, timer = self._server, self._thread, self._timer
            if expected_server is not None and server is not expected_server:
                return
            if server is not None:
                with server.state_lock:
                    server.used = True
            self._server = self._thread = self._timer = None
            if timer is not None:
                timer.cancel()
            if server is not None:
                if thread is not None and thread.is_alive():
                    server.shutdown()
                server.server_close()


class _ShareHTTPServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, address, public_key: str, fingerprint: str, code: str,
                 expires_at: float, owner: HostKeyShare):
        self.public_key = public_key
        self.fingerprint = fingerprint
        self.code = code
        self.expires_at = expires_at
        self.owner = owner
        self.attempts = 0
        self.used = False
        self.state_lock = threading.Lock()
        self._slots = threading.BoundedSemaphore(_MAX_SHARE_CONNECTIONS)
        super().__init__(address, _ShareHandler)

    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            request.settimeout(_SHARE_CONNECTION_SECONDS)
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address):
        deadline = threading.Timer(_SHARE_CONNECTION_SECONDS, self._expire_connection, args=(request,))
        deadline.daemon = True
        try:
            deadline.start()
            self.finish_request(request, client_address)
        except OSError:
            pass
        except Exception:
            self.handle_error(request, client_address)
        finally:
            deadline.cancel()
            self.shutdown_request(request)
            self._slots.release()

    @staticmethod
    def _expire_connection(request):
        try:
            request.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


class _ShareHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _reply(self, status: int, body: bytes = b"") -> None:
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        if body:
            self.send_header("Content-Type", "application/json")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self) -> None:
        share: _ShareHTTPServer = self.server
        if self.path != "/key":
            self._reply(404)
            return
        stop = False
        try:
            with share.state_lock:
                if share.used or time.monotonic() >= share.expires_at:
                    self._reply(410)
                    return
                candidate = self.headers.get("X-Compute-Relay-Code", "")
                if not _CODE_RE.fullmatch(candidate) or not secrets.compare_digest(candidate, share.code):
                    share.attempts += 1
                    stop = share.attempts >= 3
                    share.used = stop
                    self._reply(403)
                else:
                    share.used = stop = True
                    body = json.dumps({
                        "public_key": share.public_key,
                        "fingerprint": share.fingerprint,
                    }, separators=(",", ":")).encode("utf-8")
                    self._reply(200, body)
        finally:
            if stop:
                share.owner.stop(share)


def fetch_host_key(host: str, port: int, code: str) -> dict[str, str]:
    target = _local_transfer_address(host)
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("Transfer port must be an integer from 1 to 65535.")
    if not isinstance(code, str) or not _CODE_RE.fullmatch(code):
        raise ValueError("Enter the eight-digit, one-time Host transfer code.")
    connection = http.client.HTTPConnection(target, port, timeout=4)
    try:
        connection.request("GET", "/key", headers={
            "Accept": "application/json",
            "X-Compute-Relay-Code": code,
        })
        response = connection.getresponse()
        if response.status != 200 or response.getheader("Content-Type", "").split(";", 1)[0] != "application/json":
            response.read(MAX_SHARE_RESPONSE_BYTES)
            raise ValueError("The Host transfer code is invalid, expired, or already used.")
        body = response.read(MAX_SHARE_RESPONSE_BYTES + 1)
        if len(body) > MAX_SHARE_RESPONSE_BYTES:
            raise ValueError("Host key transfer response exceeds its size limit.")
    except (OSError, http.client.HTTPException) as error:
        raise ValueError("Could not reach the Host key transfer on this LAN or VPN.") from error
    finally:
        connection.close()
    try:
        data = json.loads(body.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Host key transfer response is invalid.") from error
    if not isinstance(data, dict) or set(data) != {"public_key", "fingerprint"}:
        raise ValueError("Host key transfer response fields are invalid.")
    public_key, fingerprint = data["public_key"], data["fingerprint"]
    if not isinstance(public_key, str) or not isinstance(fingerprint, str):
        raise ValueError("Host key transfer response fields are invalid.")
    fields = public_key.split()
    try:
        normalized_key, computed_fingerprint = validate_ed25519_public_key(" ".join(fields[:2]))
    except CredentialError as error:
        raise ValueError("Host transferred an invalid ed25519 public key.") from error
    if computed_fingerprint != fingerprint:
        raise ValueError("Host key fingerprint does not match the transferred key.")
    return {"public_key": normalized_key, "fingerprint": computed_fingerprint}
