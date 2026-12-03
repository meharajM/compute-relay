"""Private Lima VM lifecycle; no project or owner directories are mounted."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess


INSTANCE = "compute-relay"
CONFIG = {
    "base": ["template:_images/ubuntu-lts"],
    "plain": True,
    "mounts": [],
    "cpus": 2,
    "memory": "4GiB",
    "disk": "20GiB",
    "ssh": {"forwardAgent": False, "forwardX11": False, "forwardX11Trusted": False},
    "containerd": {"system": False, "user": False},
    "hostResolver": {"enabled": False},
    "portForwards": [{"guestIP": "0.0.0.0", "guestIPMustBeZero": False, "proto": "any", "ignore": True}],
}


class WorkerVM:
    """Trusted control plane only. Never pass task commands to this class."""

    def __init__(self, state: Path):
        self.state = Path(state).absolute()

    def _environment(self) -> dict[str, str]:
        # A private Lima home avoids operator-wide defaults adding shared disks or mounts.
        for directory in reversed((self.state, *self.state.parents)):
            if directory.is_symlink():
                raise ValueError(f"VM state contains a symlink: {directory}")
        self.state.mkdir(parents=True, exist_ok=True, mode=0o700)
        info = self.state.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("VM state must be a private directory owned by this user")
        global_config = self.state / "_config"
        if global_config.is_symlink():
            raise ValueError("Global Lima configuration is forbidden in Relay's private VM home")
        if global_config.exists() and any(p.name not in ("user", "user.pub") or p.is_symlink() for p in global_config.iterdir()):
            raise ValueError("Global Lima configuration is forbidden in Relay's private VM home")
        return {
            key: value for key, value in os.environ.items()
            if key in ("PATH", "HOME", "USER", "LOGNAME", "TMPDIR", "LANG")
        } | {"LIMA_HOME": str(self.state)}

    def _run(self, args: list[str], timeout: int = 30) -> str:
        executable = shutil.which("limactl")
        if executable is None:
            raise RuntimeError("Lima is required for isolated Worker execution")
        result = subprocess.run(
            [executable, "--tty=false", *args], env=self._environment(),
            capture_output=True, text=True, timeout=timeout, check=False,
            stdin=subprocess.DEVNULL,
        )
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or "Worker VM operation failed")
        return result.stdout

    def create(self) -> None:
        """Create once. Refuse to adopt an existing, potentially shared VM."""
        self._environment()
        if shutil.disk_usage(self.state).free < 24 * 1024 ** 3:
            raise RuntimeError("At least 24 GiB of free disk space is required before creating the Worker VM")
        if (self.state / INSTANCE).exists() or (self.state / INSTANCE).is_symlink():
            raise RuntimeError("Worker VM already exists; refusing to overwrite or adopt it")
        template = self.state / "worker.yaml"
        descriptor = os.open(template, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(CONFIG, stream, indent=2)
            stream.write("\n")
        self._run(["create", "--name", INSTANCE, "--plain", "--mount-none", str(template)], timeout=120)

    def status(self) -> str:
        output = self._run(["list", "--json", INSTANCE])
        records = [json.loads(line) for line in output.splitlines() if line.strip()]
        if not records:
            return "Missing"
        if len(records) != 1 or records[0].get("name") != INSTANCE:
            raise RuntimeError("Unexpected Worker VM inventory")
        return str(records[0].get("status", "Unknown"))
