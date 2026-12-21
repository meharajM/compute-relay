"""Launch the desktop backend in an isolated profile and verify Host state."""

from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import queue
import subprocess
import sys
import tempfile
import threading
from urllib.request import Request, urlopen


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    token = "windows-host-smoke-token"
    with tempfile.TemporaryDirectory(prefix="relay-smoke-") as profile:
        env = {
            **os.environ,
            "HOME": profile,
            "USERPROFILE": profile,
            "APPDATA": str(Path(profile) / "AppData" / "Roaming"),
            "LOCALAPPDATA": str(Path(profile) / "AppData" / "Local"),
            "COMPUTE_RELAY_SESSION_TOKEN": token,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        child = subprocess.Popen(
            [sys.executable, "-B", str(root / "app" / "relay_app.py"),
             "--host", "127.0.0.1", "--port", "0", "--no-browser"],
            cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8",
        )
        ready_lines: queue.Queue[str] = queue.Queue()

        def read_ready() -> None:
            assert child.stdout is not None
            ready_lines.put(child.stdout.readline())

        reader = threading.Thread(target=read_ready, daemon=True)
        reader.start()
        try:
            line = ready_lines.get(timeout=20)
            if not line.startswith("COMPUTE_RELAY_READY="):
                child.wait(timeout=5)
                error = child.stderr.read() if child.stderr else ""
                raise RuntimeError(f"Host backend did not become ready: {line} {error}")
            port = json.loads(line.removeprefix("COMPUTE_RELAY_READY="))["port"]
            request = Request(
                f"http://127.0.0.1:{port}/api/state",
                headers={"X-Compute-Relay-Token": token},
            )
            with urlopen(request, timeout=5) as response:
                state = json.loads(response.read())
            expected_role = "worker" if platform.system() == "Linux" else "host"
            if (state.get("mode") != expected_role or
                    state.get("worker_mode_supported") is not (platform.system() == "Linux")):
                raise RuntimeError(f"Unexpected platform role state: {state}")
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
            for stream in (child.stdout, child.stderr):
                if stream is not None:
                    stream.close()


if __name__ == "__main__":
    main()
