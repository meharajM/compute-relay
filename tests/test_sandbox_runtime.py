from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import unittest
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
        with Sandbox() as box, patch("app.sandbox_runtime.shutil.which", return_value=None), patch("app.sandbox_runtime.subprocess.run") as run:
            with self.assertRaisesRegex(RuntimeError, "refusing host execution"):
                box.run(["true"])
            run.assert_not_called()

    def test_closed_sandbox_cannot_run(self):
        box = Sandbox()
        box.close()
        with self.assertRaisesRegex(RuntimeError, "closed"):
            box.run(["true"])


if __name__ == "__main__":
    unittest.main()
