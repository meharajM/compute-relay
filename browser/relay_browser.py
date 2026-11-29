#!/usr/bin/env python3
"""Install and supervise a private Dell-hosted Firefox MCP session."""

from __future__ import annotations

import fcntl
import json
import os
import re
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading


NODE_VERSION = "22.23.5"
FIREFOX_MCP_VERSION = "0.11.1"
MARKER = "compute-relay-browser-v1\n"
ROOT = Path.home() / ".local" / "share" / "compute-relay-browser"
RUNTIME_NAME = f"node-{NODE_VERSION}-firefox-mcp-{FIREFOX_MCP_VERSION}"
MIN_MEMORY_MIB = 1536
MIN_DISK_BYTES = 2 * 1024 ** 3


def managed_root():
    if ROOT.is_symlink():
        raise RuntimeError("Browser directory is a symlink; left it untouched.")
    if not ROOT.exists():
        ROOT.mkdir(mode=0o700, parents=True)
        (ROOT / ".compute-relay-browser").write_text(MARKER, encoding="utf-8")
    marker = ROOT / ".compute-relay-browser"
    if not ROOT.is_dir() or marker.is_symlink() or not marker.is_file() or marker.read_text(encoding="utf-8") != MARKER:
        raise RuntimeError("Browser directory is not managed by Compute Relay; left it untouched.")
    if ROOT.stat().st_uid != os.getuid() or ROOT.stat().st_mode & 0o077:
        raise RuntimeError("Browser directory must be owned by the current user and private (mode 700).")
    return ROOT


def resource_problem(path):
    memory = {}
    with open("/proc/meminfo", encoding="ascii") as stream:
        for line in stream:
            key, value = line.split(":", 1)
            parts = value.split()
            if parts and parts[0].isdigit():
                memory[key] = int(parts[0]) * 1024
    if memory.get("MemAvailable", 0) < MIN_MEMORY_MIB * 1024 ** 2:
        return "available memory is below the 1536 MiB reserve"
    if shutil.disk_usage(path).free < MIN_DISK_BYTES:
        return "free disk space is below the 2 GiB reserve"
    if os.getloadavg()[0] > (os.cpu_count() or 1):
        return "CPU load is above the per-core limit"
    power = Path("/sys/class/power_supply")
    for battery in power.glob("BAT*"):
        try:
            capacity = int((battery / "capacity").read_text().strip())
            state = (battery / "status").read_text().strip().lower()
        except (OSError, ValueError):
            continue
        if state not in ("charging", "full") and capacity < 30:
            return "battery is below the 30% minimum"
    return None


