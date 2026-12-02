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

    def test_host_connection_saves_termux_ssh_port(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            with patch.object(relay_app, "CONFIG_PATH", config_path), patch.object(relay_app, "AGY_MCP_PATH", Path(directory) / "missing/mcp.json"), patch.object(compute_handoff, "request_worker", return_value={"ok": True}):
                ok, _ = relay_app.connect_to_worker("u0_a123@192.168.1.20", 8022)
            self.assertTrue(ok)
            config = json.loads(config_path.read_text())
            self.assertEqual(config["ssh_host"], "u0_a123@192.168.1.20")
            self.assertEqual(config["ssh_port"], 8022)

    def test_ssh_port_validation_and_legacy_default(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"ssh_host": "worker", "remote_workdir": "~/work"}))
            self.assertEqual(compute_handoff.load_config(path)["ssh_port"], 22)
            config = compute_handoff.default_config()
            config["ssh_port"] = 8022
            path.write_text(json.dumps(config))
            self.assertEqual(compute_handoff.load_config(path)["ssh_port"], 8022)
            config["ssh_port"] = True
            path.write_text(json.dumps(config))
            with self.assertRaises(SystemExit):
                compute_handoff.load_config(path)
        self.assertEqual(compute_handoff.ssh_port_options({"ssh_port": 8022}), ["-p", "8022"])
        self.assertEqual(compute_handoff.ssh_port_options({"ssh_port": 22}), [])

    def test_managed_ssh_transport_pins_host_and_identity(self):
        options = compute_handoff.ssh_identity_options({
            "identity_file": "/secure/relay-key",
            "known_hosts_file": "/secure/worker-known-hosts",
        })
        self.assertIn("-F", options)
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
