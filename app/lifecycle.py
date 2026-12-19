"""OS-owned setup and background lifecycle for a Relay worker."""

from __future__ import annotations

import json
import os
import pathlib
import plistlib
import platform
import re
import selectors
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time

from app.discovery import worker_ssh_port

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAC_LABEL = "com.compute-relay.worker"
MAC_AGENT = pathlib.Path.home() / "Library" / "LaunchAgents" / f"{MAC_LABEL}.plist"
LINUX_HELPER = ROOT / "linux_worker_helper.py"
PKEXEC = pathlib.Path("/usr/bin/pkexec")
PKEXEC_ERROR = ("Linux authorization requires a root-owned, setuid system pkexec. "
                "Reinstall its distribution package, then retry.")
MAX_CREDENTIAL_HELPER_IO_BYTES = 16 * 1024
LINUX_WORKER_UNIT = "compute-relay-worker.service"
# Source checkouts omit the package-only helper; this candidate is verified before use.
INSTALLED_LINUX_HELPER = pathlib.Path("/opt/Compute Relay/resources/relay/linux_worker_helper.py")


def _worker_paths() -> tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    state_dir = pathlib.Path.home() / ".local" / "share" / "compute-relay"
    return state_dir, state_dir / "worker-stopping", state_dir / "worker-active.json"


def _ensure_worker_state_dir() -> pathlib.Path:
    current = pathlib.Path.home()
    for index, part in enumerate((".local", "share", "compute-relay")):
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Relay worker state contains a symlink: {current}")
        current.mkdir(mode=0o700, exist_ok=True)
        info = current.stat()
        if (info.st_uid != os.getuid() or not stat.S_ISDIR(info.st_mode) or
                (index < 2 and info.st_mode & 0o022)):
            raise ValueError(f"Relay worker state must be owned by this account: {current}")
        if index == 2:
            os.chmod(current, 0o700)
    return current


def _set_worker_stopping(stopping: bool) -> None:
    from app.config_io import atomic_write_text

    _, marker, _ = _worker_paths()
    state_dir = _ensure_worker_state_dir()
    if marker.parent != state_dir:
        raise ValueError("Relay worker state path changed during setup.")
    if stopping:
        atomic_write_text(marker, "stopping\n", mode=0o600)
    else:
        if marker.is_symlink():
            raise ValueError("Relay's worker stop marker is a symlink; it was left unchanged.")
        marker.unlink(missing_ok=True)


def process_start_ticks(pid: int) -> int | str | None:
    if sys.platform == "darwin":
        try:
            result = subprocess.run(
                ["/bin/ps", "-p", str(pid), "-o", "lstart="],
                capture_output=True, text=True, timeout=2, check=False,
            )
            return result.stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            return None
    try:
        value = pathlib.Path(f"/proc/{pid}/stat").read_text(encoding="ascii")
        fields = value[value.rfind(")") + 2:].split()
        return int(fields[19])
    except (OSError, ValueError, IndexError):
        return None


