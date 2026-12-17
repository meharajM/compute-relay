from __future__ import annotations

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import compute_handoff
from app import pairing


STATUS = {
    "platform": "Linux", "cpu_count": 8, "load": [0.1, 0.2, 0.3],
    "memory_total_mib": 16384, "memory_available_mib": 8192, "swap_free_mib": 0,
    "disk_free_gib": 20.5, "battery": None, "sampled_at": "2026-12-04T00:00:00Z",
}


class HostStatusTransportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.home = Path(self.temporary.name)
        self.environment = patch.dict(os.environ, {"HOME": str(self.home)})
        self.environment.start()
        self.ssh_dir = pairing.ssh_directory()
        self.identity = self.ssh_dir / pairing.HOST_IDENTITY_NAME
        subprocess.run([
            pairing.SSH_KEYGEN, "-q", "-t", "ed25519", "-N", "", "-f", str(self.identity),
        ], check=True, capture_output=True, text=True)
        self.identity.chmod(0o600)
        public = Path(str(self.identity) + ".pub").read_text(encoding="utf-8").split()
        self.host = "192.0.2.8"
        self.port = 2222
        self.known_hosts = self.ssh_dir / "known-host-test"
        self.known_hosts.write_text(f"[{self.host}]:{self.port} {public[0]} {public[1]}\n", encoding="utf-8")
        self.known_hosts.chmod(0o600)
        self.config = {
            "ssh_host": self.host, "ssh_port": self.port,
            "identity_file": str(self.identity), "known_hosts_file": str(self.known_hosts),
            "worker_host_fingerprint": pairing._fingerprint(" ".join(public[:2])),
            "managed_pairing": True, "pairing_protocol": 1,
        }
        self.fake_ssh = self.home / "fake-ssh"
        self.args_file = self.home / "ssh-args.json"
        self.fake_ssh.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys, time\n"
            "open(os.environ['TEST_SSH_ARGS_PATH'], 'w').write(json.dumps(sys.argv[1:]))\n"
            "request = json.loads(sys.stdin.readline())\n"
            "assert sys.stdin.read() == ''\n"
            "mode = os.environ.get('TEST_SSH_MODE', 'success')\n"
            "if mode == 'connection-timeout':\n"
            " sys.stderr.write('ssh: connect to host 192.0.2.8 port 2222: Operation timed out'); sys.exit(255)\n"
            "if mode == 'sleep': time.sleep(3)\n"
            "if mode == 'oversized': sys.stdout.write('x' * 17000); sys.stdout.flush(); sys.exit(0)\n"
            "version = True if mode == 'bool-version' else 1\n"
            "request_id = 'wrong-id' if mode == 'wrong-id' else request['request_id']\n"
            "if mode == 'unauthorized':\n"
            " response = {'protocol_version': 1, 'request_id': request_id, 'ok': False, 'error': {'code': 'unauthorized', 'message': 'revoked', 'retryable': False}}\n"
            "else:\n"
            " status = dict(" + repr(STATUS) + ")\n"
            " if mode == 'bad-status': status['hostname'] = '/private/path'\n"
            " if mode == 'huge-load': status['load'] = [10 ** 100, 0, 0]\n"
            " response = {'protocol_version': version, 'request_id': request_id, 'ok': True, 'result': {'status': status}}\n"
            "sys.stdout.write(json.dumps(response, separators=(',', ':')) + '\\n'); sys.stdout.flush()\n",
            encoding="utf-8",
        )
        self.fake_ssh.chmod(0o755)
        self.ssh_patch = patch.object(pairing, "SSH_CLIENT", str(self.fake_ssh))
        self.ssh_patch.start()
        self.args_env = patch.dict(os.environ, {"TEST_SSH_ARGS_PATH": str(self.args_file)})
        self.args_env.start()

    def tearDown(self):
        self.args_env.stop()
        self.ssh_patch.stop()
        self.environment.stop()
        self.temporary.cleanup()

    def run_ssh(self, mode="success"):
        with patch.dict(os.environ, {"TEST_SSH_MODE": mode}):
            return compute_handoff.request_worker(self.config, {"op": "status"})

    def test_ssh_argv_uses_pinned_relay_identity_and_has_no_remote_command(self):
        result = self.run_ssh()
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["status"], STATUS)
        argv = json.loads(self.args_file.read_text(encoding="utf-8"))
        self.assertEqual(argv[:5], ["-F", "/dev/null", "-T", "-p", str(self.port)])
        self.assertIn("StrictHostKeyChecking=yes", argv)
        self.assertIn(f"UserKnownHostsFile={self.known_hosts}", argv)
        self.assertIn("GlobalKnownHostsFile=/dev/null", argv)
        self.assertIn("IdentityFile=none", argv)
        self.assertIn("IdentityAgent=none", argv)
        self.assertIn("IdentitiesOnly=yes", argv)
        self.assertIn("PasswordAuthentication=no", argv)
        self.assertIn("KbdInteractiveAuthentication=no", argv)
        self.assertEqual(argv[-1], f"compute-relay@{self.host}")
        self.assertNotIn("true", argv)
        self.assertNotIn("bash", argv)
        self.assertNotIn("python", argv)

    def test_status_cli_loads_minimal_paired_config_through_fake_ssh(self):
        config_path = self.home / "config.json"
        config_path.write_text(json.dumps(self.config), encoding="utf-8")
        for task_only_key in ("remote_workdir", "limits", "recipes"):
            self.assertNotIn(task_only_key, self.config)
        output = io.StringIO()
        with patch.object(compute_handoff.sys, "argv", [
                "compute-handoff", "--config", str(config_path), "status",
        ]), redirect_stdout(output):
            self.assertEqual(compute_handoff.main(), 0)
        self.assertIn(f"Worker: {self.host} (Linux)", output.getvalue())

    def test_internal_task_lookup_stops_if_saved_worker_target_changes(self):
        from app import host_session

        config_path = self.home / "config.json"
        config = {
            **self.config, "selected_role": "host", "role_running": True,
        }
        config_path.write_text(json.dumps(config), encoding="utf-8")
        fd = host_session.acquire(config_path)
        try:
            with patch.object(compute_handoff, "host_target_ready", return_value=False):
                result = compute_handoff._exchange_worker_frame(
                    {**config, "_config_path": str(config_path)},
                    {
                        "operation": "task.lookup", "request_id": "lookup-request",
                        "payload": {"submission_id": "original-submission"},
                    },
                    None, False,
                )
        finally:
            host_session.release(fd)

        self.assertEqual(result["code"], "worker_changed")

    def test_unpaired_and_unsupported_operations_never_start_ssh(self):
        with patch.object(compute_handoff.subprocess, "Popen") as popen:
            unpaired = compute_handoff.request_worker({**self.config, "managed_pairing": False}, {"op": "status"})
            unsupported = compute_handoff.request_worker(self.config, {"op": "exec", "command": "id"})
        self.assertEqual(unpaired["code"], "unpaired")
        self.assertEqual(unsupported["code"], "capability_unavailable")
        popen.assert_not_called()

    def test_ssh_connection_timeout_reports_network_recovery(self):
        result = self.run_ssh("connection-timeout")
        self.assertEqual(result["code"], "transport_error")
        self.assertIn("192.0.2.8:2222", result["error"])
        self.assertIn("firewall", result["error"])

    def test_selector_failure_does_not_spawn_ssh(self):
        with patch.object(pairing, "_fingerprint", return_value=self.config["worker_host_fingerprint"]), \
             patch.object(compute_handoff.selectors, "DefaultSelector",
                          side_effect=OSError("selector unavailable")), \
             patch.object(compute_handoff.subprocess, "Popen") as popen:
            result = compute_handoff.request_worker(self.config, {"op": "status"})

        self.assertEqual(result["code"], "transport_error")
        self.assertIn("selector unavailable", result["error"])
        popen.assert_not_called()

    def test_revoked_key_response_is_not_treated_as_authenticated(self):
        result = self.run_ssh("unauthorized")
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "unauthorized")
        self.assertNotIn("transport_authenticated", result)

    def test_response_version_correlation_and_status_schema_are_strict(self):
        for mode in ("bool-version", "wrong-id", "bad-status", "huge-load"):
            with self.subTest(mode=mode):
                result = self.run_ssh(mode)
                self.assertEqual(result["code"], "invalid_response")

    def test_response_size_and_timeout_are_bounded(self):
        self.assertEqual(self.run_ssh("oversized")["code"], "response_too_large")
        with patch.object(compute_handoff, "WORKER_STATUS_TIMEOUT_SECONDS", 0.1):
            self.assertEqual(self.run_ssh("sleep")["code"], "timeout")

    def test_status_summary_does_not_report_process_command_lines(self):
        status = compute_handoff._validated_worker_status(STATUS)
        status["hostname"] = "192.0.2.8"
        rendered = compute_handoff.format_status(status)
        self.assertIn("Worker: 192.0.2.8 (Linux)", rendered)
        self.assertIn("Process details: unavailable", rendered)
        self.assertNotIn("Largest processes", rendered)

    def test_branch_fetch_is_unavailable_without_starting_git_or_ssh(self):
        with patch.object(compute_handoff.subprocess, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "no SSH or Git command was run"):
                compute_handoff.fetch_local_agent_branch(self.config, "/tmp/project", {"branch": "main"})
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
