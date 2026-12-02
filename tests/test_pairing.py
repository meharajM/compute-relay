from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

from app import pairing


class PairingTests(unittest.TestCase):
    def test_pair_requires_explicit_fingerprint_confirmation_before_network(self):
        with patch.object(pairing, "_scan_host_key") as scan:
            ok, message = pairing.pair_worker("dev@192.0.2.8", 22, "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE", False)
        self.assertFalse(ok)
        self.assertIn("Compare the fingerprint", message)
        scan.assert_not_called()

    def test_pair_rejects_option_like_or_invalid_worker_addresses(self):
        for target in ("dev@-host", "dev@bad..host", "-oProxyCommand=sh"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                pairing._target_parts(target)

    def test_scan_pins_only_matching_ed25519_host_key(self):
        expected = "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE"
        output = "192.0.2.8 ssh-ed25519 AAAATESTKEY\n"
        completed = subprocess.CompletedProcess(["ssh-keyscan"], 0, output, "")
        with patch.object(pairing.subprocess, "run", return_value=completed), patch.object(pairing, "_fingerprint", return_value=expected):
            line = pairing._scan_host_key("192.0.2.8", 2202, expected)
        self.assertEqual(line, "[192.0.2.8]:2202 ssh-ed25519 AAAATESTKEY")
        with patch.object(pairing.subprocess, "run", return_value=completed), patch.object(pairing, "_fingerprint", return_value="SHA256:wrong"):
            with self.assertRaisesRegex(ValueError, "does not match"):
                pairing._scan_host_key("192.0.2.8", 22, expected)

    def test_worker_stop_removes_only_relay_labeled_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            ssh_dir = home / ".ssh"
            ssh_dir.mkdir(mode=0o700)
            ssh_dir.chmod(0o700)
            keys = ssh_dir / "authorized_keys"
            other = "ssh-ed25519 AAAAOTHER user-key\n"
            relay = "restrict ssh-ed25519 AAAARELAY compute-relay:12345678-1234-1234-1234-123456789abc\n"
            lookalike = "ssh-ed25519 AAAAOTHER custom-compute-relay:12345678-1234-1234-1234-123456789abc\n"
            keys.write_text(other + relay + lookalike, encoding="utf-8")
            keys.chmod(0o600)
            ok, message = pairing.remove_managed_authorized_keys(home, os.getuid(), os.getgid())
            self.assertTrue(ok, message)
            self.assertEqual(keys.read_text(encoding="utf-8"), other + lookalike)

    def test_worker_stop_preserves_unrelated_line_with_relay_like_comment(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            ssh_dir = home / ".ssh"
            ssh_dir.mkdir(mode=0o700)
            ssh_dir.chmod(0o700)
            keys = ssh_dir / "authorized_keys"
            other = "ssh-ed25519 AAAAOTHER compute-relay:12345678-1234-1234-1234-123456789abc\n"
            relay = "restrict ssh-ed25519 AAAARELAY compute-relay:abcdefab-cdef-abcd-efab-cdefabcdefab\n"
            keys.write_text(other + relay, encoding="utf-8")
            keys.chmod(0o600)
            ok, message = pairing.remove_managed_authorized_keys(home, os.getuid(), os.getgid())
            self.assertTrue(ok, message)
            self.assertEqual(keys.read_text(encoding="utf-8"), other)

    def test_remote_key_scripts_install_and_remove_only_the_relay_line(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            ssh_dir = home / ".ssh"
            ssh_dir.mkdir(mode=0o700)
            ssh_dir.chmod(0o700)
            keys = ssh_dir / "authorized_keys"
            other = "ssh-ed25519 AAAAOTHER user-key"
            key_id = "12345678-1234-1234-1234-123456789abc"
            unrelated = f"restrict ssh-ed25519 AAAADIFFERENT compute-relay:{key_id}"
            keys.write_text(other + "\n" + unrelated, encoding="utf-8")
            keys.chmod(0o600)
            managed = f"restrict ssh-ed25519 AAAARELAY compute-relay:{key_id}"
            environment = {**os.environ, "HOME": str(home)}
            installed = subprocess.run(["/bin/sh", "-c", pairing._INSTALL_SCRIPT], input=managed + "\n",
                                       capture_output=True, text=True, env=environment, check=False)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            self.assertEqual(installed.stdout.strip(), "COMPUTE_RELAY_ADDED=1")
            self.assertEqual(keys.read_text(encoding="utf-8"), other + "\n" + unrelated + "\n" + managed + "\n")
            self.assertEqual(keys.stat().st_mode & 0o777, 0o600)
            repeated = subprocess.run(["/bin/sh", "-c", pairing._INSTALL_SCRIPT], input=managed + "\n",
                                      capture_output=True, text=True, env=environment, check=False)
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertEqual(repeated.stdout.strip(), "COMPUTE_RELAY_ADDED=0")
            removed = subprocess.run(["/bin/sh", "-c", pairing._REMOVE_SCRIPT, "sh", f"compute-relay:{key_id}", "AAAARELAY"],
                                     capture_output=True, text=True, env=environment, check=False)
            self.assertEqual(removed.returncode, 0, removed.stderr)
            self.assertEqual(keys.read_text(encoding="utf-8"), other + "\n" + unrelated + "\n")

    def test_worker_stop_refuses_symlinked_authorized_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            ssh_dir = home / ".ssh"
            ssh_dir.mkdir(mode=0o700)
            elsewhere = home / "keep"
            elsewhere.write_text("keep\n", encoding="utf-8")
            (ssh_dir / "authorized_keys").symlink_to(elsewhere)
            ok, message = pairing.remove_managed_authorized_keys(home, os.getuid(), os.getgid())
            self.assertFalse(ok)
            self.assertIn("symlink", message)
            self.assertEqual(elsewhere.read_text(encoding="utf-8"), "keep\n")

    def test_askpass_reads_password_from_a_private_local_socket(self):
        with tempfile.TemporaryDirectory() as temporary:
            socket_path = f"/tmp/cr-test-{os.getpid()}"
            listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            listener.bind(socket_path)
            os.chmod(socket_path, 0o600)
            listener.listen(1)
            secret = b"not-a-real-password"
            env = {**os.environ, **pairing._askpass_environment(temporary, socket_path)}
            script = Path(env["SSH_ASKPASS"]).read_text(encoding="utf-8")
            self.assertNotIn(secret.decode(), script)
            self.assertNotIn(secret.decode(), str(env))
            def serve():
                connection, _ = listener.accept()
                with connection:
                    connection.sendall(secret + b"\n")
            server = threading.Thread(target=serve, daemon=True)
            server.start()
            try:
                result = subprocess.run([env["SSH_ASKPASS"]], capture_output=True, text=True, env=env, check=True)
            finally:
                listener.close()
                server.join(timeout=1)
                Path(socket_path).unlink(missing_ok=True)
            self.assertEqual(result.stdout, secret.decode() + "\n")

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH key generator is required")
    def test_pair_saves_config_only_after_managed_ssh_and_worker_status_succeed(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            config_path = home / ".config" / "compute-handoff" / "config.json"
            config_path.parent.mkdir(parents=True)
            config_path.write_text('{"custom":"keep","remote_workdir":"~/work"}\n', encoding="utf-8")
            bootstrapped = subprocess.CompletedProcess(["ssh"], 0, "COMPUTE_RELAY_ADDED=1\n", "")
            verified = subprocess.CompletedProcess(["ssh"], 0, "", "")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key", return_value="192.0.2.8 ssh-ed25519 AAAATESTKEY"), \
                    patch.object(pairing, "_run_ssh", side_effect=[bootstrapped, verified]) as ssh, \
                    patch("compute_handoff.request_worker", return_value={"ok": True}) as request:
                ok, message = pairing.pair_worker(
                    "dev@192.0.2.8", 2222, "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE", True,
                    config_path=config_path,
                )
            self.assertTrue(ok, message)
            self.assertEqual(ssh.call_count, 2)
            request_config = request.call_args.args[0]
            self.assertTrue(request_config["managed_pairing"])
            saved = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["custom"], "keep")
            self.assertEqual(saved["ssh_host"], "dev@192.0.2.8")
            self.assertEqual(saved["ssh_port"], 2222)
            self.assertEqual(saved["remote_workdir"], "~/work")
            self.assertTrue(Path(saved["identity_file"]).is_file())
            self.assertTrue(Path(saved["known_hosts_file"]).is_file())

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH key generator is required")
    def test_pair_rolls_back_key_when_worker_status_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            config_path = home / "config.json"
            config_path.write_text('{"ssh_host":"old","target":"old"}\n', encoding="utf-8")
            bootstrapped = subprocess.CompletedProcess(["ssh"], 0, "COMPUTE_RELAY_ADDED=1\n", "")
            verified = subprocess.CompletedProcess(["ssh"], 0, "", "")
            removed = subprocess.CompletedProcess(["ssh"], 0, "", "")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key", return_value="192.0.2.8 ssh-ed25519 AAAATESTKEY"), \
                    patch.object(pairing, "_run_ssh", side_effect=[bootstrapped, verified, removed]) as ssh, \
                    patch("compute_handoff.request_worker", return_value={"ok": False, "error": "not ready"}):
                ok, message = pairing.pair_worker(
                    "dev@192.0.2.8", 22, "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE", True,
                    config_path=config_path,
                )
            self.assertFalse(ok)
            self.assertIn("not ready", message)
            self.assertEqual(ssh.call_count, 3)
            self.assertIn("compute-relay:", ssh.call_args.args[3])
            self.assertEqual(json.loads(config_path.read_text(encoding="utf-8")), {"ssh_host": "old", "target": "old"})
            self.assertFalse(list((home / ".local/share/compute-relay/ssh").glob("worker-*")))

    @unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH key generator is required")
    def test_pair_rolls_back_when_worker_status_transport_exits(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            bootstrapped = subprocess.CompletedProcess(["ssh"], 0, "COMPUTE_RELAY_ADDED=1\n", "")
            verified = subprocess.CompletedProcess(["ssh"], 0, "", "")
            removed = subprocess.CompletedProcess(["ssh"], 0, "", "")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key", return_value="192.0.2.8 ssh-ed25519 AAAATESTKEY"), \
                    patch.object(pairing, "_run_ssh", side_effect=[bootstrapped, verified, removed]) as ssh, \
                    patch("compute_handoff.request_worker", side_effect=SystemExit("SSH request timed out")):
                ok, message = pairing.pair_worker(
                    "dev@192.0.2.8", 22, "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE", True,
                )
            self.assertFalse(ok)
            self.assertIn("Worker status check failed: SSH request timed out", message)
            self.assertEqual(ssh.call_count, 3)
            self.assertIn("compute-relay:", ssh.call_args.args[3])


if __name__ == "__main__":
    unittest.main()
