from __future__ import annotations

import sys
import time
import unittest

from app.bounded_process import run_bounded_process


class BoundedProcessTests(unittest.TestCase):
    def test_stdin_and_both_outputs_are_captured(self):
        result = run_bounded_process(
            [sys.executable, "-c", (
                "import sys; data=sys.stdin.buffer.read(); "
                "sys.stdout.buffer.write(b'out:'+data); sys.stderr.buffer.write(b'err')"
            )],
            input_bytes=b"request",
            timeout=3,
            stdout_limit=128,
            stderr_limit=128,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"out:request")
        self.assertEqual(result.stderr, b"err")
        self.assertFalse(result.oversized)

    def test_output_limits_terminate_the_child_and_retain_only_bounded_bytes(self):
        result = run_bounded_process(
            [sys.executable, "-c", (
                "import sys,time; sys.stdout.buffer.write(b'x'*100000); "
                "sys.stdout.flush(); time.sleep(5)"
            )],
            input_bytes=None,
            timeout=3,
            stdout_limit=32,
            stderr_limit=32,
        )
        self.assertTrue(result.oversized)
        self.assertEqual(result.stdout, b"x" * 32)

    def test_timeout_kills_child(self):
        result = run_bounded_process(
            [sys.executable, "-c", "import time; time.sleep(5)"],
            input_bytes=None,
            timeout=0.1,
            stdout_limit=32,
            stderr_limit=32,
        )
        self.assertTrue(result.timed_out)
        self.assertNotEqual(result.returncode, 0)

    def test_abort_callback_cancels_child(self):
        started = time.monotonic()
        result = run_bounded_process(
            [sys.executable, "-c", "import time; time.sleep(5)"],
            input_bytes=None,
            timeout=3,
            stdout_limit=32,
            stderr_limit=32,
            should_abort=lambda: "cancelled" if time.monotonic() - started >= 0.1 else "",
        )
        self.assertEqual(result.abort_reason, "cancelled")
        self.assertLess(time.monotonic() - started, 2)


if __name__ == "__main__":
    unittest.main()
