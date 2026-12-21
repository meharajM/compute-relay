"""Linux task isolation primitive. Not yet connected to the Worker transport."""

from __future__ import annotations

import os
from concurrent.futures import CancelledError
from contextlib import ExitStack
from pathlib import Path
import re
import selectors
import stat
import subprocess
import sys
import threading
import time
import uuid

from app.sandbox_policy import task_policy

try:
    import pwd
except ImportError:  # The Linux-only Worker service is unavailable on Windows.
    pwd = None


MANAGER_SUBGROUP = "manager"
SERVICE_CGROUP = f"/system.slice/compute-relay-worker.service/{MANAGER_SUBGROUP}"
CGROUP_CONTROLLERS = ("cpu", "memory", "pids")
TASK_LIMITS = {
    "cpu.max": "200000 100000",  # 2 CPUs
    "memory.max": str(4 * 1024 * 1024 * 1024),
    "memory.swap.max": "0",
    "memory.oom.group": "1",
    "pids.max": "256",
}
CGROUP_EMPTY_TIMEOUT = 5
BUBBLEWRAP = Path("/usr/bin/bwrap")
BUBBLEWRAP_VERSION = b"bubblewrap 0.9.0"
# A systemd tmpfs at tasks/ must use the service UID/GID and mode 0700.
TASK_STORAGE_ROOT = Path("/var/lib/compute-relay-worker")
TASK_TMPFS_SIZE = 2 * 1024 * 1024 * 1024
TASK_TMPFS_INODES = 65536
TASK_ID_RE = r"[0-9a-f]{32}"
TASK_SUBDIRECTORIES = ("workspace", "tmp", "home", "dev-shm")
TASK_RESULT_NAME = ".compute-relay-result"
TASK_RESULT_MAX_BYTES = 1024 * 1024
_DIRECTORY_FLAGS = (os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) |
                    getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0))
_LAUNCHER_CODE = (
    "import os,sys; fd=int(sys.argv[1]); ready=os.read(fd,1); os.close(fd); "
    "sys.exit(125) if ready != b'1' else os.execv(sys.argv[2],sys.argv[2:])"
)
_TASK_RUN_LOCK = threading.Lock()
_TASK_STORAGE_LOCK = threading.Lock()


def _verify_directory(
    info, *, owner_uid: int, owner_gid: int, mode: int, device: int | None = None,
) -> None:
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != owner_uid or info.st_gid != owner_gid or
            stat.S_IMODE(info.st_mode) != mode or (device is not None and info.st_dev != device)):
        raise RuntimeError("Relay task storage has an unexpected owner, mode, type, or device.")


def _open_storage_root(owner_uid: int, owner_gid: int) -> int:
    parts = TASK_STORAGE_ROOT.parts
    if (not TASK_STORAGE_ROOT.is_absolute() or len(parts) < 2 or
            any(part in (".", "..") for part in parts[1:])):
        raise RuntimeError("Relay task storage path is invalid.")
    current = os.open("/", _DIRECTORY_FLAGS)
    try:
        root_info = os.fstat(current)
        if not stat.S_ISDIR(root_info.st_mode) or root_info.st_uid != 0 or root_info.st_mode & 0o022:
            raise RuntimeError("Relay task storage path has an unsafe root.")
        for index, part in enumerate(parts[1:]):
            child = os.open(part, _DIRECTORY_FLAGS, dir_fd=current)
            try:
                info = os.fstat(child)
                is_state_directory = index == len(parts[1:]) - 1
                if is_state_directory:
                    _verify_directory(info, owner_uid=owner_uid, owner_gid=owner_gid, mode=0o700)
                else:
                    safe_owner = info.st_uid in (0, owner_uid)
                    sticky_root_dir = info.st_uid == 0 and bool(info.st_mode & stat.S_ISVTX)
                    if (not stat.S_ISDIR(info.st_mode) or not safe_owner or
                            (info.st_mode & 0o022 and not sticky_root_dir)):
                        raise RuntimeError("Relay task storage path contains an unsafe parent directory.")
            except Exception:
                os.close(child)
                raise
            os.close(current)
            current = child
        return current
    except Exception:
        os.close(current)
        raise


def _open_task_directory(
    parent_fd: int, name: str, *, owner_uid: int, owner_gid: int, device: int | None,
) -> int:
    descriptor = os.open(name, _DIRECTORY_FLAGS, dir_fd=parent_fd)
    try:
        _verify_directory(
            os.fstat(descriptor), owner_uid=owner_uid, owner_gid=owner_gid, mode=0o700, device=device,
        )
        return descriptor
    except Exception:
        os.close(descriptor)
        raise


