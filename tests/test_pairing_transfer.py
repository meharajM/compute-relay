from __future__ import annotations

import base64
import socket
import struct
import threading
import time
import unittest
from unittest.mock import patch

from app import pairing_transfer
from app.worker_credentials import validate_ed25519_public_key


def host_public_key(seed=b"k" * 32):
    blob = struct.pack(">I", 11) + b"ssh-ed25519" + struct.pack(">I", 32) + seed
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii") + " test-host"


class PairingTransferTests(unittest.TestCase):
    def test_short_code_matches_and_review_cannot_be_reused(self):
        key, pin = validate_ed25519_public_key(" ".join(host_public_key().split()[:2]))
        worker_pin = "SHA256:" + "A" * 43
        share = pairing_transfer.HostKeyShare(ttl_seconds=10)
        self.addCleanup(share.stop)
        with patch.object(pairing_transfer, "_local_transfer_address", return_value="127.0.0.1"):
            review = pairing_transfer.PairingReview("127.0.0.1", worker_pin, pin)
            data = share.start(key, pin, "127.0.0.1", review=review)
            code = pairing_transfer.review_host_request("127.0.0.1", data["port"], review.commitment, worker_pin, pin)
            self.assertRegex(code, r"^\d{5}$")
            self.assertEqual(code, review.code)
            with self.assertRaises(ValueError):
                pairing_transfer.review_host_request("127.0.0.1", data["port"], review.commitment, worker_pin, pin)

    def test_review_rejects_a_substituted_identity(self):
        key, pin = validate_ed25519_public_key(" ".join(host_public_key().split()[:2]))
        worker_pin = "SHA256:" + "A" * 43
        share = pairing_transfer.HostKeyShare(ttl_seconds=10)
        self.addCleanup(share.stop)
        with patch.object(pairing_transfer, "_local_transfer_address", return_value="127.0.0.1"):
            review = pairing_transfer.PairingReview("127.0.0.1", worker_pin, pin)
            data = share.start(key, pin, "127.0.0.1", review=review)
            with self.assertRaisesRegex(ValueError, "changed"):
                pairing_transfer.review_host_request(
                    "127.0.0.1", data["port"], review.commitment, worker_pin, "SHA256:" + "B" * 43,
                )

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
        wrong_code = "00000001" if data["code"] == "00000000" else "00000000"
        for _ in range(3):
            with self.assertRaisesRegex(ValueError, "invalid, expired, or already used"):
                pairing_transfer.fetch_host_key("127.0.0.1", data["port"], wrong_code)
        with self.assertRaisesRegex(ValueError, "invalid, expired, or already used"):
            pairing_transfer.fetch_host_key("127.0.0.1", data["port"], data["code"])

    def test_stop_rejects_a_previously_accepted_request(self):
        public_key, fingerprint = validate_ed25519_public_key(" ".join(host_public_key().split()[:2]))
        share = pairing_transfer.HostKeyShare()
        self.addCleanup(share.stop)
        with patch.object(pairing_transfer, "_local_transfer_address", return_value="127.0.0.1"):
            data = share.start(public_key, fingerprint, "127.0.0.1")
        handler = pairing_transfer._ShareHandler.__new__(pairing_transfer._ShareHandler)
        handler.server = share._server
        handler.path = "/key"
        handler.headers = {"X-Compute-Relay-Code": data["code"]}

        share.stop()

        with patch.object(handler, "_reply") as reply:
            handler.do_GET()
        reply.assert_called_once_with(410)

    def test_connections_are_capped_and_a_deadline_releases_the_slot(self):
        server = pairing_transfer._ShareHTTPServer(("127.0.0.1", 0), "", "", "", 0, None)
        self.addCleanup(server.server_close)
        for _ in range(pairing_transfer._MAX_SHARE_CONNECTIONS):
            self.assertTrue(server._slots.acquire(blocking=False))
        with patch.object(server, "shutdown_request") as shutdown_request:
            server.process_request(None, None)
        shutdown_request.assert_called_once_with(None)

        finished = threading.Event()
        accepted, peer = socket.socketpair()
        with accepted, peer:
            accepted.settimeout(1)

            def wait_for_request(request, _address):
                if request.recv(1) == b"":
                    finished.set()

            with patch.object(server, "finish_request", side_effect=wait_for_request), \
                 patch.object(pairing_transfer, "_SHARE_CONNECTION_SECONDS", 0.05):
                thread = threading.Thread(target=server.process_request_thread, args=(accepted, None))
                thread.start()
                thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
            self.assertTrue(finished.is_set())
        self.assertTrue(server._slots.acquire(blocking=False))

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