def worker_service_state() -> str:
    """Return the observed Linux unit state, preserving failed observations."""
    try:
        result = subprocess.run(
            ["/usr/bin/systemctl", "is-active", LINUX_WORKER_UNIT],
            capture_output=True, text=True, timeout=5, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    state = result.stdout.strip()
    if state == "active":
        return state if result.returncode == 0 else "unknown"
    if state in ("inactive", "activating", "deactivating", "failed", "reloading"):
        return state
    return "unknown"


def worker_service_active() -> bool:
    if platform.system() == "Linux":
        return worker_service_state() == "active"

    state_dir, _, active_file = _worker_paths()
    if _worker_stopping() or state_dir.is_symlink() or active_file.is_symlink():
        return False
    try:
        info = active_file.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            return False
        state = json.loads(active_file.read_text(encoding="utf-8"))
        pid = state.get("pid")
        if isinstance(pid, bool) or not isinstance(pid, int) or pid < 1:
            return False
        os.kill(pid, 0)
        return state.get("start_ticks") == process_start_ticks(pid)
    except (OSError, json.JSONDecodeError, AttributeError):
        return False


def set_worker_service_active(active: bool) -> tuple[bool, str]:
    if platform.system() == "Linux":
        return True, ""
    try:
        from app.config_io import atomic_write_json, read_json_object

        _, _, active_file = _worker_paths()
        _ensure_worker_state_dir()
        if active_file.is_symlink():
            return False, "Relay's worker activity file is a symlink; it was left unchanged."
        identity = {"pid": os.getpid(), "start_ticks": process_start_ticks(os.getpid())}
        if identity["start_ticks"] is None:
            return False, "Relay could not verify this Worker process identity."
        if active:
            atomic_write_json(active_file, identity, mode=0o600)
        else:
            current = read_json_object(active_file)
            if current == identity:
                active_file.unlink(missing_ok=True)
        return True, ""
    except (OSError, ValueError, RuntimeError) as error:
        return False, f"Could not update Relay Worker state: {error}"


def _worker_stopping() -> bool:
    current = pathlib.Path.home()
    for part in (".local", "share", "compute-relay"):
        current = current / part
        if current.is_symlink():
            return True
        if not current.exists():
            return False
        try:
            info = current.stat()
        except OSError:
            return True
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
            return True
    marker = current / "worker-stopping"
    return marker.is_symlink() or marker.exists()


def _wait_worker_active(timeout: float = 10) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if worker_is_running():
            return True
        time.sleep(0.2)
    return worker_is_running()


def ssh_server_ready(port: int = 22) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


def notify_systemd_ready() -> tuple[bool, str]:
    """Send readiness only to the socket assigned by systemd for this service."""
    address = os.environ.get("NOTIFY_SOCKET", "")
    if (len(address) < 2 or "\0" in address or address[0] not in "/@"):
        return False, "Systemd did not provide a valid Worker readiness socket."
    target = "\0" + address[1:] if address[0] == "@" else address
    message = b"READY=1"
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify_socket:
            sent = notify_socket.sendto(message, target)
    except OSError as error:
        return False, f"Could not notify systemd that the Worker is ready: {error}"
    if sent != len(message):
        return False, "Systemd Worker readiness notification was incomplete."
    return True, ""


def _trusted_linux_helper_file(helper: pathlib.Path) -> bool:
    try:
        if helper.is_symlink():
            return False
        trusted_paths = (helper, *helper.parents)
        for path in trusted_paths:
            info = path.stat()
            if info.st_uid != 0 or info.st_mode & 0o022:
                return False
        info = helper.stat()
    except OSError:
        return False
    return stat.S_ISREG(info.st_mode)


def _trusted_linux_helper() -> bool:
    global LINUX_HELPER
    for helper in dict.fromkeys((LINUX_HELPER, INSTALLED_LINUX_HELPER)):
        if _trusted_linux_helper_file(helper):
            LINUX_HELPER = helper
            return True
    return False


def _trusted_pkexec() -> bool:
    try:
        info = PKEXEC.lstat()
    except OSError:
        return False
    return (stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022 and
            bool(info.st_mode & stat.S_ISUID) and bool(info.st_mode & 0o111))


def _run_bounded_credential_helper(
    argv: list[str], input_text: str | None, *, timeout: float = 300,
) -> tuple[int | None, str, str, str | None]:
    try:
        selector = selectors.DefaultSelector()
    except (OSError, RuntimeError) as error:
        return None, "", "", f"Could not set up Linux authorization supervision: {error}"
    try:
        process = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as error:
        selector.close()
        return None, "", "", f"Linux authorization did not complete: {error}"

    stdout = bytearray()
    stderr = bytearray()
    timed_out = False
    oversized = False
    streams = ((process.stdout, stdout), (process.stderr, stderr))

    def kill_child() -> None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError:
            if process.poll() is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass

    try:
        for stream, buffer in streams:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, ("read", buffer))
        input_bytes = input_text.encode("utf-8", errors="strict") if input_text is not None else b""
        input_offset = 0
        os.set_blocking(process.stdin.fileno(), False)
        if input_bytes:
            selector.register(process.stdin, selectors.EVENT_WRITE, ("write", input_bytes))
        else:
            process.stdin.close()
        deadline = time.monotonic() + timeout
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                kill_child()
                break
            for key, _ in selector.select(min(remaining, 0.25)):
                operation, value = key.data
                if operation == "write":
                    try:
                        input_offset += os.write(
                            key.fileobj.fileno(), value[input_offset:input_offset + 4096],
                        )
                    except BlockingIOError:
                        continue
                    except BrokenPipeError:
                        input_offset = len(value)
                    if input_offset == len(value):
                        selector.unregister(key.fileobj)
                        key.fileobj.close()
                    continue
                try:
                    chunk = os.read(key.fileobj.fileno(), 4096)
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                captured = sum(map(len, (stdout, stderr)))
                if captured + len(chunk) > MAX_CREDENTIAL_HELPER_IO_BYTES:
                    oversized = True
                    kill_child()
                elif not oversized:
                    value.extend(chunk)
        remaining = max(0, deadline - time.monotonic())
        try:
            returncode = process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            kill_child()
            process.wait()
            timed_out = True
            returncode = process.returncode
    except (OSError, UnicodeEncodeError) as error:
        kill_child()
        process.wait()
        return None, "", "", f"Linux authorization did not complete: {error}"
    finally:
        selector.close()
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        for stream, _ in streams:
            if not stream.closed:
                stream.close()
    if timed_out:
        return None, "", "", "Linux authorization did not complete before the time limit."
    if oversized:
        return None, "", "", "The protected Worker helper exceeded its output limit."
    return returncode, stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace"), None