def verify_runtime(runtime):
    node = runtime / "node_modules" / "node" / "bin" / "node"
    server = runtime / "node_modules" / "@mozilla" / "firefox-mcp" / "dist" / "index.js"
    if runtime.is_symlink() or not node.is_file() or not os.access(node, os.X_OK) or not server.is_file():
        raise RuntimeError("Browser runtime is missing or incomplete; run browser installation.")
    result = subprocess.run([str(node), "--version"], capture_output=True, text=True, timeout=10, check=False)
    if result.returncode or result.stdout.strip() != "v" + NODE_VERSION:
        raise RuntimeError("Installed browser Node version does not match the pinned version.")
    try:
        version = json.loads((server.parent.parent / "package.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError, TypeError):
        raise RuntimeError("Installed Firefox MCP package metadata is invalid.")
    if version != FIREFOX_MCP_VERSION:
        raise RuntimeError("Installed Firefox MCP version does not match the pinned version.")
    return node, server


def install():
    if sys.platform != "linux":
        raise RuntimeError("Install the browser bridge on Linux.")
    npm = shutil.which("npm")
    if not npm or not shutil.which("firefox"):
        raise RuntimeError("Linux needs npm and Firefox before browser installation.")
    root = managed_root()
    problem = resource_problem(root)
    if problem:
        raise RuntimeError("Browser installation declined: " + problem)
    lock = open(root / ".install.lock", "a", encoding="utf-8")
    with lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        runtime = root / RUNTIME_NAME
        if runtime.exists() or runtime.is_symlink():
            verify_runtime(runtime)
        else:
            staging = Path(tempfile.mkdtemp(prefix=".runtime-", dir=str(root)))
            try:
                environment = os.environ.copy()
                environment["npm_config_cache"] = str(root / "npm-cache")
                install_command = [npm, "install", "--prefix", str(staging), "--no-audit", "--no-fund", "--save-exact"]
                subprocess.run(install_command + ["node@" + NODE_VERSION], env=environment, stdout=sys.stderr, check=True)
                environment["PATH"] = str(staging / "node_modules" / "node" / "bin") + os.pathsep + environment.get("PATH", "")
                subprocess.run(install_command + ["@mozilla/firefox-mcp@" + FIREFOX_MCP_VERSION],
                               env=environment, stdout=sys.stderr, check=True)
                verify_runtime(staging)
                os.rename(staging, runtime)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
        target = root / "relay_browser.py"
        if target.is_symlink():
            raise RuntimeError("Installed browser bridge is a symlink; left it untouched.")
        source = Path(__file__).resolve().read_bytes()
        fd, name = tempfile.mkstemp(prefix=".bridge-", dir=str(root))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(source)
            os.chmod(name, 0o700)
            os.replace(name, target)
        finally:
            if os.path.exists(name):
                os.unlink(name)
        print("Browser bridge installed at " + str(target), file=sys.stderr)
        print("Run over SSH: python3 ~/.local/share/compute-relay-browser/relay_browser.py serve", file=sys.stderr)


def stop_group(process):
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)


def serve():
    if sys.platform != "linux":
        raise RuntimeError("The browser bridge must run on Linux.")
    root = managed_root()
    problem = resource_problem(root)
    if problem:
        raise RuntimeError("Browser start declined: " + problem)
    node, server = verify_runtime(root / RUNTIME_NAME)
    profile = root / "profile"
    if profile.is_symlink():
        raise RuntimeError("Browser profile is a symlink; left it untouched.")
    profile.mkdir(mode=0o700, exist_ok=True)
    if (profile / "firefox_mcp_profile").is_symlink():
        raise RuntimeError("Firefox MCP profile is a symlink; left it untouched.")
    if not profile.is_dir() or profile.stat().st_uid != os.getuid() or profile.stat().st_mode & 0o077:
        raise RuntimeError("Browser profile must be owned by the current user and private (mode 700).")
    lock = open(root / ".browser.lock", "a", encoding="utf-8")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise RuntimeError("Another Compute Relay browser session is using the private profile.")
    environment = os.environ.copy()
    environment["DISPLAY"] = environment.get("COMPUTE_RELAY_DISPLAY", ":0")
    environment["MOZ_ENABLE_WAYLAND"] = "0"
    environment["SE_CACHE_PATH"] = str(root / "selenium")
    os.nice(10)
    command = [str(node), str(server), "--profile-path", str(profile), "--tool-preset", "slim"]
    if shutil.which("ionice"):
        command = ["ionice", "-c", "3", *command]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=sys.stdout.buffer,
                               stderr=subprocess.PIPE, env=environment, start_new_session=True)
    input_closed = threading.Event()

    def forward_input():
        try:
            while True:
                data = os.read(sys.stdin.fileno(), 65536)
                if not data:
                    break
                process.stdin.write(data)
                process.stdin.flush()
        except (BrokenPipeError, OSError, ValueError):
            pass
        finally:
            try:
                process.stdin.close()
            except (BrokenPipeError, OSError, ValueError):
                pass
            input_closed.set()

    def forward_diagnostics():
        try:
            for line in process.stderr:
                safe = re.sub(rb"(?:https?://|data:|file://|blob:)\S+", b"[URL redacted]", line, flags=re.IGNORECASE)
                sys.stderr.buffer.write(safe)
                sys.stderr.buffer.flush()
        except (BrokenPipeError, OSError, ValueError):
            pass

    def terminate(_signal, _frame):
        input_closed.set()
        try:
            process.stdin.close()
        except (BrokenPipeError, OSError, ValueError):
            pass

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, terminate)
    diagnostics = threading.Thread(target=forward_diagnostics, daemon=True)
    diagnostics.start()
    thread = threading.Thread(target=forward_input, daemon=True)
    thread.start()
    try:
        while process.poll() is None:
            if input_closed.wait(0.25):
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    stop_group(process)
                break
        return process.returncode or 0
    finally:
        stop_group(process)
        diagnostics.join(timeout=2)
        lock.close()


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("install", "serve"):
        print("Usage: python3 browser/relay_browser.py {install|serve}", file=sys.stderr)
        return 2
    try:
        if sys.argv[1] == "install":
            install()
            return 0
        return serve()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print("Compute Relay browser: " + str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
