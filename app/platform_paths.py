"""Per-user Relay paths that follow the native platform conventions."""

from __future__ import annotations

import os
from pathlib import Path


def _is_windows() -> bool:
    return os.name == "nt"


def config_directory() -> Path:
    if _is_windows():
        root = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
        return root / "Compute Relay"
    return Path.home() / ".config" / "compute-handoff"


def ssh_directory() -> Path:
    if _is_windows():
        root = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return root / "Compute Relay" / "ssh"
    return Path.home() / ".local" / "share" / "compute-relay" / "ssh"


def config_path() -> Path:
    return config_directory() / "config.json"
