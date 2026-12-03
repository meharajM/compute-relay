"""Linux task isolation primitive. Not yet connected to the Worker transport."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile


class Sandbox:
    """Create a private task workspace; callers may stage approved files only."""

    def __init__(self):
        if sys.platform != "linux":
            raise RuntimeError("This sandbox backend requires Linux")
        if not shutil.which("bwrap"):
            raise RuntimeError("Bubblewrap is required; refusing host execution")
        self.workspace = Path(tempfile.mkdtemp(prefix="compute-relay-task-")).resolve()
        self._workspace_fd = os.open(self.workspace, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)

    def run(self, argv: list[str], *, timeout: int = 60, input: str | None = None, gpu: bool = False):
        if self._workspace_fd is None:
            raise RuntimeError("Sandbox is closed")
        if not argv or any(not isinstance(item, str) or "\x00" in item for item in argv):
            raise ValueError("argv must contain nonempty command arguments without NUL")
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 3600:
            raise ValueError("timeout must be an integer between 1 and 3600")
        executable = shutil.which("bwrap")
        if not executable:
            raise RuntimeError("Bubblewrap is required; refusing host execution")
        command = [
            executable, "--unshare-all", "--unshare-user", "--die-with-parent", "--new-session",
            "--disable-userns", "--cap-drop", "ALL",
            "--ro-bind", "/usr", "/usr",
        ]
        for name in ("bin", "sbin", "lib", "lib64"):
            path = Path("/") / name
            if path.is_symlink():
                command += ["--symlink", os.readlink(path), str(path)]
            elif path.is_dir():
                command += ["--ro-bind", str(path), str(path)]
        command += [
            "--proc", "/proc", "--dev", "/dev", "--size", str(64 * 1024 * 1024), "--tmpfs", "/tmp",
            "--dir", "/home/relay", "--dir", "/etc",
            "--bind-fd", str(self._workspace_fd), "/workspace",
            "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
            "--setenv", "HOME", "/home/relay", "--setenv", "LANG", "C.UTF-8",
            "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
            "--chdir", "/workspace",
        ]
        if gpu:
            # Render nodes allow compute without the display server or full card devices.
            for node in sorted(Path("/dev/dri").glob("renderD*")):
                info = node.lstat()
                if node.is_symlink() or not stat.S_ISCHR(info.st_mode) or os.major(info.st_rdev) != 226:
                    raise RuntimeError("Unexpected GPU render node")
                command += ["--dev-bind", str(node), str(node)]
        return subprocess.run(
            [*command, "--", *argv], input=input, capture_output=True, text=True,
            timeout=timeout, check=False, close_fds=True, pass_fds=(self._workspace_fd,),
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
        )

    def close(self):
        if self._workspace_fd is not None:
            os.close(self._workspace_fd)
            self._workspace_fd = None
        # Retain the task workspace for result inspection; never clean up by HOME.

    def __enter__(self):
        return self

    def __exit__(self, *exception):
        self.close()