def _verify_task_tmpfs(tasks_fd: int) -> None:
    # Match the open descriptor to its mount even if another mount covers the path.
    fdinfo = Path(f"/proc/self/fdinfo/{tasks_fd}").read_text(encoding="ascii")
    mount_id = next((line[7:].strip() for line in fdinfo.splitlines() if line.startswith("mnt_id:")), "")
    with Path("/proc/self/mountinfo").open(encoding="ascii", errors="surrogateescape") as mounts:
        for line in mounts:
            if line.partition(" ")[0] != mount_id:
                continue
            before, _, after = line.partition(" - ")
            mount, filesystem = before.split(), after.split()
            if (len(mount) < 6 or len(filesystem) != 3 or
                    mount[3:5] != ["/", str(TASK_STORAGE_ROOT / "tasks")] or filesystem[0] != "tmpfs"):
                break
            options = set(mount[5].split(","))
            if ({"rw", "nodev", "nosuid"} <= options and "noexec" not in options and
                    {"rw", "noswap"} <= set(filesystem[2].split(","))):
                usage = os.fstatvfs(tasks_fd)
                if (0 < usage.f_blocks * usage.f_frsize <= TASK_TMPFS_SIZE and
                        0 < usage.f_files <= TASK_TMPFS_INODES):
                    return
            break
    raise RuntimeError("Relay task storage must be a writable, executable tmpfs with the required limits and mount options.")


def _open_task_storage(owner_uid: int, owner_gid: int) -> int:
    state_fd = _open_storage_root(owner_uid, owner_gid)
    try:
        tasks_fd = _open_task_directory(
            state_fd, "tasks", owner_uid=owner_uid, owner_gid=owner_gid, device=None,
        )
    finally:
        os.close(state_fd)
    try:
        _verify_task_tmpfs(tasks_fd)
        return tasks_fd
    except Exception:
        os.close(tasks_fd)
        raise


def _remove_directory_contents(directory_fd: int, *, owner_uid: int, owner_gid: int, device: int) -> None:
    for name in os.listdir(directory_fd):
        info = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
        if info.st_uid != owner_uid or info.st_gid != owner_gid or info.st_dev != device:
            raise RuntimeError("Relay task storage contains an unexpected owner, group, or device.")
        if stat.S_ISDIR(info.st_mode):
            os.chmod(name, 0o700, dir_fd=directory_fd, follow_symlinks=False)
            child_fd = os.open(name, _DIRECTORY_FLAGS, dir_fd=directory_fd)
            try:
                opened = os.fstat(child_fd)
                if (opened.st_dev != info.st_dev or opened.st_ino != info.st_ino or
                        opened.st_uid != owner_uid or opened.st_gid != owner_gid):
                    raise RuntimeError("Relay task storage changed during cleanup.")
                _remove_directory_contents(child_fd, owner_uid=owner_uid, owner_gid=owner_gid, device=device)
            finally:
                os.close(child_fd)
            current = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
            if not stat.S_ISDIR(current.st_mode) or current.st_dev != info.st_dev or current.st_ino != info.st_ino:
                raise RuntimeError("Relay task storage changed during cleanup.")
            os.rmdir(name, dir_fd=directory_fd)
        else:
            os.unlink(name, dir_fd=directory_fd)


def _create_task_workspace() -> tuple[str, Path, dict[str, int]]:
    with _TASK_STORAGE_LOCK:
        return _create_task_workspace_locked()


