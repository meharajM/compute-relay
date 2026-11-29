import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import doctor


class DoctorTests(unittest.TestCase):
    def test_network_probe_reports_real_open_and_closed_port(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            listener.listen(1)
            self.assertTrue(doctor.network_probe("127.0.0.1", port, 1)["ok"])
        self.assertFalse(doctor.network_probe("127.0.0.1", port, 1)["ok"])

    def test_unreachable_worker_suggests_only_the_mac_address(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as directory, patch.object(sys, "platform", "darwin"), \
             patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
             patch.object(doctor, "ssh_settings", return_value=("192.168.29.126", 22, False)), \
             patch.object(doctor, "network_probe", return_value={"ok": False, "local_ip": "192.168.29.230", "error": "timed out"}), \
             patch.object(doctor, "fingerprint") as scan, redirect_stdout(out):
            result = doctor.mac_doctor("meharaj@192.168.29.126", Path(directory) / "config.json", True)
        self.assertEqual(result, 1)
        self.assertIn("from 192.168.29.230 to any port 22", out.getvalue())
        scan.assert_not_called()

    def test_preflight_never_accepts_an_unverified_or_changed_key(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            auth = subprocess.CompletedProcess([], 255, "", "No ED25519 host key is known. Host key verification failed.")
            with patch.object(sys, "platform", "darwin"), patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
                 patch.object(doctor, "ssh_settings", return_value=("127.0.0.1", 22, False)), \
                 patch.object(doctor, "network_probe", return_value={"ok": True, "local_ip": "127.0.0.1"}), \
                 patch.object(doctor, "fingerprint", return_value="SHA256:example"), \
                 patch.object(doctor, "run", return_value=auth) as command, redirect_stdout(io.StringIO()):
                self.assertEqual(doctor.mac_doctor("user@127.0.0.1", config, True), 0)
                self.assertIn("StrictHostKeyChecking=yes", command.call_args.args[0])
                self.assertNotIn("StrictHostKeyChecking=accept-new", command.call_args.args[0])
                command.return_value = subprocess.CompletedProcess([], 255, "", "WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!")
                self.assertEqual(doctor.mac_doctor("user@127.0.0.1", config, True), 1)
            self.assertFalse(config.exists())

    def test_mac_doctor_requires_mcp_registration_after_login(self):
        target = "user@127.0.0.1"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            config.write_text(json.dumps({"ssh_host": target}), encoding="utf-8")

            def fake_run(argv, **kwargs):
                return subprocess.CompletedProcess(argv, 0, "Worker: example\n" if "status" in argv else "", "")

            with patch.object(sys, "platform", "darwin"), patch.dict(os.environ, {"HOME": directory}), \
                 patch.object(doctor.shutil, "which", return_value="/bin/tool"), \
                 patch.object(doctor, "ssh_settings", return_value=("127.0.0.1", 22, False)), \
                 patch.object(doctor, "network_probe", return_value={"ok": True, "local_ip": "127.0.0.1"}), \
                 patch.object(doctor, "fingerprint", return_value="SHA256:example"), \
                 patch.object(doctor, "run", side_effect=fake_run), redirect_stdout(io.StringIO()):
                self.assertEqual(doctor.mac_doctor(target, config), 1)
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
        self.assertIn("Linux accessibility libraries are installed", out.getvalue())
        self.assertIn("Browser bridge is not installed", out.getvalue())
        self.assertIn("Local SSH ED25519 fingerprint: SHA256:example", out.getvalue())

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

    @unittest.skipUnless(sys.platform == "darwin", "Mac setup requires macOS")
    def test_mac_setup_updates_target_after_ssh_and_keeps_existing_recipes(self):
        setup = Path(__file__).resolve().parents[1] / "setup.sh"
        with tempfile.TemporaryDirectory() as directory, socket.socket() as listener:
            root = Path(directory)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            ssh_dir = root / ".ssh"
            ssh_dir.mkdir()
            (ssh_dir / "id_ed25519").write_text("test private key", encoding="utf-8")
            (ssh_dir / "id_ed25519.pub").write_text("test public key", encoding="utf-8")
            config = root / ".config/compute-handoff/config.json"
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({"ssh_host": "user@192.186.29.126", "remote_workdir": "~/compute-handoff-work", "recipes": {"keep": {"argv": ["true"]}}}), encoding="utf-8")
            listener.bind(("127.0.0.1", 0))
            listener.listen(4)
            port = listener.getsockname()[1]
            scripts = {
                "ssh": f'''#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
if "-G" in args:
    print("hostname 127.0.0.1\\nport {port}\\nuser user")
elif args[-1] == "true":
    if not (pathlib.Path.home()/".ssh/fake_authorized").exists():
        print("Permission denied", file=sys.stderr); sys.exit(255)
elif args[-1].startswith("bash -lc"):
    sys.stdin.readline()
    print(json.dumps({{"ok": True, "status": {{"hostname":"test-worker", "cpu_count":2, "load":[0,0,0], "memory_available_mib":4096, "memory_total_mib":8192, "swap_free_mib":0, "disk_free_gib":20, "battery":None, "top_processes":[]}}}}))
''',
                "ssh-copy-id": '''#!/usr/bin/env python3
import pathlib, sys
assert "StrictHostKeyChecking=ask" in sys.argv
assert "ConnectTimeout=7" in sys.argv
assert "ConnectionAttempts=1" in sys.argv
(pathlib.Path.home()/".ssh/fake_authorized").touch()
''',
                "ssh-add": "#!/bin/sh\nexit 0\n",
                "ssh-keyscan": "#!/bin/sh\nexit 1\n",
            }
            for name, text in scripts.items():
                path = bin_dir / name
                path.write_text(text, encoding="utf-8")
                path.chmod(0o755)
            env = {**os.environ, "HOME": directory, "PATH": str(bin_dir) + os.pathsep + os.environ.get("PATH", "")}
            result = subprocess.run([str(setup), "mac", "user@127.0.0.1"], env=env, capture_output=True, text=True, timeout=25)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            saved = json.loads(config.read_text(encoding="utf-8"))
            self.assertEqual(saved["ssh_host"], "user@127.0.0.1")
            self.assertIn("keep", saved["recipes"])
            self.assertIn("[mcp_servers.compute_relay]", (root / ".codex/config.toml").read_text(encoding="utf-8"))

    def test_worker_setup_rejects_invalid_firewall_source_before_sudo(self):
        setup = Path(__file__).resolve().parents[1] / "setup.sh"
        for address in ("garbage", "127.0.0.1", "255.255.255.255", "::1"):
            with self.subTest(address=address):
                result = subprocess.run([str(setup), "worker", "--allow-from", address], capture_output=True, text=True, timeout=8)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("must be a unicast IPv4 address", result.stderr)


if __name__ == "__main__":
    unittest.main()