def _linux_helper(action: str, timeout: int = 300) -> tuple[bool, str]:
    if action not in ("start", "stop"):
        return False, "Unsupported Worker service action."
    if not _trusted_linux_helper():
        return False, (
            "The protected Worker helper is missing or has unsafe permissions. "
            "Reinstall Compute Relay and retry."
        )
    if not _trusted_pkexec():
        return False, PKEXEC_ERROR
    try:
        result = subprocess.run(
            [str(PKEXEC), "--disable-internal-agent", "/usr/bin/python3", "-I", "-B", str(LINUX_HELPER), action],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, f"Linux authorization did not complete: {error}"
    message = "\n".join(part for part in (result.stdout.strip(), result.stderr.strip()) if part)
    if result.returncode:
        return False, message or "Linux setup was canceled or failed. You can retry from this screen."
    return True, message or "Worker service is ready."


def install_desktop_update(version: str, *, repair: bool = False) -> tuple[bool, str]:
    if not _trusted_linux_helper():
        return False, "The installed update helper is unavailable or unsafe. Reinstall Compute Relay."
    if not _trusted_pkexec():
        return False, PKEXEC_ERROR
    try:
        with tempfile.TemporaryFile() as log:
            result = subprocess.run(
                [str(PKEXEC), "--disable-internal-agent", "/usr/bin/python3", "-I", "-B",
                 str(LINUX_HELPER), "repair" if repair else "update"],
                input=version + "\n", text=True, stdout=log, stderr=log, check=False,
            )
            if result.returncode == 0:
                log.seek(max(0, log.tell() - 2000))
                detail = log.read().decode("utf-8", errors="replace").strip()
                if "Compute Relay: Worker refresh deferred" in detail:
                    return True, (
                        "The desktop update installed. Worker is still running the previous build; "
                        "finish any current task, then Stop and Start Worker."
                    )
                return True, ""
            log.seek(max(0, log.tell() - 2000))
            detail = log.read().decode("utf-8", errors="replace").strip()
    except OSError as error:
        return False, f"Could not open Linux update authorization: {error}"
    if result.returncode == 3:
        return True, "The update installed, but the Worker service could not restart. " + detail
    return False, detail or "The update was canceled or failed. Try again from Compute Relay."


def install_desktop_repair(version: str) -> tuple[bool, str]:
    return install_desktop_update(version, repair=True)


def setup_worker_plan() -> dict:
    """Read the fixed helper's inventory without requesting authorization."""
    blocked = {"changes": [], "state": "blocked", "reason": "Worker setup could not be verified.", "revision": ""}
    if not _trusted_linux_helper():
        return blocked
    try:
        result = subprocess.run(
            ["/usr/bin/python3", "-I", "-B", str(LINUX_HELPER), "setup-plan"],
            capture_output=True, text=True, timeout=15, check=False,
        )
        if result.returncode or len(result.stdout) > MAX_CREDENTIAL_HELPER_IO_BYTES:
            return blocked
        plan = json.loads(result.stdout)
        if (not isinstance(plan, dict) or set(plan) != {"changes", "state", "reason", "revision"} or
                plan["state"] not in ("ready", "changes") or not isinstance(plan["changes"], list) or
                not isinstance(plan["reason"], str) or not isinstance(plan["revision"], str) or
                not re.fullmatch(r"[a-f0-9]{64}", plan["revision"]) or
                (plan["state"] == "ready") != (not plan["changes"])):
            return blocked
        for change in plan["changes"]:
            if (not isinstance(change, dict) or set(change) != {"id", "description", "privileged", "bytes"} or
                    not isinstance(change["id"], str) or not isinstance(change["description"], str) or
                    change["privileged"] is not True or change["bytes"] is not None and
                    (type(change["bytes"]) is not int or change["bytes"] < 0)):
                return blocked
        return plan
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):
        return blocked