def _create_task_workspace_locked() -> tuple[str, Path, dict[str, int]]:
    owner_uid = os.geteuid()
    owner_gid = os.getegid()
    tasks_fd = _open_task_storage(owner_uid, owner_gid)
    task_fd = -1
    task_fds = {}
    task_id = None
    try:
        tasks_device = os.fstat(tasks_fd).st_dev
        if os.listdir(tasks_fd):
            raise RuntimeError("An undeleted Relay task workspace already exists.")
        for _ in range(8):
            task_id = uuid.uuid4().hex
            try:
                os.mkdir(task_id, 0o700, dir_fd=tasks_fd)
                break
            except FileExistsError:
                task_id = None
        if task_id is None:
            raise RuntimeError("Could not allocate a unique Relay task workspace.")
        task_fd = _open_task_directory(
            tasks_fd, task_id, owner_uid=owner_uid, owner_gid=owner_gid, device=tasks_device,
        )
        for name in TASK_SUBDIRECTORIES:
            os.mkdir(name, 0o700, dir_fd=task_fd)
            task_fds[name] = _open_task_directory(
                task_fd, name, owner_uid=owner_uid, owner_gid=owner_gid, device=tasks_device,
            )
        return task_id, TASK_STORAGE_ROOT / "tasks" / task_id / "workspace", task_fds
    except Exception:
        for descriptor in task_fds.values():
            os.close(descriptor)
        task_fds.clear()
        if task_fd >= 0:
            try:
                _remove_directory_contents(
                    task_fd, owner_uid=owner_uid, owner_gid=owner_gid, device=os.fstat(task_fd).st_dev,
                )
            except OSError:
                pass
            except RuntimeError:
                pass
            os.close(task_fd)
            task_fd = -1
            if task_id is not None:
                try:
                    os.rmdir(task_id, dir_fd=tasks_fd)
                except OSError:
                    pass
        raise
    finally:
        if task_fd >= 0:
            os.close(task_fd)
        os.close(tasks_fd)


def _delete_task_workspace(task_id: str) -> None:
    """Remove one workspace using only validated, descriptor-relative paths."""
    if not isinstance(task_id, str) or re.fullmatch(TASK_ID_RE, task_id) is None:
        raise ValueError("task_id must be a 128-bit lowercase hex ID.")
    with _TASK_STORAGE_LOCK:
        owner_uid = os.geteuid()
        owner_gid = os.getegid()
        tasks_fd = _open_task_storage(owner_uid, owner_gid)
        task_fd = -1
        try:
            tasks_device = os.fstat(tasks_fd).st_dev
            task_fd = _open_task_directory(
                tasks_fd, task_id, owner_uid=owner_uid, owner_gid=owner_gid, device=tasks_device,
            )
            workspace_info = os.stat("workspace", dir_fd=task_fd, follow_symlinks=False)
            if (not stat.S_ISDIR(workspace_info.st_mode) or workspace_info.st_uid != owner_uid or
                    workspace_info.st_gid != owner_gid or workspace_info.st_dev != tasks_device):
                raise RuntimeError("Relay task workspace has an unexpected owner, group, type, or device.")
            _remove_directory_contents(
                task_fd, owner_uid=owner_uid, owner_gid=owner_gid, device=tasks_device,
            )
            os.close(task_fd)
            task_fd = -1
            os.rmdir(task_id, dir_fd=tasks_fd)
        finally:
            if task_fd >= 0:
                os.close(task_fd)
            os.close(tasks_fd)


