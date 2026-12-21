#!/usr/bin/env python3
"""Zero-dependency UDP LAN discovery for Compute Relay Host and Worker."""

from __future__ import annotations

import ipaddress
import json
import os
import platform
import re
import secrets
import shlex
import shutil
import socket
import subprocess
import threading
import time

from app.pairing_transfer import SHARE_TTL_SECONDS, _COMMITMENT_RE, _local_transfer_address
from app.worker_credentials import CredentialError, validate_ed25519_public_key

DISCOVERY_PORT = 45454
MAGIC = "compute-relay-v1"
PAIRING_SERVICE = "_relay-code._tcp"
CREDENTIAL_ENROLLMENT_PROTOCOL = 1


def worker_ssh_port() -> int:
    prefix = os.environ.get("PREFIX", "")
    termux = bool(os.environ.get("TERMUX_VERSION") or (prefix and os.path.isfile(os.path.join(prefix, "etc", "ssh", "sshd_config"))) or os.path.isfile("/data/data/com.termux/files/usr/etc/ssh/sshd_config"))
    default = 8022 if termux else 22
    try:
        port = int(os.environ.get("COMPUTE_RELAY_SSH_PORT", default))
    except ValueError:
        return default
    if "COMPUTE_RELAY_SSH_PORT" in os.environ:
        return port if 1 <= port <= 65535 else default
    sshd = shutil.which("sshd")
    if sshd:
        try:
            config = subprocess.run([sshd, "-T"], capture_output=True, text=True, timeout=3, check=False)
            for line in config.stdout.splitlines():
                key, _, value = line.partition(" ")
                if key == "port":
                    configured = int(value.strip())
                    return configured if 1 <= configured <= 65535 else default
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    return default


def ssh_host_key_path() -> str:
    prefix = os.environ.get("PREFIX")
    if os.environ.get("TERMUX_VERSION") or (prefix and os.path.isfile(os.path.join(prefix, "etc", "ssh", "sshd_config"))) or os.path.isfile("/data/data/com.termux/files/usr/etc/ssh/sshd_config"):
        return os.path.join(prefix or "/data/data/com.termux/files/usr", "etc", "ssh", "ssh_host_ed25519_key.pub")
    return "/etc/ssh/ssh_host_ed25519_key.pub"


def worker_platform() -> str:
    prefix = os.environ.get("PREFIX", "")
    if os.environ.get("TERMUX_VERSION") or (prefix and os.path.isfile(os.path.join(prefix, "etc", "ssh", "sshd_config"))) or os.path.isfile("/data/data/com.termux/files/usr/etc/ssh/sshd_config"):
        return "Android (Termux)"
    return platform.system()


def parse_worker_datagram(data: bytes, source_ip: str) -> dict | None:
    if len(data) >= 4096:
        return None
    try:
        msg = json.loads(data.decode("utf-8"))
        source_ip = str(ipaddress.IPv4Address(source_ip))
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(msg, dict) or msg.get("magic") != MAGIC:
        return None
    ssh_port = msg.get("ssh_port", 22)
    if isinstance(ssh_port, bool) or not isinstance(ssh_port, int) or not 1 <= ssh_port <= 65535:
        return None
    hostname = msg.get("hostname")
    if not isinstance(hostname, str) or not hostname or len(hostname) > 128:
        return None
    fingerprint = msg.get("fingerprint", "unknown")
    if not isinstance(fingerprint, str) or len(fingerprint) > 256:
        return None
    worker_platform = msg.get("platform", "Linux")
    if not isinstance(worker_platform, str) or len(worker_platform) > 64:
        worker_platform = "Linux"
    enrollment_protocol = msg.get("credential_enrollment_protocol")
    if (isinstance(enrollment_protocol, bool) or not isinstance(enrollment_protocol, int)
            or not 1 <= enrollment_protocol <= 255):
        enrollment_protocol = None
    return {
        "magic": MAGIC,
        "hostname": hostname,
        "ip": source_ip,
        "target": source_ip,
        "ssh_port": ssh_port,
        "platform": worker_platform,
        "fingerprint": fingerprint,
        "credential_enrollment_protocol": enrollment_protocol,
        "last_seen": time.time(),
    }


