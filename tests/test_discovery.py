from __future__ import annotations

import json
import unittest
from unittest.mock import Mock, patch

from app import discovery
from app.discovery import HostScanner, MAGIC, WorkerBeacon, parse_worker_datagram


class DiscoveryValidationTests(unittest.TestCase):
    def packet(self, **overrides):
        payload = {
            "magic": MAGIC,
            "hostname": "build-machine",
            "ip": "198.51.100.99",
            "platform": "Linux",
            "ssh_port": 22,
            "fingerprint": "SHA256:abc123",
        }
        payload.update(overrides)
        return json.dumps(payload).encode()

    def test_uses_packet_source_ip_instead_of_claimed_ip(self):
        worker = parse_worker_datagram(self.packet(), "192.0.2.14")
        self.assertEqual(worker["ip"], "192.0.2.14")
        self.assertEqual(worker["target"], "192.0.2.14")

    def test_owner_account_is_not_required_or_returned(self):
        worker = parse_worker_datagram(self.packet(user="dev';alert(1)//"), "192.0.2.14")
        self.assertEqual(worker["target"], "192.0.2.14")
        self.assertNotIn("user", worker)

    def test_rejects_invalid_port(self):
        self.assertIsNone(parse_worker_datagram(self.packet(ssh_port=True), "192.0.2.14"))
        self.assertIsNone(parse_worker_datagram(b"{bad json", "192.0.2.14"))

    def test_rejects_oversized_and_non_ipv4_records(self):
        self.assertIsNone(parse_worker_datagram(b" " * 4096, "192.0.2.14"))
        self.assertIsNone(parse_worker_datagram(self.packet(), "2001:db8::1"))


class HostScannerLifecycleTests(unittest.TestCase):
    def test_bind_failure_is_reported_before_scanner_starts(self):
        scanner = HostScanner(port=0)
        with patch("app.discovery.socket.socket") as factory:
            factory.return_value.bind.side_effect = OSError("bind failed")
            with self.assertRaisesRegex(OSError, "bind failed"):
                scanner.start()
            factory.return_value.close.assert_called_once()
        self.assertFalse(scanner.is_running())

    def test_running_state_supports_saved_host_restart(self):
        scanner = HostScanner(port=0)
        scanner.start()
        try:
            self.assertTrue(scanner.is_running())
        finally:
            scanner.stop()
            scanner._thread.join(timeout=2)
        self.assertFalse(scanner.is_running())


class WorkerBeaconLifecycleTests(unittest.TestCase):
    def test_start_initializes_broadcast_socket_before_thread_start(self):
        events = []
        sock = Mock()
        sock.setsockopt.side_effect = lambda *_: events.append("broadcast-option")
        thread = Mock()
        thread.start.side_effect = lambda: events.append("thread-start")
        beacon = WorkerBeacon()

        with patch.object(discovery.socket, "socket",
                          side_effect=lambda *_: events.append("socket") or sock) as create_socket, \
                patch.object(discovery.threading, "Thread", return_value=thread) as create_thread:
            beacon.start()

        self.assertEqual(events, ["socket", "broadcast-option", "thread-start"])
        create_socket.assert_called_once_with(discovery.socket.AF_INET, discovery.socket.SOCK_DGRAM)
        sock.setsockopt.assert_called_once_with(
            discovery.socket.SOL_SOCKET, discovery.socket.SO_BROADCAST, 1,
        )
        create_thread.assert_called_once_with(target=beacon._run, args=(sock,), daemon=True)

    def test_broadcast_socket_setup_failure_closes_socket_and_skips_thread(self):
        sock = Mock()
        sock.setsockopt.side_effect = OSError("broadcast unavailable")
        beacon = WorkerBeacon()

        with patch.object(discovery.socket, "socket", return_value=sock), \
                patch.object(discovery.threading, "Thread") as create_thread:
            with self.assertRaisesRegex(OSError, "broadcast unavailable"):
                beacon.start()

        sock.close.assert_called_once_with()
        create_thread.assert_not_called()
        self.assertIsNone(beacon._thread)


if __name__ == "__main__":
    unittest.main()
