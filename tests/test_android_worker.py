from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app.discovery as discovery
import app.relay_app as relay_app
import compute_handoff
import compute_relay_worker as worker
from app import pairing


class AndroidWorkerTests(unittest.TestCase):
    def test_termux_beacon_uses_android_port_and_host_key(self):
        with patch.dict(os.environ, {"TERMUX_VERSION": "test"}, clear=True):
            self.assertEqual(discovery.worker_ssh_port(), 8022)
            self.assertEqual(discovery.WorkerBeacon().ssh_port, 8022)
            self.assertEqual(discovery.worker_platform(), "Android (Termux)")
        with patch.dict(os.environ, {"TERMUX_VERSION": "test", "COMPUTE_RELAY_SSH_PORT": "2222"}, clear=True):
            self.assertEqual(discovery.worker_ssh_port(), 2222)
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"TERMUX_VERSION": "test", "PREFIX": directory}, clear=True):
            self.assertEqual(discovery.ssh_host_key_path(), str(Path(directory) / "etc/ssh/ssh_host_ed25519_key.pub"))

    def test_termux_owner_account_pairing_is_rejected_without_config_change(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(compute_handoff, "request_worker") as request:
            config_path = Path(directory) / "config.json"
            with patch.object(relay_app, "CONFIG_PATH", config_path):
                ok, message = relay_app.connect_to_worker("u0_a123@192.168.1.20", 8022)
            self.assertFalse(ok)
            self.assertIn("without a user name", message)
            self.assertFalse(config_path.exists())
            request.assert_not_called()

    def test_managed_ssh_port_validation_and_default(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"managed_pairing": True, "ssh_host": "worker"}))
            self.assertEqual(compute_handoff.load_config(path)["ssh_port"], 22)
            config = compute_handoff.default_config()
            config["managed_pairing"] = True
            config["ssh_port"] = 8022
            path.write_text(json.dumps(config))
            self.assertEqual(compute_handoff.load_config(path)["ssh_port"], 8022)
            config["ssh_port"] = True
            path.write_text(json.dumps(config))
            with self.assertRaises(SystemExit):
                compute_handoff.load_config(path)

    def test_managed_ssh_transport_pins_identity_and_known_hosts(self):
        options = pairing._ssh_options(8022, Path("/secure/worker-known-hosts"), Path("/secure/relay-key"))
        self.assertIn("-F", options)
        self.assertIn("/dev/null", options)
        self.assertIn("StrictHostKeyChecking=yes", options)
        self.assertIn("UserKnownHostsFile=/secure/worker-known-hosts", options)
        self.assertIn("IdentitiesOnly=yes", options)
        self.assertIn("/secure/relay-key", options)

    def test_termux_battery_is_parsed_and_unknown_state_fails_closed(self):
        self.assertEqual(worker.parse_termux_battery({"percentage": 47, "status": "DISCHARGING"}), {"percent": 47, "state": "DISCHARGING"})
        self.assertIsNone(worker.parse_termux_battery({"percentage": True, "status": "CHARGING"}))
        limits = {"min_available_mib": 0, "min_free_gib": 0, "max_load_per_cpu": 999, "min_battery_percent": 30}
        snapshot = {"memory_available_mib": 99999, "disk_free_gib": 100, "cpu_count": 4, "load": [0, 0, 0], "battery": None}
        with patch.dict(os.environ, {"TERMUX_VERSION": "test"}, clear=True):
            self.assertIn("battery state unavailable; install and grant Termux:API", worker.resource_reasons(snapshot, limits))


if __name__ == "__main__":
    unittest.main()
