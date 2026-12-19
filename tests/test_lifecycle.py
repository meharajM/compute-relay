from __future__ import annotations

import json
import os
import plistlib
import subprocess
import stat
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, Mock, patch

from app import lifecycle


class WorkerLifecycleTests(unittest.TestCase):
    def test_linux_update_surfaces_a_deferred_worker_refresh(self):
        def install(argv, *, stdout, **kwargs):
            stdout.write(b"Compute Relay: Worker refresh deferred because task is active.\n")
            return subprocess.CompletedProcess(argv, 0)

        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
                patch.object(lifecycle.subprocess, "run", side_effect=install):
            ok, message = lifecycle.install_desktop_update("0.2.18")
        self.assertTrue(ok)
        self.assertIn("finish any current task", message)
        self.assertIn("Stop and Start Worker", message)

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

    def test_source_app_falls_back_only_to_trusted_installed_worker_helper(self):
        source_helper = Path("/workspace/compute-relay/linux_worker_helper.py")
        installed_helper = Path("/opt/Compute Relay/resources/relay/linux_worker_helper.py")
        with patch.object(lifecycle, "LINUX_HELPER", source_helper), \
                patch.object(lifecycle, "INSTALLED_LINUX_HELPER", installed_helper), \
                patch.object(lifecycle, "_trusted_linux_helper_file", side_effect=lambda path: path == installed_helper):
            self.assertTrue(lifecycle._trusted_linux_helper())
            self.assertEqual(lifecycle.LINUX_HELPER, installed_helper)

        with patch.object(lifecycle, "LINUX_HELPER", source_helper), \
                patch.object(lifecycle, "INSTALLED_LINUX_HELPER", installed_helper), \
                patch.object(lifecycle, "_trusted_linux_helper_file", return_value=False):
            self.assertFalse(lifecycle._trusted_linux_helper())
            self.assertEqual(lifecycle.LINUX_HELPER, source_helper)

    def test_linux_service_helper_uses_trusted_fixed_command(self):
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
                patch.object(lifecycle.subprocess, "run",
                             return_value=subprocess.CompletedProcess([], 0, "Started", "")) as run:
            self.assertEqual(lifecycle._linux_helper("start"), (True, "Started"))
            self.assertEqual(run.call_args.args[0], [
                str(lifecycle.PKEXEC), "--disable-internal-agent", "/usr/bin/python3",
                "-I", "-B", str(lifecycle.LINUX_HELPER), "start",
            ])
            run.reset_mock()
            self.assertFalse(lifecycle._linux_helper("update")[0])
            run.assert_not_called()
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=False), \
                patch.object(lifecycle.subprocess, "run") as run:
            self.assertFalse(lifecycle._linux_helper("stop")[0])
            run.assert_not_called()

    def test_worker_stop_keeps_approved_status_credentials_until_explicit_revoke(self):
        with patch.object(lifecycle.platform, "system", return_value="Linux"), \
             patch.object(lifecycle, "_set_worker_stopping") as stopping, \
             patch.object(lifecycle, "_linux_helper", return_value=(True, "service stopped")), \
             patch.object(lifecycle, "_remove_managed_ssh_keys", return_value=(True, "")), \
             patch.object(lifecycle, "_linux_credential_helper") as credential_helper:
            ok, message = lifecycle.stop_worker()

        self.assertTrue(ok, message)
        self.assertIn("Worker service stopped", message)
        self.assertIn("remain authorized for worker.status", message)
        self.assertIn("explicitly revoked in the Worker credential screen", message)
        self.assertNotIn("job", message.lower())
        stopping.assert_not_called()
        credential_helper.assert_not_called()

    def test_linux_start_uses_reviewed_plan_without_owner_home_markers(self):
        with tempfile.TemporaryDirectory() as temporary, \
                patch.dict(os.environ, {"HOME": temporary}), \
                patch.object(lifecycle.platform, "system", return_value="Linux"), \
                patch.object(lifecycle, "setup_worker_plan", return_value={
                    "state": "changes", "revision": "a" * 64,
                }), patch.object(lifecycle, "setup_worker", return_value=(True, "started")) as setup:
            self.assertEqual(lifecycle.start_worker(), (True, "started"))
        setup.assert_called_once_with("a" * 64)
        self.assertFalse((Path(temporary) / ".local").exists())

    def test_slow_start_never_stops_an_unconfirmed_service(self):
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
                patch.object(lifecycle, "_run_bounded_credential_helper", return_value=(0, "", "", None)), \
                patch.object(lifecycle, "_wait_worker_active", return_value=False), \
                patch.object(lifecycle, "worker_service_state", return_value="activating"), \
                patch.object(lifecycle, "_linux_helper") as helper:
            ok, message = lifecycle.setup_worker("a" * 64)
        self.assertFalse(ok)
        self.assertIn("activating", message)
        helper.assert_not_called()

    def test_setup_reconciles_lost_helper_reply_when_plan_and_service_are_ready(self):
        ready = {"state": "ready", "changes": [], "reason": "", "revision": "b" * 64}
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
                patch.object(lifecycle, "_run_bounded_credential_helper",
                             return_value=(None, "", "", "helper reply timed out")) as helper, \
                patch.object(lifecycle, "setup_worker_plan", return_value=ready) as plan, \
                patch.object(lifecycle, "worker_service_state", return_value="active"), \
                patch.object(lifecycle, "_wait_worker_active") as wait, \
                patch.object(lifecycle, "_linux_helper") as service_action:
            ok, message = lifecycle.setup_worker("a" * 64)

        self.assertTrue(ok, message)
        self.assertIn("after rechecking setup", message)
        helper.assert_called_once()
        plan.assert_called_once_with()
        wait.assert_not_called()
        service_action.assert_not_called()

    def test_setup_keeps_lost_reply_pending_when_service_state_is_unknown(self):
        ready = {"state": "ready", "changes": [], "reason": "", "revision": "b" * 64}
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
                patch.object(lifecycle, "_run_bounded_credential_helper",
                             return_value=(None, "", "", "helper reply timed out")) as helper, \
                patch.object(lifecycle, "setup_worker_plan", return_value=ready), \
                patch.object(lifecycle, "worker_service_state", return_value="unknown"), \
                patch.object(lifecycle, "_linux_helper") as service_action:
            ok, message = lifecycle.setup_worker("a" * 64)

        self.assertFalse(ok)
        self.assertIn("service state is unknown", message)
        helper.assert_called_once()
        service_action.assert_not_called()

    def test_setup_does_not_retry_mutation_when_lost_reply_leaves_changes(self):
        changes = {
            "state": "changes", "changes": [{"id": "service", "description": "pending",
                                                "privileged": True, "bytes": None}],
            "reason": "pending", "revision": "b" * 64,
        }
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
                patch.object(lifecycle, "_run_bounded_credential_helper",
                             return_value=(None, "", "", "helper reply timed out")) as helper, \
                patch.object(lifecycle, "setup_worker_plan", return_value=changes), \
                patch.object(lifecycle, "worker_service_state", return_value="activating"), \
                patch.object(lifecycle, "_linux_helper") as service_action:
            ok, message = lifecycle.setup_worker("a" * 64)

        self.assertFalse(ok)
        self.assertIn("status is changes", message)
        self.assertIn("service state is activating", message)
        helper.assert_called_once()
        service_action.assert_not_called()

    def test_setup_accepts_a_delayed_start_after_a_successful_helper_reply(self):
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
                patch.object(lifecycle, "_run_bounded_credential_helper",
                             return_value=(0, "setup complete", "", None)) as helper, \
                patch.object(lifecycle, "worker_is_running", side_effect=[False, False, True]), \
                patch.object(lifecycle.time, "monotonic", side_effect=[0, 0, 1, 2]), \
                patch.object(lifecycle.time, "sleep") as sleep, \
                patch.object(lifecycle, "_linux_helper") as service_action:
            ok, message = lifecycle.setup_worker("a" * 64)

        self.assertTrue(ok, message)
        helper.assert_called_once()
        self.assertEqual(sleep.call_count, 2)
        service_action.assert_not_called()

    def test_setup_rejects_invalid_approval_before_authorization(self):
        with patch.object(lifecycle, "_trusted_linux_helper") as helper:
            self.assertFalse(lifecycle.setup_worker("bad")[0])
        helper.assert_not_called()

    def test_setup_plan_validates_helper_output(self):
        plan = {"state": "changes", "reason": "", "revision": "a" * 64,
                "changes": [{"id": "worker-service", "description": "Start", "privileged": True, "bytes": None}]}
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
                patch.object(lifecycle.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, json.dumps(plan), "")
            self.assertEqual(lifecycle.setup_worker_plan(), plan)
            plan["state"] = "ready"
            run.return_value = subprocess.CompletedProcess([], 0, json.dumps(plan), "")
            self.assertEqual(lifecycle.setup_worker_plan()["state"], "blocked")

    def test_linux_worker_status_uses_fixed_systemd_unit(self):
        active = subprocess.CompletedProcess(
            ["systemctl"], 0, "active\n", "",
        )
        with patch.object(lifecycle.platform, "system", return_value="Linux"), \
                patch.object(lifecycle, "_worker_paths", side_effect=AssertionError("home marker read")), \
                patch.object(lifecycle.subprocess, "run", return_value=active) as run:
            self.assertTrue(lifecycle.worker_is_running())

        run.assert_called_once_with(
            ["/usr/bin/systemctl", "is-active", "compute-relay-worker.service"],
            capture_output=True, text=True, timeout=5, check=False,
        )

    def test_linux_activity_hook_does_not_create_owner_home_state(self):
        with tempfile.TemporaryDirectory() as temporary, \
                patch.dict(os.environ, {"HOME": temporary}), \
                patch.object(lifecycle.platform, "system", return_value="Linux"):
            self.assertEqual(lifecycle.set_worker_service_active(True), (True, ""))
            self.assertEqual(lifecycle.set_worker_service_active(False), (True, ""))

        self.assertFalse((Path(temporary) / ".local").exists())

    def test_systemd_readiness_uses_only_the_supplied_pathname_socket(self):
        notify_socket = MagicMock()
        notify_socket.__enter__.return_value = notify_socket
        notify_socket.sendto.return_value = len(b"READY=1")
        with patch.dict(os.environ, {"NOTIFY_SOCKET": "/run/systemd/notify"}), \
                patch.object(lifecycle.socket, "socket", return_value=notify_socket) as create_socket:
            self.assertEqual(lifecycle.notify_systemd_ready(), (True, ""))

        create_socket.assert_called_once_with(lifecycle.socket.AF_UNIX, lifecycle.socket.SOCK_DGRAM)
        notify_socket.sendto.assert_called_once_with(b"READY=1", "/run/systemd/notify")

    def test_systemd_readiness_uses_only_the_supplied_abstract_socket(self):
        notify_socket = MagicMock()
        notify_socket.__enter__.return_value = notify_socket
        notify_socket.sendto.return_value = len(b"READY=1")
        with patch.dict(os.environ, {"NOTIFY_SOCKET": "@/org/freedesktop/systemd1/notify"}), \
                patch.object(lifecycle.socket, "socket", return_value=notify_socket):
            self.assertEqual(lifecycle.notify_systemd_ready(), (True, ""))

        notify_socket.sendto.assert_called_once_with(
            b"READY=1", "\0/org/freedesktop/systemd1/notify",
        )

    def test_systemd_readiness_fails_closed_without_a_valid_socket(self):
        for value in (None, "", "relative/notify", "vsock:2:3", "@"):
            with self.subTest(value=value), patch.dict(os.environ, {}, clear=False), \
                    patch.object(lifecycle.socket, "socket") as create_socket:
                if value is None:
                    os.environ.pop("NOTIFY_SOCKET", None)
                else:
                    os.environ["NOTIFY_SOCKET"] = value
                ok, message = lifecycle.notify_systemd_ready()
                self.assertFalse(ok)
                self.assertIn("valid Worker readiness socket", message)
                create_socket.assert_not_called()

    def test_systemd_readiness_fails_closed_when_notification_send_fails(self):
        notify_socket = MagicMock()
        notify_socket.__enter__.return_value = notify_socket
        notify_socket.sendto.side_effect = OSError("socket unavailable")
        with patch.dict(os.environ, {"NOTIFY_SOCKET": "/run/systemd/notify"}), \
                patch.object(lifecycle.socket, "socket", return_value=notify_socket):
            ok, message = lifecycle.notify_systemd_ready()

        self.assertFalse(ok)
        self.assertIn("Could not notify systemd", message)

    def test_linux_credential_helper_uses_fixed_pkexec_command_and_json(self):
        response = {"ok": True, "credential_id": "c2dc2b9f-8ae6-4ffc-a648-1a273bdc0f88",
                    "host_id": "ea81bea7-7857-4c2a-8b4e-a619b1ae30cf",
                    "fingerprint": "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE",
                    "grants": ["worker.status"], "created": True}
        request = {"action": "credential-add", "public_key": "ssh-ed25519 AAAA"}
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
             patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
             patch.object(lifecycle, "_run_bounded_credential_helper", return_value=(
                 0, json.dumps(response), "", None,
             )) as run:
            ok, result = lifecycle._linux_credential_helper("credential-add", request)

        self.assertTrue(ok)
        self.assertEqual(result, response)
        run.assert_called_once_with(
            ["/usr/bin/pkexec", "/usr/bin/python3", str(lifecycle.LINUX_HELPER), "credential-add"],
            json.dumps(request, separators=(",", ":")) + "\n",
        )

    def test_linux_credential_helper_rejects_unfixed_actions_oversized_input_and_bad_json(self):
        with patch.object(lifecycle, "_trusted_linux_helper") as trusted, \
             patch.object(lifecycle, "_run_bounded_credential_helper") as run:
            self.assertFalse(lifecycle._linux_credential_helper("start")[0])
            self.assertFalse(lifecycle._linux_credential_helper(
                "credential-add", {"action": "credential-add", "public_key": "x" * (16 * 1024)},
            )[0])
            trusted.assert_not_called()
            run.assert_not_called()

        response = (0, "not-json", "", None)
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
             patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
             patch.object(lifecycle, "_run_bounded_credential_helper", return_value=response):
            ok, result = lifecycle._linux_credential_helper("identity-ensure")
        self.assertFalse(ok)
        self.assertIn("invalid JSON", result)

        extra_field = lifecycle.json.dumps({"ok": True, "identity_ready": True, "unexpected": 1})
        with patch.object(lifecycle, "_trusted_linux_helper", return_value=True), \
             patch.object(lifecycle, "_trusted_pkexec", return_value=True), \
             patch.object(lifecycle, "_run_bounded_credential_helper", return_value=(
                 0, extra_field, "", None,
             )):
            ok, result = lifecycle._linux_credential_helper("identity-ensure")
        self.assertFalse(ok)
        self.assertIn("invalid response", result)

    def test_bounded_credential_helper_caps_captured_output(self):
        result = lifecycle._run_bounded_credential_helper(
            [lifecycle.sys.executable, "-c", "import sys; print(sys.stdin.read())"], "small request\n",
        )
        self.assertEqual(result, (0, "small request\n\n", "", None))

        result = lifecycle._run_bounded_credential_helper(
            [lifecycle.sys.executable, "-c", "print('x' * 20000)"], None, timeout=5,
        )
        self.assertEqual(result[0], None)
        self.assertIn("output limit", result[3])

        result = lifecycle._run_bounded_credential_helper(
            [lifecycle.sys.executable, "-c", "import time; time.sleep(5)"], None, timeout=0.05,
        )
        self.assertEqual(result[0], None)
        self.assertIn("time limit", result[3])

    def test_selector_failure_does_not_spawn_privileged_helper(self):
        with patch.object(lifecycle.selectors, "DefaultSelector",
                          side_effect=OSError("selector unavailable")), \
             patch.object(lifecycle.subprocess, "Popen") as popen:
            result = lifecycle._run_bounded_credential_helper(
                [sys.executable, "-c", "pass"], None,
            )

        self.assertIsNone(result[0])
        self.assertIn("selector unavailable", result[3])
        popen.assert_not_called()

    def test_bounded_credential_helper_kills_inherited_process_group(self):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "child-finished"
            child_code = (
                "import pathlib,sys,time; time.sleep(.25); pathlib.Path(sys.argv[1]).touch()"
            )
            parent_code = (
                "import subprocess,sys; "
                f"subprocess.Popen([sys.executable, '-c', {child_code!r}, sys.argv[1]])"
            )
            result = lifecycle._run_bounded_credential_helper(
                [sys.executable, "-c", parent_code, str(marker)], None, timeout=0.05,
            )
            self.assertEqual(result[0], None)
            self.assertIn("time limit", result[3])
            time.sleep(0.35)
            self.assertFalse(marker.exists(), "privileged helper descendant outlived the request")

    def test_worker_credential_flow_rejects_group_writable_pkexec_binary(self):
        with tempfile.TemporaryDirectory() as temporary:
            executable = Path(temporary) / "pkexec"
            executable.write_text("test helper", encoding="utf-8")
            executable.chmod(0o775)
            with patch.object(lifecycle, "PKEXEC", executable):
                self.assertFalse(lifecycle._trusted_pkexec())

    def test_pkexec_requires_root_owned_setuid_executable(self):
        with patch.object(lifecycle, "PKEXEC") as executable:
            for mode, owner, trusted in ((0o4755, 0, True), (0o755, 0, False),
                                         (0o4777, 0, False), (0o4755, 1000, False)):
                with self.subTest(mode=oct(mode), owner=owner):
                    executable.lstat.return_value = Mock(st_mode=stat.S_IFREG | mode, st_uid=owner)
                    self.assertEqual(lifecycle._trusted_pkexec(), trusted)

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
            with patch.object(lifecycle.platform, "system", return_value="Darwin"):
                ok, message = lifecycle.set_worker_service_active(True)
                self.assertTrue(ok, message)
                state = json.loads((state_dir / "worker-active.json").read_text(encoding="utf-8"))
                self.assertEqual(state["pid"], os.getpid())
                self.assertTrue(lifecycle.worker_service_active())

                lifecycle._set_worker_stopping(True)
                self.assertTrue((state_dir / "worker-stopping").is_file())
                self.assertFalse(lifecycle.worker_service_active())

                lifecycle._set_worker_stopping(False)
                self.assertTrue(lifecycle.worker_service_active())
                ok, message = lifecycle.set_worker_service_active(False)
                self.assertTrue(ok, message)
                self.assertFalse((state_dir / "worker-active.json").exists())
                self.assertFalse(lifecycle.worker_service_active())

    def test_worker_lifecycle_uses_marker_files_without_importing_task_dispatcher(self):
        with tempfile.TemporaryDirectory() as temporary, \
                patch.dict(os.environ, {"HOME": temporary}), \
                patch.dict(sys.modules, {"compute_relay_worker": None}), \
                patch.object(lifecycle.platform, "system", return_value="Darwin"):
            ok, message = lifecycle.set_worker_service_active(True)
            self.assertTrue(ok, message)
            self.assertTrue(lifecycle.worker_service_active())
            lifecycle._set_worker_stopping(True)
            self.assertFalse(lifecycle.worker_service_active())


if __name__ == "__main__":
    unittest.main()