class PairingAnnouncement:
    """Advertise one pending Host public key through the system LAN discovery service."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._resource = None
        self._timer = None

    def start(self, worker: str, public_key: str, port: int, commitment: str,
              host_address: str | None = None) -> int:
        key, _ = validate_ed25519_public_key(" ".join(public_key.split()[:2]))
        expires_at = int(time.time() + SHARE_TTL_SECONDS)
        args = [
            f"Compute Relay {secrets.token_hex(6)}", PAIRING_SERVICE, str(port),
            f"worker={worker}", f"key={key.split()[1]}", f"expires={expires_at}",
            f"commit={commitment}",
        ]
        if platform.system() == "Windows":
            return self._start_windows(args, host_address, expires_at)
        if platform.system() == "Darwin":
            args[2:2] = ["local"]
            command = ["dns-sd", "-R", *args]
        else:
            command = ["avahi-publish-service", *args]
        with self._lock:
            self.stop()
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                process.wait(timeout=0.25)
            except subprocess.TimeoutExpired:
                pass
            else:
                raise OSError("The local network discovery service could not publish the request.")
            self._resource = process
            self._timer = threading.Timer(SHARE_TTL_SECONDS, self.stop, args=(process,))
            self._timer.daemon = True
            self._timer.start()
        return expires_at

    def _start_windows(self, args: list[str], host_address: str | None, expires_at: int) -> int:
        if host_address is None:
            raise OSError("The local IPv4 address for pairing discovery was not provided.")
        try:
            address = _local_transfer_address(host_address)
        except ValueError as error:
            raise OSError(str(error)) from error
        try:
            from zeroconf import IPVersion, ServiceInfo, Zeroconf
        except ImportError as error:
            raise OSError("Windows pairing discovery is unavailable. Reinstall Compute Relay.") from error

        hostname = re.sub(r"[^A-Za-z0-9-]", "-", socket.gethostname())[:63].strip("-") or "compute-relay-host"
        service_type = f"{PAIRING_SERVICE}.local."
        info = ServiceInfo(
            service_type,
            f"{args[0]}.{service_type}",
            port=int(args[2]),
            properties={item.split("=", 1)[0]: item.split("=", 1)[1] for item in args[3:]},
            server=f"{hostname}.local.",
            addresses=[socket.inet_aton(address)],
        )

        with self._lock:
            self.stop()
            zeroconf = Zeroconf(interfaces=[address], ip_version=IPVersion.V4Only)
            try:
                zeroconf.register_service(info)
            except BaseException:
                zeroconf.close()
                raise
            resource = (zeroconf, info)
            self._resource = resource
            self._timer = threading.Timer(SHARE_TTL_SECONDS, self.stop, args=(resource,))
            self._timer.daemon = True
            self._timer.start()
        return expires_at

    def stop(self, expected_resource=None) -> None:
        with self._lock:
            if expected_resource is not None and expected_resource is not self._resource:
                return
            resource, timer = self._resource, self._timer
            self._resource = self._timer = None
            if timer is not None:
                timer.cancel()
            if isinstance(resource, tuple):
                zeroconf, info = resource
                try:
                    zeroconf.unregister_service(info)
                finally:
                    zeroconf.close()
            elif resource is not None and resource.poll() is None:
                resource.terminate()
                try:
                    resource.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    resource.kill()
                    resource.wait()


def parse_pairing_record(line: str, worker: str, now: int) -> dict | None:
    fields = line.split(";", 9)
    if len(line) > 1024 or len(fields) != 10 or fields[0] != "=" or fields[4] != PAIRING_SERVICE:
        return None
    try:
        host = _local_transfer_address(fields[7])
        port = int(fields[8])
        values = dict(item.split("=", 1) for item in shlex.split(fields[9]))
        expires = int(values["expires"])
        commitment = values["commit"]
        if (values["worker"] != worker or not now <= expires <= now + SHARE_TTL_SECONDS + 60
                or not 1 <= port <= 65535 or not _COMMITMENT_RE.fullmatch(commitment)):
            return None
        key, fingerprint = validate_ed25519_public_key(f"ssh-ed25519 {values['key']}")
    except (CredentialError, KeyError, ValueError):
        return None
    return {
        "target": host, "public_key": key, "fingerprint": fingerprint,
        "port": port, "commitment": commitment, "expires_at": expires,
    }


def list_pairing_requests(worker: str) -> list[dict]:
    result = subprocess.run(
        ["avahi-browse", "--resolve", "--terminate", "--parsable", PAIRING_SERVICE],
        capture_output=True, text=True, errors="replace", timeout=4, check=True,
    )
    now = int(time.time())
    requests = {}
    for line in result.stdout.splitlines():
        request = parse_pairing_record(line, worker, now)
        if request is not None:
            requests[(request["target"], request["commitment"])] = request
            if len(requests) == 64:
                break
    return list(requests.values())


def get_local_ip(peer: tuple[str, int] | None = None) -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(peer or ("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError as error:
        if peer is not None:
            raise ValueError("Could not find a local IPv4 route to the prepared Worker.") from error
        return "127.0.0.1"


def get_ssh_fingerprint() -> str:
    try:
        out = subprocess.check_output(
            ["ssh-keygen", "-lf", ssh_host_key_path()],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        )
        parts = out.strip().split()
        return parts[1] if len(parts) >= 2 else out.strip()
    except Exception:
        return "unknown"


class WorkerBeacon:
    """Broadcasts this machine's availability as a Compute Relay worker on LAN."""

    def __init__(self, port: int = DISCOVERY_PORT, interval: float = 2.0, ssh_port: int | None = None) -> None:
        self.port = port
        self.interval = interval
        self.ssh_port = ssh_port or worker_ssh_port()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            self._thread = threading.Thread(target=self._run, args=(sock,), daemon=True)
            self._thread.start()
        except BaseException:
            self._thread = None
            sock.close()
            raise

    def stop(self) -> None:
        self._stop.set()

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and not self._stop.is_set())

    def _run(self, sock: socket.socket) -> None:
        try:
            while not self._stop.is_set():
                payload = json.dumps({
                    "magic": MAGIC,
                    "hostname": socket.gethostname(),
                    "ip": get_local_ip(),
                    "platform": worker_platform(),
                    "ssh_port": self.ssh_port,
                    "fingerprint": get_ssh_fingerprint(),
                    "credential_enrollment_protocol": CREDENTIAL_ENROLLMENT_PROTOCOL,
                    "ts": time.time(),
                }).encode("utf-8")
                try:
                    sock.sendto(payload, ("255.255.255.255", self.port))
                except Exception:
                    pass
                self._stop.wait(self.interval)
        finally:
            sock.close()


