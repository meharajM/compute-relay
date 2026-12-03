#!/usr/bin/python3
"""Fixed, root-owned operations used by the Linux desktop's worker controls."""

import os
import pathlib
import pwd
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile

UNIT = pathlib.Path("/etc/systemd/system/compute-relay-worker@.service")
MARKER = "# Compute Relay managed worker service"
USERNAME_RE = re.compile(r"[a-z_][a-z0-9_-]{0,31}\$?\Z")


def run(argv):
    result = subprocess.run(argv, capture_output=True, text=True, check=False)
    if result.stdout:
        print(result.stdout.rstrip())
    if result.stderr:
        print(result.stderr.rstrip(), file=sys.stderr)
    return result.returncode == 0


def unit_user():
    try:
        uid = int(os.environ["PKEXEC_UID"])
        user = pwd.getpwuid(uid).pw_name
    except (KeyError, ValueError) as error:
        raise RuntimeError("Could not identify the account that approved worker setup.") from error
    if not USERNAME_RE.fullmatch(user):
        raise RuntimeError("This Linux account name cannot be represented safely in a service name.")
    return user


def trusted_install():
    source = pathlib.Path(__file__)
    if source.is_symlink():
        raise RuntimeError("The worker setup helper must not be a symlink.")
    path = source.resolve()
    info = path.stat()
    if info.st_uid != 0 or not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022:
        raise RuntimeError("The worker setup helper must come from the root-owned Compute Relay package.")
    for parent in path.parents:
        parent_info = parent.stat()
        if parent_info.st_uid != 0 or parent_info.st_mode & 0o022:
            raise RuntimeError("The installed worker setup path is writable by an unprivileged account.")
    root = path.parent
    runtime = (root / "runtime" / "bin" / "python3").resolve()
    app = (root / "app" / "relay_app.py").resolve()
    if not runtime.is_file() or not app.is_file() or root not in runtime.parents or root not in app.parents:
        raise RuntimeError("The installed Compute Relay runtime is incomplete. Repair the desktop package.")
    return runtime, app


def supported_linux():
    try:
        values = {}
        for line in pathlib.Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            values[key] = value.strip('"')
    except OSError as error:
        raise RuntimeError("Could not identify this Linux distribution.") from error
    family = values.get("ID", "") + " " + values.get("ID_LIKE", "")
    if not any(item in family for item in ("debian", "ubuntu", "linuxmint")):
        raise RuntimeError("Worker setup supports Debian, Ubuntu, and Linux Mint only.")


def install_packages():
    supported_linux()
    missing = []
    if not shutil.which("sshd"):
        missing.append("openssh-server")
    if not shutil.which("git"):
        missing.append("git")
    if missing:
        print("Installing required worker packages: " + ", ".join(missing), flush=True)
        if not run(["/usr/bin/apt-get", "update"]):
            raise RuntimeError("Package index refresh failed. Check the network and retry.")
        if not run(["/usr/bin/apt-get", "install", "-y", *missing]):
            raise RuntimeError("Package installation failed. Existing SSH settings were not changed.")


def ssh_ports():
    sshd = shutil.which("sshd")
    if sshd:
        try:
            result = subprocess.run([sshd, "-T"], capture_output=True, text=True, timeout=3, check=False)
            ports = [int(line.partition(" ")[2]) for line in result.stdout.splitlines() if line.startswith("port ")]
            if result.returncode == 0 and ports and all(1 <= port <= 65535 for port in ports):
                return ports
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return [22]


def ssh_active():
    for port in ssh_ports():
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.4):
                return True
        except OSError:
            continue
    return False


def prepare_ssh():
    if ssh_active():
        return
    if not run(["/usr/bin/systemctl", "enable", "--now", "ssh.service"]):
        raise RuntimeError("OpenSSH could not be enabled. Existing SSH configuration was left unchanged.")


def systemd_quote(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'


def service_unit(runtime, app):
    return "\n".join((
        MARKER,
        "[Unit]",
        "Description=Compute Relay worker for %i",
        "After=network-online.target ssh.service",
        "Wants=network-online.target",
        "[Service]",
        "Type=simple",
        "User=%i",
        "WorkingDirectory=~",
        "Environment=PYTHONDONTWRITEBYTECODE=1",
        f"ExecStart={systemd_quote(str(runtime))} {systemd_quote(str(app))} --worker-service",
        "Restart=on-failure",
        "RestartSec=5s",
        "KillMode=control-group",
        "TimeoutStopSec=15s",
        "[Install]",
        "WantedBy=multi-user.target",
        "",
    ))


def install_unit(runtime, app):
    if UNIT.is_symlink():
        raise RuntimeError("Relay's service definition path is a symlink; it was left unchanged.")
    if UNIT.exists():
        current = UNIT.read_text(encoding="utf-8")
        if MARKER not in current:
            raise RuntimeError("A service with Relay's reserved name already exists; it was left unchanged.")
    content = service_unit(runtime, app)
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=UNIT.name + ".", dir=UNIT.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o644)
        os.replace(temporary, UNIT)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    if not run(["/usr/bin/systemctl", "daemon-reload"]):
        raise RuntimeError("systemd could not reload the Relay service definition.")


def main():
    if os.geteuid() != 0:
        raise RuntimeError("This helper must be opened through the Linux graphical authorization prompt.")
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action not in ("start", "stop"):
        raise RuntimeError("Unsupported worker setup action.")
    uid = int(os.environ["PKEXEC_UID"])
    account = pwd.getpwuid(uid)
    user = account.pw_name
    if not USERNAME_RE.fullmatch(user):
        raise RuntimeError("This Linux account name cannot be represented safely in a service name.")
    unit = f"compute-relay-worker@{user}.service"
    if action == "start":
        runtime, app = trusted_install()
        install_packages()
        prepare_ssh()
        install_unit(runtime, app)
        if not run(["/usr/bin/systemctl", "enable", unit]):
            raise RuntimeError("The Relay worker could not be enabled at boot.")
        active = subprocess.run(["/usr/bin/systemctl", "is-active", "--quiet", unit], check=False).returncode == 0
        start = ["/usr/bin/systemctl", "restart" if active else "start", unit]
        if not run(start):
            raise RuntimeError("The Relay worker service could not start. Check the service log and retry.")
        print("Worker started. OpenSSH remains available when Relay is stopped.")
    else:
        active = run(["/usr/bin/systemctl", "is-active", "--quiet", unit])
        if active and not run(["/usr/bin/systemctl", "disable", "--now", unit]):
            raise RuntimeError("The Relay worker did not stop cleanly.")
        if not active:
            run(["/usr/bin/systemctl", "disable", unit])
        print("Relay worker service stopped. OpenSSH and unrelated sessions were left running.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Compute Relay worker setup: {error}", file=sys.stderr)
        raise SystemExit(1)
