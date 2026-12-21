from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from app import pairing


FINGERPRINT = "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE"


class PairingTests(unittest.TestCase):
    def test_windows_openssh_resolves_the_in_box_client_first(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tool = root / "System32" / "OpenSSH" / "ssh.exe"
            tool.parent.mkdir(parents=True)
            tool.write_bytes(b"fixture")
            with patch.dict(os.environ, {"SystemRoot": str(root)}), \
                    patch.object(pairing.shutil, "which", return_value="C:/Git/usr/bin/ssh.exe"):
                self.assertEqual(pairing._openssh_tool("ssh", windows=True), str(tool))

    def test_windows_openssh_falls_back_to_path_when_in_box_client_is_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"SystemRoot": temporary}), \
                    patch.object(pairing.shutil, "which", return_value="C:/Git/usr/bin/ssh.exe"):
                self.assertEqual(pairing._openssh_tool("ssh", windows=True), "C:/Git/usr/bin/ssh.exe")

    def test_scan_failure_is_retryable_but_fingerprint_mismatch_is_not(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "config.json"
            config.write_text('{"custom": "keep"}\n', encoding="utf-8")
            for error, retryable in ((pairing.WorkerSSHUnavailable("SSH unavailable"), True),
                                     (ValueError("fingerprint mismatch"), False)):
                with self.subTest(error=error), \
                        patch.object(pairing, "ensure_host_identity", return_value={"fingerprint": FINGERPRINT}), \
                        patch.object(pairing, "_scan_host_key", side_effect=error), \
                        patch.object(pairing, "_pin_host_key") as pin:
                    ok, result = pairing.prepare_worker_pairing(
                        "192.0.2.8", 22, FINGERPRINT, True, "Linux", config_path=config,
                    )
                    self.assertFalse(ok)
                    if retryable:
                        self.assertEqual(result, {"error": "SSH unavailable", "code": "worker_ssh_unavailable"})
                    else:
                        self.assertEqual(result, "fingerprint mismatch")
                    pin.assert_not_called()
                    self.assertEqual(json.loads(config.read_text(encoding="utf-8")), {"custom": "keep"})

    def test_keyscan_selector_failure_does_not_spawn_child(self):
        with patch.object(pairing.selectors, "DefaultSelector",
                          side_effect=OSError("selector unavailable")), \
             patch.object(pairing.subprocess, "Popen") as popen:
            with self.assertRaisesRegex(ValueError, "selector unavailable"):
                pairing._scan_host_key("192.0.2.8", 2222, FINGERPRINT)

        popen.assert_not_called()

    def test_keyscan_closed_pipes_with_running_child_times_out(self):
        streams = []
        for _ in range(2):
            read_fd, write_fd = os.pipe()
            os.close(write_fd)
            streams.append(os.fdopen(read_fd, "rb"))
        process = Mock(stdout=streams[0], stderr=streams[1], pid=12345)
        process.poll.return_value = None
        process.wait.side_effect = [subprocess.TimeoutExpired("ssh-keyscan", 10), -9]
        with patch.object(pairing.subprocess, "Popen", return_value=process), \
                patch.object(pairing.os, "killpg") as killpg:
            with self.assertRaisesRegex(pairing.WorkerSSHUnavailable, "did not respond"):
                pairing._scan_host_key("192.0.2.8", 22, FINGERPRINT)
        killpg.assert_called_once_with(12345, 9)
        self.assertEqual(process.wait.call_count, 2)
        self.assertTrue(all(stream.closed for stream in streams))

    @unittest.skipUnless(Path("/usr/bin/ssh-keygen").is_file(), "OpenSSH key generator is required")
    def test_prepare_generates_relay_key_pins_fingerprint_and_keeps_pairing_pending(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            config_path = home / "config.json"
            original = {"custom": "keep", "ssh_host": "old", "target": "old", "remote_workdir": "~/work"}
            config_path.write_text(json.dumps(original) + "\n", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key", return_value="[192.0.2.8]:2222 ssh-ed25519 AAAATESTKEY"):
                ok, prepared = pairing.prepare_worker_pairing(
                    "192.0.2.8", 2222, FINGERPRINT, True, "Linux", config_path=config_path,
                )
            self.assertTrue(ok, prepared)
            self.assertTrue(prepared["public_key"].startswith("ssh-ed25519 "))
            self.assertEqual(prepared["host"], "192.0.2.8")
            self.assertEqual(prepared["ssh_port"], 2222)
            self.assertEqual(prepared["fingerprint"], FINGERPRINT)
            self.assertEqual(prepared["host_fingerprint"], pairing._fingerprint(prepared["public_key"]))
            self.assertEqual(Path(prepared["identity_file"]).stat().st_mode & 0o777, 0o600)
            saved = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual({key: saved[key] for key in original}, original)
            known_hosts = Path(saved["relay_pairing_pending"]["known_hosts_file"])
            self.assertEqual(known_hosts.read_text(encoding="utf-8"), "[192.0.2.8]:2222 ssh-ed25519 AAAATESTKEY\n")
            self.assertEqual(known_hosts.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("managed_pairing", saved)

    def test_prepare_requires_explicit_host_and_fingerprint_confirmation_before_scan(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = Path(temporary) / "config.json"
            config_path.write_text("{}\n", encoding="utf-8")
            with patch.object(pairing, "_scan_host_key") as scan:
                ok, message = pairing.prepare_worker_pairing(
                    "192.0.2.8", 22, FINGERPRINT, False, "Linux", config_path=config_path,
                )
            self.assertFalse(ok)
            self.assertIn("Compare the Worker fingerprint", message)
            scan.assert_not_called()

    def test_prepare_rejects_non_linux_worker_before_creating_identity_or_scanning(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            config_path = home / "config.json"
            config_path.write_text("{}\n", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key") as scan:
                ok, message = pairing.prepare_worker_pairing(
                    "192.0.2.8", 22, FINGERPRINT, True, "Darwin", config_path=config_path,
                )
            self.assertFalse(ok)
            self.assertIn("Only Linux Workers", message)
            scan.assert_not_called()
            self.assertFalse((home / ".local" / "share" / "compute-relay").exists())

    def test_prepare_rejects_owner_usernames_and_invalid_hosts(self):
        for host in ("owner@192.0.2.8", "bad..host", "-oProxyCommand=sh", "[::1]"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                pairing._host_name(host)

    def test_verify_requires_worker_approval_and_accepts_only_authenticated_status_proof(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            config_path = home / "config.json"
            config_path.write_text(json.dumps({"custom": "keep"}) + "\n", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key", return_value="192.0.2.8 ssh-ed25519 AAAATESTKEY"):
                ok, _prepared = pairing.prepare_worker_pairing(
                    "192.0.2.8", 22, FINGERPRINT, True, "Linux", config_path=config_path,
                )
            self.assertTrue(ok)
            with patch("compute_handoff.request_worker") as request:
                ok, message = pairing.verify_worker_pairing(False, config_path=config_path)
            self.assertFalse(ok)
            self.assertIn("approved on the Worker", message)
            request.assert_not_called()

            with patch("compute_handoff.request_worker", return_value={
                "ok": True, "status": {"platform": "Linux"},
            }) as request:
                ok, message = pairing.verify_worker_pairing(True, config_path=config_path)
            self.assertTrue(ok, message)
            self.assertIn("worker.status received", message)
            self.assertIn("Keep the Compute Relay app running in Host mode", message)
            request.assert_called_once()
            self.assertEqual(request.call_args.args[1], {"op": "status"})
            candidate = request.call_args.args[0]
            self.assertTrue(candidate["managed_pairing"])
            self.assertEqual(candidate["pairing_protocol"], 1)
            self.assertFalse({"remote_workdir", "limits", "recipes"} & candidate.keys())
            saved = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertTrue(saved["managed_pairing"])
            self.assertEqual(saved["ssh_host"], "192.0.2.8")
            self.assertEqual(saved["worker_host_fingerprint"], FINGERPRINT)
            self.assertNotIn("relay_pairing_pending", saved)
            self.assertEqual(saved["custom"], "keep")

    def test_verify_keeps_pairing_pending_after_authentication_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            config_path = home / "config.json"
            config_path.write_text("{}\n", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key", return_value="192.0.2.8 ssh-ed25519 AAAATESTKEY"):
                self.assertTrue(pairing.prepare_worker_pairing(
                    "192.0.2.8", 22, FINGERPRINT, True, "Linux", config_path=config_path,
                )[0])
            with patch("compute_handoff.request_worker", return_value={
                "ok": False, "code": "unpaired", "error": "unauthorized key",
            }):
                ok, message = pairing.verify_worker_pairing(True, config_path=config_path)
            self.assertFalse(ok)
            self.assertIn("unauthorized key", message)
            saved = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertIn("relay_pairing_pending", saved)
            self.assertNotIn("managed_pairing", saved)

    def test_verify_rejects_non_linux_worker_status(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            config_path = home / "config.json"
            config_path.write_text("{}\n", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(pairing, "_scan_host_key", return_value="192.0.2.8 ssh-ed25519 AAAATESTKEY"):
                self.assertTrue(pairing.prepare_worker_pairing(
                    "192.0.2.8", 22, FINGERPRINT, True, "Linux", config_path=config_path,
                )[0])
            with patch("compute_handoff.request_worker", return_value={
                "ok": True, "status": {"platform": "Darwin"},
            }):
                ok, message = pairing.verify_worker_pairing(True, config_path=config_path)
            self.assertFalse(ok)
            self.assertIn("Only Linux Workers", message)
            saved = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertIn("relay_pairing_pending", saved)
            self.assertNotIn("managed_pairing", saved)

    def test_ssh_options_pin_identity_and_disable_user_ssh_configuration(self):
        options = pairing._ssh_options(2222, Path("/relay/known-hosts"), Path("/relay/host-ed25519"))
        self.assertEqual(options[:4], ["-F", "/dev/null", "-T", "-p"])
        self.assertIn("StrictHostKeyChecking=yes", options)
        self.assertIn("GlobalKnownHostsFile=/dev/null", options)
        self.assertIn("IdentityFile=none", options)
        self.assertIn("IdentityAgent=none", options)
        self.assertIn("IdentitiesOnly=yes", options)
        self.assertIn("PasswordAuthentication=no", options)
        self.assertIn("KbdInteractiveAuthentication=no", options)
        self.assertEqual(options[-2:], ["-i", "/relay/host-ed25519"])

    def test_worker_stop_removes_only_relay_labeled_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            ssh_dir = home / ".ssh"
            ssh_dir.mkdir(mode=0o700)
            ssh_dir.chmod(0o700)
            keys = ssh_dir / "authorized_keys"
            other = "ssh-ed25519 AAAAOTHER user-key\n"
            relay = "restrict ssh-ed25519 AAAARELAY compute-relay:12345678-1234-1234-1234-123456789abc\n"
            keys.write_text(other + relay, encoding="utf-8")
            keys.chmod(0o600)
            ok, message = pairing.remove_managed_authorized_keys(home, os.getuid(), os.getgid())
            self.assertTrue(ok, message)
            self.assertEqual(keys.read_text(encoding="utf-8"), other)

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


if __name__ == "__main__":
    unittest.main()