def setup_worker(revision: str) -> tuple[bool, str]:
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{64}", revision):
        return False, "Invalid Worker setup approval. Check setup again."
    if not _trusted_linux_helper() or not _trusted_pkexec():
        return False, "The protected Worker setup or Linux authorization is unavailable."
    code, stdout, stderr, error = _run_bounded_credential_helper(
        [str(PKEXEC), "--disable-internal-agent", "/usr/bin/python3", "-I", "-B",
         str(LINUX_HELPER), "setup"], revision + "\n",
    )
    if error or code != 0:
        # The helper may have committed setup before its reply was lost. Reconcile
        # from read-only state; never repeat setup or stop a possibly healthy service.
        plan = setup_worker_plan()
        state = worker_service_state()
        if plan.get("state") == "ready" and state == "active":
            return True, "Worker service is ready after rechecking setup."
        detail = error or stderr.strip() or "Worker setup was canceled or failed."
        plan_state = plan.get("state", "unknown")
        if plan_state == "ready":
            return False, (
                f"{detail} Setup is complete, but Worker service state is {state}; "
                "check setup before retrying."
            )
        return False, (
            f"{detail} Setup status is {plan_state} and Worker service state is {state}; "
            "check setup before retrying."
        )
    if not _wait_worker_active():
        return False, (f"Worker readiness was not confirmed (service state: {worker_service_state()}). "
                       "The service was left unchanged. Check setup before retrying.")
    return True, stdout.strip() or "Worker service is ready."


def _runtime_binding_action(action: str, request: dict | None = None) -> tuple[bool, dict | str]:
    if not _trusted_linux_helper() or not _trusted_pkexec():
        return False, "The protected Worker setup or Linux authorization is unavailable."
    code, stdout, stderr, error = _run_bounded_credential_helper(
        [str(PKEXEC), "--disable-internal-agent", "/usr/bin/python3", "-I", "-B",
         str(LINUX_HELPER), action], json.dumps(request) + "\n" if request is not None else None,
    )
    if error or code != 0:
        return False, error or stderr.strip() or "Runtime owner authorization was canceled."
    try:
        value = json.loads(stdout)
        if (not isinstance(value, dict) or set(value) != {"uid", "caller_uid"} or
                type(value["caller_uid"]) is not int or value["caller_uid"] < 1000 or
                value["uid"] is not None and (type(value["uid"]) is not int or value["uid"] < 1000)):
            raise ValueError()
    except (ValueError, TypeError):
        return False, "The protected Worker helper returned an invalid binding."
    return True, value


def runtime_binding() -> tuple[bool, dict | str]:
    return _runtime_binding_action("runtime-binding")


def bind_runtime_owner(previous_uid: int | None) -> tuple[bool, str]:
    if previous_uid is not None and (type(previous_uid) is not int or not 1000 <= previous_uid < 60000):
        return False, "Invalid prior runtime owner."
    ok, value = _runtime_binding_action("runtime-bind", {"previous_uid": previous_uid})
    return (True, "Runtime owner binding verified.") if ok else (False, str(value))


def ai_runtime_offer() -> dict:
    from app.magnitude_release import fetch_deb_offer
    offer = fetch_deb_offer()
    return {key: offer[key] for key in ("version", "bytes", "sha256")}