class CgroupRoot:
    """The unit's delegated cgroup-v2 root; systemd owns its controller settings."""

    def __init__(self, path: Path, manager: Path):
        self.path = Path(path)
        self.manager = Path(manager)

    @classmethod
    def for_current_service(
        cls, proc_cgroup: Path = Path("/proc/self/cgroup"),
        cgroup_mount: Path = Path("/sys/fs/cgroup"),
    ) -> CgroupRoot:
        if pwd is None:
            raise RuntimeError("The Linux Worker cgroup service is unavailable on this platform.")
        try:
            entries = [
                line[3:] for line in proc_cgroup.read_text(encoding="utf-8").splitlines()
                if line.startswith("0::")
            ]
        except OSError as error:
            raise RuntimeError("Could not read the Worker cgroup membership.") from error
        if len(entries) != 1:
            raise RuntimeError("Unified cgroup v2 is required for Worker task limits.")
        if entries[0] != SERVICE_CGROUP:
            raise RuntimeError("Worker service is not running in its fixed delegated manager subgroup.")
        try:
            service_uid = pwd.getpwnam("compute-relay").pw_uid
        except KeyError as error:
            raise RuntimeError("The dedicated compute-relay service account is unavailable.") from error
        if os.geteuid() != service_uid:
            raise RuntimeError("Worker service must run as the dedicated compute-relay account.")
        root = Path(cgroup_mount) / "system.slice/compute-relay-worker.service"
        result = cls(root, root / MANAGER_SUBGROUP)
        result.validate()
        return result

    def validate(self) -> None:
        available = set(self._tokens(self.path / "cgroup.controllers"))
        if missing := set(CGROUP_CONTROLLERS) - available:
            raise RuntimeError(f"Required cgroup v2 controllers unavailable: {', '.join(sorted(missing))}.")
        if self._tokens(self.path / "cgroup.procs"):
            raise RuntimeError("Worker unit cgroup must be empty before task controllers are used.")
        if str(os.getpid()) not in self._tokens(self.manager / "cgroup.procs"):
            raise RuntimeError("Worker process is not in the delegated manager subgroup.")
        if (
            not os.access(self.path, os.W_OK)
            or not os.access(self.path / "cgroup.procs", os.W_OK)
        ):
            raise RuntimeError("Worker cannot create task cgroups in its delegated unit subtree.")
        subtree_control = self.path / "cgroup.subtree_control"
        enabled = set(self._tokens(subtree_control))
        if missing := set(CGROUP_CONTROLLERS) - enabled:
            try:
                subtree_control.write_text(" ".join(f"+{controller}" for controller in sorted(missing)), encoding="ascii")
            except OSError as error:
                raise RuntimeError("Could not enable the delegated Worker task controllers.") from error

    @staticmethod
    def _tokens(path: Path) -> list[str]:
        try:
            return path.read_text(encoding="ascii").split()
        except OSError as error:
            raise RuntimeError(f"Could not read delegated cgroup control: {path.name}.") from error

    def create_task(self, workspace_id: str | None = None) -> TaskCgroup:
        if workspace_id is not None and (
            not isinstance(workspace_id, str) or re.fullmatch(TASK_ID_RE, workspace_id) is None
        ):
            raise ValueError("workspace_id must be a 128-bit lowercase hex ID.")
        path = self.path / f"task-{uuid.uuid4().hex}"
        try:
            path.mkdir(mode=0o700)
            task = TaskCgroup(path, workspace_id)
            task.configure()
            return task
        except Exception:
            try:
                path.rmdir()
            except OSError:
                pass
            raise


class TaskCgroup:
    def __init__(self, path: Path, workspace_id: str | None = None):
        self.path = Path(path)
        self.workspace_id = workspace_id
        self._empty = False
        self._removed = False
        self._state_lock = threading.Lock()

    @property
    def empty(self) -> bool:
        with self._state_lock:
            return self._empty

    @property
    def removed(self) -> bool:
        with self._state_lock:
            return self._removed

    def configure(self) -> None:
        kill_control = self.path / "cgroup.kill"
        if not kill_control.is_file() or not os.access(kill_control, os.W_OK):
            raise RuntimeError("Kernel cgroup.kill support is required for task cleanup.")
        for name, value in TASK_LIMITS.items():
            control = self.path / name
            if not control.is_file() or not os.access(control, os.W_OK):
                raise RuntimeError(f"Task cgroup limit is unavailable: {name}.")
            try:
                control.write_text(value + "\n", encoding="ascii")
            except OSError as error:
                raise RuntimeError(f"Could not set task cgroup limit: {name}.") from error

    def add_process(self, pid: int) -> None:
        with self._state_lock:
            if self._empty or self._removed:
                raise RuntimeError("Task cgroup no longer accepts processes.")
            try:
                (self.path / "cgroup.procs").write_text(f"{pid}\n", encoding="ascii")
            except OSError as error:
                raise RuntimeError("Could not place the task launcher in its cgroup.") from error

    def kill(self) -> None:
        try:
            (self.path / "cgroup.kill").write_text("1\n", encoding="ascii")
        except OSError as error:
            raise RuntimeError("Could not kill the task cgroup.") from error

    def wait_empty(self) -> None:
        deadline = time.monotonic() + CGROUP_EMPTY_TIMEOUT
        events = self.path / "cgroup.events"
        while True:
            with self._state_lock:
                if self._removed:
                    raise RuntimeError("Task cgroup was already removed.")
                try:
                    values = dict(line.split() for line in events.read_text(encoding="ascii").splitlines())
                except (OSError, ValueError) as error:
                    raise RuntimeError("Could not read task cgroup state.") from error
                if values.get("populated") == "0":
                    self._empty = True
                    return
            if time.monotonic() >= deadline:
                raise RuntimeError("Task cgroup did not become empty after SIGKILL.")
            time.sleep(0.01)

    def remove(self) -> None:
        with self._state_lock:
            if self._removed:
                raise RuntimeError("Task cgroup was already removed.")
            if not self._empty:
                raise RuntimeError("Task cgroup must be empty before removal.")
            try:
                self.path.rmdir()
            except OSError as error:
                raise RuntimeError("Could not remove the empty task cgroup.") from error
            self._removed = True