class HostScanner:
    """Listens for Compute Relay worker broadcasts on the local network."""

    def __init__(self, port: int = DISCOVERY_PORT, ttl: float = 10.0) -> None:
        self.port = port
        self.ttl = ttl
        self.max_workers = 64
        self._workers: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._lifecycle_lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        with self._lifecycle_lock:
            if self._thread and self._thread.is_alive():
                return
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                if hasattr(socket, "SO_REUSEPORT"):
                    try:
                        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                    except OSError:
                        pass
                sock.settimeout(1.0)
                sock.bind(("", self.port))
                self._stop.clear()
                thread = threading.Thread(target=self._run, args=(sock,), daemon=True)
                thread.start()
            except (OSError, RuntimeError):
                sock.close()
                raise
            self._thread = thread

    def stop(self) -> None:
        with self._lifecycle_lock:
            self._stop.set()
            if self._thread:
                self._thread.join()

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and not self._stop.is_set())

    def list_workers(self) -> list[dict]:
        now = time.time()
        with self._lock:
            stale = [k for k, v in self._workers.items() if now - v.get("last_seen", 0) > self.ttl]
            for k in stale:
                del self._workers[k]
            return list(self._workers.values())

    def _run(self, sock: socket.socket) -> None:
        try:
            while not self._stop.is_set():
                try:
                    data, addr = sock.recvfrom(4096)
                    msg = parse_worker_datagram(data, addr[0])
                    if msg is None:
                        continue
                    with self._lock:
                        key = msg["target"]
                        if key not in self._workers and len(self._workers) >= self.max_workers:
                            oldest = min(self._workers, key=lambda item: self._workers[item].get("last_seen", 0))
                            del self._workers[oldest]
                        self._workers[key] = msg
                except socket.timeout:
                    continue
                except Exception:
                    continue
        finally:
            sock.close()
