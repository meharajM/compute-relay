import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import doctor


class DoctorTests(unittest.TestCase):
    def test_mac_doctor_unpaired_fails_without_network_or_remote_shell(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as directory, patch.object(sys, "platform", "darwin"), \
             patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
             patch.object(doctor, "run") as run, \
             redirect_stdout(out):
            result = doctor.mac_doctor("192.168.29.126", Path(directory) / "config.json", True)
        self.assertEqual(result, 1)
        self.assertIn("Cannot read", out.getvalue())
        run.assert_not_called()

    def test_mac_doctor_rejects_unpaired_target_username_without_ssh(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            config.write_text(json.dumps({"ssh_host": "user@127.0.0.1"}), encoding="utf-8")
            with patch.object(sys, "platform", "darwin"), patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
                 patch.object(doctor, "run") as command, redirect_stdout(io.StringIO()):
                self.assertEqual(doctor.mac_doctor("user@127.0.0.1", config, True), 1)
            command.assert_not_called()

    def test_mac_doctor_uses_saved_status_only_transport_and_checks_mcp_registration(self):
        target = "127.0.0.1"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            config.write_text(json.dumps({"ssh_host": target, "ssh_port": 22,
                "managed_pairing": True, "pairing_protocol": 1,
                "selected_role": "host", "role_running": True,
            }), encoding="utf-8")

            def fake_run(argv, **kwargs):
                return subprocess.CompletedProcess(argv, 0, "Worker: example (Linux)\n", "")

            with patch.object(sys, "platform", "darwin"), patch.dict(os.environ, {"HOME": directory}), \
                 patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
                 patch.object(doctor, "run", side_effect=fake_run), redirect_stdout(io.StringIO()):
                self.assertEqual(doctor.mac_doctor(target, config), 1)
                status_command = doctor.run.call_args.args[0]
                self.assertEqual(status_command[-1], "status")
                self.assertNotIn("ssh", status_command)
                codex = root / ".codex/config.toml"
                codex.parent.mkdir()
                codex.write_text('[mcp_servers.compute_relay]\ncommand = "compute-handoff"\nargs = ["mcp"]\n', encoding="utf-8")
                self.assertEqual(doctor.mac_doctor(target, config), 0)

    def test_worker_reports_firewall_and_local_fingerprint(self):
        def fake_run(argv, **kwargs):
            if argv[:3] == ["systemctl", "is-active", "ssh"]:
                output = "active\n"
            elif argv[:3] == ["systemctl", "is-enabled", "ssh"]:
                output = "enabled\n"
            elif argv[:2] == ["hostname", "-I"]:
                output = "192.168.29.126 172.17.0.1\n"
            elif argv[:4] == ["ip", "-4", "route", "get"]:
                output = "1.1.1.1 via 192.168.29.1 src 192.168.29.126\n"
            elif argv[0] == "ss":
                output = "LISTEN 0 128 0.0.0.0:22 0.0.0.0:*\n"
            elif "ufw" in argv:
                output = "Status: active\n"
            else:
                output = ""
            return subprocess.CompletedProcess(argv, 0, output, "")

        out = io.StringIO()
        with tempfile.TemporaryDirectory() as directory, patch.object(sys, "platform", "linux"), \
             patch.dict(os.environ, {"HOME": directory}), patch.object(doctor.os, "geteuid", return_value=1000), \
             patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
             patch.object(doctor, "run", side_effect=fake_run), \
             patch.object(doctor, "fingerprint", return_value="SHA256:example"), redirect_stdout(out):
            self.assertEqual(doctor.worker_doctor(), 0)
        self.assertIn("192.168.29.126", out.getvalue())
        self.assertIn("UFW Status: active", out.getvalue())
        self.assertIn("Local SSH ED25519 fingerprint: SHA256:example", out.getvalue())
        self.assertIn("Task, browser, process, GPU, model, Git, and A2A capabilities remain unavailable.", out.getvalue())
        self.assertNotIn("authorized_keys", out.getvalue())

    def test_status_only_worker_doctor_does_not_require_bash_or_git(self):
        def fake_run(argv, **kwargs):
            if argv[:2] == ["systemctl", "is-active"]:
                output = "active\n"
            elif argv[:2] == ["systemctl", "is-enabled"]:
                output = "enabled\n"
            elif argv[0] == "hostname":
                output = "192.0.2.9\n"
            else:
                output = ""
            return subprocess.CompletedProcess(argv, 0, output, "")

        required = {"python3", "ssh-keyscan", "ssh-keygen", "systemctl"}
        out = io.StringIO()
        with patch.object(sys, "platform", "linux"), patch.dict(os.environ, {"PREFIX": ""}), \
             patch.object(doctor.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}" if name in required else None), \
             patch.object(doctor, "run", side_effect=fake_run), \
             patch.object(doctor, "fingerprint", return_value="SHA256:worker"), redirect_stdout(out):
            self.assertEqual(doctor.worker_doctor(), 0)
        self.assertNotIn("Missing dependencies", out.getvalue())
        self.assertIn("capabilities remain unavailable", out.getvalue())

    def test_inactive_worker_ssh_is_nonfatal_and_keeps_network_checks(self):
        def fake_run(argv, **kwargs):
            if argv[:3] == ["systemctl", "is-active", "ssh"]:
                return subprocess.CompletedProcess(argv, 3, "inactive\n", "")
            if argv[:2] == ["hostname", "-I"]:
                return subprocess.CompletedProcess(argv, 0, "192.0.2.9\n", "")
            if argv[:4] == ["ip", "-4", "route", "get"]:
                return subprocess.CompletedProcess(argv, 0, "1.1.1.1 via 192.0.2.1 src 192.0.2.9\n", "")
            return subprocess.CompletedProcess(argv, 0, "Status: inactive\n", "")

        out = io.StringIO()
        with patch.object(sys, "platform", "linux"), patch.dict(os.environ, {"PREFIX": ""}), \
             patch.object(doctor.shutil, "which", return_value="/usr/bin/tool"), \
             patch.object(doctor, "run", side_effect=fake_run), \
             patch.object(doctor, "fingerprint") as fingerprint, redirect_stdout(out):
            result = doctor.worker_doctor()

        self.assertEqual(result, 0)
        self.assertIn("192.0.2.9", out.getvalue())
        self.assertIn("SSH service is inactive", out.getvalue())
        self.assertIn("app to apply its SSH policy", out.getvalue())
        self.assertIn("SSH listener and fingerprint checks are deferred", out.getvalue())
        fingerprint.assert_not_called()

    def test_worker_rejects_a_loopback_only_listener(self):
        def fake_run(argv, **kwargs):
            if argv[:2] == ["systemctl", "is-active"]:
                output = "active\n"
            elif argv[:2] == ["systemctl", "is-enabled"]:
                output = "enabled\n"
            elif argv[:2] == ["hostname", "-I"]:
                output = "192.168.29.126\n"
            elif argv[0] == "ss":
                output = "LISTEN 0 128 127.0.0.1:22 0.0.0.0:*\n"
            else:
                output = ""
            return subprocess.CompletedProcess(argv, 0, output, "")

        out = io.StringIO()
        with tempfile.TemporaryDirectory() as directory, patch.object(sys, "platform", "linux"), \
             patch.dict(os.environ, {"HOME": directory}), patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
             patch.object(doctor, "run", side_effect=fake_run), \
             patch.object(doctor, "fingerprint", return_value="SHA256:example"), redirect_stdout(out):
            self.assertEqual(doctor.worker_doctor(), 1)
        self.assertIn("only on loopback", out.getvalue())

    def test_mac_setup_rejects_legacy_target_without_ssh_or_authorized_keys_changes(self):
        setup = Path(__file__).resolve().parents[1] / "setup.sh"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            ssh_dir = root / ".ssh"
            ssh_dir.mkdir()
            authorized = ssh_dir / "authorized_keys"
            authorized.write_text("ssh-ed25519 AAAA existing-key\n", encoding="utf-8")
            config = root / ".config/compute-handoff/config.json"
            config.parent.mkdir(parents=True)
            original = {"ssh_host": "old", "remote_workdir": "~/compute-handoff-work", "recipes": {"keep": {"argv": ["true"]}}}
            config.write_text(json.dumps(original), encoding="utf-8")
            ssh = bin_dir / "ssh"
            ssh.write_text("#!/bin/sh\ntouch \"$HOME/ssh-was-run\"\nexit 0\n", encoding="utf-8")
            ssh.chmod(0o755)
            env = {**os.environ, "HOME": directory, "PATH": str(bin_dir) + os.pathsep + os.environ.get("PATH", "")}
            result = subprocess.run([str(setup), "mac", "user@127.0.0.1"], env=env, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Target-based SSH setup is disabled", result.stderr)
            self.assertFalse((root / "ssh-was-run").exists())
            self.assertEqual(authorized.read_text(encoding="utf-8"), "ssh-ed25519 AAAA existing-key\n")
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

    def test_worker_setup_rejects_invalid_firewall_source_before_sudo(self):
        setup = Path(__file__).resolve().parents[1] / "setup.sh"
        for address in ("garbage", "127.0.0.1", "255.255.255.255", "::1"):
            with self.subTest(address=address):
                result = subprocess.run([str(setup), "worker", "--allow-from", address], capture_output=True, text=True, timeout=8)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("must be a unicast IPv4 address", result.stderr)


if __name__ == "__main__":
    unittest.main()