def _bubblewrap_path() -> str:
    try:
        info = BUBBLEWRAP.lstat()
    except OSError as error:
        raise RuntimeError("Bubblewrap is required; refusing host execution") from error
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o6022 or
            not os.access(BUBBLEWRAP, os.X_OK)):
        raise RuntimeError("Bubblewrap must be a trusted, unprivileged system executable.")
    return str(BUBBLEWRAP)


def validate_bubblewrap_version() -> None:
    result = subprocess.run(
        [_bubblewrap_path(), "--version"], capture_output=True, timeout=5,
        env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
    )
    if result.returncode or result.stdout.strip() != BUBBLEWRAP_VERSION:
        raise RuntimeError(f"Worker requires {BUBBLEWRAP_VERSION.decode('ascii')}.")


def validate_worker_sandbox() -> None:
    """Exercise the task boundary from the managed service before announcing readiness."""
    validate_bubblewrap_version()
    namespaces = ("mnt", "pid", "ipc", "user", "net")
    host_namespaces = [os.readlink(f"/proc/self/ns/{name}") for name in namespaces]
    probe = """import errno, os, pathlib, pwd, socket, sys
for name, outside in zip(('mnt', 'pid', 'ipc', 'user', 'net'), sys.argv[1:]):
    if os.readlink('/proc/self/ns/' + name) == outside:
        raise RuntimeError('Worker namespace is shared: ' + name)
try:
    socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, socket.NETLINK_ROUTE).close()
except OSError as error:
    if error.errno != errno.EAFNOSUPPORT:
        raise
else:
    raise RuntimeError('Worker task socket filter is missing.')
if pwd.getpwuid(os.getuid()).pw_dir != '/home/relay':
    raise RuntimeError('Worker task identity is missing.')
paths = [pathlib.Path(path) for path in ('/workspace', '/tmp', '/home/relay', '/dev/shm')]
if len({path.stat().st_dev for path in paths}) != 1:
    raise RuntimeError('Worker writable paths do not share the task mount.')
for path in paths:
    (path / 'readiness').write_bytes(b'ready')
"""
    with Sandbox() as sandbox:
        try:
            result = sandbox.run(["/usr/bin/python3", "-I", "-S", "-c", probe, *host_namespaces], timeout=10)
            if result.returncode:
                raise RuntimeError(f"Worker sandbox readiness probe failed: {result.stderr.strip()[:1024]}")
        finally:
            sandbox.delete_workspace()


def _launch_in_cgroup(command: list[str], task: TaskCgroup, *, pass_fds: tuple[int, ...], env: dict[str, str]):
    gate_read, gate_write = os.pipe()
    process = None
    try:
        process = subprocess.Popen(
            [sys.executable, "-B", "-I", "-S", "-c", _LAUNCHER_CODE, str(gate_read), *command],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            close_fds=True, pass_fds=(*pass_fds, gate_read), env=env, start_new_session=True,
            bufsize=0,
        )
        os.close(gate_read)
        gate_read = -1
        task.add_process(process.pid)
        if process.poll() is not None or os.write(gate_write, b"1") != 1:
            raise RuntimeError("Trusted task launcher exited before entering its cgroup.")
        return process
    except Exception:
        if process is not None:
            if process.poll() is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
            try:
                process.wait()
            finally:
                for stream in (process.stdin, process.stdout, process.stderr):
                    if stream and not stream.closed:
                        stream.close()
        raise
    finally:
        if gate_read >= 0:
            os.close(gate_read)
        os.close(gate_write)


def _cleanup_task_cgroup(task: TaskCgroup, process: subprocess.Popen | None) -> None:
    error = None
    cgroup_killed = False
    try:
        task.kill()
        cgroup_killed = True
    except Exception as caught:
        error = caught
    if process is not None:
        if not cgroup_killed:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            except OSError as caught:
                error = error or caught
        try:
            process.wait(timeout=CGROUP_EMPTY_TIMEOUT)
        except subprocess.TimeoutExpired as caught:
            error = error or caught
            try:
                process.kill()
            except ProcessLookupError:
                pass
            except OSError as kill_error:
                error = error or kill_error
            try:
                process.wait(timeout=CGROUP_EMPTY_TIMEOUT)
            except Exception as wait_error:
                error = error or wait_error
        except Exception as caught:
            error = error or caught
    try:
        task.wait_empty()
    except Exception as caught:
        # Let systemd's KillMode=control-group reap descendants before restart.
        try:
            os.write(2, b"Worker task cgroup is not confirmed empty; terminating the service.\n")
        except OSError:
            pass
        os._exit(1)
        raise RuntimeError("Worker must exit because task cleanup could not be verified.") from caught
    try:
        task.remove()
    except Exception as caught:
        error = error or caught
    if error is not None:
        raise error


