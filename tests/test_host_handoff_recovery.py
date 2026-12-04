import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import compute_handoff


class HostHandoffRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.host = self.root / "host"
        self.host.mkdir()
        self.config = compute_handoff.default_config()

    def test_worker_branch_fetch_is_unavailable_before_ssh_or_git(self):
        handoff = {
            "branch": "compute-relay/example",
            "commit": "a" * 40,
            "base_commit": "b" * 40,
            "project_path": "/worker/project",
        }
        with patch.object(compute_handoff.subprocess, "run") as git_run, \
             patch.object(compute_handoff.subprocess, "Popen") as ssh_start:
            with self.assertRaisesRegex(RuntimeError, "unavailable.*no SSH or Git command"):
                compute_handoff.fetch_local_agent_branch(self.config, str(self.host), handoff)
        git_run.assert_not_called()
        ssh_start.assert_not_called()
        self.assertFalse((self.root / ".compute-relay-worktrees").exists())

    def test_local_agent_mcp_and_cli_fail_closed_without_ssh_git_or_task_output(self):
        with patch.object(compute_handoff.subprocess, "run") as git_run, \
             patch.object(compute_handoff.subprocess, "Popen") as ssh_start:
            with patch.object(compute_handoff, "request_worker") as mcp_request:
                result = compute_handoff.mcp_tool_call(
                    "remote_local_agent",
                    {"project_path": "project", "task_name": "fix", "prompt": "task"},
                    self.config,
                )
                mcp_request.assert_not_called()
            stderr = io.StringIO()
            with patch.object(compute_handoff.sys, "argv", [
                    "compute-handoff", "--config", "/missing/config.json",
                    "local-agent", "project", "fix", "--prompt", "task",
            ]), contextlib.redirect_stderr(stderr):
                code = compute_handoff.main()

        self.assertTrue(result["isError"])
        self.assertIn("capability_unavailable", result["content"][0]["text"])
        unavailable = compute_handoff.request_worker(self.config, {"op": "local_agent"})
        self.assertEqual(unavailable["code"], "capability_unavailable")
        self.assertEqual(code, 2)
        self.assertIn("capability_unavailable", stderr.getvalue())
        git_run.assert_not_called()
        ssh_start.assert_not_called()

    def test_a2a_cli_failure_does_not_record_task_or_start_transport(self):
        stderr = io.StringIO()
        with patch.object(compute_handoff.subprocess, "Popen") as ssh_start, \
             patch.object(compute_handoff, "a2a_record_outcome") as record, \
             contextlib.redirect_stderr(stderr):
            response = compute_handoff.a2a_response(
                self.config, {"op": "a2a_run", "task_id": "task-1"},
            )
        self.assertIsNone(response)
        self.assertIn("task capabilities are not ready", stderr.getvalue())
        unavailable = compute_handoff.request_worker(self.config, {"op": "a2a_run", "task_id": "task-1"})
        self.assertEqual(unavailable["code"], "capability_unavailable")
        record.assert_not_called()
        ssh_start.assert_not_called()
        self.assertFalse(compute_handoff.delegations_path().exists())


if __name__ == "__main__":
    unittest.main()
