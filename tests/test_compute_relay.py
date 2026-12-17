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
from contextlib import redirect_stderr, redirect_stdout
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
    def test_managed_mcp_host_role_follows_saved_start_and_stop_state(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            self.assertFalse(compute_handoff.host_role_ready(config_path))
            config_path.write_text(json.dumps({"target": "dev@192.0.2.8"}), encoding="utf-8")
            self.assertTrue(compute_handoff.host_role_ready(config_path))
            config_path.write_text(json.dumps({"managed_pairing": True, "selected_role": "host", "role_running": True}), encoding="utf-8")
            self.assertFalse(compute_handoff.host_role_ready(config_path))
            from app import host_session
            session = host_session.acquire(config_path)
            try:
                self.assertTrue(compute_handoff.host_role_ready(config_path))
            finally:
                host_session.release(session)
            self.assertFalse(compute_handoff.host_role_ready(config_path))
            config_path.write_text(json.dumps({"managed_pairing": True, "selected_role": "host", "role_running": False}), encoding="utf-8")
            self.assertFalse(compute_handoff.host_role_ready(config_path))
            config_path.write_text(json.dumps({"managed_pairing": True, "selected_role": "worker", "role_running": True}), encoding="utf-8")
            self.assertFalse(compute_handoff.host_role_ready(config_path))

    def test_browser_mcp_is_unavailable_without_ssh(self):
        config = compute_handoff.default_config()
        config["identity_file"] = "/tmp/test-key"
        with patch.object(compute_handoff.subprocess, "call") as call, redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(compute_handoff.cmd_browser_mcp(config), 1)
        call.assert_not_called()
        self.assertIn("capability_unavailable", stderr.getvalue())

    def test_desktop_mcp_is_locally_unavailable(self):
        config = compute_handoff.default_config()
        with patch.object(compute_handoff, "request_worker") as request:
            result = compute_handoff.mcp_tool_call("remote_desktop", {"op": "screenshot"}, config, job_token="b" * 32)
        self.assertTrue(result["isError"])
        self.assertIn("capability_unavailable", result["content"][0]["text"])
        request.assert_not_called()

    def test_default_config_is_minimal_for_status_pairing(self):
        config = compute_handoff.default_config()
        self.assertEqual(config, {"ssh_host": "dell", "ssh_port": 22})
        example = Path(compute_handoff.__file__).with_name("config.example.json")
        self.assertEqual(json.loads(example.read_text(encoding="utf-8")), config)

    def test_init_writes_only_status_config_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            with patch.object(sys, "argv", ["compute-handoff", "--config", str(path), "init"]), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(compute_handoff.main(), 0)
            saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved, {"ssh_host": "dell", "ssh_port": 22})

    def test_status_config_rejects_owner_user_component_before_transport(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"managed_pairing": True, "ssh_host": "owner@worker.example"}), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "without a user name"):
                compute_handoff.load_config(path)
            path.write_text(json.dumps({"managed_pairing": True, "ssh_host": "worker.example."}), encoding="utf-8")
            self.assertEqual(compute_handoff.load_config(path)["ssh_host"], "worker.example")

    def test_cli_symlink_resolves_bundled_worker_source(self):
        with tempfile.TemporaryDirectory() as directory:
            link = Path(directory) / "compute-handoff"
            link.symlink_to(Path(compute_handoff.__file__).resolve())
            result = subprocess.run([sys.executable, str(link), "--help"], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("aggregate status", result.stdout)

    def test_mcp_stdio_initialize_and_tool_list_smoke(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(json.dumps({"ssh_host": "worker", "ssh_port": 2222}), encoding="utf-8")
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
        self.assertEqual([tool["name"] for tool in responses[1]["result"]["tools"]], ["remote_status"])

    def test_mcp_initializes_and_lists_tools_without_valid_pairing_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"ssh_host": "owner@worker.example"}), encoding="utf-8")
            messages = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "method": "exit"},
            ]
            output = io.StringIO()
            with patch.object(sys, "argv", ["compute-handoff", "--config", str(path), "mcp"]), \
                    patch("sys.stdin", io.StringIO("".join(json.dumps(item) + "\n" for item in messages))), \
                    patch("sys.stdout", output), patch.object(compute_handoff, "request_worker") as request, \
                    redirect_stderr(io.StringIO()):
                self.assertEqual(compute_handoff.main(), 0)
            responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(responses[0]["id"], 1)
        self.assertEqual(responses[1]["id"], 2)
        self.assertEqual([tool["name"] for tool in responses[1]["result"]["tools"]], ["remote_status"])
        request.assert_not_called()

    def test_mcp_reads_current_pairing_for_each_status_call(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            from app import host_session
            self.addCleanup(host_session.release, host_session.acquire(path))
            response_written = threading.Event()
            paired = {
                "ssh_host": "worker.example", "ssh_port": 22,
                "managed_pairing": True, "pairing_protocol": 1,
                "selected_role": "host", "role_running": True,
            }

            replacement = {**paired, "ssh_host": "offline.example"}

            class PairingInput:
                def __iter__(self):
                    yield json.dumps({
                        "jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2026-07-28"},
                    }) + "\n"
                    for request_id, config in ((2, paired), (3, replacement)):
                        path.write_text(json.dumps(config), encoding="utf-8")
                        response_written.clear()
                        yield json.dumps({
                            "jsonrpc": "2.0", "id": request_id, "method": "tools/call",
                            "params": {"name": "remote_status", "arguments": {}},
                        }) + "\n"
                        if not response_written.wait(2):
                            raise AssertionError("MCP status response was not written")
                    yield json.dumps({"jsonrpc": "2.0", "method": "exit"}) + "\n"

            status = {
                "platform": "Linux", "cpu_count": 2, "load": [0.1, 0.2, 0.3],
                "memory_total_mib": 1024, "memory_available_mib": 512,
                "swap_free_mib": 0, "disk_free_gib": 10.0, "battery": None,
                "sampled_at": "2026-12-04T00:00:00Z",
            }
            class ResponseBuffer(io.StringIO):
                def write(self, value):
                    written = super().write(value)
                    if json.loads(value).get("id") in (2, 3):
                        response_written.set()
                    return written

            output = ResponseBuffer()
            with patch.object(sys, "argv", ["compute-handoff", "--config", str(path), "mcp"]), \
                    patch("sys.stdin", PairingInput()), patch("sys.stdout", output), \
                    patch.object(compute_handoff, "request_worker", side_effect=[
                        {"ok": True, "status": status}, {"ok": False, "error": "Connection timed out"},
                    ]) as request, \
                    redirect_stderr(io.StringIO()):
                self.assertEqual(compute_handoff.main(), 0)
            _, first, second = [json.loads(line)["result"] for line in output.getvalue().splitlines()]
        self.assertFalse(first["isError"])
        self.assertIn("Worker: worker.example", first["content"][0]["text"])
        self.assertIn("Sampled at: 2026-12-04T00:00:00Z", first["content"][0]["text"])
        self.assertTrue(second["isError"])
        self.assertEqual(second["content"][0]["text"], "Connection timed out")
        self.assertEqual([call.args for call in request.call_args_list],
                         [({**paired, "_config_path": str(path)}, {"op": "status"}),
                          ({**replacement, "_config_path": str(path)}, {"op": "status"})])

    def test_status_cli_loads_minimal_pairing_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"ssh_host": "worker", "ssh_port": 2222}), encoding="utf-8")
            status = {
                "platform": "Linux", "cpu_count": 2, "load": [0.1, 0.2, 0.3],
                "memory_total_mib": 1024, "memory_available_mib": 512,
                "swap_free_mib": 0, "disk_free_gib": 10.0,
                "battery": None, "sampled_at": "2026-12-04T00:00:00Z",
            }
            with patch.object(sys, "argv", ["compute-handoff", "--config", str(path), "status"]), \
                    patch.object(compute_handoff, "request_worker", return_value={"ok": True, "status": status}) as request, \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(compute_handoff.main(), 0)
            self.assertEqual(request.call_args.args[0], {"ssh_host": "worker", "ssh_port": 2222})

    def test_unsupported_cli_command_fails_before_config_load(self):
        with patch.object(sys, "argv", ["compute-handoff", "--config", "/missing/config.json", "exec", "id"]), \
                patch.object(compute_handoff, "load_config") as load, \
                redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(compute_handoff.main(), 2)
        load.assert_not_called()
        self.assertIn("capability_unavailable", stderr.getvalue())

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

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux /proc process identity is required")
    def test_stop_cancels_relay_jobs_without_signaling_unrelated_processes(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}):
            token = uuid.uuid4().hex
            relay_process = subprocess.Popen(["sleep", "30"], start_new_session=True)
            unrelated_process = subprocess.Popen(["sleep", "30"], start_new_session=True)
            try:
                worker.record_job(token, relay_process.pid)
                result = worker.cancel_all_jobs()
                self.assertEqual(result, {"stopped": 1, "errors": []})
                self.assertIsNotNone(relay_process.wait(timeout=4))
                self.assertIsNone(unrelated_process.poll())
            finally:
                worker.clear_job(token)
                if relay_process.poll() is None:
                    relay_process.kill()
                    relay_process.wait()
                unrelated_process.terminate()
                unrelated_process.wait(timeout=4)

    def test_run_process_refuses_new_jobs_while_worker_is_stopping(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ, {"HOME": directory}), \
                patch.object(worker, "worker_stopping", return_value=True), \
                patch.object(worker.subprocess, "Popen") as popen:
            result = worker.run_process(["true"], directory, 10, LIMITS, directory, uuid.uuid4().hex)
        self.assertTrue(result["cancelled"])
        popen.assert_not_called()

    def test_remote_requests_are_rejected_when_worker_service_is_not_active(self):
        request = {"workspace": "/tmp", "op": "status"}
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(json.dumps(request))), \
                patch.object(worker, "worker_service_active", return_value=False), \
                redirect_stdout(output):
            worker.main()
        result = json.loads(output.getvalue())
        self.assertFalse(result["ok"])
        self.assertIn("Worker service is stopped", result["error"])
        self.assertNotIn("SSH reached this computer", result["error"])

    def test_a2a_card_reports_loopback_endpoint_by_default(self):
        with patch.object(worker, "memory_info", return_value={"MemTotal": 1024 * 1024}), \
                patch.object(worker, "gpu_status", return_value={"devices": []}):
            card = worker.a2a_card({})
        self.assertEqual(card["supportedInterfaces"][0]["url"], "http://127.0.0.1:8767/")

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

    def test_remote_worktree_is_isolated_and_never_copies_dirty_source(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}), patch.object(worker, "live_resource_reasons", return_value=[]):
            root = Path(directory)
            workspace = root / "workspace"
            source = workspace / "project"
            source.mkdir(parents=True)
            subprocess.run(["git", "init", "--initial-branch=main", str(source)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(source), "config", "user.name", "Compute Relay Test"], check=True)
            subprocess.run(["git", "-C", str(source), "config", "user.email", "test@example.invalid"], check=True)
            (source / "tracked.txt").write_text("committed\\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(source), "add", "tracked.txt"], check=True)
            subprocess.run(["git", "-C", str(source), "commit", "-m", "initial"], check=True, capture_output=True)
            commit = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            (source / "tracked.txt").write_text("unsaved user change\\n", encoding="utf-8")
            (source / "new.txt").write_text("unsaved file\\n", encoding="utf-8")
            request = {"project_path": "project", "task_name": "review", "base_commit": commit, "limits": LIMITS}
            result = worker.create_worktree(request, str(workspace), worker.sample(str(workspace)))
            self.assertTrue(result["ok"], result)
            info = result["worktree"]
            worktree = Path(info["path"])
            self.assertEqual(info["base_commit"], commit)
            self.assertTrue(info["source_dirty"])
            self.assertFalse(info["source_changes_copied"])
            self.assertEqual((worktree / "tracked.txt").read_text(encoding="utf-8"), "committed\\n")
            self.assertFalse((worktree / "new.txt").exists())
            (worktree / "tracked.txt").write_text("agent change\\n", encoding="utf-8")
            self.assertEqual((source / "tracked.txt").read_text(encoding="utf-8"), "unsaved user change\\n")
            another = worker.create_worktree(request, str(workspace), worker.sample(str(workspace)))
            self.assertNotEqual(another["worktree"]["path"], info["path"])
            branched = worker.create_worktree_locked({**request, "task_name": "coding"}, str(workspace), worker.sample(str(workspace)), branch=True)
            self.assertTrue(branched["ok"], branched)
            branch_name = subprocess.run(["git", "-C", branched["worktree"]["path"], "branch", "--show-current"], check=True, capture_output=True, text=True).stdout.strip()
            self.assertEqual(branch_name, branched["worktree"]["branch"])
            with self.assertRaisesRegex(ValueError, "task_name"):
                worker.create_worktree({**request, "task_name": "../escape"}, str(workspace), worker.sample(str(workspace)))
            with self.assertRaisesRegex(ValueError, "full Git commit"):
                worker.create_worktree({**request, "base_commit": "HEAD"}, str(workspace), worker.sample(str(workspace)))
            with self.assertRaisesRegex(ValueError, "inside the configured remote workspace"):
                worker.create_worktree({**request, "project_path": str(root)}, str(workspace), worker.sample(str(workspace)))

    def test_worktree_mcp_call_is_unavailable_without_remote_request(self):
        config = compute_handoff.default_config()
        with patch.object(compute_handoff, "request_worker") as request:
            result = compute_handoff.mcp_tool_call("remote_worktree_create", {
                "project_path": "project", "task_name": "fix", "base_commit": "a" * 40,
            }, config, job_token="b" * 32)
        self.assertTrue(result["isError"])
        self.assertIn("capability_unavailable", result["content"][0]["text"])
        request.assert_not_called()

    def test_mcp_disabled_task_returns_capability_unavailable_without_transport(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "remote_exec", "arguments": {"command": "sleep 30"}}},
            {"jsonrpc": "2.0", "method": "exit"},
        ]
        source = io.StringIO("".join(json.dumps(message) + "\n" for message in messages))
        output = io.StringIO()
        config = {"remote_workdir": "~/compute-handoff-work", "limits": LIMITS}
        with patch.object(compute_handoff, "host_role_ready", return_value=False), \
                patch.object(compute_handoff, "request_worker") as request, patch("sys.stdin", source), patch("sys.stdout", output), redirect_stderr(io.StringIO()):
            compute_handoff.mcp_server(config)
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2026-07-28")
        result = next(response["result"] for response in responses if response.get("id") == 2)
        self.assertTrue(result["isError"])
        self.assertIn("capability_unavailable", result["content"][0]["text"])
        request.assert_not_called()

    def test_stopped_host_explains_status_gate_and_does_not_start_transport(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(json.dumps({
                "managed_pairing": True, "selected_role": "host", "role_running": False,
            }), encoding="utf-8")
            messages = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "remote_status", "arguments": {}}},
                {"jsonrpc": "2.0", "method": "exit"},
            ]
            output = io.StringIO()
            with patch.object(compute_handoff, "request_worker") as request, \
                    patch("sys.stdin", io.StringIO("".join(json.dumps(item) + "\n" for item in messages))), \
                    patch("sys.stdout", output), redirect_stderr(io.StringIO()):
                compute_handoff.mcp_server(compute_handoff.default_config(), config_path)
            result = next(item["result"] for item in map(json.loads, output.getvalue().splitlines())
                          if item.get("id") == 2)
        self.assertTrue(result["isError"])
        self.assertIn("MCP Worker status requires Host mode", result["content"][0]["text"])
        request.assert_not_called()

    def test_unpaired_status_does_not_start_ssh(self):
        with patch.object(compute_handoff.subprocess, "Popen") as start_ssh:
            result = compute_handoff.request_worker(
                {"ssh_host": "unused", "remote_workdir": "~/workspace"},
                {"op": "status"},
            )
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "unpaired")
        start_ssh.assert_not_called()

    def test_mcp_status_ignores_stale_owner_target_when_unpaired(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            from app import host_session
            self.addCleanup(host_session.release, host_session.acquire(config_path))
            config_path.write_text(json.dumps({
                "ssh_host": "owner@worker.example", "selected_role": "host", "role_running": True,
            }), encoding="utf-8")
            call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "remote_status", "arguments": {}}}
            output = io.StringIO()
            response_written = threading.Event()

            def messages():
                yield json.dumps(call) + "\n"
                self.assertTrue(response_written.wait(2))

            with patch.object(compute_handoff.subprocess, "Popen") as start_ssh, \
                    patch("sys.stdin", messages()), patch("sys.stdout", output), \
                    patch.object(output, "flush", side_effect=response_written.set):
                compute_handoff.mcp_server(compute_handoff.default_config(), config_path)
        result = json.loads(output.getvalue())["result"]
        self.assertTrue(result["isError"])
        self.assertIn("No Relay-managed Worker pairing is active", result["content"][0]["text"])
        start_ssh.assert_not_called()

    def test_mcp_disabled_task_does_not_forward_progress(self):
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
        output = io.StringIO()
        config = {"remote_workdir": "~/compute-handoff-work", "limits": LIMITS}
        with patch.object(compute_handoff, "request_worker") as request, patch("sys.stdin", io.StringIO("".join(json.dumps(message) + "\n" for message in messages))), patch("sys.stdout", output), redirect_stderr(io.StringIO()):
            compute_handoff.mcp_server(config)
        notifications = [json.loads(line) for line in output.getvalue().splitlines()]
        result = next(message["result"] for message in notifications if message.get("id") == 2)
        self.assertTrue(result["isError"])
        self.assertIn("capability_unavailable", result["content"][0]["text"])
        self.assertFalse(any(message.get("method") == "notifications/progress" for message in notifications))
        request.assert_not_called()

    def test_local_agent_parses_fenced_json_and_guards_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "src").mkdir()
            self.assertEqual(worker.agent_path(root, "src").name, "src")
            with self.assertRaises(ValueError):
                worker.agent_path(root, "../outside")
            with self.assertRaises(ValueError):
                worker.agent_path(root, "/etc/passwd")
        action = worker.parse_agent_action('```json\n{"action":"final","summary":"ok"}\n```')
        self.assertEqual(action, {"action": "final", "summary": "ok"})
        with self.assertRaises(ValueError):
            worker.parse_agent_action("not json")

    def test_local_agent_blocks_destructive_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with patch.object(worker, "run_process") as run:
                detail = worker.execute_agent_action(
                    {"action": "run", "argv": ["git", "push"]},
                    root, LIMITS, "a" * 32, worker.time.monotonic() + 60, lambda: False,
                )
        self.assertIn("Refused", detail)
        run.assert_not_called()

    def test_gpu_status_parses_sysfs_devices_and_ollama_occupancy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "drm"
            amd = root / "card0" / "device"
            intel = root / "card1" / "device"
            connector = root / "card1-eDP-1" / "device"
            for path in (amd, intel, connector):
                path.mkdir(parents=True)
            (amd / "uevent").write_text(
                "DRIVER=amdgpu\nPCI_ID=1002:6660\nPCI_SLOT_NAME=0000:01:00.0\n", encoding="utf-8")
            (amd / "mem_info_vram_total").write_text("2147483648\n", encoding="utf-8")
            (amd / "mem_info_vram_used").write_text("2097152\n", encoding="utf-8")
            (intel / "uevent").write_text(
                "DRIVER=i915\nPCI_ID=8086:5916\nPCI_SLOT_NAME=0000:00:02.0\n", encoding="utf-8")
            (connector / "uevent").write_text("PCI_ID=8086:5916\n", encoding="utf-8")
            pci_output = (
                '00:02.0 "VGA compatible controller [0300]" "Intel Corporation [8086]" "HD Graphics 620 [5916]" -r02\n'
                '01:00.0 "Display controller [0380]" "Advanced Micro Devices, Inc. [AMD/ATI] [1002]" '
                '"Sun XT [Radeon HD 8670A/8670M/8690M / R5 M330 / M430 / Radeon 520 Mobile] [6660]" -r83\n'
            )
            ollama = {"reachable": True, "models": [
                {"name": "qwen2.5-coder:3b", "size_mib": 2069, "vram_mib": 0},
            ]}
            result = worker.build_gpu_status(str(root), pci_output, ollama)
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["devices"]), 2)
        amd_device, intel_device = result["devices"]
        self.assertEqual(amd_device["vendor"], "amd")
        self.assertEqual(amd_device["type"], "discrete")
        self.assertFalse(amd_device["unified"])
        self.assertTrue(amd_device["name"].startswith("AMD "))
        self.assertEqual(amd_device["memory_total_mib"], 2048)
        self.assertEqual(amd_device["memory_used_mib"], 2)
        self.assertIsNone(amd_device["utilization_percent"])
        self.assertEqual(intel_device["vendor"], "intel")
        self.assertEqual(intel_device["type"], "integrated")
        self.assertTrue(intel_device["unified"])
        self.assertIsNone(intel_device["memory_total_mib"])
        self.assertEqual(result["ollama"], ollama)
        self.assertTrue(any("unified" in note for note in result["notes"]))

    def test_parse_lspci_strips_ids_and_gpu_name_falls_back(self):
        names = worker.parse_lspci(
            '01:00.0 "Display controller [0380]" "Advanced Micro Devices, Inc. [AMD/ATI] [1002]" '
            '"Sun XT [Radeon R5 M330] [6660]" -r83\n'
        )
        self.assertEqual(names["01:00.0"]["device"], "Sun XT [Radeon R5 M330]")
        self.assertEqual(worker.gpu_name("1002", "Sun XT [Radeon R5 M330]"), "AMD Sun XT [Radeon R5 M330]")
        self.assertEqual(worker.gpu_name("8086", "Intel HD Graphics 620"), "Intel HD Graphics 620")
        self.assertEqual(worker.gpu_name("1234", ""), "unknown GPU")

    def test_gpu_status_handles_missing_sysfs_and_unreachable_ollama(self):
        with tempfile.TemporaryDirectory() as directory:
            result = worker.build_gpu_status(directory, "", {"reachable": False, "models": []})
        self.assertTrue(result["ok"])
        self.assertEqual(result["devices"], [])
        self.assertFalse(result["ollama"]["reachable"])
        self.assertTrue(any("not reachable" in note for note in result["notes"]))

    def test_worker_gpu_status_op_returns_json(self):
        with tempfile.TemporaryDirectory() as directory:
            state_dir = Path(directory) / ".local" / "share" / "compute-relay"
            current = Path(directory)
            for part in (".local", "share", "compute-relay"):
                current = current / part
                current.mkdir(mode=0o700)
            process = subprocess.Popen(
                [sys.executable, str(Path(compute_handoff.__file__).resolve().with_name("compute_relay_worker.py"))],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, env={**os.environ, "HOME": directory},
            )
            state = {"pid": process.pid, "start_ticks": worker.process_start_ticks(process.pid)}
            active_file = state_dir / "worker-active.json"
            active_file.write_text(json.dumps(state), encoding="utf-8")
            active_file.chmod(0o600)
            stdout, stderr = process.communicate(
                json.dumps({"workspace": ".", "op": "gpu_status"}), timeout=15,
            )
        self.assertEqual(process.returncode, 0, stderr)
        payload = json.loads(stdout)
        self.assertTrue(payload["ok"], payload)
        self.assertIsInstance(payload["devices"], list)
        self.assertIn("reachable", payload["ollama"])

    def test_gpu_cli_is_unavailable_without_starting_ssh(self):
        config = compute_handoff.default_config()
        error = io.StringIO()
        with patch.object(compute_handoff.subprocess, "Popen") as start_ssh, redirect_stderr(error):
            self.assertEqual(compute_handoff.cmd_gpu(config), 1)
        self.assertIn("task capabilities are not ready", error.getvalue())
        self.assertEqual(compute_handoff.request_worker(config, {"op": "gpu_status"})["code"], "capability_unavailable")
        start_ssh.assert_not_called()

    def test_local_agent_mcp_tool_is_unavailable_without_remote_request(self):
        config = compute_handoff.default_config()
        with patch.object(compute_handoff, "request_worker") as request:
            result = compute_handoff.mcp_tool_call(
                "remote_local_agent",
                {"project_path": "project", "task_name": "task", "prompt": "fix it"},
                config, job_token="c" * 32,
            )
        self.assertTrue(result["isError"])
        self.assertIn("capability_unavailable", result["content"][0]["text"])
        request.assert_not_called()

    def test_local_agent_branch_fetch_is_unavailable_without_git_or_ssh(self):
        with tempfile.TemporaryDirectory() as directory:
            host_project = Path(directory) / "host-project"
            host_project.mkdir()
            handoff = {"branch": "compute-relay/coding-abc123", "commit": "a" * 40,
                       "base_commit": "b" * 40, "project_path": "/worker/project"}
            with patch.object(compute_handoff.subprocess, "run") as git_run, \
                 patch.object(compute_handoff.subprocess, "Popen") as start_ssh:
                with self.assertRaisesRegex(RuntimeError, "unavailable.*no SSH or Git command"):
                    compute_handoff.fetch_local_agent_branch(
                        compute_handoff.default_config(), str(host_project), handoff,
                    )
            git_run.assert_not_called()
            start_ssh.assert_not_called()
            self.assertEqual(list(host_project.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
