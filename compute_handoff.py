#!/usr/bin/env python3
"""Small Mac controller for explicitly configured Linux compute workers."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


CONFIG_PATH = Path.home() / ".config" / "compute-handoff" / "config.json"
REMOTE_WORKER = r'''import json, os, pathlib, shutil, signal, subprocess, sys, tempfile, time

def memory_info():
    values = {}
    with open("/proc/meminfo", encoding="utf-8") as f:
        for line in f:
            key, rest = line.split(":", 1)
            parts = rest.split()
            if parts and parts[0].isdigit():
                values[key] = int(parts[0]) * 1024
    return values

def battery_info():
    root = pathlib.Path("/sys/class/power_supply")
    if not root.exists():
        return None
    for item in root.glob("BAT*"):
        try:
            capacity = int((item / "capacity").read_text().strip())
            state = (item / "status").read_text().strip()
            return {"percent": capacity, "state": state}
        except (OSError, ValueError):
            continue
    return None

def sample(workspace):
    mem = memory_info()
    cpu_count = os.cpu_count() or 1
    try:
        load1, load5, load15 = os.getloadavg()
    except OSError:
        load1 = load5 = load15 = None
    base = pathlib.Path(workspace).expanduser()
    disk_path = base if base.exists() else pathlib.Path.home()
    disk = shutil.disk_usage(disk_path)
    processes = []
    try:
        result = subprocess.run(["ps", "-eo", "pid,comm,rss,%cpu", "--sort=-rss", "--no-headers"], capture_output=True, text=True, timeout=3, check=False)
        for line in result.stdout.splitlines()[:5]:
            parts = line.split(None, 3)
            if len(parts) == 4:
                processes.append({"pid": int(parts[0]), "name": parts[1], "rss_mib": round(int(parts[2]) / 1024, 1), "cpu_percent": float(parts[3])})
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return {
        "hostname": os.uname().nodename,
        "cpu_count": cpu_count,
        "load": [round(x, 2) for x in (load1, load5, load15)] if load1 is not None else None,
        "memory_total_mib": round(mem.get("MemTotal", 0) / 1048576),
        "memory_available_mib": round(mem.get("MemAvailable", 0) / 1048576),
        "swap_free_mib": round(mem.get("SwapFree", 0) / 1048576),
        "disk_free_gib": round(disk.free / (1024 ** 3), 2),
        "battery": battery_info(),
        "top_processes": processes,
        "sampled_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

def remote_path(value, workspace):
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("path must be a non-empty string")
    path = pathlib.Path(value).expanduser()
    return path if path.is_absolute() else pathlib.Path(workspace).expanduser() / path

def resource_reasons(snapshot, limits):
    reasons = []
    if snapshot["memory_available_mib"] < limits["min_available_mib"]:
        reasons.append("available RAM is below the configured reserve")
    if snapshot["load"] and snapshot["load"][0] / max(snapshot["cpu_count"], 1) > limits["max_load_per_cpu"]:
        reasons.append("CPU load is above the configured limit")
    battery = snapshot["battery"]
    if battery and battery["state"].lower() not in ("charging", "full") and battery["percent"] < limits["min_battery_percent"]:
        reasons.append("battery is below the configured minimum")
    return reasons

def read_tail(file):
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(max(0, size - 1048576))
    return file.read().decode("utf-8", errors="replace"), size > 1048576

def run_remote_command(request, workspace, snapshot):
    command = request.get("command")
    if not isinstance(command, str) or not command.strip() or "\x00" in command:
        raise ValueError("command must be a non-empty shell command string")
    timeout = int(request.get("timeout_seconds", 3600))
    if not 1 <= timeout <= 86400:
        raise ValueError("timeout_seconds must be between 1 and 86400")
    input_text = request.get("stdin")
    if input_text is not None and (not isinstance(input_text, str) or len(input_text.encode("utf-8")) > 1048576):
        raise ValueError("stdin must be text no larger than 1 MiB")
    cwd = remote_path(request.get("cwd", str(workspace)), workspace).resolve()
    if not cwd.is_dir():
        raise ValueError("working directory does not exist or is not a directory: " + str(cwd))
    limits = request["limits"]
    reasons = resource_reasons(snapshot, limits)
    if reasons:
        return {"ok": False, "error": "Resource gate declined the command: " + "; ".join(reasons), "status_before": snapshot}
    command_argv = ["bash", "-lc", command]
    ionice = shutil.which("ionice")
    if ionice:
        command_argv = [ionice, "-c", "3", "--"] + command_argv
    input_bytes = input_text.encode("utf-8") if input_text is not None else None
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            proc = subprocess.Popen(
                command_argv,
                cwd=str(cwd),
                stdin=subprocess.PIPE if input_bytes is not None else subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                shell=False,
                start_new_session=True,
                preexec_fn=lambda: os.nice(10),
            )
            try:
                proc.communicate(input=input_bytes, timeout=timeout)
                timed_out = False
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
        except OSError as error:
            return {"ok": False, "error": "Could not start remote command: " + str(error)}
        stdout, stdout_truncated = read_tail(out)
        stderr, stderr_truncated = read_tail(err)
    return {
        "ok": True,
        "exit_code": 124 if timed_out else proc.returncode,
        "timed_out": timed_out,
        "cwd": str(cwd),
        "priority": "nice +10" + (", ionice idle class" if ionice else ""),
        "stdout": stdout,
        "stderr": stderr,
        "output_truncated": stdout_truncated or stderr_truncated,
        "status_before": snapshot,
        "status_after": sample(workspace),
    }

def main():
    request = json.load(sys.stdin)
    workspace = request["workspace"]
    snapshot = sample(workspace)
    op = request["op"]
    if op == "status":
        print(json.dumps({"ok": True, "status": snapshot}))
        return
    if op == "list_directory":
        path = remote_path(request.get("path", "."), workspace).resolve()
        if not path.is_dir():
            print(json.dumps({"ok": False, "error": "Not a directory: " + str(path)}))
            return
        entries = []
        for item in sorted(path.iterdir(), key=lambda entry: entry.name.casefold())[:500]:
            try:
                kind = "symlink" if item.is_symlink() else "directory" if item.is_dir() else "file" if item.is_file() else "other"
                entries.append({"name": item.name, "type": kind, "size_bytes": item.stat().st_size if kind == "file" else None})
            except OSError:
                entries.append({"name": item.name, "type": "unavailable", "size_bytes": None})
        print(json.dumps({"ok": True, "path": str(path), "entries": entries, "truncated": len(entries) == 500}))
        return
    if op == "read_file":
        path = remote_path(request.get("path"), workspace).resolve()
        if not path.is_file():
            print(json.dumps({"ok": False, "error": "Not a regular file: " + str(path)}))
            return
        with path.open("rb") as stream:
            content = stream.read(1048577)
        if len(content) > 1048576:
            print(json.dumps({"ok": False, "error": "File exceeds the 1 MiB read limit; use remote_exec to inspect a smaller range."}))
            return
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            print(json.dumps({"ok": False, "error": "File is not UTF-8 text; use remote_exec for binary-safe operations."}))
            return
        print(json.dumps({"ok": True, "path": str(path), "content": text}))
        return
    if op == "write_file":
        path = remote_path(request.get("path"), workspace).resolve()
        content = request.get("content")
        if not isinstance(content, str) or len(content.encode("utf-8")) > 2097152:
            print(json.dumps({"ok": False, "error": "content must be text no larger than 2 MiB"}))
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and not path.is_file():
            print(json.dumps({"ok": False, "error": "Destination is not a regular file: " + str(path)}))
            return
        mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
        fd, temp_name = tempfile.mkstemp(prefix="." + path.name + ".", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temp_name, mode)
            os.replace(temp_name, path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        print(json.dumps({"ok": True, "path": str(path.resolve()), "bytes_written": len(content.encode("utf-8"))}))
        return
    if op == "exec":
        print(json.dumps(run_remote_command(request, workspace, snapshot)))
        return
    if op != "run":
        raise ValueError("unsupported operation")
    base = pathlib.Path(workspace).expanduser().resolve()
    limits = request["limits"]
    reasons = resource_reasons(snapshot, limits)
    if reasons:
        print(json.dumps({"ok": False, "error": "Resource gate declined the job: " + "; ".join(reasons), "status": snapshot}))
        return
    if not base.exists():
        base.mkdir(parents=True, exist_ok=True)
    project = request.get("project")
    run_dir = base.resolve()
    project_info = None
    if project:
        name = project.get("name", "")
        branch = project.get("branch", "")
        commit = project.get("commit", "")
        repo_url = project.get("repo_url", "")
        if not name or name in (".", "..") or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for c in name):
            print(json.dumps({"ok": False, "error": "Unsafe project directory name."}))
            return
        if not branch or branch.startswith("-") or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._/-" for c in branch) or ".." in branch.split("/"):
            print(json.dumps({"ok": False, "error": "Unsafe or unsupported branch name."}))
            return
        if not commit or any(c not in "0123456789abcdef" for c in commit.lower()):
            print(json.dumps({"ok": False, "error": "Invalid project commit identifier."}))
            return
        if not repo_url or repo_url.startswith("-") or "\x00" in repo_url:
            print(json.dumps({"ok": False, "error": "Invalid Git origin URL."}))
            return
        project_dir = (run_dir / name).resolve()
        if project_dir.parent != run_dir:
            print(json.dumps({"ok": False, "error": "Project path escaped the configured remote workspace."}))
            return
        created = False
        if not project_dir.exists():
            clone = subprocess.run(["git", "clone", "--branch", branch, "--single-branch", "--", repo_url, str(project_dir)], cwd=str(run_dir), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300, check=False)
            if clone.returncode:
                detail = (clone.stderr or clone.stdout).strip()[-4000:]
                print(json.dumps({"ok": False, "error": "Remote clone failed. Configure Git access on the Dell and ensure the branch is pushed. " + detail}))
                return
            created = True
        if not (project_dir / ".git").exists():
            print(json.dumps({"ok": False, "error": "A non-Git directory already occupies the remote project path; left it untouched."}))
            return
        origin = subprocess.run(["git", "-C", str(project_dir), "remote", "get-url", "origin"], capture_output=True, text=True, check=False)
        current_branch = subprocess.run(["git", "-C", str(project_dir), "branch", "--show-current"], capture_output=True, text=True, check=False)
        current_commit = subprocess.run(["git", "-C", str(project_dir), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
        if origin.returncode or origin.stdout.strip() != repo_url:
            print(json.dumps({"ok": False, "error": "Remote project path exists but its origin does not match; left it untouched."}))
            return
        if current_branch.returncode or current_branch.stdout.strip() != branch:
            print(json.dumps({"ok": False, "error": "Remote checkout is on a different branch; left it untouched."}))
            return
        if current_commit.returncode or current_commit.stdout.strip().lower() != commit.lower():
            print(json.dumps({"ok": False, "error": "Remote checkout is at a different commit. Update it deliberately, then retry."}))
            return
        run_dir = project_dir
        project_info = {"path": str(project_dir), "branch": branch, "commit": commit, "cloned": created}
    argv = request["argv"]
    prepare_argv = request.get("prepare_argv")
    for label, command_argv in (("prepare", prepare_argv), ("recipe", argv)):
        if command_argv is None and label == "prepare":
            continue
        if not isinstance(command_argv, list) or not command_argv or any(not isinstance(x, str) or "\x00" in x for x in command_argv):
            raise ValueError(label + " argv must be a non-empty list of strings")
    timeout = int(request["timeout_seconds"])
    ionice = shutil.which("ionice")
    start = time.monotonic()
    outputs = []
    def run_one(label, command_argv):
        command = command_argv
        if ionice:
            command = [ionice, "-c", "3", "--"] + command
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            try:
                proc = subprocess.Popen(command, cwd=str(run_dir), stdin=subprocess.DEVNULL, stdout=out, stderr=err, shell=False, preexec_fn=lambda: os.nice(10))
                try:
                    exit_code = proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
                    exit_code = 124
                    timed_out = True
                else:
                    timed_out = False
            except OSError as e:
                return {"ok": False, "error": "Could not start " + label + " command: " + str(e)}
            def tail(file):
                file.seek(0, os.SEEK_END)
                size = file.tell()
                file.seek(max(0, size - 1048576))
                value = file.read().decode("utf-8", errors="replace")
                return value, size > 1048576
            stdout, stdout_truncated = tail(out)
            stderr, stderr_truncated = tail(err)
            return {"ok": True, "exit_code": exit_code, "timed_out": timed_out, "stdout": stdout, "stderr": stderr, "output_truncated": stdout_truncated or stderr_truncated}
    for label, command_argv in (("prepare", prepare_argv), ("recipe", argv)):
        if command_argv is None:
            continue
        result = run_one(label, command_argv)
        outputs.append({"step": label, **result})
        if not result.get("ok") or result.get("exit_code") != 0:
            print(json.dumps({"ok": False, "error": label + " step failed.", "failed_step": label, "steps": outputs, "project": project_info, "status": snapshot}))
            return
    response = {
        "ok": True,
        "exit_code": outputs[-1]["exit_code"],
        "timed_out": any(item.get("timed_out", False) for item in outputs),
        "duration_seconds": round(time.monotonic() - start, 1),
        "steps": outputs,
        "project": project_info,
        "priority": "nice +10" + (", ionice idle class" if ionice else ""),
        "status_after": sample(workspace),
    }
    print(json.dumps(response))

main()
'''


def default_config() -> dict[str, Any]:
    return {
        "ssh_host": "dell",
        "remote_workdir": "~/compute-handoff-work",
        "limits": {
            "min_available_mib": 1536,
            "max_load_per_cpu": 1.0,
            "min_battery_percent": 30,
        },
        "recipes": {
            "example": {
                "description": "Replace this with a safe, repeatable task in argv form.",
                "argv": ["python3", "--version"],
                "timeout_seconds": 3600,
            }
        },
    }


def load_config(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"No config found. Run: compute-handoff init (expected {path})")
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Cannot read config {path}: {exc}")
    host = data.get("ssh_host")
    workdir = data.get("remote_workdir")
    if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9_.@-]+", host) or host.startswith("-"):
        raise SystemExit("ssh_host must be a simple OpenSSH config alias or user@host")
    if not isinstance(workdir, str) or not re.fullmatch(r"(?:/[A-Za-z0-9_./-]+|~/[A-Za-z0-9_./-]+)", workdir) or ".." in Path(workdir.replace("~", "/home/placeholder", 1)).parts:
        raise SystemExit("remote_workdir must be an absolute Linux path (no spaces or '..')")
    identity_file = data.get("identity_file")
    if identity_file is not None and (not isinstance(identity_file, str) or "\x00" in identity_file):
        raise SystemExit("identity_file must be a local SSH private-key path")
    limits = data.get("limits", {})
    if not isinstance(limits, dict):
        raise SystemExit("limits must be an object")
    data["limits"] = {
        "min_available_mib": int(limits.get("min_available_mib", 1536)),
        "max_load_per_cpu": float(limits.get("max_load_per_cpu", 1.0)),
        "min_battery_percent": int(limits.get("min_battery_percent", 30)),
    }
    recipes = data.get("recipes", {})
    if not isinstance(recipes, dict):
        raise SystemExit("recipes must be an object")
    data["recipes"] = recipes
    return data


def request_worker(config: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    request = {"workspace": config["remote_workdir"], **payload}
    login_command = "exec python3 -c " + shlex.quote(REMOTE_WORKER)
    remote_cmd = "bash -lc " + shlex.quote(login_command)
    ssh_cmd = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=7"]
    identity_file = config.get("identity_file")
    if identity_file:
        ssh_cmd.extend(["-i", os.path.expanduser(identity_file), "-o", "IdentitiesOnly=yes"])
    ssh_cmd.extend([config["ssh_host"], remote_cmd])
    try:
        if payload.get("op") == "run":
            timeout = int(payload.get("timeout_seconds", 3600)) * 2 + 330
        elif payload.get("op") == "exec":
            timeout = int(payload.get("timeout_seconds", 3600)) + 60
        else:
            timeout = 60
        result = subprocess.run(ssh_cmd, input=json.dumps(request), text=True, capture_output=True, timeout=timeout)
    except FileNotFoundError:
        raise SystemExit("OpenSSH client not found. Install or enable ssh on this Mac.")
    except subprocess.TimeoutExpired:
        raise SystemExit("SSH request timed out.")
    if result.returncode:
        detail = result.stderr.strip() or f"ssh exited {result.returncode}"
        raise SystemExit(f"Remote request failed: {detail}")
    try:
        lines = result.stdout.splitlines()
        if not lines:
            raise json.JSONDecodeError("empty worker response", "", 0)
        return json.loads(lines[-1])
    except json.JSONDecodeError:
        raise SystemExit("Worker returned invalid data. Check remote Python 3 and SSH connectivity.")


MCP_INSTRUCTIONS = (
    "Keep Codex reasoning on the Mac; use the Linux worker as the project machine by default. Unless "
    "the user requests another machine, run remote_status before substantial work and use "
    "remote_list_directory, remote_read_file, remote_write_file, and remote_exec for project files and "
    "commands. Do not use the Mac shell or filesystem for project work. Commands run as the configured "
    "SSH user; remote_exec has that account's permissions. It is resource-gated and low priority. Clone "
    "projects on Linux; Mac files and environment variables are not copied. Ask before destructive or "
    "privileged actions unless the user already authorized them."
)


MCP_TOOLS = [
    {
        "name": "remote_status",
        "description": "Inspect the Linux worker's RAM, CPU load, disk space, battery, and largest processes.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "remote_list_directory",
        "description": "List a directory on Linux. Relative paths resolve from the configured remote workspace. Returns at most 500 entries.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Absolute, home-relative, or workspace-relative Linux path. Defaults to the configured workspace."}},
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "remote_read_file",
        "description": "Read a UTF-8 text file from Linux, up to 1 MiB. Relative paths resolve from the configured remote workspace.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Absolute, home-relative, or workspace-relative Linux file path."}},
            "required": ["path"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "remote_write_file",
        "description": "Atomically create or replace a UTF-8 text file on Linux. Parent directories are created, new files default to mode 0600, and content is limited to 2 MiB.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Absolute, home-relative, or workspace-relative Linux file path."},
                "content": {"type": "string", "description": "Complete UTF-8 text to write."},
            },
            "required": ["path", "content"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": False},
    },
    {
        "name": "remote_exec",
        "description": "Run an arbitrary Bash login-shell command on Linux as the configured SSH user. Defaults to the remote workspace, checks resource thresholds, applies nice +10 and ionice idle priority when available, and returns output and exit status. It can read or change anything that SSH user can access.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Shell command to execute on Linux."},
                "cwd": {"type": "string", "description": "Optional absolute, home-relative, or workspace-relative working directory."},
                "stdin": {"type": "string", "description": "Optional text to send to the command's standard input (maximum 1 MiB)."},
                "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 86400, "default": 3600},
            },
            "required": ["command"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": True},
    },
]


def mcp_tool_call(name: str, arguments: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any]
    if name == "remote_status":
        payload = {"op": "status"}
    elif name == "remote_list_directory":
        payload = {"op": "list_directory", "path": arguments.get("path", ".")}
    elif name == "remote_read_file":
        payload = {"op": "read_file", "path": arguments.get("path")}
    elif name == "remote_write_file":
        payload = {"op": "write_file", "path": arguments.get("path"), "content": arguments.get("content")}
    elif name == "remote_exec":
        timeout = arguments.get("timeout_seconds", 3600)
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 86400:
            raise ValueError("timeout_seconds must be an integer from 1 to 86400")
        payload = {
            "op": "exec",
            "command": arguments.get("command"),
            "cwd": arguments.get("cwd", config["remote_workdir"]),
            "stdin": arguments.get("stdin"),
            "timeout_seconds": timeout,
            "limits": config["limits"],
        }
    else:
        raise ValueError("unknown remote tool: " + name)
    try:
        result = request_worker(config, payload)
    except SystemExit as error:
        return {"content": [{"type": "text", "text": str(error)}], "isError": True}
    if not result.get("ok"):
        detail = result.get("error", "Remote operation failed")
        snapshot = result.get("status") or result.get("status_before")
        if snapshot:
            detail += "\n" + format_status(snapshot)
        return {"content": [{"type": "text", "text": detail}], "isError": True}
    if name == "remote_status":
        text = format_status(result["status"])
    elif name == "remote_read_file":
        text = result["content"]
    elif name == "remote_exec":
        text = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        text = json.dumps(result, ensure_ascii=False, indent=2)
    return {"content": [{"type": "text", "text": text}]}


def mcp_server(config: dict[str, Any]) -> int:
    supported_versions = {"2025-11-25", "2025-06-18", "2024-11-05"}
    for line in sys.stdin:
        try:
            message = json.loads(line)
        except json.JSONDecodeError as error:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error: " + str(error)}}
            print(json.dumps(response, ensure_ascii=False), flush=True)
            continue
        if not isinstance(message, dict):
            continue
        method = message.get("method")
        request_id = message.get("id")
        if method in ("notifications/initialized", "notifications/cancelled", "notifications/progress"):
            continue
        if method == "exit":
            break
        if method == "initialize":
            params = message.get("params") if isinstance(message.get("params"), dict) else {}
            requested_version = params.get("protocolVersion")
            result = {
                "protocolVersion": requested_version if requested_version in supported_versions else "2025-11-25",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "compute-relay", "version": "0.2.0"},
                "instructions": MCP_INSTRUCTIONS,
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": MCP_TOOLS}
        elif method == "tools/call":
            params = message.get("params") if isinstance(message.get("params"), dict) else {}
            name = params.get("name")
            arguments = params.get("arguments", {})
            try:
                if not isinstance(name, str) or not isinstance(arguments, dict):
                    raise ValueError("tools/call requires a tool name and object arguments")
                result = mcp_tool_call(name, arguments, config)
            except Exception as error:
                result = {"content": [{"type": "text", "text": str(error)}], "isError": True}
        elif request_id is not None:
            response = {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}
            print(json.dumps(response, ensure_ascii=False), flush=True)
            continue
        else:
            continue
        if request_id is not None:
            response = {"jsonrpc": "2.0", "id": request_id, "result": result}
            print(json.dumps(response, ensure_ascii=False), flush=True)
    return 0


def format_status(status: dict[str, Any]) -> str:
    load = status.get("load")
    load_text = ", ".join(map(str, load)) if load else "unavailable"
    battery = status.get("battery")
    battery_text = f"{battery['percent']}% ({battery['state']})" if battery else "not reported"
    lines = [
        f"Worker: {status.get('hostname', '?')}",
        f"CPU: {status.get('cpu_count', '?')} cores; load avg 1/5/15m: {load_text}",
        f"RAM available: {status.get('memory_available_mib', '?')} MiB / {status.get('memory_total_mib', '?')} MiB; swap free: {status.get('swap_free_mib', '?')} MiB",
        f"Disk free near workspace: {status.get('disk_free_gib', '?')} GiB",
        f"Battery: {battery_text}",
        "Largest processes (observed only; none will be stopped):",
    ]
    for p in status.get("top_processes", []):
        lines.append(f"  PID {p['pid']:>6}  {p['rss_mib']:>7} MiB  CPU {p['cpu_percent']:>5.1f}%  {p['name']}")
    return "\n".join(lines)


def cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.config).expanduser()
    if path.exists():
        print(f"Config already exists; left unchanged: {path}", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(default_config(), indent=2) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    print(f"Created {path}. Edit ssh_host and remote_workdir before connecting.")
    return 0


def cmd_status(config: dict[str, Any]) -> int:
    response = request_worker(config, {"op": "status"})
    if not response.get("ok"):
        print(response.get("error", "Worker status failed"), file=sys.stderr)
        return 1
    print(format_status(response["status"]))
    return 0


def cmd_exec(config: dict[str, Any], command: str, cwd: str | None, timeout: int, read_stdin: bool) -> int:
    if not 1 <= timeout <= 86400:
        print("timeout-seconds must be between 1 and 86400.", file=sys.stderr)
        return 2
    input_text = None
    if read_stdin:
        input_text = sys.stdin.read(1048577)
        if len(input_text.encode("utf-8")) > 1048576:
            print("stdin exceeds the 1 MiB limit.", file=sys.stderr)
            return 2
    response = request_worker(config, {
        "op": "exec",
        "command": command,
        "cwd": cwd or config["remote_workdir"],
        "stdin": input_text,
        "timeout_seconds": timeout,
        "limits": config["limits"],
    })
    if not response.get("ok"):
        print(response.get("error", "Remote command failed."), file=sys.stderr)
        snapshot = response.get("status_before")
        if snapshot:
            print(format_status(snapshot), file=sys.stderr)
        return 1
    if response.get("stdout"):
        print(response["stdout"], end="" if response["stdout"].endswith("\n") else "\n")
    if response.get("stderr"):
        print(response["stderr"], file=sys.stderr, end="" if response["stderr"].endswith("\n") else "\n")
    if response.get("output_truncated"):
        print("Remote output was truncated to its last 1 MiB per stream.", file=sys.stderr)
    if response.get("timed_out"):
        print("Remote command exceeded its timeout and its process group was stopped.", file=sys.stderr)
    return int(response["exit_code"])


def git_value(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, check=False)
    if result.returncode:
        detail = result.stderr.strip() or "Git command failed."
        raise SystemExit(detail)
    return result.stdout.strip()


def discover_project(path: str) -> dict[str, str]:
    local_path = Path(path).expanduser().resolve()
    if not local_path.exists():
        raise SystemExit(f"Project path does not exist: {local_path}")
    try:
        root_text = git_value(local_path, "rev-parse", "--show-toplevel")
    except SystemExit:
        raise SystemExit(f"--project must point inside a Git working tree: {local_path}")
    root = Path(root_text).resolve()
    dirty = git_value(root, "status", "--porcelain", "--untracked-files=all")
    if dirty:
        raise SystemExit("Local project has uncommitted or untracked changes. Push/commit them first; this clone flow intentionally does not copy local files.")
    repo_url = git_value(root, "remote", "get-url", "origin")
    if "\x00" in repo_url or repo_url.startswith("-"):
        raise SystemExit("Git origin URL is not safe to pass to the remote clone operation.")
    if "://" in repo_url:
        parsed = urlsplit(repo_url)
        if parsed.scheme not in ("https", "ssh") or parsed.password or (parsed.scheme == "https" and parsed.username) or parsed.query or parsed.fragment:
            raise SystemExit("Use a credential-free Git origin URL; configure repository access on the Dell itself.")
    elif not re.fullmatch(r"(?:[A-Za-z0-9_.-]+@)?[A-Za-z0-9_.-]+:.+", repo_url):
        raise SystemExit("Origin must be an SSH, HTTPS, or Git URL reachable from the Dell.")
    branch = git_value(root, "branch", "--show-current")
    if not branch:
        raise SystemExit("Project is in detached-HEAD state. Check out a named branch before handing it off.")
    commit = git_value(root, "rev-parse", "HEAD")
    name = root.name
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name) or name in (".", ".."):
        raise SystemExit("Project folder name must use letters, numbers, dots, underscores, or hyphens for remote cloning.")
    return {"name": name, "repo_url": repo_url, "branch": branch, "commit": commit}


def cmd_run(config: dict[str, Any], name: str, yes: bool, project_path: str | None) -> int:
    recipe = config["recipes"].get(name)
    if not isinstance(recipe, dict):
        names = ", ".join(sorted(config["recipes"])) or "(none configured)"
        print(f"Unknown recipe {name!r}. Configured recipes: {names}", file=sys.stderr)
        return 2
    argv = recipe.get("argv")
    if not isinstance(argv, list) or not argv or not all(isinstance(x, str) for x in argv):
        print(f"Recipe {name!r} needs a non-empty argv list of strings.", file=sys.stderr)
        return 2
    timeout = int(recipe.get("timeout_seconds", 3600))
    if not 1 <= timeout <= 86400:
        print("timeout_seconds must be between 1 and 86400.", file=sys.stderr)
        return 2
    prepare_argv = recipe.get("prepare_argv")
    if prepare_argv is not None and (not isinstance(prepare_argv, list) or not prepare_argv or not all(isinstance(x, str) for x in prepare_argv)):
        print(f"Recipe {name!r} prepare_argv must be a non-empty argv array.", file=sys.stderr)
        return 2
    project = discover_project(project_path) if project_path else None
    print(f"Recipe: {name} — {recipe.get('description', 'No description')}")
    print("argv: " + shlex.join(argv))
    if prepare_argv:
        print("prepare argv: " + shlex.join(prepare_argv))
    if project:
        print(f"Project: {project['name']} branch {project['branch']} at {project['commit'][:12]} (clean local checkout)")
        print("The Dell will clone it if missing; Git credentials and login-shell environment come from the Dell.")
    if not yes:
        try:
            answer = input("Run this recipe on the remote worker? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            return 130
        if answer != "y":
            return 0
    request = {
        "op": "run",
        "argv": argv,
        "prepare_argv": prepare_argv,
        "timeout_seconds": timeout,
        "limits": config["limits"],
    }
    if project:
        request["project"] = project
    response = request_worker(config, request)
    if response.get("status"):
        print(format_status(response["status"]))
    if not response.get("ok"):
        for step in response.get("steps", []):
            print_step_output(step)
        print(response.get("error", "Remote job declined"), file=sys.stderr)
        return 1
    remote_project = response.get("project")
    if remote_project:
        action = "cloned" if remote_project["cloned"] else "reused"
        print(f"Remote project {action}: {remote_project['path']} ({remote_project['branch']} @ {remote_project['commit'][:12]})")
    print(f"\nFinished in {response['duration_seconds']}s; exit code {response['exit_code']}; priority {response['priority']}.")
    if response.get("timed_out"):
        print("The recipe exceeded its timeout and was stopped.")
    for step in response.get("steps", []):
        print_step_output(step)
    return int(response["exit_code"])


def print_step_output(step: dict[str, Any]) -> None:
    if step.get("output_truncated"):
        print(f"Only the last 1 MiB of {step.get('step', 'command')} output is shown.")
    if step.get("stdout"):
        print(f"\n--- {step.get('step', 'command')} stdout (tail) ---\n" + step["stdout"], end="" if step["stdout"].endswith("\n") else "\n")
    if step.get("stderr"):
        print(f"\n--- {step.get('step', 'command')} stderr (tail) ---\n" + step["stderr"], end="" if step["stderr"].endswith("\n") else "\n")


def main() -> int:
    parser = argparse.ArgumentParser(prog="compute-handoff", description="Use a Linux worker as a remote workstation over SSH.")
    parser.add_argument("--config", default=str(CONFIG_PATH), help=f"config file (default: {CONFIG_PATH})")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="create an example config without overwriting an existing one")
    sub.add_parser("status", help="inspect remote resources and largest processes")
    sub.add_parser("mcp", help="serve remote Linux file and command tools to Codex over stdio")
    remote_exec = sub.add_parser("exec", help="run an arbitrary resource-gated Bash command on Linux")
    remote_exec.add_argument("--cwd", help="Linux working directory (default: configured remote workspace)")
    remote_exec.add_argument("--timeout-seconds", type=int, default=3600, help="command timeout from 1 to 86400 seconds")
    remote_exec.add_argument("--stdin", action="store_true", help="send up to 1 MiB from local stdin to the remote command")
    remote_exec.add_argument("remote_command", help="Bash login-shell command to run on Linux")
    run = sub.add_parser("run", help="run a named configured recipe on the remote worker")
    run.add_argument("recipe")
    run.add_argument("--project", metavar="PATH", help="clone/use this local Git project at the same commit on the Dell")
    run.add_argument("--yes", action="store_true", help="skip the interactive confirmation")
    args = parser.parse_args()
    if args.command == "init":
        return cmd_init(args)
    config = load_config(Path(args.config).expanduser())
    if args.command == "status":
        return cmd_status(config)
    if args.command == "mcp":
        return mcp_server(config)
    if args.command == "exec":
        return cmd_exec(config, args.remote_command, args.cwd, args.timeout_seconds, args.stdin)
    return cmd_run(config, args.recipe, args.yes, args.project)


if __name__ == "__main__":
    raise SystemExit(main())
