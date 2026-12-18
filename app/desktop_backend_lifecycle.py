from __future__ import annotations

import os
import signal
import threading


def watch_desktop_parent(parent_pid: int, stop: threading.Event) -> None:
    """Stop the UI backend when its native desktop process disappears."""
    while not stop.wait(0.5):
        if os.getppid() != parent_pid:
            os.kill(os.getpid(), signal.SIGTERM)
            return
