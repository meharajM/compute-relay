from __future__ import annotations

import os
import pathlib
import selectors
import signal
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def process_is_running(pid: int) -> bool:
    result = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    state = result.stdout.strip()
    return bool(state) and not state.startswith("Z")


class DesktopBackendLifecycleTests(unittest.TestCase):
    def test_backend_exits_when_native_parent_disappears(self):
        wrapper = r'''import os, subprocess, sys, time
root = sys.argv[1]
child_code = r"""import threading, time
from app.desktop_backend_lifecycle import watch_desktop_parent
stop = threading.Event()
threading.Thread(target=watch_desktop_parent, args=(__import__('os').getppid(), stop), daemon=True).start()
print('BACKEND_READY', flush=True)
time.sleep(60)
"""
child = subprocess.Popen(
    [sys.executable, "-B", "-c", child_code], cwd=root, stdout=None, stderr=None,
)
print("BACKEND_PID=" + str(child.pid), flush=True)
time.sleep(60)
'''
        with tempfile.TemporaryDirectory(prefix="relay-parent-exit-") as profile:
            environment = os.environ.copy()
            environment["HOME"] = profile
            environment["XDG_CONFIG_HOME"] = profile
            parent = subprocess.Popen(
                [sys.executable, "-c", wrapper, str(ROOT)], cwd=ROOT, env=environment,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0,
            )
            backend_pid = None
            output_lines = []
            pending_output = b""
            selector = selectors.DefaultSelector()
            selector.register(parent.stdout, selectors.EVENT_READ)
            try:
                deadline = time.monotonic() + 10
                ready = False
                while time.monotonic() < deadline:
                    if not selector.select(timeout=max(0, deadline - time.monotonic())):
                        break
                    pending_output += os.read(parent.stdout.fileno(), 4096)
                    while b"\n" in pending_output:
                        raw_line, pending_output = pending_output.split(b"\n", 1)
                        line = raw_line.decode("utf-8", errors="replace").strip()
                        output_lines.append(line)
                        if line.startswith("BACKEND_PID="):
                            backend_pid = int(line.split("=", 1)[1])
                        elif line == "BACKEND_READY":
                            ready = True
                    if ready and backend_pid is not None:
                        break
                self.assertTrue(ready, f"the isolated backend did not start; output: {output_lines!r}")
                self.assertIsNotNone(backend_pid)
                self.assertTrue(process_is_running(backend_pid))

                parent.send_signal(signal.SIGKILL)
                parent.wait(timeout=3)
                deadline = time.monotonic() + 6
                while time.monotonic() < deadline and process_is_running(backend_pid):
                    time.sleep(0.1)
                self.assertFalse(process_is_running(backend_pid), "the backend outlived its desktop parent")
            finally:
                selector.close()
                if parent.stdout is not None:
                    parent.stdout.close()
                if parent.poll() is None:
                    parent.kill()
                    parent.wait(timeout=3)
                if backend_pid is not None and process_is_running(backend_pid):
                    os.kill(backend_pid, signal.SIGKILL)

    def test_relay_app_wires_parent_watch_to_the_native_process_identity(self):
        relay_app = (ROOT / "app" / "relay_app.py").read_text(encoding="utf-8")
        desktop_main = (ROOT / "desktop-app" / "main.js").read_text(encoding="utf-8")
        self.assertIn("from app.desktop_backend_lifecycle import watch_desktop_parent", relay_app)
        self.assertIn("target=watch_desktop_parent", relay_app)
        self.assertIn('os.environ.get("COMPUTE_RELAY_PARENT_PID")', relay_app)
        self.assertIn('COMPUTE_RELAY_PARENT_PID: String(process.pid)', desktop_main)


if __name__ == "__main__":
    unittest.main()