def install_ai_runtime(offer: dict) -> tuple[bool, str]:
    if (not isinstance(offer, dict) or set(offer) != {"version", "bytes", "sha256"} or
            not isinstance(offer["version"], str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", offer["version"]) or
            type(offer["bytes"]) is not int or not 0 < offer["bytes"] <= 2147483648 or
            not isinstance(offer["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", offer["sha256"])):
        return False, "Invalid runtime approval. Check the release again."
    if not _trusted_linux_helper() or not _trusted_pkexec():
        return False, "The protected Worker setup or Linux authorization is unavailable."
    code, stdout, stderr, error = _run_bounded_credential_helper(
        [str(PKEXEC), "--disable-internal-agent", "/usr/bin/python3", "-I", "-B",
         str(LINUX_HELPER), "ai-install"], json.dumps(offer, separators=(",", ":")) + "\n",
        timeout=3600,
    )
    if error or code != 0:
        return False, error or stderr.strip() or "Runtime installation was canceled or failed."
    return True, stdout.strip() or "Verified runtime installed."


def _linux_credential_helper(action: str, request: dict | None = None) -> tuple[bool, dict | str]:
    expected_request = {
        "credential-add": {"action", "public_key"},
        "credential-inference": {"action", "credential_id", "fingerprint", "enabled"},
        "credential-revoke": {"action", "credential_id"},
    }
    expected_response = {
        "identity-ensure": {"ok", "identity_ready"},
        "credential-add": {"ok", "credential_id", "host_id", "fingerprint", "grants", "created"},
        "credential-inference": {"ok", "credential_id", "grants"},
        "credential-revoke": {"ok", "credential_id", "revoked"},
    }
    if (not isinstance(action, str) or action not in expected_response or
            (action == "identity-ensure") != (request is None)):
        return False, "Unsupported Worker credential helper action."
    if request is not None and (not isinstance(request, dict) or set(request) != expected_request[action] or
                                request.get("action") != action):
        return False, "Invalid Worker credential helper request."
    try:
        request_text = json.dumps(request, separators=(",", ":"), ensure_ascii=False) + "\n" if request is not None else None
        if request_text is not None and len(request_text.encode("utf-8", errors="strict")) > 16 * 1024:
            return False, "Worker credential request exceeds its size limit."
    except (TypeError, UnicodeEncodeError):
        return False, "Invalid Worker credential helper request."
    if not _trusted_linux_helper():
        return False, (
            "The protected Worker helper is missing or has unsafe permissions. "
            "Reinstall Compute Relay and retry."
        )
    if not _trusted_pkexec():
        return False, PKEXEC_ERROR
    returncode, stdout, stderr, process_error = _run_bounded_credential_helper(
        [str(PKEXEC), "/usr/bin/python3", str(LINUX_HELPER), action], request_text,
    )
    if process_error:
        return False, process_error
    if returncode:
        message = "\n".join(part.strip() for part in (stdout, stderr) if part and part.strip())
        return False, message[:1000] or "Linux authorization was canceled or the Worker helper failed."

    def unique_object(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("duplicate helper response field")
            obj[key] = value
        return obj

    try:
        response = json.loads(stdout, object_pairs_hook=unique_object)
    except (TypeError, ValueError, json.JSONDecodeError):
        return False, "The protected Worker helper returned invalid JSON."
    if (not isinstance(response, dict) or set(response) != expected_response[action] or
            response.get("ok") is not True or
            (action == "identity-ensure" and response.get("identity_ready") is not True)):
        return False, "The protected Worker helper returned an invalid response."
    return True, response


def _mac_remote_login_setup() -> tuple[bool, str]:
    if ssh_server_ready():
        return True, "Remote Login is available."
    try:
        subprocess.Popen(
            ["/usr/bin/open", "x-apple.systempreferences:com.apple.Sharing-Settings.extension"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except OSError as error:
        return False, f"Could not open Sharing settings: {error}"
    return False, "Turn on Remote Login in System Settings, then choose Start Worker again. Relay will preserve your SSH settings and keys."


def _mac_worker_command() -> list[str]:
    app_script = ROOT / "app" / "relay_app.py"
    bundled_python = ROOT / "runtime" / "bin" / "python3"
    if bundled_python.is_file():
        return [str(bundled_python), str(app_script), "--worker-service"]
    return [sys.executable, str(app_script), "--worker-service"]


def _prepare_ssh_runtime() -> tuple[bool, str]:
    bundled = ROOT / "runtime"
    if not (bundled / "bin" / "python3").is_file():
        return True, ""
    state = pathlib.Path.home() / ".local" / "share" / "compute-relay"
    current = pathlib.Path.home()
    try:
        for part in (".local", "share", "compute-relay"):
            current = current / part
            if current.is_symlink():
                return False, f"Relay runtime storage contains a symlink: {current}"
            current.mkdir(mode=0o700, exist_ok=True)
        if current.stat().st_uid != os.getuid():
            return False, "Relay runtime storage must be owned by this account."
        os.chmod(current, 0o700)
        link = state / "runtime"
        if link.is_symlink():
            if link.resolve(strict=False) == bundled.resolve(strict=False):
                return True, ""
            return False, "A different runtime is already registered for Compute Relay; it was left unchanged."
        if link.exists():
            return False, "The Relay runtime path is occupied by another file or folder; it was left unchanged."
        temporary = state / f".runtime-{os.getpid()}"
        if temporary.exists() or temporary.is_symlink():
            return False, "A temporary Relay runtime path already exists; it was left unchanged."
        os.symlink(bundled, temporary, target_is_directory=True)
        os.replace(temporary, link)
    except OSError as error:
        return False, f"Could not register the bundled Worker runtime: {error}"
    return True, ""


def _remove_managed_ssh_keys() -> tuple[bool, str]:
    import pwd
    from app.pairing import remove_managed_authorized_keys

    account = pwd.getpwuid(os.getuid())
    return remove_managed_authorized_keys(pathlib.Path(account.pw_dir), account.pw_uid, account.pw_gid)


def _write_launch_agent() -> tuple[bool, str]:
    if not ssh_server_ready(worker_ssh_port()):
        return _mac_remote_login_setup()
    try:
        MAC_AGENT.parent.mkdir(parents=True, exist_ok=True)
        if MAC_AGENT.is_symlink():
            return False, "Relay’s LaunchAgent path is a symlink. Remove it in System Settings or choose another account."
        if MAC_AGENT.exists():
            try:
                old = plistlib.loads(MAC_AGENT.read_bytes())
            except (OSError, plistlib.InvalidFileException):
                return False, "Relay’s existing LaunchAgent file is unreadable; it was left unchanged."
            if not isinstance(old, dict) or old.get("Label") != MAC_LABEL:
                return False, "The Relay LaunchAgent path belongs to another service; it was left unchanged."
        payload = plistlib.dumps({
            "Label": MAC_LABEL,
            "ProgramArguments": _mac_worker_command(),
            "RunAtLoad": True,
            "KeepAlive": True,
            "ProcessType": "Background",
            "EnvironmentVariables": {"PYTHONDONTWRITEBYTECODE": "1"},
            "StandardOutPath": str(pathlib.Path.home() / "Library" / "Logs" / "Compute Relay Worker.log"),
            "StandardErrorPath": str(pathlib.Path.home() / "Library" / "Logs" / "Compute Relay Worker.log"),
        }, fmt=plistlib.FMT_XML, sort_keys=True)
        temp = MAC_AGENT.with_name(MAC_AGENT.name + ".tmp")
        temp.write_bytes(payload)
        os.chmod(temp, 0o600)
        os.replace(temp, MAC_AGENT)
        pathlib.Path.home().joinpath("Library", "Logs").mkdir(parents=True, exist_ok=True)
    except OSError as error:
        return False, f"Could not install the worker LaunchAgent: {error}"

    uid = os.getuid()
    loaded = subprocess.run(["/bin/launchctl", "print", f"gui/{uid}/{MAC_LABEL}"], capture_output=True, text=True, check=False)
    if loaded.returncode == 0:
        result = subprocess.run(["/bin/launchctl", "bootout", f"gui/{uid}/{MAC_LABEL}"], capture_output=True, text=True, check=False)
        if result.returncode:
            return False, result.stderr.strip() or "macOS could not reload the Worker service."
    result = subprocess.run(["/bin/launchctl", "bootstrap", f"gui/{uid}", str(MAC_AGENT)], capture_output=True, text=True, check=False)
    if result.returncode:
        return False, result.stderr.strip() or "macOS could not start the worker LaunchAgent."
    return True, "Worker is running in the background and will return at login."


def start_worker() -> tuple[bool, str]:
    if platform.system() == "Linux":
        plan = setup_worker_plan()
        if plan["state"] == "blocked":
            return False, plan["reason"]
        if plan["state"] == "ready":
            return True, "Worker service is already ready."
        return setup_worker(plan["revision"])
    if platform.system() == "Darwin":
        ready, message = _prepare_ssh_runtime()
        if not ready:
            return False, message
        started, message = _write_launch_agent()
        if started:
            try:
                _set_worker_stopping(False)
            except (OSError, ValueError) as error:
                uid = os.getuid()
                subprocess.run(["/bin/launchctl", "bootout", f"gui/{uid}/{MAC_LABEL}"], capture_output=True, text=True, check=False)
                return False, f"Worker service started but could not be enabled safely: {error}"
            if not _wait_worker_active():
                _set_worker_stopping(True)
                uid = os.getuid()
                subprocess.run(["/bin/launchctl", "bootout", f"gui/{uid}/{MAC_LABEL}"], capture_output=True, text=True, check=False)
                return False, "Worker service started but did not report readiness. Check the Worker log and retry."
        return started, message
    return False, "Worker mode is supported on macOS and Linux."


def stop_worker() -> tuple[bool, str]:
    if platform.system() == "Linux":
        stopped, detail = _linux_helper("stop")
        if not stopped:
            return False, f"Worker service could not be stopped: {detail}"
        ok, message = _remove_managed_ssh_keys()
        if not ok:
            return False, (
                f"Worker service stopped, but legacy owner-account Relay-key cleanup failed: {message} "
                "Approved Relay credentials remain authorized for worker.status until explicitly revoked."
            )
        return True, (
            "Worker service stopped."
            " Approved Relay credentials remain authorized for worker.status until explicitly revoked in the Worker credential screen. "
            "Any legacy owner-account Relay entries were cleaned up; OpenSSH and unrelated SSH sessions are unchanged."
        )
    if platform.system() == "Darwin":
        try:
            _set_worker_stopping(True)
        except (OSError, ValueError) as error:
            return False, f"Could not mark Worker as stopping: {error}"
        uid = os.getuid()
        if MAC_AGENT.is_symlink():
            return False, "Relay’s LaunchAgent path is a symlink and was left unchanged."
        result = subprocess.run(["/bin/launchctl", "bootout", f"gui/{uid}/{MAC_LABEL}"], capture_output=True, text=True, check=False)
        if result.returncode and "Could not find specified service" not in result.stderr:
            return False, result.stderr.strip() or "macOS could not stop the worker service."
        if MAC_AGENT.exists():
            try:
                old = plistlib.loads(MAC_AGENT.read_bytes())
            except (OSError, plistlib.InvalidFileException):
                return False, "Relay’s LaunchAgent file is unreadable and was left unchanged."
            if not isinstance(old, dict) or old.get("Label") != MAC_LABEL:
                return False, "Relay’s LaunchAgent path belongs to another service and was left unchanged."
            MAC_AGENT.unlink(missing_ok=True)
        ok, message = _remove_managed_ssh_keys()
        if not ok:
            return False, (
                f"Worker service stopped, but legacy owner-account Relay-key cleanup failed: {message} "
                "Approved Relay credentials remain authorized for worker.status until explicitly revoked."
            )
        return True, (
            "Worker service stopped. "
            "Approved Relay credentials remain authorized for worker.status until explicitly revoked in the Worker credential screen. "
            "Any legacy owner-account Relay entries were cleaned up; Remote Login and unrelated SSH sessions are unchanged."
        )
    return False, "Worker mode is supported on macOS and Linux."


def worker_is_running() -> bool:
    if platform.system() == "Linux":
        return worker_service_active()
    if not worker_service_active():
        return False
    if platform.system() == "Darwin":
        result = subprocess.run(["/bin/launchctl", "print", f"gui/{os.getuid()}/{MAC_LABEL}"], capture_output=True, text=True, timeout=5, check=False)
        return result.returncode == 0
    return False
