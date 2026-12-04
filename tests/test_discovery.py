from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from app.discovery import HostScanner, MAGIC, parse_worker_datagram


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


if __name__ == "__main__":
    unittest.main()
