"""Safe, serialized reads and writes for user-owned JSON configuration."""

from __future__ import annotations

from contextlib import contextmanager
import errno
import json
import os
from pathlib import Path
import stat
import tempfile

from app.file_lock import exclusive_file_lock
from app.windows_security import secure_user_private_path


@contextmanager
def config_lock(path: Path):
    path = Path(path)
    if path.is_symlink():
        raise ValueError(f"Refusing to update symlinked configuration: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        secure_user_private_path(path.parent, directory=True)
    lock_path = path.with_name(path.name + ".lock")
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(lock_path, flags, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"Configuration lock is not a regular file: {lock_path}")
        if os.name != "nt":
            os.fchmod(fd, 0o600)
        else:
            secure_user_private_path(lock_path)
        with exclusive_file_lock(fd):
            if path.is_symlink():
                raise ValueError(f"Refusing to update symlinked configuration: {path}")
            if os.name == "nt" and path.exists():
                secure_user_private_path(path)
            yield
    finally:
        os.close(fd)


def read_json_object(path: Path) -> dict:
    path = Path(path)
    if path.is_symlink():
        raise ValueError(f"Refusing to read symlinked configuration: {path}")
    if os.name == "nt":
        path.parent.mkdir(parents=True, exist_ok=True)
        secure_user_private_path(path.parent, directory=True)
        if path.exists():
            secure_user_private_path(path)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return {}
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ValueError(f"Refusing to read symlinked configuration: {path}") from error
        raise
    with os.fdopen(fd, "r", encoding="utf-8") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError(f"Configuration is not a regular file: {path}")
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError(f"Configuration root must be a JSON object: {path}")
    return data


def atomic_write_text(path: Path, text: str, mode: int | None = None) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError(f"Refusing to replace symlinked configuration: {path}")
    if mode is None:
        mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name != "nt":
            os.chmod(temporary, mode)
        else:
            secure_user_private_path(temporary)
        if path.is_symlink():
            raise ValueError(f"Refusing to replace symlinked configuration: {path}")
        os.replace(temporary, path)
        if os.name != "nt":
            directory_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def atomic_write_json(path: Path, data: dict, mode: int | None = None) -> None:
    if not isinstance(data, dict):
        raise ValueError("Configuration root must be a JSON object")
    atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n", mode)
