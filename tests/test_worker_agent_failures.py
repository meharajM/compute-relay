import contextlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import compute_relay_worker as worker


class WorkerAgentFailureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "initial"], check=True)
        base = subprocess.run(["git", "-C", str(self.root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        self.worktree = {"path": str(self.root), "base_commit": base,
                         "branch": "compute-relay/test", "project_path": str(self.root)}
        self.request = {"limits": {}, "prompt": "test", "model": "test-model", "max_steps": 1,
                        "timeout_seconds": 30, "job_token": "a" * 32}
        self.marker = self.root / "cancel-marker"
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(worker, "resource_reasons", return_value=[]))
        self.stack.enter_context(patch.object(worker, "ollama_models", return_value={"ok": True, "models": ["test-model"]}))
        self.stack.enter_context(patch.object(worker, "create_worktree_locked", return_value={"ok": True, "worktree": self.worktree}))
        self.stack.enter_context(patch.object(worker, "job_paths", return_value=(self.root / "job", self.marker)))

    def run_agent(self):
        return worker.agent_execute(self.request, str(self.root), {})

    def run_research(self, reply):
        with patch.object(worker, "ollama_chat", side_effect=reply if callable(reply) or isinstance(reply, Exception) else None,
                          return_value=reply if isinstance(reply, str) else None):
            return worker.local_research(self.request, {})

    def test_local_research_reports_only_final_summaries_as_success(self):
        for reply in ('{"action":"final","summary":""}', '{"action":"unknown"}'):
            with self.subTest(reply=reply):
                result = self.run_research(reply)
                self.assertFalse(result["ok"])
                self.assertTrue(result["error"])
        result = self.run_research(RuntimeError("model disconnected"))
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "model disconnected")
        self.assertTrue(self.run_research('{"action":"final","summary":"done"}')["ok"])

    def test_local_research_cancellation_is_failure(self):
        def cancel_before_reply(*_):
            self.marker.touch()
            return '{"action":"final","summary":"done"}'
        result = self.run_research(cancel_before_reply)
        self.assertFalse(result["ok"])
        self.assertIn("cancelled", result["error"])

    def test_model_error_and_timeout_are_failure_with_worktree(self):
        for error in (RuntimeError("model crashed"), TimeoutError("model timed out"), ValueError("invalid JSON")):
            with self.subTest(error=error), patch.object(worker, "ollama_chat", side_effect=error):
                result = self.run_agent()
                self.assertFalse(result["ok"])
                self.assertIn(str(error), result["error"])
                self.assertEqual(result["worktree"], self.worktree)
                self.assertEqual(result["steps"][-1]["action"], "error")
                self.assertIsNone(result["handoff"])
                self.assertNotIn("changes are committed", result["note"])

    def test_cancellation_preserves_uncommitted_work(self):
        (self.root / "change.txt").write_text("work in progress")
        self.marker.touch()
        result = self.run_agent()
        self.assertFalse(result["ok"])
        self.assertIn("cancel", result["error"])
        self.assertTrue((self.root / "change.txt").exists())
        self.assertTrue(result["files_changed"])
        self.assertIsNone(result["handoff"])

    def test_cancellation_after_final_does_not_commit(self):
        (self.root / "change.txt").write_text("work")
        def finish_after_cancel(*args):
            self.marker.touch()
            return '{"action":"final","summary":"done"}'
        with patch.object(worker, "ollama_chat", side_effect=finish_after_cancel):
            result = self.run_agent()
        self.assertFalse(result["ok"])
        self.assertIn("cancel", result["error"])
        self.assertIsNone(result["handoff"])
        self.assertEqual(self.worktree["base_commit"], subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip())

    def test_deadline_exhaustion_fails(self):
        with patch.object(worker.time, "monotonic", side_effect=[0, 0, 31, 31, 31, 31]):
            result = self.run_agent()
        self.assertFalse(result["ok"])
        self.assertIn("time budget", result["error"])

    def test_step_exhaustion_and_empty_final_are_failures(self):
        for reply in ('{"action":"unknown"}', '{"action":"final","summary":""}'):
            with self.subTest(reply=reply), patch.object(worker, "ollama_chat", return_value=reply):
                result = self.run_agent()
                self.assertFalse(result["ok"])
                self.assertTrue(result["error"])
                self.assertIsNone(result["handoff"])

    def test_git_failure_retains_changes_and_is_not_success(self):
        (self.root / "change.txt").write_text("work")
        real_git_output = worker.git_output
        def fail_add(cwd, *args):
            if args[0] == "add":
                raise RuntimeError("simulated Git failure")
            return real_git_output(cwd, *args)
        with patch.object(worker, "ollama_chat", return_value='{"action":"final","summary":"done"}'), patch.object(worker, "git_output", side_effect=fail_add):
            result = self.run_agent()
        self.assertFalse(result["ok"])
        self.assertIn("simulated Git failure", result["error"])
        self.assertTrue(result["files_changed"])
        self.assertEqual(result["worktree"], self.worktree)
        self.assertIsNone(result["handoff"])

    def test_cancellation_during_git_is_not_reported_as_success(self):
        (self.root / "change.txt").write_text("work")
        real_git_output = worker.git_output
        def cancel_during_git(cwd, *args):
            output = real_git_output(cwd, *args)
            if args[0] == "add":
                self.marker.touch()
            return output
        with patch.object(worker, "ollama_chat", return_value='{"action":"final","summary":"done"}'), patch.object(worker, "git_output", side_effect=cancel_during_git):
            result = self.run_agent()
        self.assertFalse(result["ok"])
        self.assertIn("cancel", result["error"])
        self.assertIsNone(result["handoff"])

    def test_success_without_changes_has_no_commit(self):
        with patch.object(worker, "ollama_chat", return_value='{"action":"final","summary":"No changes needed"}'):
            result = self.run_agent()
        self.assertTrue(result["ok"])
        self.assertIsNone(result["handoff"])
        self.assertIn("No changes to commit", result["note"])

    def test_success_with_changes_creates_commit(self):
        (self.root / "change.txt").write_text("finished")
        with patch.object(worker, "ollama_chat", return_value='{"action":"final","summary":"done"}'):
            result = self.run_agent()
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["handoff"]["commit"], subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip())

    def test_a2a_failure_has_failed_state_and_retained_worktree_artifact(self):
        task = {"id": "t", "status": {"state": "TASK_STATE_SUBMITTED"},
                "metadata": {"assigned_to": "worker", "goal": "test", "project_path": str(self.root)}}
        def update(task_id, mutate):
            mutate(task)
            return task
        failed = {"ok": False, "error": "model crashed", "worktree": self.worktree,
                  "steps": [{"action": "error", "detail": "model crashed"}]}
        with patch.object(worker, "a2a_read_task", return_value=task), patch.object(worker, "a2a_update", side_effect=update), patch.object(worker, "job_lock", side_effect=contextlib.nullcontext), patch.object(worker, "agent_execute", return_value=failed), patch.object(worker, "clear_job"):
            result = worker.a2a_run({"task_id": "t", "limits": {}, "snapshot": {}, "job_token": "a" * 32}, str(self.root))
        self.assertFalse(result["ok"])
        self.assertEqual(task["status"]["state"], "TASK_STATE_FAILED")
        self.assertEqual(task["artifacts"][0]["parts"][1]["data"]["worktree"], self.worktree)
        self.assertEqual(task["artifacts"][0]["parts"][1]["data"]["steps"], failed["steps"])

    def test_a2a_canceled_task_retains_worktree_after_terminal_transition(self):
        task = {"id": "t", "status": {"state": "TASK_STATE_CANCELED"}}
        def update(task_id, mutate):
            mutate(task)
            return task
        artifact = {"name": "result", "parts": [{"data": {"worktree": self.worktree}}]}
        with patch.object(worker, "a2a_update", side_effect=update):
            worker.a2a_finish("t", "TASK_STATE_COMPLETED", "Finished just as cancellation arrived.", artifact)
        self.assertEqual(task["status"]["state"], "TASK_STATE_CANCELED")
        self.assertEqual(task["artifacts"], [artifact])


if __name__ == "__main__":
    unittest.main()
