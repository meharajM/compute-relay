"""Read-only local prerequisites. These checks do not certify end-to-end setup."""

from pathlib import Path
import re
import shutil
import subprocess
import sys

from app.sandbox_runtime import BUBBLEWRAP, BUBBLEWRAP_VERSION, CGROUP_CONTROLLERS
from app.build_info import inspect_build
from app.lifecycle import PKEXEC_ERROR, _trusted_pkexec
from app.setup_ai import check_ai_readiness


def _run(*args):
    return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, timeout=3, check=False)


def _runtime():
    root = Path(__file__).resolve().parents[1] / "runtime"
    executable = root / ("python.exe" if sys.platform == "win32" else "bin/python3")
    if not shutil.which(str(executable)):
        return "missing", "Bundled Python executable not found."
    if Path(sys.prefix).resolve() != root:
        return "unknown", "The running backend is outside the bundled runtime."
    if sys.version_info < (3, 11):
        return "incompatible", "Python 3.11 or newer is required."
    return "ready", "Backend is running on bundled Python."


def _tool(name, fallback=None):
    if shutil.which(name) or (fallback and shutil.which(fallback)):
        return "ready", "Executable found."
    return "missing", "Executable not found."


def _pkexec():
    if not _trusted_pkexec():
        return "incompatible", PKEXEC_ERROR
    return "ready", "Trusted system authorization executable found."


def _bubblewrap():
    if not shutil.which(str(BUBBLEWRAP)):
        return "missing", "Bubblewrap executable not found."
    result = _run(str(BUBBLEWRAP), "--version")
    version = result.stdout.strip()
    if result.returncode or not re.fullmatch(rb"bubblewrap \d+\.\d+\.\d+", version):
        return "unknown", "Cannot verify Bubblewrap version."
    expected = BUBBLEWRAP_VERSION.decode("ascii")
    if version != BUBBLEWRAP_VERSION:
        return "incompatible", f"Worker requires exactly {expected}."
    return "ready", f"Found {expected}."


def _systemd():
    if not shutil.which("/usr/bin/systemctl"):
        return "missing", "systemctl not found."
    result = _run("/usr/bin/systemctl", "is-system-running")
    state = result.stdout.strip()
    if not result.returncode and state == b"running":
        return "ready", "System manager is running."
    if state in (b"offline", b"stopping"):
        return "stopped", "System manager is offline or stopping."
    return "unknown", "Cannot confirm a healthy system manager."


def _sshd():
    if not shutil.which("/usr/sbin/sshd"):
        return "missing", "SSH server executable not found."
    result = _run("/usr/bin/systemctl", "is-active", "ssh.service", "sshd.service", "ssh.socket")
    states = result.stdout.splitlines()
    if not result.returncode and b"active" in states:
        return "ready", "SSH service or socket active. Listener not tested."
    if result.returncode == 3 and states and all(s in (b"inactive", b"failed") for s in states):
        return "stopped", "SSH service and socket are inactive."
    return "unknown", "Cannot verify SSH service or socket activity."


def _cgroup():
    try:
        controllers = Path("/sys/fs/cgroup/cgroup.controllers").read_text().split()
    except FileNotFoundError:
        return "missing", "cgroup v2 controller file not found."
    missing = sorted(set(CGROUP_CONTROLLERS).difference(controllers))
    if missing:
        return "incompatible", "Unavailable controllers: " + ", ".join(missing)
    return "ready", "Required controllers available. Delegation not tested."


def _ai_inventory():
    result = check_ai_readiness()
    if result["status"] == "unavailable":
        return "unavailable", "Local Magnitude inventory is unavailable."
    if result["status"] == "empty_inventory":
        return "empty", "Magnitude advertises no models."
    return "available", "Models advertised. Generation and service ownership are unverified."


def _build_resources():
    result = inspect_build(Path(__file__).resolve().parents[1])
    if result["verified"]:
        return "consistent", "Listed resources match the local manifest. Running processes are unverified."
    return "unverified", "Resource manifest check: " + result["status"] + "."


def inspect_setup(role: str) -> dict:
    """Inspect host, worker or optional ai dependencies independently."""
    components = []

    def check(identifier, probe, *args, optional=False):
        try:
            state, detail = probe(*args)
        except (OSError, subprocess.SubprocessError, UnicodeError):
            state, detail = "unknown", "Local check could not complete."
        components.append({"id": identifier, "state": state, "detail": detail,
                           "required": role != "ai" and not optional})

    if role in ("host", "worker"):
        check("build_resources", _build_resources)
    if role == "host":
        check("bundled_runtime", _runtime)
        check("ssh", _tool, "ssh")
    elif role == "ai":
        check("magnitude", _tool, "magnitude", "/usr/bin/magnitude")
    elif role == "worker":
        if sys.platform != "linux":
            check("linux", lambda: ("incompatible", "Worker requires Linux."))
        else:
            check("sshd", _sshd)
            check("bwrap", _bubblewrap)
            check("systemd", _systemd)
            check("cgroup_v2", _cgroup)
            check("pkexec", _pkexec)
            check("avahi-browse", _tool, "avahi-browse")
            check("avahi-publish-service", _tool, "avahi-publish-service")
            check("ai_inventory", _ai_inventory, optional=True)
    else:
        raise ValueError("Expected host, worker or ai.")
    return {"role": role, "components": components}
