"""A process-held lock marks the desktop Host as running, including after crashes."""
import fcntl
import os
import stat


def _open(config_path, create=False):
    path = config_path.with_name(config_path.name + ".host-session")
    flags = os.O_RDWR | os.O_NOFOLLOW | (os.O_CREAT if create else 0)
    fd = os.open(path, flags, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        os.close(fd)
        raise OSError("Unsafe Host session file.")
    return fd


def acquire(config_path):
    fd = _open(config_path, create=True)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise
    return fd


def running(config_path):
    try:
        fd = _open(config_path)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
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
