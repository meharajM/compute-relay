"""A process-held lock marks the desktop Host as running, including after crashes."""
import os
import stat

from app.file_lock import acquire_exclusive_file_lock, exclusive_file_lock


def _open(config_path, create=False):
    path = config_path.with_name(config_path.name + ".host-session")
    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0) | (os.O_CREAT if create else 0)
    fd = os.open(path, flags, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or (os.name != "nt" and
            (info.st_uid != os.getuid() or info.st_mode & 0o077)):
        os.close(fd)
        raise OSError("Unsafe Host session file.")
    return fd


def acquire(config_path):
    fd = _open(config_path, create=True)
    try:
        acquire_exclusive_file_lock(fd, blocking=False)
    except OSError:
        os.close(fd)
        raise
    return fd


def running(config_path):
    try:
        fd = _open(config_path)
        try:
            try:
                with exclusive_file_lock(fd, blocking=False):
                    pass
            except BlockingIOError:
                return True
            return False
        finally:
            os.close(fd)
    except OSError:
        return False


def release(fd):
    if fd is not None:
        os.close(fd)
