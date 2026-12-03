import contextlib
import io
import subprocess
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
        self.worker = self.root / "worker"
        self.host = self.root / "host"
        self.git(self.root, "init", "--initial-branch=main", str(self.worker))
        self.git(self.worker, "config", "user.name", "Test")
        self.git(self.worker, "config", "user.email", "test@example.invalid")
        (self.worker / "file.txt").write_text("base\n")
        self.git(self.worker, "add", "file.txt")
        self.git(self.worker, "commit", "-m", "base")
        self.base = self.git(self.worker, "rev-parse", "HEAD").stdout.strip()
        self.git(self.root, "clone", str(self.worker), str(self.host))
        self.git(self.worker, "checkout", "-b", "compute-relay/example")
        (self.worker / "file.txt").write_text("completed\n")
        self.git(self.worker, "commit", "-am", "work")
        self.commit = self.git(self.worker, "rev-parse", "HEAD").stdout.strip()
        self.handoff = {"branch": "compute-relay/example", "commit": self.commit,
                        "base_commit": self.base, "project_path": "/worker"}
        self.real_run = subprocess.run

    def git(self, repo, *args, check=True):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check)

    def run_local(self, command, **kwargs):
        if len(command) > 3 and command[3] == "fetch":
            command = [*command[:5], str(self.worker), command[-1]]
        return self.real_run(command, **kwargs)

    def import_branch(self):
        return compute_handoff.fetch_local_agent_branch(
            compute_handoff.default_config(), str(self.host), self.handoff)

    def test_failed_worktree_creation_can_retry(self):
        target = self.root / ".compute-relay-worktrees" / "example"
        target.mkdir(parents=True)
        (target / "preserve").write_text("keep")
        with patch.object(compute_handoff.subprocess, "run", side_effect=self.run_local):
            with self.assertRaisesRegex(ValueError, "target already exists"):
                self.import_branch()
            self.assertFalse(self.git(self.host, "show-ref", "--verify", "--quiet",
                                      "refs/remotes/compute-relay/example", check=False).returncode == 0)
            self.assertEqual((target / "preserve").read_text(), "keep")
            (target / "preserve").unlink()
            target.rmdir()
            result = self.import_branch()
        self.assertEqual((Path(result["worktree"]) / "file.txt").read_text(), "completed\n")

    def test_unrelated_repository_rejected_before_fetch(self):
        unrelated = self.root / "unrelated"
        self.git(self.root, "init", "--initial-branch=main", str(unrelated))
        with patch.object(compute_handoff.subprocess, "run", side_effect=self.run_local) as runner:
            with self.assertRaisesRegex(ValueError, "base commit is not present"):
                compute_handoff.fetch_local_agent_branch(
                    compute_handoff.default_config(), str(unrelated), self.handoff)
        self.assertFalse(any(len(call.args[0]) > 3 and call.args[0][3] == "fetch" for call in runner.call_args_list))
        self.assertFalse((self.root / ".compute-relay-worktrees").exists())

    def test_timeout_after_fetch_can_retry(self):
        def timeout_after_fetch(command, **kwargs):
            result = self.run_local(command, **kwargs)
            if len(command) > 3 and command[3] == "fetch":
                raise subprocess.TimeoutExpired(command, 1)
            return result

        with patch.object(compute_handoff.subprocess, "run", side_effect=timeout_after_fetch):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.import_branch()
        self.assertNotEqual(self.git(self.host, "show-ref", "--verify", "--quiet",
                                     "refs/remotes/compute-relay/example", check=False).returncode, 0)
        with patch.object(compute_handoff.subprocess, "run", side_effect=self.run_local):
            result = self.import_branch()
        self.assertEqual((Path(result["worktree"]) / "file.txt").read_text(), "completed\n")

    def test_existing_ref_is_preserved(self):
        ref = "refs/remotes/compute-relay/example"
        self.git(self.host, "update-ref", ref, self.base)
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.import_branch()
        self.assertEqual(self.git(self.host, "rev-parse", ref).stdout.strip(), self.base)

    def test_concurrent_tracking_ref_is_preserved(self):
        ref = "refs/remotes/compute-relay/example"
        def competing_fetch(command, **kwargs):
            result = self.run_local(command, **kwargs)
            if len(command) > 3 and command[3] == "fetch":
                self.git(self.host, "update-ref", ref, self.base)
            return result
        with patch.object(compute_handoff.subprocess, "run", side_effect=competing_fetch):
            with self.assertRaisesRegex(ValueError, "already exists"):
                self.import_branch()
        self.assertEqual(self.git(self.host, "rev-parse", ref).stdout.strip(), self.base)
        self.assertFalse(self.git(self.host, "for-each-ref", "refs/compute-relay/import/").stdout.strip())

    def test_changed_temporary_ref_is_preserved_and_retry_uses_new_ref(self):
        other = self.git(self.host, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                         "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "other").stdout.strip()
        temporary_ref = []
        def competing_fetch(command, **kwargs):
            result = self.run_local(command, **kwargs)
            if len(command) > 3 and command[3] == "fetch":
                ref = command[-1].split(":", 1)[1]
                temporary_ref.append(ref)
                self.git(self.host, "update-ref", ref, other)
            return result
        with patch.object(compute_handoff.subprocess, "run", side_effect=competing_fetch):
            with self.assertRaisesRegex(RuntimeError, "does not match"):
                self.import_branch()
        self.assertEqual(self.git(self.host, "rev-parse", temporary_ref[0]).stdout.strip(), other)
        with patch.object(compute_handoff.subprocess, "run", side_effect=self.run_local):
            result = self.import_branch()
        self.assertEqual((Path(result["worktree"]) / "file.txt").read_text(), "completed\n")
        self.assertEqual(self.git(self.host, "rev-parse", temporary_ref[0]).stdout.strip(), other)

    def test_failure_results_keep_recovery_details_for_mcp_and_cli(self):
        response = {"ok": False, "error": "model failed", "model": "test",
                    "worktree": {"path": "/tmp/worker-task", "base_commit": self.base},
                    "steps": [{"step": 1, "action": "error", "detail": "inference failed"}]}
        config = compute_handoff.default_config()
        with patch.object(compute_handoff, "request_worker", return_value=response):
            result = compute_handoff.mcp_tool_call(
                "remote_local_agent", {"project_path": "p", "task_name": "t", "prompt": "x"}, config)
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = compute_handoff.cmd_local_agent(config, "p", "t", "x", None, 2, 30)
        self.assertTrue(result["isError"])
        self.assertEqual(code, 1)
        for text in (result["content"][0]["text"], stderr.getvalue()):
            self.assertIn("model failed", text)
            self.assertIn("/tmp/worker-task", text)
            self.assertIn("inference failed", text)

    def test_a2a_failure_keeps_recovery_details_for_mcp_and_cli(self):
        result = {"ok": False, "error": "model failed", "model": "test",
                  "worktree": {"path": "/tmp/worker-task", "base_commit": self.base},
                  "steps": [{"step": 1, "action": "error", "detail": "inference failed"}]}
        response = {"ok": False, "task": {"id": "task-1", "status": {"state": "TASK_STATE_FAILED"}},
                    "result": result}
        config = compute_handoff.default_config()
        with patch.object(compute_handoff, "request_worker", return_value=response), \
             patch.object(compute_handoff, "a2a_record_outcome") as record:
            mcp = compute_handoff.mcp_tool_call("remote_a2a_run", {"task_id": "task-1"}, config)
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                self.assertIsNone(compute_handoff.a2a_response(config, {"op": "a2a_run", "task_id": "task-1"}))
        self.assertTrue(mcp["isError"])
        self.assertEqual(record.call_count, 2)
        for text in (mcp["content"][0]["text"], stderr.getvalue()):
            self.assertIn("TASK_STATE_FAILED", text)
            self.assertIn("/tmp/worker-task", text)
            self.assertIn("inference failed", text)


if __name__ == "__main__":
    unittest.main()
