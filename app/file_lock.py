"""Cross-process exclusive file locks for Relay's small state files."""

from __future__ import annotations

from contextlib import contextmanager
import errno
import os
import time


def acquire_exclusive_file_lock(fd: int, *, blocking: bool = True) -> None:
    """Acquire byte zero using the native OS primitive."""
    if os.name == "nt":
        import msvcrt

        # Windows byte-range locks cannot lock past EOF. Keep one stable byte in
        # the private lock file; this is metadata, not application state.
        if os.fstat(fd).st_size == 0:
            os.lseek(fd, 0, os.SEEK_SET)
            os.write(fd, b"\0")
            os.fsync(fd)
        while True:
            os.lseek(fd, 0, os.SEEK_SET)
            try:
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                return
            except OSError as error:
                if not blocking:
                    raise BlockingIOError(errno.EWOULDBLOCK, "File is already locked") from error
                if error.errno not in (errno.EACCES, errno.EDEADLK, errno.EAGAIN, errno.EWOULDBLOCK):
                    raise
                time.sleep(0.05)
        return

    import fcntl

    operation = fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB)
    fcntl.flock(fd, operation)


def release_exclusive_file_lock(fd: int) -> None:
    """Release byte zero."""
    if os.name == "nt":
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        return
    import fcntl

    fcntl.flock(fd, fcntl.LOCK_UN)


@contextmanager
def exclusive_file_lock(fd: int, *, blocking: bool = True):
    acquire_exclusive_file_lock(fd, blocking=blocking)
    try:
        yield
    finally:
        release_exclusive_file_lock(fd)
