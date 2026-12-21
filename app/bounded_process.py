"""Bounded subprocess pipe handling for platforms whose selectors cannot watch pipes."""

from __future__ import annotations

from dataclasses import dataclass
import os
import signal
import subprocess
import threading
import time
from typing import Callable, Sequence


@dataclass(frozen=True)
class BoundedProcessResult:
    returncode: int
    stdout: bytes
    stderr: bytes
    timed_out: bool = False
    oversized: bool = False
    abort_reason: str = ""
    error: str = ""


def run_bounded_process(
    command: Sequence[str],
    *,
    input_bytes: bytes | None,
    timeout: float,
    stdout_limit: int,
    stderr_limit: int,
    should_abort: Callable[[], str] | None = None,
) -> BoundedProcessResult:
    """Run one child while bounded reader/writer threads supervise its pipes."""
    options: dict = {
        "stdin": subprocess.PIPE if input_bytes is not None else subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "bufsize": 0,
    }
    if os.name == "nt":
        options["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        options["start_new_session"] = True
    process = subprocess.Popen(list(command), **options)

    output = {"stdout": bytearray(), "stderr": bytearray()}
    limits = {"stdout": stdout_limit, "stderr": stderr_limit}
    oversized = threading.Event()
    errors: list[str] = []
    output_lock = threading.Lock()

    def read_stream(name: str, stream) -> None:
        try:
            while True:
                chunk = os.read(stream.fileno(), 4096)
                if not chunk:
                    return
                with output_lock:
                    room = max(0, limits[name] - len(output[name]))
                    if len(chunk) > room:
                        oversized.set()
                    if room:
                        output[name].extend(chunk[:room])
        except (OSError, ValueError) as error:
            if not isinstance(error, OSError) or error.errno not in (9, 22):
                errors.append(f"Could not read subprocess {name}: {error}")

    def write_input() -> None:
        if process.stdin is None or input_bytes is None:
            return
        try:
            view = memoryview(input_bytes)
            offset = 0
            while offset < len(view):
                written = os.write(process.stdin.fileno(), view[offset:offset + 4096])
                if written <= 0:
                    return
                offset += written
        except (BrokenPipeError, OSError, ValueError):
            pass
        finally:
            try:
                process.stdin.close()
            except OSError:
                pass

    readers = [
        threading.Thread(target=read_stream, args=(name, stream), daemon=True,
                         name=f"relay-process-{name}")
        for name, stream in (("stdout", process.stdout), ("stderr", process.stderr))
    ]
    for thread in readers:
        thread.start()
    writer = None
    if input_bytes is not None:
        writer = threading.Thread(target=write_input, daemon=True, name="relay-process-stdin")
        writer.start()

    deadline = time.monotonic() + timeout
    abort_reason = ""
    timed_out = False

    def terminate() -> None:
        if process.poll() is not None:
            return
        try:
            if os.name == "nt":
                process.kill()
            else:
                os.killpg(process.pid, signal.SIGKILL)
        except (OSError, ProcessLookupError):
            try:
                process.kill()
            except (OSError, ProcessLookupError):
                pass

    try:
        while process.poll() is None:
            if oversized.is_set():
                break
            if should_abort is not None:
                try:
                    abort_reason = should_abort() or ""
                except Exception as error:
                    abort_reason = f"supervision-error:{error}"
                if abort_reason:
                    break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                break
            time.sleep(min(0.05, remaining))
    except BaseException:
        terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            terminate()
            process.wait()
        raise

    if process.poll() is None:
        terminate()
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        terminate()
        process.wait()

    if writer is not None:
        writer.join(timeout=2)
    for thread in readers:
        thread.join(timeout=2)
    for stream in (process.stdin, process.stdout, process.stderr):
        if stream is not None and not stream.closed:
            stream.close()

    return BoundedProcessResult(
        returncode=process.returncode if process.returncode is not None else -1,
        stdout=bytes(output["stdout"]),
        stderr=bytes(output["stderr"]),
        timed_out=timed_out,
        oversized=oversized.is_set(),
        abort_reason=abort_reason,
        error=errors[0] if errors else "",
    )
