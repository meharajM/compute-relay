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
            self.assertTrue(compute_handoff.host_role_ready(config_path))
            config_path.write_text(json.dumps({"managed_pairing": True, "selected_role": "host", "role_running": False}), encoding="utf-8")
            self.assertFalse(compute_handoff.host_role_ready(config_path))
            config_path.write_text(json.dumps({"managed_pairing": True, "selected_role": "worker", "role_running": True}), encoding="utf-8")
            self.assertFalse(compute_handoff.host_role_ready(config_path))

    def test_browser_mcp_bridges_over_configured_ssh(self):
        config = compute_handoff.default_config()
        config["identity_file"] = "/tmp/test-key"
        with patch.object(compute_handoff.subprocess, "call", return_value=0) as call:
            self.assertEqual(compute_handoff.cmd_browser_mcp(config), 0)
        args = call.call_args.args[0]
        self.assertEqual(args[0:2], ["ssh", "-T"])
        self.assertIn("/tmp/test-key", args)
        self.assertIn("IdentitiesOnly=yes", args)
        self.assertEqual(args[-2], "dell")
        self.assertEqual(args[-1], "exec python3 ~/.local/share/compute-relay-browser/relay_browser.py serve")

    def test_desktop_mcp_returns_images_and_surfaces_errors(self):
        config = compute_handoff.default_config()
        screenshot = {"ok": True, "screenshot": {"mime_type": "image/jpeg", "width": 10, "height": 5, "data": "aGVsbG8="}}
        response = {"ok": True, "exit_code": 0, "stdout": json.dumps(screenshot), "stderr": "", "output_truncated": False}
        with patch.object(compute_handoff, "request_worker", return_value=response) as request:
            result = compute_handoff.mcp_tool_call("remote_desktop", {"op": "screenshot"}, config, job_token="b" * 32)
        self.assertEqual(result["content"][1], {"type": "image", "mimeType": "image/jpeg", "data": "aGVsbG8="})
        self.assertIn("/usr/bin/python3 -c", request.call_args.args[1]["command"])
        self.assertEqual(json.loads(request.call_args.args[1]["stdin"]), {"op": "screenshot"})
        response["exit_code"] = 1
        response["stdout"] = json.dumps({"ok": False, "error": "stale target"})
        with patch.object(compute_handoff, "request_worker", return_value=response):
            result = compute_handoff.mcp_tool_call("remote_desktop", {"op": "action"}, config)
        self.assertTrue(result["isError"])
        self.assertIn("stale target", result["content"][0]["text"])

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
        self.assertIn("remote_worktree_create", [tool["name"] for tool in responses[1]["result"]["tools"]])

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

    def test_worktree_mcp_call_forwards_request(self):
        config = compute_handoff.default_config()
        with patch.object(compute_handoff, "request_worker", return_value={"ok": True, "worktree": {"path": "/tmp/remote"}}) as request:
            result = compute_handoff.mcp_tool_call("remote_worktree_create", {
                "project_path": "project", "task_name": "fix", "base_commit": "a" * 40,
            }, config, job_token="b" * 32)
        self.assertNotIn("isError", result)
        payload = request.call_args.args[1]
        self.assertEqual(payload["op"], "worktree_create")
        self.assertEqual(payload["base_commit"], "a" * 40)
        self.assertEqual(payload["job_token"], "b" * 32)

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

    def test_gpu_cli_prints_worker_json_and_fails_nonzero(self):
        config = compute_handoff.default_config()
        payload = {"ok": True, "devices": [], "ollama": {"reachable": False, "models": []}, "notes": []}
        output = io.StringIO()
        with patch.object(compute_handoff, "request_worker", return_value=payload) as request, redirect_stdout(output):
            self.assertEqual(compute_handoff.cmd_gpu(config), 0)
        self.assertEqual(request.call_args.args[1], {"op": "gpu_status"})
        self.assertEqual(json.loads(output.getvalue()), payload)
        with patch.object(compute_handoff, "request_worker", return_value={"ok": False, "error": "no lspci"}), redirect_stderr(io.StringIO()):
            self.assertEqual(compute_handoff.cmd_gpu(config), 1)

    def test_local_agent_mcp_tool_targets_worker_ollama(self):
        config = compute_handoff.default_config()
        response = {
            "ok": True, "model": "qwen2.5-coder:3b", "summary": "done",
            "worktree": {"path": "/w", "base_commit": "abcdef123456"},
            "files_changed": ["M a.py"], "steps": [], "diff": "",
        }
        with patch.object(compute_handoff, "request_worker", return_value=response) as request:
            result = compute_handoff.mcp_tool_call(
                "remote_local_agent",
                {"project_path": "project", "task_name": "task", "prompt": "fix it"},
                config, job_token="c" * 32,
            )
        payload = request.call_args.args[1]
        self.assertEqual(payload["op"], "local_agent")
        self.assertEqual(payload["project_path"], "project")
        self.assertIn("done", result["content"][0]["text"])

    def test_local_agent_fetch_creates_host_worktree_from_worker_branch(self):
        real_run = subprocess.run
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            worker_project = root / "worker-project"
            host_project = root / "host-project"
            worker_project.mkdir()
            real_run(["git", "init", "--initial-branch=main", str(worker_project)], check=True, capture_output=True)
            real_run(["git", "-C", str(worker_project), "config", "user.name", "Compute Relay Test"], check=True)
            real_run(["git", "-C", str(worker_project), "config", "user.email", "test@example.invalid"], check=True)
            readme = worker_project / "README.md"
            readme.write_text("before\n", encoding="utf-8")
            real_run(["git", "-C", str(worker_project), "add", "README.md"], check=True)
            real_run(["git", "-C", str(worker_project), "commit", "-m", "initial"], check=True, capture_output=True)
            base_commit = real_run(
                ["git", "-C", str(worker_project), "rev-parse", "HEAD"], check=True, capture_output=True, text=True,
            ).stdout.strip()
            real_run(["git", "clone", str(worker_project), str(host_project)], check=True, capture_output=True)
            real_run(["git", "-C", str(worker_project), "checkout", "-b", "compute-relay/coding-abc123"], check=True, capture_output=True)
            readme.write_text("after\n", encoding="utf-8")
            real_run(["git", "-C", str(worker_project), "commit", "-am", "completed task"], check=True, capture_output=True)
            commit = real_run(
                ["git", "-C", str(worker_project), "rev-parse", "HEAD"], check=True, capture_output=True, text=True,
            ).stdout.strip()
            def fetch_worker_branch(command, **kwargs):
                if len(command) > 4 and command[3] == "fetch":
                    name = "coding-abc123"
                    return real_run(
                        ["git", "-C", str(host_project), "fetch", "--no-tags", str(worker_project),
                         f"refs/heads/compute-relay/{name}:refs/remotes/compute-relay/{name}"],
                        capture_output=True, text=True, check=False,
                    )
                return real_run(command, **kwargs)

            with patch.object(compute_handoff.subprocess, "run", side_effect=fetch_worker_branch):
                result = compute_handoff.fetch_local_agent_branch(
                    compute_handoff.default_config(), str(host_project),
                    {"branch": "compute-relay/coding-abc123", "commit": commit,
                     "base_commit": base_commit, "project_path": "/worker/project"},
                )

            worktree = Path(result["worktree"])
            self.assertEqual(result["local_branch"], "relay/coding-abc123")
            self.assertEqual((worktree / "README.md").read_text(encoding="utf-8"), "after\n")
            branch = real_run(
                ["git", "-C", str(worktree), "branch", "--show-current"], check=True, capture_output=True, text=True,
            ).stdout.strip()
            self.assertEqual(branch, "relay/coding-abc123")
            self.assertEqual(
                real_run(["git", "-C", str(host_project), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip(),
                base_commit,
            )


if __name__ == "__main__":
    unittest.main()
