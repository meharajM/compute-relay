from __future__ import annotations

import json
import unittest

from app.discovery import MAGIC, parse_worker_datagram


class DiscoveryValidationTests(unittest.TestCase):
    def packet(self, **overrides):
        payload = {
            "magic": MAGIC,
            "hostname": "build-machine",
            "user": "dev",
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
        self.assertEqual(worker["target"], "dev@192.0.2.14")

    def test_rejects_malformed_identity_and_invalid_port(self):
        self.assertIsNone(parse_worker_datagram(self.packet(user="dev';alert(1)//"), "192.0.2.14"))
        self.assertIsNone(parse_worker_datagram(self.packet(ssh_port=True), "192.0.2.14"))
        self.assertIsNone(parse_worker_datagram(b"{bad json", "192.0.2.14"))

    def test_rejects_oversized_and_non_ipv4_records(self):
        self.assertIsNone(parse_worker_datagram(b" " * 4096, "192.0.2.14"))
        self.assertIsNone(parse_worker_datagram(self.packet(), "2001:db8::1"))


if __name__ == "__main__":
    unittest.main()
