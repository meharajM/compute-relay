"""Linux task isolation primitive. Not yet connected to the Worker transport."""

from __future__ import annotations

import os
from pathlib import Path
import selectors
import signal
import shutil
import stat
import subprocess
import sys
import tempfile
import time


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
        if input is not None and not isinstance(input, str):
            raise ValueError("input must be UTF-8 text no larger than 1 MiB")
        input_bytes = input.encode("utf-8") if input is not None else b""
        if len(input_bytes) > 1024 * 1024:
            raise ValueError("input must be UTF-8 text no larger than 1 MiB")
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
        captured = {"stdout": bytearray(), "stderr": bytearray()}
        truncated = {"stdout": False, "stderr": False}
        limit = 1024 * 1024
        selector = None
        finished = False
        process = subprocess.Popen(
            [*command, "--", *argv], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, close_fds=True, pass_fds=(self._workspace_fd,),
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}, start_new_session=True,
            bufsize=0,
        )
        try:
            selector = selectors.DefaultSelector()
            streams = {process.stdout: "stdout", process.stderr: "stderr"}
            for stream, name in streams.items():
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ, (name, None))
            if input_bytes:
                os.set_blocking(process.stdin.fileno(), False)
                selector.register(process.stdin, selectors.EVENT_WRITE, ("stdin", input_bytes))
            else:
                process.stdin.close()

            deadline = time.monotonic() + timeout
            timed_out = False
            while selector.get_map() or process.poll() is None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    timed_out = True
                    break
                if not selector.get_map():
                    try:
                        process.wait(timeout=min(remaining, 0.1))
                    except subprocess.TimeoutExpired:
                        pass
                    continue
                ready = selector.select(min(remaining, 0.1))
                if not ready:
                    continue
                for key, _ in ready:
                    stream = key.fileobj
                    name, payload = key.data
                    if name == "stdin":
                        try:
                            written = os.write(stream.fileno(), payload)
                            payload = payload[written:]
                        except BlockingIOError:
                            continue
                        except BrokenPipeError:
                            payload = b""
                        if payload:
                            selector.modify(stream, selectors.EVENT_WRITE, (name, payload))
                        else:
                            selector.unregister(stream)
                            stream.close()
                        continue
                    try:
                        chunk = os.read(stream.fileno(), 65536)
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selector.unregister(stream)
                        stream.close()
                        continue
                    output = captured[name]
                    keep = max(0, limit - len(output))
                    output.extend(chunk[:keep])
                    truncated[name] |= len(chunk) > keep
            if timed_out:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                time.sleep(0.2)
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            returncode = process.wait()
            if timed_out:
                for key in list(selector.get_map().values()):
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                finished = True
                raise subprocess.TimeoutExpired(
                    [*command, "--", *argv], timeout,
                    output=bytes(captured["stdout"]).decode("utf-8", "replace"),
                    stderr=bytes(captured["stderr"]).decode("utf-8", "replace"),
                )
            result = subprocess.CompletedProcess(
                [*command, "--", *argv], returncode,
                bytes(captured["stdout"]).decode("utf-8", "replace"),
                bytes(captured["stderr"]).decode("utf-8", "replace"),
            )
            result.stdout_truncated = truncated["stdout"]
            result.stderr_truncated = truncated["stderr"]
            result.output_truncated = any(truncated.values())
            finished = True
            return result
        finally:
            if not finished:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            if selector is not None:
                selector.close()
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream and not stream.closed:
                    stream.close()

    def close(self):
        if self._workspace_fd is not None:
            os.close(self._workspace_fd)
            self._workspace_fd = None
        # Retain the task workspace for result inspection; never clean up by HOME.

    def __enter__(self):
        return self

    def __exit__(self, *exception):
        self.close()
