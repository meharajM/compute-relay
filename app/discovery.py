#!/usr/bin/env python3
"""Zero-dependency UDP LAN discovery for Compute Relay Host and Worker."""

from __future__ import annotations

import getpass
import json
import socket
import subprocess
import threading
import time

DISCOVERY_PORT = 45454
MAGIC = "compute-relay-v1"


def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def get_ssh_fingerprint() -> str:
    try:
        out = subprocess.check_output(
            ["ssh-keygen", "-lf", "/etc/ssh/ssh_host_ed25519_key.pub"],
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

    def __init__(self, port: int = DISCOVERY_PORT, interval: float = 2.0) -> None:
        self.port = port
        self.interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and not self._stop.is_set())

    def _run(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            while not self._stop.is_set():
                payload = json.dumps({
                    "magic": MAGIC,
                    "hostname": socket.gethostname(),
                    "user": getpass.getuser(),
                    "ip": get_local_ip(),
                    "ssh_port": 22,
                    "fingerprint": get_ssh_fingerprint(),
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
        self._workers: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def list_workers(self) -> list[dict]:
        now = time.time()
        with self._lock:
            stale = [k for k, v in self._workers.items() if now - v.get("last_seen", 0) > self.ttl]
            for k in stale:
                del self._workers[k]
            return list(self._workers.values())

    def _run(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except Exception:
                pass
        sock.settimeout(1.0)
        try:
            sock.bind(("", self.port))
            while not self._stop.is_set():
                try:
                    data, addr = sock.recvfrom(4096)
                    msg = json.loads(data.decode("utf-8", errors="ignore"))
                    if msg.get("magic") != MAGIC:
                        continue
                    key = f"{msg.get('user')}@{msg.get('ip') or addr[0]}"
                    msg["ip"] = msg.get("ip") or addr[0]
                    msg["target"] = key
                    msg["last_seen"] = time.time()
                    with self._lock:
                        self._workers[key] = msg
                except socket.timeout:
                    continue
                except Exception:
                    continue
        finally:
            sock.close()
