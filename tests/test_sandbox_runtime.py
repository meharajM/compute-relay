from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from app.sandbox_runtime import Sandbox


@unittest.skipUnless(sys.platform == "linux" and shutil.which("bwrap"), "Linux Bubblewrap required")
class SandboxRuntimeTests(unittest.TestCase):
    def test_workspace_is_writable_but_owner_files_and_symlinks_are_hidden(self):
        with tempfile.TemporaryDirectory(prefix="relay-owner-probe-") as temporary, Sandbox() as box:
            sentinel = Path(temporary) / "sentinel"
            sentinel.write_text("unchanged")
            (box.workspace / "escape").symlink_to(sentinel)
            code = """import pathlib,sys
for p in (pathlib.Path(sys.argv[1]), pathlib.Path('/workspace/escape'), pathlib.Path('/proc/1/root') / sys.argv[1].lstrip('/')):
    assert not p.exists(), str(p)
pathlib.Path('/workspace/result').write_text('done')
assert not pathlib.Path('/home/meharaj').exists()
"""
            result = box.run(["python3", "-c", code, str(sentinel)])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(sentinel.read_text(), "unchanged")
            self.assertEqual((box.workspace / "result").read_text(), "done")

    def test_environment_file_descriptors_and_network_do_not_cross_boundary(self):
        with tempfile.TemporaryFile() as secret, socket.socket() as listener, Sandbox() as box:
            secret.write(b"synthetic-secret")
            secret.seek(0)
            os.set_inheritable(secret.fileno(), True)
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]
            code = """import os,socket,sys
assert 'RELAY_TEST_SECRET' not in os.environ
assert 'SSH_AUTH_SOCK' not in os.environ
for item in os.listdir('/proc/self/fd'):
    try:
        target=os.readlink('/proc/self/fd/'+item)
    except FileNotFoundError:
        continue
    assert 'relay-owner-probe' not in target
    assert 'compute-relay-task-' not in target, 'host workspace descriptor leaked'
try:
    os.fstat(int(sys.argv[1]))
except OSError:
    pass
else:
    raise AssertionError('inherited descriptor leaked')
s=socket.socket()
s.settimeout(0.2)
try:
    s.connect(('127.0.0.1',int(sys.argv[2])))
except OSError:
    pass
else:
    raise AssertionError('host network is visible')
"""
            with patch.dict(os.environ, {"RELAY_TEST_SECRET": "synthetic-secret", "SSH_AUTH_SOCK": "/tmp/synthetic-agent"}):
                result = box.run(["python3", "-c", code, str(secret.fileno()), str(port)])
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_gpu_requires_explicit_grant(self):
        with Sandbox() as box:
            result = box.run(["python3", "-c", "import pathlib; assert not pathlib.Path('/dev/dri').exists()"])
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_sandbox_never_executes_on_host(self):
        with Sandbox() as box, patch("app.sandbox_runtime.shutil.which", return_value=None), patch("app.sandbox_runtime.subprocess.Popen") as popen:
            with self.assertRaisesRegex(RuntimeError, "refusing host execution"):
                box.run(["true"])
            popen.assert_not_called()

    def test_closed_sandbox_cannot_run(self):
        box = Sandbox()
        box.close()
        with self.assertRaisesRegex(RuntimeError, "closed"):
            box.run(["true"])

    def test_input_is_bounded_before_spawning(self):
        with Sandbox() as box, patch("app.sandbox_runtime.subprocess.Popen") as popen:
            with self.assertRaisesRegex(ValueError, "1 MiB"):
                box.run(["true"], input="x" * (1024 * 1024 + 1))
            with self.assertRaisesRegex(ValueError, "UTF-8 text"):
                box.run(["true"], input=b"not text")
            popen.assert_not_called()

    def test_stdout_and_stderr_are_bounded_and_report_truncation(self):
        output = 1024 * 1024 + 100
        code = (
            "import os; data=b'x'*" + str(output) + "; "
            "os.write(1,data); os.write(2,data)"
        )
        with Sandbox() as box:
            result = box.run(["python3", "-c", code])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(result.stdout.encode("utf-8")), 1024 * 1024)
        self.assertEqual(len(result.stderr.encode("utf-8")), 1024 * 1024)
        self.assertTrue(result.stdout_truncated)
        self.assertTrue(result.stderr_truncated)
        self.assertTrue(result.output_truncated)

    def test_malformed_utf8_is_decoded_with_replacement(self):
        with Sandbox() as box:
            result = box.run(["python3", "-c", "import os; os.write(1,b'\\xff')"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "\ufffd")
        self.assertFalse(result.output_truncated)

    def test_closed_stdio_wait_does_not_busy_spin(self):
        launched = threading.Event()
        original_popen = subprocess.Popen

        def capture_process(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            launched.set()
            return process

        result, errors = [], []
        code = "import os,time; [os.close(fd) for fd in (0,1,2)]; time.sleep(2)"
        with Sandbox() as box, patch("app.sandbox_runtime.subprocess.Popen", side_effect=capture_process):
            def run():
                try:
                    result.append(box.run(["python3", "-c", code], timeout=3))
                except Exception as error:
                    errors.append(error)

            runner = threading.Thread(target=run)
            runner.start()
            self.assertTrue(launched.wait(3), "Bubblewrap did not start")
            time.sleep(0.4)
            cpu_start = time.process_time()
            runner.join(0.6)
            self.assertTrue(runner.is_alive(), "sandbox process exited before CPU sampling")
            cpu_used = time.process_time() - cpu_start
            runner.join(3)
        self.assertFalse(runner.is_alive(), "sandbox process did not finish")
        self.assertFalse(errors, errors)
        self.assertEqual(result[0].returncode, 0)
        self.assertLess(cpu_used, 0.3, f"empty-pipe wait used {cpu_used:.3f}s CPU")

    def test_selector_setup_failure_kills_and_reaps_sandbox(self):
        original_popen = subprocess.Popen
        launched = []

        def capture_process(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            launched.append(process)
            return process

        with Sandbox() as box, patch("app.sandbox_runtime.subprocess.Popen", side_effect=capture_process):
            with patch("app.sandbox_runtime.selectors.DefaultSelector", side_effect=OSError("synthetic selector failure")):
                with self.assertRaisesRegex(OSError, "synthetic selector failure"):
                    box.run(["python3", "-c", "import time; time.sleep(30)"])
        self.assertEqual(len(launched), 1)
        self.assertIsNotNone(launched[0].returncode)

    def test_timeout_kills_bubblewrap_process_group_and_descendants(self):
        original_popen = subprocess.Popen
        launched = []

        def capture_process(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            launched.append(process)
            return process

        code = (
            "import subprocess,time; "
            "subprocess.Popen(['python3','-c',\"import pathlib,time; time.sleep(1.5); pathlib.Path('/workspace/late').write_text('late')\"]); "
            "time.sleep(30)"
        )
        with Sandbox() as box:
            workspace = box.workspace
            with patch("app.sandbox_runtime.subprocess.Popen", side_effect=capture_process):
                with self.assertRaises(subprocess.TimeoutExpired):
                    box.run(["python3", "-c", code], timeout=1)
            time.sleep(1.7)
            self.assertFalse((workspace / "late").exists(), "timed-out descendant wrote into the workspace")
        self.assertEqual(len(launched), 1)
        self.assertIsNotNone(launched[0].returncode)
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            group_alive = False
            for entry in Path("/proc").iterdir():
                if not entry.name.isdigit():
                    continue
                try:
                    stat_fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
                    if int(stat_fields[2]) == launched[0].pid and stat_fields[0] != "Z":
                        group_alive = True
                        break
                except (OSError, ValueError, IndexError):
                    continue
            if not group_alive:
                break
            time.sleep(0.05)
        else:
            self.fail("Bubblewrap task descendants remained alive after timeout")


if __name__ == "__main__":
    unittest.main()
