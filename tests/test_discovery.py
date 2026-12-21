from __future__ import annotations

import json
import socket
import sys
import threading
import time
import types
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

    def test_reports_pairing_compatibility_without_trusting_discovery(self):
        old_worker = parse_worker_datagram(self.packet(), "192.0.2.14")
        current_worker = parse_worker_datagram(
            self.packet(credential_enrollment_protocol=discovery.CREDENTIAL_ENROLLMENT_PROTOCOL),
            "192.0.2.14",
        )
        invalid_worker = parse_worker_datagram(
            self.packet(credential_enrollment_protocol=True), "192.0.2.14",
        )

        self.assertIsNone(old_worker["credential_enrollment_protocol"])
        self.assertEqual(current_worker["credential_enrollment_protocol"], 1)
        self.assertIsNone(invalid_worker["credential_enrollment_protocol"])

    def test_pairing_offer_contains_only_validated_public_identity(self):
        encoded = "AAAAC3NzaC1lZDI1NTE5AAAAIGtra2tra2tra2tra2tra2tra2tra2tra2tra2tra2tr"
        worker_pin = "SHA256:" + "A" * 43
        commitment = "a" * 64
        record = (f'=;eth0;IPv4;Host;{discovery.PAIRING_SERVICE};local;host.local;192.168.1.2;45454;'
                  f'"key={encoded}" "worker={worker_pin}" "expires=1120" "commit={commitment}"')
        request = discovery.parse_pairing_record(record, worker_pin, 1000)
        self.assertEqual(request["public_key"], f"ssh-ed25519 {encoded}")
        self.assertEqual(request["target"], "192.168.1.2")
        self.assertEqual(request["commitment"], commitment)
        self.assertIsNone(discovery.parse_pairing_record(record, "another-worker", 1000))
        self.assertIsNone(discovery.parse_pairing_record(record, worker_pin, 1121))
        self.assertIsNone(discovery.parse_pairing_record(record.replace("192.168.1.2", "203.0.113.5"), worker_pin, 1000))
        self.assertIsNone(discovery.parse_pairing_record(record.replace(encoded, "invalid-key"), worker_pin, 1000))


class WindowsPairingAnnouncementTests(unittest.TestCase):
    def test_windows_zeroconf_publishes_a_record_the_linux_avahi_parser_accepts(self):
        encoded = "AAAAC3NzaC1lZDI1NTE5AAAAIGtra2tra2tra2tra2tra2tra2tra2tra2tra2tra2tr"
        captured = {}

        class ServiceInfo:
            def __init__(self, *args, **kwargs):
                captured["args"] = args
                captured["kwargs"] = kwargs
                captured["info"] = self

        zeroconf = Mock()
        zeroconf_module = types.SimpleNamespace(
            IPVersion=types.SimpleNamespace(V4Only=object()),
            ServiceInfo=ServiceInfo,
            Zeroconf=Mock(return_value=zeroconf),
        )
        announcement = discovery.PairingAnnouncement()
        worker = "SHA256:" + "A" * 43
        commitment = "b" * 64
        host_address = "192.168.1.8"
        with patch.object(discovery.platform, "system", return_value="Windows"), \
                patch.object(discovery.socket, "gethostname", return_value="Windows Host"), \
                patch.dict(sys.modules, {"zeroconf": zeroconf_module}):
            expires = announcement.start(worker, f"ssh-ed25519 {encoded}", 45454, commitment,
                                         host_address=host_address)

            self.assertEqual(captured["args"][0], f"{discovery.PAIRING_SERVICE}.local.")
            self.assertTrue(captured["args"][1].startswith("Compute Relay "))
            self.assertEqual(captured["kwargs"]["port"], 45454)
            self.assertEqual(captured["kwargs"]["addresses"], [socket.inet_aton(host_address)])
            self.assertEqual(captured["kwargs"]["server"], "Windows-Host.local.")
            properties = captured["kwargs"]["properties"]
            record = (f"=;eth0;IPv4;Host;{discovery.PAIRING_SERVICE};local;Windows-Host.local;"
                      f"{host_address};45454;" + " ".join(f'\"{key}={value}\"' for key, value in properties.items()))
            request = discovery.parse_pairing_record(record, worker, int(time.time()))
            self.assertEqual(request["target"], host_address)
            self.assertEqual(request["commitment"], commitment)
            self.assertGreaterEqual(expires, int(time.time()))

            resource = announcement._resource
            announcement.stop()
            announcement.stop(resource)

        zeroconf.register_service.assert_called_once_with(captured["info"])
        zeroconf.unregister_service.assert_called_once_with(captured["info"])
        zeroconf.close.assert_called_once_with()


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
        self.assertFalse(scanner.is_running())

    def test_immediate_restart_receives_worker_beacon(self):
        scanner = HostScanner(port=0)
        receiving = threading.Event()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as first_socket, \
             socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as restarted_socket, \
             socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            first_receiver = Mock(wraps=first_socket)

            def receive(size):
                receiving.set()
                return first_socket.recvfrom(size)

            first_receiver.recvfrom.side_effect = receive
            with patch.object(discovery.socket, "socket", side_effect=[first_receiver, restarted_socket]):
                try:
                    scanner.start()
                    self.assertTrue(receiving.wait(2))
                    scanner.stop()
                    scanner.start()
                    self.assertTrue(scanner.is_running())
                    packet = json.dumps({"magic": MAGIC, "hostname": "restart-worker"}).encode()
                    sender.sendto(packet, ("127.0.0.1", restarted_socket.getsockname()[1]))
                    deadline = time.monotonic() + 2
                    workers = scanner.list_workers()
                    while not workers and time.monotonic() < deadline:
                        time.sleep(0.01)
                        workers = scanner.list_workers()
                    self.assertEqual([worker["hostname"] for worker in workers], ["restart-worker"])
                finally:
                    scanner.stop()


class WorkerBeaconLifecycleTests(unittest.TestCase):
    def test_beacon_advertises_worker_credential_enrollment_protocol(self):
        beacon = WorkerBeacon()
        beacon._stop = Mock()
        beacon._stop.is_set.side_effect = [False, True]
        beacon._stop.wait.return_value = True
        sock = Mock()

        with patch.object(discovery, "get_local_ip", return_value="192.168.1.2"), \
                patch.object(discovery, "get_ssh_fingerprint", return_value="SHA256:test"), \
                patch.object(discovery.socket, "gethostname", return_value="worker"):
            beacon._run(sock)

        packet = json.loads(sock.sendto.call_args.args[0])
        self.assertEqual(packet["credential_enrollment_protocol"], 1)
        sock.close.assert_called_once_with()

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
