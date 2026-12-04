from __future__ import annotations

import base64
import struct
import time
import unittest
from unittest.mock import patch

from app import pairing_transfer
from app.worker_credentials import validate_ed25519_public_key


def host_public_key(seed=b"k" * 32):
    blob = struct.pack(">I", 11) + b"ssh-ed25519" + struct.pack(">I", 32) + seed
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii") + " test-host"


class PairingTransferTests(unittest.TestCase):
    def _start_local_share(self):
        public_key, fingerprint = validate_ed25519_public_key(" ".join(host_public_key().split()[:2]))
        share = pairing_transfer.HostKeyShare(ttl_seconds=30)
        stop = share.stop
        patcher = patch.object(pairing_transfer, "_local_transfer_address", side_effect=lambda host: host)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(stop)
        stop_patch = patch.object(share, "stop")
        # Keep the listener open long enough to check that a consumed share rejects a second request.
        stop_patch.start()
        self.addCleanup(stop_patch.stop)
        return share, public_key, fingerprint

    def test_one_time_share_fetches_only_the_validated_public_key(self):
        share, public_key, fingerprint = self._start_local_share()
        data = share.start(host_public_key(), fingerprint, "127.0.0.1")

        fetched = pairing_transfer.fetch_host_key("127.0.0.1", data["port"], data["code"])
        self.assertEqual(fetched, {"public_key": public_key, "fingerprint": fingerprint})
        with self.assertRaisesRegex(ValueError, "invalid, expired, or already used"):
            pairing_transfer.fetch_host_key("127.0.0.1", data["port"], data["code"])

    def test_three_wrong_codes_exhaust_the_share(self):
        share, _public_key, fingerprint = self._start_local_share()
        data = share.start(host_public_key(), fingerprint, "127.0.0.1")
        for _ in range(3):
            with self.assertRaisesRegex(ValueError, "invalid, expired, or already used"):
                pairing_transfer.fetch_host_key("127.0.0.1", data["port"], "00000000")
        with self.assertRaisesRegex(ValueError, "invalid, expired, or already used"):
            pairing_transfer.fetch_host_key("127.0.0.1", data["port"], data["code"])

    def test_share_expires_after_its_ttl(self):
        public_key, fingerprint = validate_ed25519_public_key(" ".join(host_public_key().split()[:2]))
        share = pairing_transfer.HostKeyShare(ttl_seconds=0.05)
        with patch.object(pairing_transfer, "_local_transfer_address", side_effect=lambda host: host):
            share.start(public_key, fingerprint, "127.0.0.1")
        time.sleep(0.2)
        with share._lock:
            self.assertIsNone(share._server)

    def test_only_private_lan_and_shared_vpn_ipv4_are_accepted(self):
        for address in ("8.8.8.8", "127.0.0.1", "169.254.1.2", "192.0.2.10", "::1"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                pairing_transfer._local_transfer_address(address)
        self.assertEqual(pairing_transfer._local_transfer_address("192.168.29.126"), "192.168.29.126")
        self.assertEqual(pairing_transfer._local_transfer_address("100.100.20.4"), "100.100.20.4")

    def test_host_share_rejects_wrong_fingerprint_and_untrusted_bind_address(self):
        public_key, fingerprint = validate_ed25519_public_key(" ".join(host_public_key().split()[:2]))
        share = pairing_transfer.HostKeyShare()
        with self.assertRaisesRegex(ValueError, "fingerprint does not match"):
            share.start(public_key, "SHA256:wrong", "192.168.1.10")
        with self.assertRaisesRegex(ValueError, "private IPv4 LAN or VPN"):
            share.start(host_public_key(), fingerprint, "8.8.8.8")


if __name__ == "__main__":
    unittest.main()
