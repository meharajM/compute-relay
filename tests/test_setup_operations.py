import subprocess
import threading
import time
import unittest

from app.setup_operations import SetupOperations


class SetupOperationsTests(unittest.TestCase):
    def setUp(self):
        self.ops = SetupOperations()
        self.plan = {"state": "changes", "revision": "one", "changes": [{"id": "start"}]}

    def wait(self, identifier):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            result = self.ops.status(identifier)
            if result["state"] in ("done", "failed"):
                return result
            time.sleep(0.01)
        self.fail("Setup did not finish")

    def test_review_is_single_use_and_role_bound(self):
        review = self.ops.plan("worker", lambda role: self.plan)["review"]
        with self.assertRaises(ValueError):
            self.ops.start(review, "host", lambda role: self.plan, lambda plan: (True, "ok"))
        applied = []
        def inspect(role):
            return {"state": "ready"} if applied else self.plan
        def apply(plan):
            applied.append(plan)
            return True, "ok"
        operation = self.ops.start(review, "worker", inspect, apply)
        self.assertEqual(self.wait(operation["id"])["state"], "done")
        with self.assertRaises(ValueError):
            self.ops.start(review, "worker", lambda role: self.plan, lambda plan: (True, "ok"))

    def test_changed_plan_cannot_apply(self):
        review = self.ops.plan("worker", lambda role: self.plan)["review"]
        calls = []
        operation = self.ops.start(review, "worker", lambda role: {**self.plan, "revision": "two"},
                                   lambda plan: calls.append(plan))
        self.assertEqual(self.wait(operation["id"])["state"], "failed")
        self.assertEqual(calls, [])

    def test_cancel_before_apply_and_duplicate_start(self):
        entered, release = threading.Event(), threading.Event()
        def inspect(role):
            entered.set()
            release.wait(3)
            return self.plan
        review = self.ops.plan("worker", lambda role: self.plan)["review"]
        calls = []
        operation = self.ops.start(review, "worker", inspect, lambda plan: calls.append(plan))
        self.assertTrue(entered.wait(2))
        self.assertEqual(self.ops.plan("worker", inspect)["state"], "busy")
        self.assertEqual(self.ops.status(operation["id"], cancel=True)["state"], "canceling")
        release.set()
        self.assertEqual(self.wait(operation["id"])["state"], "failed")
        self.assertEqual(calls, [])

    def test_blocked_plan_and_unknown_operation_are_rejected(self):
        review = self.ops.plan("worker", lambda role: {"state": "blocked"})["review"]
        with self.assertRaises(ValueError):
            self.ops.start(review, "worker", lambda role: self.plan, lambda plan: (True, "ok"))
        with self.assertRaises(ValueError):
            self.ops.status("unknown")

    def test_subprocess_timeout_finishes_operation(self):
        review = self.ops.plan("worker", lambda role: self.plan)["review"]

        def timeout(_):
            raise subprocess.TimeoutExpired("apt-get", 5)

        operation = self.ops.start(
            review, "worker", lambda role: self.plan, timeout,
        )
        self.assertEqual(self.wait(operation["id"])["state"], "failed")
