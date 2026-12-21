"""Windows ACL checks for Relay's per-user SSH identity and config storage."""

from __future__ import annotations

import csv
import io
import os
from pathlib import Path
import shutil
import stat
import subprocess


def _system_tool(name: str) -> str:
    path = shutil.which(name)
    if path:
        return path
    root = os.environ.get("SystemRoot", r"C:\Windows")
    candidate = Path(root) / "System32" / name
    if candidate.is_file():
        return str(candidate)
    raise OSError(f"Windows system tool {name} was not found.")


def _current_user_sid() -> str:
    result = subprocess.run(
        [_system_tool("whoami.exe"), "/user", "/fo", "csv", "/nh"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5, check=False,
    )
    if result.returncode:
        raise OSError("Windows could not identify the current account for private Relay storage.")
    rows = list(csv.reader(io.StringIO(result.stdout)))
    if len(rows) != 1 or len(rows[0]) != 2 or not rows[0][1].startswith("S-"):
        raise OSError("Windows returned an invalid account identity for private Relay storage.")
    return rows[0][1]


def _run_icacls(path: Path, *arguments: str) -> None:
    result = subprocess.run(
        [_system_tool("icacls.exe"), str(path), *arguments],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, check=False,
    )
    if result.returncode:
        raise OSError("Could not apply the required Windows access controls to Relay storage.")


def _reject_reparse(path: Path, *, directory: bool) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        raise
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    if (getattr(info, "st_file_attributes", 0) & reparse or path.is_symlink() or
            (directory and not stat.S_ISDIR(info.st_mode)) or
            (not directory and not stat.S_ISREG(info.st_mode))):
        raise OSError(f"Relay private storage is not a regular {'directory' if directory else 'file'}: {path}")


def secure_user_private_path(path: str | os.PathLike[str], *, directory: bool = False) -> None:
    """Restrict one existing Relay path to the current Windows account only.

    Resetting first removes stale explicit entries, disabling inheritance drops
    access inherited from broader profile directories, and the final grant gives
    only the current user full control. All operations target the exact path.
    """
    if os.name != "nt":
        return
    target = Path(path)
    _reject_reparse(target, directory=directory)
    sid = _current_user_sid()
    _run_icacls(target, "/reset")
    _run_icacls(target, "/inheritance:r")
    permission = "(OI)(CI)F" if directory else "F"
    _run_icacls(target, "/grant:r", f"*{sid}:{permission}")

