from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import compute_handoff


def make_task(**overrides):
    task = {
        "id": "12345678-aaaa-bbbb-cccc-1234567890ab",
        "contextId": "ctx-1",
        "status": {"state": "TASK_STATE_WORKING", "timestamp": "2026-01-01T00:00:00+00:00"},
        "metadata": {
            "assigned_to": "worker",
            "model": "qwen2.5-coder:3b",
            "project_path": "~/compute-handoff-work/demo",
            "task_name": "fix-tests",
            "goal": "Fix the failing test in demo.py\nThen run the suite.",
        },
    }
    task.update(overrides)
    return task


class A2AHostTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        env = patch.dict(os.environ, {"HOME": self.home.name})
        env.start()
        self.addCleanup(env.stop)

    def test_ledger_roundtrip_and_empty_stats(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(compute_handoff.cmd_a2a_stats(), 0)
        self.assertIn("No delegations recorded yet", output.getvalue())
        self.assertFalse(compute_handoff.delegations_path().exists())

    def test_decision_and_outcome_feed_stats(self):
        task = make_task()
        compute_handoff.a2a_record_decision(task, "worker", None, "localized fix")
        compute_handoff.a2a_record_decision(make_task(id="other", metadata={**task["metadata"], "assigned_to": "host"}), "host", None, "architectural")
        completed = make_task(status={"state": "TASK_STATE_COMPLETED", "timestamp": "2026-01-01T00:05:00+00:00"},
                              metadata={**task["metadata"], "duration_seconds": 300, "files_changed": ["demo.py"]})
        compute_handoff.a2a_record_outcome(completed)
        # Recording the same terminal task twice must not double count.
        compute_handoff.a2a_record_outcome(completed)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(compute_handoff.cmd_a2a_stats(), 0)
        text = output.getvalue()
        self.assertIn("worker 1", text)
        self.assertIn("host 1", text)
        self.assertIn("qwen2.5-coder:3b: 1/1 completed (100%)", text)
        records = compute_handoff.read_delegations()
        self.assertEqual(sum(1 for r in records if r.get("outcome")), 1)
        self.assertEqual(records[0]["goal_excerpt"], "Fix the failing test in demo.py\nThen run the suite."[:200])

    def test_failed_worker_run_shows_avoid_list(self):
        task = make_task()
        compute_handoff.a2a_record_decision(task, "worker", "qwen2.5-coder:3b", None)
        compute_handoff.a2a_record_outcome(make_task(
            status={"state": "TASK_STATE_FAILED", "timestamp": "2026-01-01T00:05:00+00:00", "message": "Tests still fail"},
            metadata=task["metadata"],
        ))
        output = io.StringIO()
        with redirect_stdout(output):
            compute_handoff.cmd_a2a_stats()
        text = output.getvalue()
        self.assertIn("0/1 completed (0%)", text)
        self.assertIn("Failures:", text)
        self.assertIn("Avoid delegating tasks like:", text)
        self.assertIn("Fix the failing test in demo.py", text)

    def test_table_rendering_uses_short_id_and_metadata(self):
        task = make_task(status={"state": "TASK_STATE_SUBMITTED", "timestamp": "2020-01-01T00:00:00+00:00"})
        text = compute_handoff.format_task_table([task])
        self.assertIn("12345678", text)
        self.assertNotIn("TASK_STATE_", text)
        self.assertIn("SUBMITTED", text)
        self.assertIn("worker", text)
        self.assertIn("demo / fix-tests", text)
        self.assertIn("Fix the failing test in demo.py", text)
        self.assertIn("d", text)  # age renders in days for an old timestamp

    def test_a2a_mcp_tools_fail_closed_without_request_or_ledger_side_effect(self):
        config = compute_handoff.default_config()
        calls = (
            ("remote_a2a_card", {}),
            ("remote_a2a_tasks", {"state": "TASK_STATE_WORKING", "assigned_to": "worker"}),
            ("remote_a2a_task", {"task_id": "task-1"}),
            ("remote_a2a_decide", {"task_id": "task-1", "executor": "worker"}),
            ("remote_a2a_run", {"task_id": "task-1"}),
        )
        with patch.object(compute_handoff, "request_worker") as request:
            for name, arguments in calls:
                with self.subTest(name=name):
                    result = compute_handoff.mcp_tool_call(name, arguments, config)
                    self.assertTrue(result["isError"])
                    self.assertIn("capability_unavailable", result["content"][0]["text"])
        request.assert_not_called()
        self.assertFalse(compute_handoff.delegations_path().exists())

    def test_cli_a2a_response_fails_closed_before_starting_ssh(self):
        error = io.StringIO()
        with patch.object(compute_handoff.subprocess, "Popen") as popen, redirect_stderr(error):
            result = compute_handoff.a2a_response(compute_handoff.default_config(), {"op": "a2a_card"})
        self.assertIsNone(result)
        self.assertIn("task capabilities are not ready", error.getvalue())
        self.assertEqual(compute_handoff.request_worker(
            compute_handoff.default_config(), {"op": "a2a_card"})["code"], "capability_unavailable")
        popen.assert_not_called()

    def test_mcp_tools_are_strict_and_annotated(self):
        tools = {tool["name"]: tool for tool in compute_handoff.MCP_TOOLS}
        for name in ("remote_a2a_card", "remote_a2a_tasks", "remote_a2a_task", "remote_a2a_decide", "remote_a2a_run"):
            self.assertIn(name, tools)
            self.assertFalse(tools[name]["inputSchema"]["additionalProperties"])
        self.assertTrue(tools["remote_a2a_card"]["annotations"]["readOnlyHint"])
        self.assertTrue(tools["remote_a2a_tasks"]["annotations"]["readOnlyHint"])
        self.assertTrue(tools["remote_a2a_task"]["annotations"]["readOnlyHint"])
        self.assertFalse(tools["remote_a2a_decide"]["annotations"]["readOnlyHint"])
        self.assertTrue(tools["remote_a2a_run"]["annotations"]["destructiveHint"])

if __name__ == "__main__":
    unittest.main()
