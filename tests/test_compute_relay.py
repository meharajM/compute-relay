from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import compute_handoff
import compute_relay_worker as worker


LIMITS = {
    "min_available_mib": 0,
    "min_free_gib": 0.0,
    "max_load_per_cpu": 1000.0,
    "min_battery_percent": 0,
}


class ComputeRelayTests(unittest.TestCase):
    def test_default_config_includes_disk_reserve(self):
        self.assertEqual(compute_handoff.default_config()["limits"]["min_free_gib"], 2.0)

    def test_cli_symlink_resolves_bundled_worker_source(self):
        with tempfile.TemporaryDirectory() as directory:
            link = Path(directory) / "compute-handoff"
            link.symlink_to(Path(compute_handoff.__file__).resolve())
            result = subprocess.run([sys.executable, str(link), "--help"], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("remote workstation", result.stdout)

    def test_mcp_stdio_initialize_and_tool_list_smoke(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(json.dumps(compute_handoff.default_config()), encoding="utf-8")
            messages = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "method": "exit"},
            ]
            result = subprocess.run(
                [sys.executable, str(Path(compute_handoff.__file__).resolve()), "--config", str(config_path), "mcp"],
                input="".join(json.dumps(message) + "\n" for message in messages),
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        responses = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2026-07-28")
        self.assertIn("remote_project_setup", [tool["name"] for tool in responses[1]["result"]["tools"]])

    def test_load_config_rejects_negative_reserves(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            data = compute_handoff.default_config()
            data["limits"]["min_free_gib"] = -1
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit):
                compute_handoff.load_config(path)
            data["limits"]["min_free_gib"] = float("nan")
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit):
                compute_handoff.load_config(path)
            data["limits"]["min_free_gib"] = True
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit):
                compute_handoff.load_config(path)

    def test_resource_gate_checks_memory_disk_cpu_and_battery(self):
        status = {
            "memory_available_mib": 100,
            "disk_free_gib": 1.0,
            "cpu_count": 2,
            "load": [3.0, 2.0, 1.0],
            "battery": {"percent": 10, "state": "Discharging"},
        }
        reasons = worker.resource_reasons(status, {
            "min_available_mib": 500,
            "min_free_gib": 2.0,
            "max_load_per_cpu": 1.0,
            "min_battery_percent": 30,
        })
        self.assertEqual(len(reasons), 4)

    def test_output_capture_retains_only_tail(self):
        capture = worker.TailCapture()
        capture.drain(io.BytesIO(b"a" * (worker.MAX_OUTPUT_BYTES + 17)))
        self.assertEqual(capture.total_bytes, worker.MAX_OUTPUT_BYTES + 17)
        self.assertEqual(len(capture.data), worker.MAX_OUTPUT_BYTES)
        self.assertTrue(capture.truncated)
        self.assertEqual(capture.text(), "a" * worker.MAX_OUTPUT_BYTES)

    def test_command_output_is_bounded_and_timeout_stops_process(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}), patch.object(worker, "live_resource_reasons", return_value=[]):
            output = worker.run_process(
                [sys.executable, "-c", "import sys; sys.stdout.write('x' * 1500000)"],
                directory, 5, LIMITS, directory, uuid.uuid4().hex,
            )
            self.assertEqual(output["exit_code"], 0)
            self.assertTrue(output["output_truncated"])
            self.assertEqual(len(output["stdout"].encode()), worker.MAX_OUTPUT_BYTES)

            timed_out = worker.run_process(["sleep", "30"], directory, 1, LIMITS, directory, uuid.uuid4().hex)
            self.assertTrue(timed_out["timed_out"])
            self.assertEqual(timed_out["exit_code"], 124)

    def test_live_resource_guard_stops_active_command(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}), patch.object(worker, "RESOURCE_POLL_SECONDS", 0), patch.object(worker, "live_resource_reasons", return_value=["available RAM fell below the configured reserve"]):
            result = worker.run_process(["sleep", "30"], directory, 20, LIMITS, directory, uuid.uuid4().hex)
        self.assertTrue(result["resource_stopped"])
        self.assertEqual(result["exit_code"], 125)

    def test_disconnect_guard_stops_active_command(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}), patch.object(worker, "HEARTBEAT_SECONDS", 0), patch.object(worker, "send_heartbeat", return_value=False):
            result = worker.run_process(["sleep", "30"], directory, 20, LIMITS, directory, uuid.uuid4().hex)
        self.assertTrue(result["connection_lost"])
        self.assertEqual(result["exit_code"], 125)

    def test_compute_relay_jobs_do_not_overlap(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}):
            with worker.job_lock():
                with self.assertRaisesRegex(RuntimeError, "already running"):
                    with worker.job_lock():
                        pass

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux /proc process identity is required")
    def test_cancel_targets_only_recorded_job_group(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}):
            token = uuid.uuid4().hex
            process = subprocess.Popen(["sleep", "30"], start_new_session=True)
            worker.record_job(token, process.pid)
            result = worker.cancel_job(token)
            self.assertTrue(result["running_process_found"])
            self.assertIsNotNone(process.wait(timeout=4))
            worker.clear_job(token)

    def test_project_clone_reuse_and_dirty_checkout_protection(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}), patch.object(worker, "live_resource_reasons", return_value=[]):
            root = Path(directory)
            source = root / "source"
            workspace = root / "workspace"
            source.mkdir()
            subprocess.run(["git", "init", "--initial-branch=main", str(source)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(source), "config", "user.name", "Compute Relay Test"], check=True)
            subprocess.run(["git", "-C", str(source), "config", "user.email", "test@example.invalid"], check=True)
            (source / "README.md").write_text("clean\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(source), "add", "README.md"], check=True)
            subprocess.run(["git", "-C", str(source), "commit", "-m", "initial"], check=True, capture_output=True)
            commit = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

            with self.assertRaisesRegex(RuntimeError, "temporary clone was removed"):
                worker.clone_project(str(source), "main", "stale", str(workspace), LIMITS, uuid.uuid4().hex, expected_commit="0" * 40)
            self.assertFalse((workspace / "stale").exists())

            created = worker.clone_project(str(source), "main", "project", str(workspace), LIMITS, uuid.uuid4().hex, expected_commit=commit)
            self.assertTrue(created["cloned"])
            reused = worker.clone_project(str(source), "main", "project", str(workspace), LIMITS, uuid.uuid4().hex, expected_commit=commit)
            self.assertFalse(reused["cloned"])
            marker = Path(reused["path"]) / "local.txt"
            marker.write_text("keep me\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "local changes"):
                worker.clone_project(str(source), "main", "project", str(workspace), LIMITS, uuid.uuid4().hex)
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep me\n")

    def test_mcp_cancel_notification_suppresses_cancelled_tool_response(self):
        cancelled = threading.Event()
        original_request_worker = compute_handoff.request_worker

        def fake_request_worker(config, payload, progress_callback=None, cancel_event=None):
            if payload["op"] == "cancel":
                cancelled.set()
                return {"ok": True}
            cancelled.wait(timeout=2)
            return {"ok": True, "exit_code": 0, "stdout": "done"}

        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "remote_exec", "arguments": {"command": "sleep 30"}}},
            {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 2}},
            {"jsonrpc": "2.0", "method": "exit"},
        ]
        source = io.StringIO("".join(json.dumps(message) + "\n" for message in messages))
        output = io.StringIO()
        config = {"remote_workdir": "~/compute-handoff-work", "limits": LIMITS}
        with patch.object(compute_handoff, "request_worker", side_effect=fake_request_worker), patch("sys.stdin", source), patch("sys.stdout", output), redirect_stderr(io.StringIO()):
            compute_handoff.mcp_server(config)
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2026-07-28")
        listed = next(response for response in responses if response.get("id") == 3)
        self.assertIn("remote_project_setup", [tool["name"] for tool in listed["result"]["tools"]])
        self.assertFalse(any(response.get("id") == 2 for response in responses))
        self.assertTrue(cancelled.is_set())
        self.assertIs(compute_handoff.request_worker, original_request_worker)

    def test_ssh_transport_parses_live_progress_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            fake_ssh = Path(directory) / "ssh"
            fake_ssh.write_text(
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "json.load(sys.stdin)\n"
                "sys.stderr.write('__COMPUTE_RELAY_EVENT__' + json.dumps({'type':'output','stream':'stdout','bytes':7,'text':'working'}) + '\\n')\n"
                "sys.stderr.flush()\n"
                "print(json.dumps({'ok': True, 'status': {'hostname':'test'}}))\n",
                encoding="utf-8",
            )
            fake_ssh.chmod(0o755)
            events = []
            env = {"PATH": str(Path(directory)) + os.pathsep + os.environ.get("PATH", "")}
            with patch.dict(os.environ, env):
                result = compute_handoff.request_worker(
                    {"ssh_host": "unused", "remote_workdir": "~/workspace"},
                    {"op": "status"},
                    progress_callback=events.append,
                )
        self.assertTrue(result["ok"])
        self.assertEqual(events, [{"type": "output", "stream": "stdout", "bytes": 7, "text": "working"}])

    def test_mcp_forwards_progress_only_for_a_requested_token(self):
        progress_sent = threading.Event()
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                "name": "remote_exec",
                "arguments": {"command": "long-command"},
                "_meta": {"progressToken": "job-2"},
            }},
            {"jsonrpc": "2.0", "method": "exit"},
        ]

        class DelayedInput:
            def __iter__(self):
                yield from (json.dumps(message) + "\n" for message in messages[:3])
                progress_sent.wait(timeout=2)
                yield json.dumps(messages[3]) + "\n"

        def fake_request_worker(config, payload, progress_callback=None, cancel_event=None):
            if progress_callback:
                progress_callback({"type": "output", "stream": "stdout", "bytes": 9, "text": "working"})
            progress_sent.set()
            return {"ok": True, "exit_code": 0, "stdout": "done"}

        output = io.StringIO()
        config = {"remote_workdir": "~/compute-handoff-work", "limits": LIMITS}
        with patch.object(compute_handoff, "request_worker", side_effect=fake_request_worker), patch("sys.stdin", DelayedInput()), patch("sys.stdout", output), redirect_stderr(io.StringIO()):
            compute_handoff.mcp_server(config)
        notifications = [json.loads(line) for line in output.getvalue().splitlines()]
        progress = next(message for message in notifications if message.get("method") == "notifications/progress")
        self.assertEqual(progress["params"]["progressToken"], "job-2")
        self.assertIn("working", progress["params"]["message"])


if __name__ == "__main__":
    unittest.main()