class Sandbox:
    """Create a private task workspace; callers may stage approved files only."""

    def __init__(self):
        if sys.platform != "linux":
            raise RuntimeError("This sandbox backend requires Linux")
        _bubblewrap_path()
        self._cgroups = CgroupRoot.for_current_service()
        self.task_id, self.workspace, self._task_fds = _create_task_workspace()
        self._workspace_fd = self._task_fds["workspace"]
        self._task_started = False
        self._latest_task_cgroup = None
        self._workspace_deleted = False

    def run(self, argv: list[str], *, timeout: int = 60, input: str | None = None,
            gpu: bool = False, cancel: threading.Event | None = None):
        if not _TASK_RUN_LOCK.acquire(blocking=False):
            raise RuntimeError("A Worker task is already running.")
        try:
            if self._workspace_deleted:
                raise RuntimeError("Sandbox is closed because its workspace was deleted.")
            if self._workspace_fd is None:
                raise RuntimeError("Sandbox is closed.")
            return self._run_task(argv, timeout=timeout, input=input, gpu=gpu, cancel=cancel)
        finally:
            _TASK_RUN_LOCK.release()

    def _run_task(self, argv: list[str], *, timeout: int, input: str | None, gpu: bool,
                  cancel: threading.Event | None):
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
        if cancel is not None and cancel.is_set():
            raise CancelledError("Sandbox task was cancelled before launch.")
        command = [
            _bubblewrap_path(), "--unshare-all", "--unshare-user", "--die-with-parent", "--new-session",
            "--disable-userns", "--cap-drop", "ALL",
        ]
        for directory in ("/usr/bin", "/usr/lib", "/usr/lib64", "/usr/include", "/usr/share/locale",
                          "/usr/share/git-core", "/usr/share/zoneinfo"):
            if Path(directory).is_dir():
                command += ["--ro-bind", directory, directory]
        for name in ("bin", "sbin", "lib", "lib64"):
            path = Path("/") / name
            if path.is_symlink():
                command += ["--symlink", os.readlink(path), str(path)]
            elif path.is_dir():
                command += ["--ro-bind", str(path), str(path)]
        command += [
            "--proc", "/proc", "--dir", "/dev",
            "--dir", "/tmp",
            "--bind-fd", str(self._task_fds["tmp"]), "/tmp",
            "--dir", "/home/relay",
            "--bind-fd", str(self._task_fds["home"]), "/home/relay",
            "--dir", "/etc",
            "--bind-fd", str(self._workspace_fd), "/workspace",
            "--bind-fd", str(self._task_fds["dev-shm"]), "/dev/shm",
            "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
            "--setenv", "HOME", "/home/relay", "--setenv", "LANG", "C.UTF-8",
            "--setenv", "TMPDIR", "/tmp", "--setenv", "USER", "relay", "--setenv", "LOGNAME", "relay",
            "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
            "--chdir", "/workspace",
        ]
        for device in ("null", "zero", "full", "random", "urandom"):
            path = f"/dev/{device}"
            command += ["--dev-bind", path, path]
        for name, target in (("fd", "/proc/self/fd"), ("stdin", "/proc/self/fd/0"),
                             ("stdout", "/proc/self/fd/1"), ("stderr", "/proc/self/fd/2")):
            command += ["--symlink", target, f"/dev/{name}"]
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
        process = None
        task = self._cgroups.create_task(self.task_id)
        # A returned cgroup is the point at which the old no-live-task proof expires.
        self._task_started = True
        self._latest_task_cgroup = None
        try:
            with ExitStack() as resources:
                policy_args, policy_fds = task_policy(resources)
                # These remounts are non-recursive, so task-storage bind mounts stay writable.
                task_command = [
                    *command, *policy_args,
                    "--remount-ro", "/proc", "--remount-ro", "/", "--", *argv,
                ]
                process = _launch_in_cgroup(
                    task_command, task, pass_fds=(*self._task_fds.values(), *policy_fds),
                    env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                )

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
                if cancel is not None and cancel.is_set():
                    raise CancelledError("Sandbox task was cancelled.")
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
                raise subprocess.TimeoutExpired(
                    argv, timeout,
                    output=bytes(captured["stdout"]).decode("utf-8", "replace"),
                    stderr=bytes(captured["stderr"]).decode("utf-8", "replace"),
                )
            result = subprocess.CompletedProcess(
                argv, process.wait(),
                bytes(captured["stdout"]).decode("utf-8", "replace"),
                bytes(captured["stderr"]).decode("utf-8", "replace"),
            )
            result.stdout_truncated = truncated["stdout"]
            result.stderr_truncated = truncated["stderr"]
            result.output_truncated = any(truncated.values())
            return result
        finally:
            try:
                if selector is not None:
                    selector.close()
                if process is not None:
                    for stream in (process.stdin, process.stdout, process.stderr):
                        if stream and not stream.closed:
                            stream.close()
            finally:
                try:
                    _cleanup_task_cgroup(task, process)
                finally:
                    if task.empty and task.removed and task.workspace_id == self.task_id:
                        self._latest_task_cgroup = task

    def _has_removed_task_cgroup(self) -> bool:
        task = self._latest_task_cgroup
        return (isinstance(task, TaskCgroup) and task.workspace_id == self.task_id and
                task.empty and task.removed)

    def read_result_artifact(self) -> bytes:
        """Read the fixed, opaque result after the latest task cgroup was removed."""
        if not _TASK_RUN_LOCK.acquire(blocking=False):
            raise RuntimeError("Cannot read a result while a Worker task is running.")
        try:
            workspace_fd = self._workspace_fd
            if workspace_fd is None:
                raise RuntimeError("Sandbox workspace is closed.")
            if not self._has_removed_task_cgroup():
                raise RuntimeError("Result reading requires the latest removed task cgroup.")
            workspace = os.fstat(workspace_fd)
            entry = os.stat(TASK_RESULT_NAME, dir_fd=workspace_fd, follow_symlinks=False)
            if (not stat.S_ISREG(entry.st_mode) or entry.st_nlink != 1 or
                    (entry.st_uid, entry.st_gid, entry.st_dev) !=
                    (workspace.st_uid, workspace.st_gid, workspace.st_dev)):
                raise RuntimeError("Task result must be a regular file owned by the workspace with a single link.")
            if entry.st_size > TASK_RESULT_MAX_BYTES:
                raise RuntimeError("Task result exceeds its size limit.")
            fd = os.open(TASK_RESULT_NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                         dir_fd=workspace_fd)
            try:
                if os.fstat(fd) != entry:
                    raise RuntimeError("Task result changed while it was opened.")
                with open(fd, "rb", closefd=False) as stream:
                    data = stream.read(TASK_RESULT_MAX_BYTES + 1)
                if len(data) > TASK_RESULT_MAX_BYTES:
                    raise RuntimeError("Task result exceeds its size limit.")
                return data
            finally:
                os.close(fd)
        finally:
            _TASK_RUN_LOCK.release()

    def delete_workspace(self) -> None:
        """Delete this workspace only after its latest task cgroup was removed."""
        if not _TASK_RUN_LOCK.acquire(blocking=False):
            raise RuntimeError("Cannot delete a workspace while a Worker task is running.")
        try:
            if self._workspace_deleted:
                raise RuntimeError("Sandbox workspace was already deleted.")
            if self._task_started and not self._has_removed_task_cgroup():
                raise RuntimeError("Workspace deletion requires its latest removed task cgroup.")
            self._close_task_fds()
            _delete_task_workspace(self.task_id)
            self._workspace_deleted = True
        finally:
            _TASK_RUN_LOCK.release()

    def close(self):
        if not _TASK_RUN_LOCK.acquire(blocking=False):
            raise RuntimeError("Cannot close a workspace while a Worker task is running.")
        try:
            self._close_task_fds()
            # Retain the task workspace for result inspection; never clean up by HOME.
        finally:
            _TASK_RUN_LOCK.release()

    def __enter__(self):
        return self

    def _close_task_fds(self):
        for name, descriptor in tuple(self._task_fds.items()):
            os.close(descriptor)
            del self._task_fds[name]
            if name == "workspace":
                self._workspace_fd = None

    def __exit__(self, *exception):
        self.close()
