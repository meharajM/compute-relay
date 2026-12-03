from __future__ import annotations

import json
import os
import plistlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import lifecycle
import compute_relay_worker


class WorkerLifecycleTests(unittest.TestCase):
    def test_macos_launch_agent_disables_bytecode_writes(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {"HOME": temporary}):
            agent = Path(temporary) / "Library" / "LaunchAgents" / "worker.plist"
            def launchctl(args, **kwargs):
                return lifecycle.subprocess.CompletedProcess(args, 1 if args[1] == "print" else 0, "", "")

            with patch.object(lifecycle, "MAC_AGENT", agent):
                with patch.object(lifecycle, "ssh_server_ready", return_value=True):
                    with patch.object(lifecycle.subprocess, "run", side_effect=launchctl):
                        ok, message = lifecycle._write_launch_agent()

            self.assertTrue(ok, message)
            payload = plistlib.loads(agent.read_bytes())
            self.assertEqual(payload["EnvironmentVariables"], {"PYTHONDONTWRITEBYTECODE": "1"})

    def test_untrusted_linux_helper_reports_reinstall_recovery(self):
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=False):
            self.assertEqual(
                lifecycle._linux_helper("start"),
                (
                    False,
                    "The protected Worker helper is missing or has unsafe permissions. "
                    "Reinstall Compute Relay and retry.",
                ),
            )

    def test_launch_agent_checks_configured_ssh_port_before_macos_setup(self):
        with patch.dict(os.environ, {"COMPUTE_RELAY_SSH_PORT": "2222"}):
            with patch.object(lifecycle, "ssh_server_ready", return_value=False) as ssh_ready:
                with patch.object(lifecycle, "_mac_remote_login_setup", return_value=(False, "Enable Remote Login")) as setup:
                    self.assertEqual(lifecycle._write_launch_agent(), (False, "Enable Remote Login"))

        ssh_ready.assert_called_once_with(2222)
        setup.assert_called_once_with()

    def test_macos_remote_login_error_names_the_visible_retry_button(self):
        with patch.object(lifecycle, "ssh_server_ready", return_value=False):
            with patch.object(lifecycle.subprocess, "Popen") as open_settings:
                ok, message = lifecycle._mac_remote_login_setup()

        self.assertFalse(ok)
        self.assertIn("choose Start Worker again", message)
        open_settings.assert_called_once_with(
            ["/usr/bin/open", "x-apple.systempreferences:com.apple.Sharing-Settings.extension"],
            stdout=lifecycle.subprocess.DEVNULL,
            stderr=lifecycle.subprocess.DEVNULL,
        )

    def test_worker_gate_tracks_service_identity_and_stop_marker(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {"HOME": temporary}):
            state_dir = Path(temporary) / ".local" / "share" / "compute-relay"
            ok, message = lifecycle.set_worker_service_active(True)
            self.assertTrue(ok, message)
            state = json.loads((state_dir / "worker-active.json").read_text(encoding="utf-8"))
            self.assertEqual(state["pid"], os.getpid())
            self.assertTrue(compute_relay_worker.worker_service_active())

            lifecycle._set_worker_stopping(True)
            self.assertTrue((state_dir / "worker-stopping").is_file())
            self.assertFalse(compute_relay_worker.worker_service_active())

            lifecycle._set_worker_stopping(False)
            self.assertTrue(compute_relay_worker.worker_service_active())
            ok, message = lifecycle.set_worker_service_active(False)
            self.assertTrue(ok, message)
            self.assertFalse((state_dir / "worker-active.json").exists())
            self.assertFalse(compute_relay_worker.worker_service_active())


if __name__ == "__main__":
    unittest.main()
