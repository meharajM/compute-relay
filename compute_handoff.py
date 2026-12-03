#!/usr/bin/env python3
"""Small Mac controller for explicitly configured Linux compute workers."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shlex
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


CONFIG_PATH = Path.home() / ".config" / "compute-handoff" / "config.json"
REMOTE_WORKER = Path(__file__).resolve().with_name("compute_relay_worker.py").read_text(encoding="utf-8")
DESKTOP_ACCESSIBILITY = (Path(__file__).resolve().parent / "desktop" / "accessibility.py").read_text(encoding="utf-8")


def default_config() -> dict[str, Any]:
    return {
        "ssh_host": "dell",
        "ssh_port": 22,
        "remote_workdir": "~/compute-handoff-work",
        "limits": {
            "min_available_mib": 1536,
            "min_free_gib": 2.0,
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
    if not isinstance(data, dict):
        raise SystemExit("Config root must be a JSON object.")
    host = data.get("ssh_host")
    workdir = data.get("remote_workdir")
    if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9_.@-]+", host) or host.startswith("-"):
        raise SystemExit("ssh_host must be a simple OpenSSH config alias or user@host")
    ssh_port = data.get("ssh_port", 22)
    if isinstance(ssh_port, bool) or not isinstance(ssh_port, int) or not 1 <= ssh_port <= 65535:
        raise SystemExit("ssh_port must be an integer from 1 to 65535")
    data["ssh_port"] = ssh_port
    if not isinstance(workdir, str) or not re.fullmatch(r"(?:/[A-Za-z0-9_./-]+|~/[A-Za-z0-9_./-]+)", workdir) or ".." in Path(workdir.replace("~", "/home/placeholder", 1)).parts:
        raise SystemExit("remote_workdir must be an absolute Linux path (no spaces or '..')")
    identity_file = data.get("identity_file")
    if identity_file is not None and (not isinstance(identity_file, str) or "\x00" in identity_file):
        raise SystemExit("identity_file must be a local SSH private-key path")
    known_hosts_file = data.get("known_hosts_file")
    if known_hosts_file is not None and (not isinstance(known_hosts_file, str) or "\x00" in known_hosts_file):
        raise SystemExit("known_hosts_file must be a local OpenSSH known-hosts path")
    limits = data.get("limits", {})
    if not isinstance(limits, dict):
        raise SystemExit("limits must be an object")
    if any(isinstance(limits.get(key), bool) for key in ("min_available_mib", "min_free_gib", "max_load_per_cpu", "min_battery_percent")):
        raise SystemExit("Resource limits must be numeric values, not booleans.")
    try:
        normalized_limits = {
            "min_available_mib": int(limits.get("min_available_mib", 1536)),
            "min_free_gib": float(limits.get("min_free_gib", 2.0)),
            "max_load_per_cpu": float(limits.get("max_load_per_cpu", 1.0)),
            "min_battery_percent": int(limits.get("min_battery_percent", 30)),
        }
    except (TypeError, ValueError, OverflowError):
        raise SystemExit("Resource limits must be numeric values.")
    if not math.isfinite(normalized_limits["min_free_gib"]) or not math.isfinite(normalized_limits["max_load_per_cpu"]):
        raise SystemExit("min_free_gib and max_load_per_cpu must be finite numbers.")
    if (
        normalized_limits["min_available_mib"] < 0
        or normalized_limits["min_free_gib"] < 0
        or normalized_limits["max_load_per_cpu"] < 0
        or not 0 <= normalized_limits["min_battery_percent"] <= 100
    ):
        raise SystemExit("Resource limits must be non-negative; min_battery_percent must be 0–100.")
    data["limits"] = normalized_limits
    recipes = data.get("recipes", {})
    if not isinstance(recipes, dict):
        raise SystemExit("recipes must be an object")
    data["recipes"] = recipes
    return data


def ssh_port_options(config: dict[str, Any]) -> list[str]:
    port = config.get("ssh_port", 22)
    return ["-p", str(port)] if port != 22 else []


def ssh_identity_options(config: dict[str, Any]) -> list[str]:
    options: list[str] = []
    known_hosts = config.get("known_hosts_file")
    if known_hosts:
        options.extend([
            "-F", "/dev/null", "-o", "StrictHostKeyChecking=yes",
            "-o", f"UserKnownHostsFile={os.path.expanduser(known_hosts)}",
            "-o", "GlobalKnownHostsFile=/dev/null",
        ])
    identity_file = config.get("identity_file")
    if identity_file:
        options.extend(["-i", os.path.expanduser(identity_file), "-o", "IdentitiesOnly=yes"])
    return options


def request_worker(
    config: dict[str, Any],
    payload: dict[str, Any],
    progress_callback: Any | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    request = {"workspace": config["remote_workdir"], **payload}
    login_command = (
        'if [ -x "$HOME/.local/share/compute-relay/runtime/bin/python3" ]; then '
        '_cr_python="$HOME/.local/share/compute-relay/runtime/bin/python3"; '
        'elif command -v python3 >/dev/null 2>&1; then _cr_python=$(command -v python3); '
        'else echo "Compute Relay Python runtime is unavailable; start Worker from the installed app." >&2; exit 127; fi; '
        'exec "$_cr_python" -c ' + shlex.quote(REMOTE_WORKER)
    )
    remote_cmd = "bash -lc " + shlex.quote(login_command)
    ssh_cmd = [
        "ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=7",
        "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
    ]
    ssh_cmd.extend(ssh_port_options(config))
    ssh_cmd.extend(ssh_identity_options(config))
    ssh_cmd.extend([config["ssh_host"], remote_cmd])
    if payload.get("op") in ("run", "exec", "local_agent", "local_research"):
        timeout = int(payload.get("timeout_seconds", 3600)) + 120
    elif payload.get("op") == "a2a_run":
        timeout = int(payload.get("timeout_seconds", 7200)) + 120
    elif payload.get("op") == "project_setup":
        timeout = 360
    elif payload.get("op") == "worktree_create":
        timeout = 180
    else:
        timeout = 60
    try:
        process = subprocess.Popen(
            ssh_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
    except FileNotFoundError:
        raise SystemExit("OpenSSH client not found. Install or enable ssh on this Mac.")

    worker_responses: list[dict[str, Any]] = []
    stdout_noise = [""]
    stderr_noise = [""]

    def remember_tail(target: list[str], value: str) -> None:
        target[0] = (target[0] + value)[-65536:]

    def read_stdout() -> None:
        for line in process.stdout:
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                remember_tail(stdout_noise, line)
                continue
            if isinstance(value, dict):
                worker_responses.append(value)
            else:
                remember_tail(stdout_noise, line)

    def read_stderr() -> None:
        for line in process.stderr:
            stripped = line.rstrip("\r\n")
            if stripped == "__COMPUTE_RELAY_HEARTBEAT__":
                if progress_callback:
                    try:
                        progress_callback({"type": "status", "message": "Remote command is running on Linux"})
                    except Exception:
                        pass
                continue
            if stripped.startswith("__COMPUTE_RELAY_EVENT__"):
                try:
                    event = json.loads(stripped[len("__COMPUTE_RELAY_EVENT__"):])
                except json.JSONDecodeError:
                    continue
                if progress_callback and isinstance(event, dict) and event.get("type") == "output":
                    try:
                        progress_callback(event)
                    except Exception:
                        pass
                continue
            remember_tail(stderr_noise, line)

    stdout_thread = threading.Thread(target=read_stdout, daemon=True)
    stderr_thread = threading.Thread(target=read_stderr, daemon=True)
    stdout_thread.start()
    stderr_thread.start()
    try:
        process.stdin.write(json.dumps(request) + "\n")
        process.stdin.close()
        deadline = time.monotonic() + timeout
        while True:
            if cancel_event and cancel_event.is_set():
                process.kill()
                process.wait()
                raise SystemExit("MCP request was cancelled; the Linux worker will stop its process group after SSH closes.")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                process.kill()
                process.wait()
                raise SystemExit("SSH request timed out; the Linux worker will stop its process group after it detects the disconnected session.")
            try:
                return_code = process.wait(timeout=min(0.25, remaining))
                break
            except subprocess.TimeoutExpired:
                continue
    except (BrokenPipeError, OSError) as error:
        process.kill()
        process.wait()
        raise SystemExit(f"SSH request could not send or receive worker data: {error}")
    except KeyboardInterrupt:
        process.kill()
        process.wait()
        raise
    finally:
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        stdout_thread.join(timeout=2)
        stderr_thread.join(timeout=2)
        if process.stdout:
            process.stdout.close()
        if process.stderr:
            process.stderr.close()
    if return_code:
        detail = stderr_noise[0].strip() or stdout_noise[0].strip() or f"ssh exited {return_code}"
        raise SystemExit(f"Remote request failed: {detail}")
    if worker_responses:
        return worker_responses[-1]
    detail = stderr_noise[0].strip() or stdout_noise[0].strip()
    message = "Worker returned invalid data. Check remote Python 3 and SSH connectivity."
    if detail:
        message += " " + detail[-2000:]
    raise SystemExit(message)


MCP_INSTRUCTIONS = (
    "Use the host application's native subagent for visible delegation: that subagent is a thin dispatcher and "
    "must send suitable independent tasks to the Worker's local model, then return its result without doing the task itself. "
    "At the start of a new conversation, call remote_a2a_card to discover the live local model, hardware, and limits. "
    "Use the Worker model for suitable coding tasks. Before any workspace task, ask the user once in this conversation for permission to pass the current workspace path and project task to Relay; remember the answer for the conversation. "
    "For research that does not need workspace files, call remote_local_research; its Worker tool only searches public web results and cannot read or write project files. "
    "For coding, pass the current host checkout path to remote_local_agent so Relay can fetch the completed branch over SSH "
    "and create a separate host worktree. "
    "Use the Linux worker as the project machine by default. Unless the user requests another machine, "
    "run remote_status before substantial work and use remote_project_setup when a Git repository must "
    "be cloned. For delegated project edits, create a separate remote_worktree_create worktree at the "
    "intended commit, then use remote_list_directory, remote_read_file, remote_write_file, and remote_exec "
    "there. Report the Linux path, branch, full base commit, dirty state, changes, tests and remaining work. "
    "remote_project_setup only clones or verifies; it does not fetch. A clean checkout can still be behind its "
    "remote: compare full commit IDs before claiming the Mac and Linux "
    "copies are synchronized. Never assume uncommitted "
    "Mac changes were copied. Use remote_desktop for accessible Linux GUI controls and the separate "
    "Linux browser MCP for web interaction when available. The user enters passwords directly; do not "
    "inspect unrelated apps or signed-in pages. If worker tools are unavailable, report that instead of doing project work "
    "on the Mac. These instructions guide tool choice but cannot technically disable other Codex tools. "
    "Commands run as the configured SSH user; remote_exec has that account's permissions. "
    "Each worker job is serialized, low priority, time-limited, output-bounded, and stopped if its RAM or "
    "disk reserve is crossed. Project clones use the Linux machine's Git credentials, PATH, and login "
    "environment; Mac files, uncommitted changes, and environment variables are not copied. Ask before "
    "destructive or privileged actions unless the user already authorized them. "
    "A worker identified as Android (Termux) is user-started and may disconnect when Android stops its session; "
    "use it for compatible command-line tasks only, not Linux desktop or browser control. "
    "The remote_a2a_* tools use SSH stdio; the optional worker HTTP endpoint is loopback-only and is not a LAN service. "
    "For A2A task handoff, read remote_a2a_card, list tasks with remote_a2a_tasks, and decide with "
    "remote_a2a_decide; only remote_a2a_run a task that meets the delegation policy in the skill."
)


def format_local_agent(result: dict[str, Any]) -> str:
    worktree = result.get("worktree") or {}
    lines = [
        f"Local model: {result.get('model', '?')} ({result.get('duration_seconds', '?')}s)",
        f"Worktree: {worktree.get('path', '?')} (base {str(worktree.get('base_commit', '?'))[:12]})",
        f"Summary: {result.get('summary', '(none)')}",
        "Files changed:",
    ]
    lines.extend("  " + line for line in result.get("files_changed") or ["(none)"])
    if worktree.get("source_dirty"):
        lines.append("Warning: the Worker's source checkout was dirty; its uncommitted files were not included.")
    if result.get("diff_stat"):
        lines.extend(["", result["diff_stat"]])
    if result.get("diff"):
        lines.extend(["", "Diff:", result["diff"] + ("\n...(diff truncated)" if result.get("diff_truncated") else "")])
    handoff = result.get("local_handoff") or result.get("handoff")
    if handoff:
        lines.extend(["", f"Worker branch: {handoff.get('branch')}", f"Worker commit: {handoff.get('commit')}"])
        if handoff.get("worktree"):
            lines.append(f"Local worktree: {handoff['worktree']}")
        if handoff.get("fetch_error"):
            lines.append("Local checkout was not created: " + handoff["fetch_error"])
    elif result.get("local_project_path"):
        lines.extend(["", "No completed Worker commit was available to fetch."])
    if result.get("note"):
        lines.append("\n" + result["note"])
    lines.append("\nSteps:")
    for step in result.get("steps", []):
        detail = step.get("detail")
        lines.append(f"  {step.get('step')}. {step.get('action')}" + (f" — {detail}" if detail else ""))
    return "\n".join(lines)


def format_local_research(result: dict[str, Any]) -> str:
    lines = [f"Local model: {result.get('model', '?')} ({result.get('duration_seconds', '?')}s)",
             "Research result:", result.get("summary", "(none)"), "", "Steps:"]
    lines.extend(f"  {step.get('step')}. {step.get('action')}: {step.get('detail', '')}" for step in result.get("steps", []))
    return "\n".join(lines)


MCP_TOOLS = [
    {
        "name": "remote_status",
        "description": "Check the active Linux Worker's SSH-backed status and inspect RAM, CPU load, disk space, battery, and largest processes. A successful response confirms the Worker was running for this request.",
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
        "name": "remote_project_setup",
        "description": "Clone a Git repository into the configured Linux workspace if missing, or verify the existing checkout. Existing checkouts with a mismatched origin, branch, or local changes are left untouched. Does not fetch or sync an existing checkout; a clean checkout may be behind its remote. Uses Git credentials configured on Linux.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_url": {"type": "string", "description": "Credential-free HTTPS or SSH Git URL reachable from Linux."},
                "branch": {"type": "string", "description": "Optional branch to clone or verify."},
                "path": {"type": "string", "description": "Optional project directory under the configured Linux workspace. Defaults to repository name."},
            },
            "required": ["repo_url"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": True},
    },
    {
        "name": "remote_worktree_create",
        "description": "Create a new isolated, detached Git worktree on Linux for one delegated task. Starts at a committed revision, never copies uncommitted changes, and leaves the source checkout untouched.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {"type": "string", "description": "Root of a Git checkout inside the Linux workspace."},
                "task_name": {"type": "string", "description": "Short task name using letters, digits, dots, underscores or hyphens."},
                "base_commit": {"type": "string", "description": "Optional full commit hash already present on Linux; defaults to checkout HEAD."},
            },
            "required": ["project_path", "task_name"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
    },
    {
        "name": "remote_desktop",
        "description": "Inspect or control the Linux desktop using AT-SPI accessibility. List applications, inspect a bounded tree, perform a verified named action, read or set non-password text, or take a screenshot. Password entry is left to the user. Actions affect the Linux SSH user's GUI session.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "op": {"type": "string", "enum": ["applications", "tree", "action", "read_text", "set_text", "screenshot"]},
                "pid": {"type": "integer", "description": "Application PID from applications."},
                "path": {"type": "array", "items": {"type": "integer"}, "description": "Accessibility path from tree."},
                "expected_name": {"type": "string", "description": "Exact current node name from tree."},
                "expected_role": {"type": "string", "description": "Exact current node role from tree."},
                "action": {"type": "string", "description": "Exact action name from tree."},
                "text": {"type": "string", "description": "Replacement non-password text for set_text."},
                "max_depth": {"type": "integer", "minimum": 0, "maximum": 10},
                "max_nodes": {"type": "integer", "minimum": 1, "maximum": 500},
                "max_width": {"type": "integer", "minimum": 256, "maximum": 1600}
            },
            "required": ["op"],
            "additionalProperties": False
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": False}
    },
    {
        "name": "remote_local_agent",
        "description": "Delegate one coding task to the Worker's local Ollama model. The Worker creates a fresh branch and worktree, runs the task, commits completed changes to that branch, then the host fetches the Git branch over SSH and creates a separate local worktree when local_project_path is provided. No central Git remote is pushed to.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_path": {"type": "string", "description": "Root of a Git checkout inside the Linux workspace."},
                "local_project_path": {"type": "string", "description": "Optional root of the matching Git checkout on this host. When provided, fetches the completed Worker branch over SSH and creates a separate local worktree beside this checkout."},
                "task_name": {"type": "string", "description": "Short task name using letters, digits, dots, underscores or hyphens."},
                "prompt": {"type": "string", "description": "The task for the worker's local model (maximum 8000 characters)."},
                "model": {"type": "string", "description": "Installed Ollama model name on Linux. Defaults to qwen2.5-coder:3b."},
                "max_steps": {"type": "integer", "minimum": 1, "maximum": 40, "default": 12, "description": "Maximum model/tool turns."},
                "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 7200, "default": 1800, "description": "Wall-clock budget for the whole task."},
            },
            "required": ["project_path", "task_name", "prompt"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": False},
    },
    {
        "name": "remote_local_research",
        "description": "Delegate a non-workspace research task to the Worker's local Ollama model. It gets public search result snippets and URLs over HTTPS, not full page contents, and has no project-file, shell, or write tools. Search terms leave the Worker; do not include private or workspace content.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Research question or task (maximum 8000 characters). Keep private or workspace details out."},
                "model": {"type": "string", "description": "Installed Ollama model name on Linux. Defaults to qwen2.5-coder:3b."},
                "max_steps": {"type": "integer", "minimum": 1, "maximum": 40, "default": 8},
                "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 7200, "default": 900},
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
    },
    {
        "name": "remote_exec",
        "description": "Run an arbitrary Bash login-shell command on Linux as the configured SSH user. Defaults to the remote workspace, checks and monitors RAM and disk reserves, applies nice +10 and ionice idle priority when available, stops the command process group on timeout or cancellation, and returns at most the last 1 MiB of each output stream. It can read or change anything that SSH user can access.",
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
    {
        "name": "remote_a2a_card",
        "description": "Read the active Linux Worker's A2A card: hostname, CPU, RAM, workspace, installed models, GPUs, and limits. This uses SSH stdio; the optional HTTP endpoint is loopback-only. Check this before deciding who should run a task.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "remote_a2a_tasks",
        "description": "List A2A tasks waiting for or handled by the active Linux Worker, newest first. This uses SSH stdio. An unavailable Worker returns an error; it does not mean the task history is empty.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "state": {"type": "string", "description": "Optional exact task state, for example TASK_STATE_SUBMITTED."},
                "assigned_to": {"type": "string", "description": "Optional assigned executor filter, for example worker or host."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "description": "Maximum tasks to return."},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "remote_a2a_task",
        "description": "Read one A2A task with its status, metadata, result artifacts, and diff.",
        "inputSchema": {
            "type": "object",
            "properties": {"task_id": {"type": "string", "description": "A2A task id."}},
            "required": ["task_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "remote_a2a_decide",
        "description": "Record who runs an A2A task: worker, host, or reject. Optionally pin the worker model and record a reason. Appends the decision to the local delegation ledger.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "A2A task id."},
                "executor": {"type": "string", "enum": ["worker", "host", "reject"]},
                "model": {"type": "string", "description": "Optional installed Ollama model name on the worker."},
                "reason": {"type": "string", "description": "Short reason for the routing decision."},
            },
            "required": ["task_id", "executor"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "remote_a2a_run",
        "description": "Run an A2A task with the Worker's local model in a fresh branch and worktree. Completed changes are committed on the Worker only; no central remote is pushed to and nothing is merged. Verify the returned diff.",
        "inputSchema": {
            "type": "object",
            "properties": {"task_id": {"type": "string", "description": "A2A task id previously assigned to worker."}},
            "required": ["task_id"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": False},
    },
]


def is_a2a_agent_card(response: Any) -> bool:
    return (
        isinstance(response, dict)
        and isinstance(response.get("name"), str)
        and isinstance(response.get("supportedInterfaces"), list)
        and isinstance(response.get("skills"), list)
        and isinstance(response.get("metadata"), dict)
    )


def mcp_tool_call(
    name: str,
    arguments: dict[str, Any],
    config: dict[str, Any],
    job_token: str | None = None,
    progress_callback: Any | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any]
    if name == "remote_status":
        payload = {"op": "status"}
    elif name == "remote_list_directory":
        payload = {"op": "list_directory", "path": arguments.get("path", ".")}
    elif name == "remote_read_file":
        payload = {"op": "read_file", "path": arguments.get("path")}
    elif name == "remote_write_file":
        payload = {"op": "write_file", "path": arguments.get("path"), "content": arguments.get("content")}
    elif name == "remote_project_setup":
        payload = {
            "op": "project_setup",
            "repo_url": arguments.get("repo_url"),
            "branch": arguments.get("branch"),
            "path": arguments.get("path"),
            "limits": config["limits"],
            "job_token": job_token,
        }
    elif name == "remote_worktree_create":
        payload = {
            "op": "worktree_create",
            "project_path": arguments.get("project_path"),
            "task_name": arguments.get("task_name"),
            "base_commit": arguments.get("base_commit"),
            "limits": config["limits"],
            "job_token": job_token,
        }
    elif name == "remote_local_agent":
        payload = {
            "op": "local_agent",
            "project_path": arguments.get("project_path"),
            "task_name": arguments.get("task_name"),
            "prompt": arguments.get("prompt"),
            "model": arguments.get("model"),
            "max_steps": arguments.get("max_steps", 12),
            "timeout_seconds": arguments.get("timeout_seconds", 1800),
            "include_diff": not bool(arguments.get("local_project_path")),
            "limits": config["limits"],
            "job_token": job_token,
        }
    elif name == "remote_local_research":
        payload = {
            "op": "local_research",
            "prompt": arguments.get("prompt"),
            "model": arguments.get("model"),
            "max_steps": arguments.get("max_steps", 8),
            "timeout_seconds": arguments.get("timeout_seconds", 900),
            "limits": config["limits"],
            "job_token": job_token,
        }
    elif name == "remote_desktop":
        payload = {
            "op": "exec",
            "command": "/usr/bin/python3 -c " + shlex.quote(DESKTOP_ACCESSIBILITY),
            "cwd": config["remote_workdir"],
            "stdin": json.dumps(arguments, ensure_ascii=False),
            "timeout_seconds": 30,
            "limits": config["limits"],
            "job_token": job_token,
        }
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
            "job_token": job_token,
        }
    elif name == "remote_a2a_card":
        payload = {"op": "a2a_card"}
    elif name == "remote_a2a_tasks":
        payload = {
            "op": "a2a_list",
            "state": arguments.get("state"),
            "assigned_to": arguments.get("assigned_to"),
            "limit": arguments.get("limit"),
        }
    elif name == "remote_a2a_task":
        payload = {"op": "a2a_get", "task_id": arguments.get("task_id")}
    elif name == "remote_a2a_decide":
        payload = {
            "op": "a2a_decide",
            "task_id": arguments.get("task_id"),
            "executor": arguments.get("executor"),
            "model": arguments.get("model"),
            "reason": arguments.get("reason"),
        }
    elif name == "remote_a2a_run":
        payload = {"op": "a2a_run", "task_id": arguments.get("task_id")}
        if job_token is not None:
            payload["job_token"] = job_token
    else:
        raise ValueError("unknown remote tool: " + name)
    try:
        result = request_worker(config, payload, progress_callback=progress_callback, cancel_event=cancel_event)
    except SystemExit as error:
        detail = str(error).strip() or "Remote request failed."
        if name in ("remote_a2a_card", "remote_a2a_tasks"):
            detail += "\nA2A task data was not read; this error is not evidence that the task list is empty. Check Worker service and SSH reachability."
        return {"content": [{"type": "text", "text": detail}], "isError": True}
    if name == "remote_a2a_card" and is_a2a_agent_card(result):
        return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}]}
    if not result.get("ok"):
        detail = result.get("error")
        if not isinstance(detail, str) or not detail.strip():
            detail = "Remote operation failed without a diagnostic. Check that the Worker is running and SSH is reachable."
        if name in ("remote_a2a_card", "remote_a2a_tasks"):
            detail += "\nA2A task data was not read; this error is not evidence that the task list is empty."
        if name == "remote_local_agent" and (result.get("worktree") or result.get("steps")):
            detail += "\n" + format_local_agent(result)
        if name == "remote_a2a_run":
            if isinstance(result.get("task"), dict):
                a2a_record_outcome(result["task"])
                detail += "\n" + format_task(result["task"])
            if isinstance(result.get("result"), dict):
                detail += "\n" + format_local_agent(result["result"])
        snapshot = result.get("status") or result.get("status_before")
        if snapshot:
            detail += "\n" + format_status(snapshot)
        return {"content": [{"type": "text", "text": detail}], "isError": True}
    if name == "remote_local_agent" and arguments.get("local_project_path"):
        try:
            result["local_handoff"] = fetch_local_agent_branch(
                config, arguments["local_project_path"], result.get("handoff"),
            )
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            result["local_handoff"] = {
                **(result.get("handoff") or {}), "fetch_error": str(error),
            }
        result["local_project_path"] = arguments["local_project_path"]
    if name == "remote_a2a_decide" and isinstance(result.get("task"), dict):
        a2a_record_decision(result["task"], str(arguments.get("executor") or ""), arguments.get("model"), arguments.get("reason"))
    if name in ("remote_a2a_run", "remote_a2a_task") and isinstance(result.get("task"), dict):
        a2a_record_outcome(result["task"])
    if name == "remote_desktop":
        if result.get("timed_out") or result.get("cancelled") or result.get("resource_stopped") or result.get("connection_lost"):
            return {"content": [{"type": "text", "text": result.get("error", "Linux desktop operation was stopped.")}], "isError": True}
        if result.get("output_truncated"):
            return {"content": [{"type": "text", "text": "Linux desktop output exceeded its limit."}], "isError": True}
        try:
            desktop_result = json.loads(result.get("stdout", ""))
        except (TypeError, json.JSONDecodeError):
            return {"content": [{"type": "text", "text": "Linux desktop control returned invalid output: " + result.get("stderr", "")[-1000:]}], "isError": True}
        if not isinstance(desktop_result, dict) or not desktop_result.get("ok") or result.get("exit_code") != 0:
            detail = desktop_result.get("error", "Linux desktop operation failed.") if isinstance(desktop_result, dict) else "Invalid Linux desktop result."
            return {"content": [{"type": "text", "text": detail}], "isError": True}
        screenshot = desktop_result.get("screenshot")
        if screenshot:
            if not isinstance(screenshot, dict) or screenshot.get("mime_type") != "image/jpeg" or not isinstance(screenshot.get("data"), str) or len(screenshot["data"]) > 900000:
                return {"content": [{"type": "text", "text": "Invalid Linux screenshot."}], "isError": True}
            return {"content": [
                {"type": "text", "text": f"Linux desktop screenshot: {screenshot.get('width')} x {screenshot.get('height')}"},
                {"type": "image", "mimeType": "image/jpeg", "data": screenshot["data"]},
            ]}
        return {"content": [{"type": "text", "text": json.dumps(desktop_result, ensure_ascii=False, indent=2)}]}
    if name == "remote_status":
        text = format_status(result["status"])
    elif name == "remote_local_agent":
        text = format_local_agent(result)
    elif name == "remote_local_research":
        text = format_local_research(result)
    elif name == "remote_read_file":
        text = result["content"]
    elif name == "remote_a2a_card":
        text = json.dumps(result, ensure_ascii=False, indent=2)
    elif name == "remote_a2a_tasks":
        text = format_task_table(result.get("tasks") or [])
    elif name in ("remote_a2a_task", "remote_a2a_decide", "remote_a2a_run"):
        text = format_task(result["task"]) if isinstance(result.get("task"), dict) else json.dumps(result, ensure_ascii=False, indent=2)
    elif name in ("remote_exec", "remote_project_setup"):
        text = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        text = json.dumps(result, ensure_ascii=False, indent=2)
    return {"content": [{"type": "text", "text": text}]}


def fetch_local_agent_branch(config: dict[str, Any], local_project_path: str,
                             handoff: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(handoff, dict):
        raise ValueError("Worker did not produce a completed branch commit.")
    branch, commit = handoff.get("branch"), handoff.get("commit")
    remote_project = handoff.get("project_path")
    base_commit = handoff.get("base_commit")
    if (not isinstance(branch, str) or not re.fullmatch(r"compute-relay/[A-Za-z0-9._-]{1,80}", branch)
            or not isinstance(commit, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit)
            or not isinstance(base_commit, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", base_commit)
            or not isinstance(remote_project, str) or not remote_project.startswith("/")):
        raise ValueError("Worker returned invalid Git handoff metadata.")
    provided = Path(local_project_path).expanduser()
    if provided.is_symlink() or not provided.is_dir():
        raise ValueError("local_project_path must be an existing, non-symlink Git checkout.")
    project = provided.resolve()
    def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, check=False, timeout=600)
        if check and result.returncode:
            raise RuntimeError((result.stderr or result.stdout).strip() or "Local Git operation failed.")
        return result
    root = Path(git("rev-parse", "--show-toplevel").stdout.strip()).resolve()
    if root != project:
        raise ValueError("local_project_path must be the root of its Git checkout.")
    if git("cat-file", "-e", base_commit + "^{commit}", check=False).returncode:
        raise ValueError("Worker base commit is not present in the local checkout; no branch was fetched.")
    reachable = git("merge-base", "--is-ancestor", base_commit, "HEAD", check=False).returncode == 0
    if not reachable and not git("for-each-ref", "--contains=" + base_commit, "--count=1", "--format=%(refname)").stdout.strip():
        raise ValueError("Worker base commit is not reachable from a local ref; no branch was fetched.")
    ssh = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=7",
           "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2"]
    ssh.extend(ssh_port_options(config))
    ssh.extend(ssh_identity_options(config))
    env = os.environ.copy()
    env["GIT_SSH_COMMAND"] = shlex.join(ssh)
    env["GIT_TERMINAL_PROMPT"] = "0"
    tracking_ref = "refs/remotes/compute-relay/" + branch.split("/", 1)[1]
    if git("show-ref", "--verify", "--quiet", tracking_ref, check=False).returncode == 0:
        raise ValueError("Worker branch already exists in the local tracking namespace; left it untouched.")
    temp_ref = "refs/compute-relay/import/" + uuid.uuid4().hex
    git("update-ref", temp_ref, base_commit, "0" * len(base_commit))
    completed = False
    tracking_created = False
    try:
        fetch = subprocess.run(
            ["git", "-C", str(project), "fetch", "--no-tags", config["ssh_host"] + ":" + remote_project,
             "refs/heads/" + branch + ":" + temp_ref],
            capture_output=True, text=True, check=False, timeout=600, env=env,
        )
        if fetch.returncode:
            raise RuntimeError((fetch.stderr or fetch.stdout).strip() or "Could not fetch Worker branch over SSH.")
        fetched_commit = git("rev-parse", "--verify", temp_ref + "^{commit}").stdout.strip()
        if fetched_commit != commit:
            raise RuntimeError("Fetched Worker branch does not match the reported commit.")
        ancestry = git("merge-base", "--is-ancestor", base_commit, fetched_commit, check=False)
        if ancestry.returncode:
            raise RuntimeError("Worker branch does not contain its reported base commit.")
        name = branch.split("/", 1)[1]
        local_branch = "relay/" + name
        managed_root = project.parent / ".compute-relay-worktrees"
        if managed_root.is_symlink():
            raise ValueError("Local managed worktree directory is a symlink; left it untouched.")
        managed_root.mkdir(exist_ok=True)
        target = managed_root / name
        if target.exists() or target.is_symlink():
            raise ValueError("Local worktree target already exists; left it untouched: " + str(target))
        if git("update-ref", tracking_ref, commit, "0" * len(commit), check=False).returncode:
            raise ValueError("Worker branch already exists in the local tracking namespace; left it untouched.")
        tracking_created = True
        git("worktree", "add", "-b", local_branch, str(target), tracking_ref)
        completed = True
        return {"branch": branch, "commit": commit, "worktree": str(target), "local_branch": local_branch}
    finally:
        if not completed and tracking_created:
            git("update-ref", "-d", tracking_ref, commit, check=False)
        current = git("rev-parse", "--verify", temp_ref + "^{commit}", check=False)
        if current.returncode == 0 and current.stdout.strip() in (base_commit, commit):
            git("update-ref", "-d", temp_ref, current.stdout.strip(), check=False)


def host_role_ready(config_path: Path | None) -> bool:
    if config_path is None:
        return True
    try:
        data = json.loads(Path(config_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    managed_role = data.get("managed_pairing") is True or "selected_role" in data or "role_running" in data
    return not managed_role or (data.get("selected_role") == "host" and data.get("role_running") is True)


def mcp_server(config: dict[str, Any], config_path: Path | None = None) -> int:
    supported_versions = {"2026-07-28", "2025-11-25", "2025-06-18", "2024-11-05"}
    write_lock = threading.Lock()
    state_lock = threading.Lock()
    active: dict[str, dict[str, Any]] = {}
    cancelled: set[str] = set()
    calls = ThreadPoolExecutor(max_workers=8, thread_name_prefix="compute-relay-call")
    cancellations = ThreadPoolExecutor(max_workers=8, thread_name_prefix="compute-relay-cancel")
    monitor_stop = threading.Event()

    def send(message: dict[str, Any]) -> None:
        with write_lock:
            sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
            sys.stdout.flush()

    def request_key(value: Any) -> str | None:
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            return None
        return json.dumps(value, ensure_ascii=False)

    def cancel_remote(token: str) -> None:
        try:
            request_worker(config, {"op": "cancel", "job_token": token})
        except SystemExit:
            # The original SSH worker also watches for a disconnected controller.
            return

    def finish_tool(key: str, request_id: Any, result: dict[str, Any]) -> None:
        with state_lock:
            state = active.pop(key, None)
            suppress_response = key in cancelled or bool(state and state.get("cancelled"))
            cancelled.discard(key)
            if not suppress_response:
                send({"jsonrpc": "2.0", "id": request_id, "result": result})

    def dispatch_tool(
        key: str,
        request_id: Any,
        name: str,
        arguments: dict[str, Any],
        token: str | None,
        progress_token: str | int | None,
        cancel_event: threading.Event,
    ) -> None:
        progress_count = 0

        def report_progress(event: dict[str, Any]) -> None:
            nonlocal progress_count
            if progress_token is None:
                return
            with state_lock:
                state = active.get(key)
                if state is None or state.get("cancelled"):
                    return
                progress_count += 1
                progress = progress_count
                if event.get("type") == "output":
                    text = event.get("text", "")
                    message = f"Linux {event.get('stream', 'command')} output ({event.get('bytes', 0)} bytes): {text}"
                else:
                    message = str(event.get("message", "Remote command is running on Linux"))
                send({
                    "jsonrpc": "2.0",
                    "method": "notifications/progress",
                    "params": {"progressToken": progress_token, "progress": progress, "message": message[:2048]},
                })

        try:
            result = mcp_tool_call(name, arguments, config, job_token=token, progress_callback=report_progress, cancel_event=cancel_event)
        except SystemExit as error:
            result = {"content": [{"type": "text", "text": str(error)}], "isError": True}
        except Exception as error:
            result = {"content": [{"type": "text", "text": str(error)}], "isError": True}
        finish_tool(key, request_id, result)

    def monitor_host_role() -> None:
        while not monitor_stop.wait(0.25):
            if host_role_ready(config_path):
                continue
            with state_lock:
                tokens = []
                for state in active.values():
                    if state.get("host_stopped"):
                        continue
                    state["host_stopped"] = True
                    state["cancel_event"].set()
                    if state.get("token"):
                        tokens.append(state["token"])
            for token in tokens:
                cancellations.submit(cancel_remote, token)

    monitor = threading.Thread(target=monitor_host_role, name="compute-relay-host-gate", daemon=True)
    monitor.start()

    try:
        for line in sys.stdin:
            try:
                message = json.loads(line)
            except json.JSONDecodeError as error:
                send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error: " + str(error)}})
                continue
            if not isinstance(message, dict):
                send({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}})
                continue
            method = message.get("method")
            request_id = message.get("id")
            if method == "notifications/cancelled":
                params = message.get("params") if isinstance(message.get("params"), dict) else {}
                key = request_key(params.get("requestId"))
                if key is not None:
                    with state_lock:
                        state = active.get(key)
                        if state is not None:
                            state["cancelled"] = True
                            state["cancel_event"].set()
                            token = state.get("token")
                            if token:
                                cancellations.submit(cancel_remote, token)
                continue
            if method == "tools/call" and not host_role_ready(config_path):
                if request_id is not None:
                    send({"jsonrpc": "2.0", "id": request_id, "result": {
                        "content": [{"type": "text", "text": "Host is stopped. Start Host in the Compute Relay app before sending work."}],
                        "isError": True,
                    }})
                continue
            if method in ("notifications/initialized", "notifications/progress"):
                continue
            if method == "exit":
                break
            if method == "initialize":
                params = message.get("params") if isinstance(message.get("params"), dict) else {}
                requested_version = params.get("protocolVersion")
                result = {
                    "protocolVersion": requested_version if requested_version in supported_versions else "2026-07-28",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "compute-relay", "version": "0.4.0"},
                    "instructions": MCP_INSTRUCTIONS,
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"resultType": "complete", "tools": MCP_TOOLS, "ttlMs": 300000, "cacheScope": "public"}
            elif method == "tools/call":
                if request_id is None:
                    continue
                key = request_key(request_id)
                if key is None:
                    send({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request id"}})
                    continue
                params = message.get("params") if isinstance(message.get("params"), dict) else {}
                name = params.get("name")
                arguments = params.get("arguments", {})
                if not isinstance(name, str) or not isinstance(arguments, dict):
                    send({"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": "tools/call requires a tool name and object arguments"}], "isError": True}})
                    continue
                token = uuid.uuid4().hex if name in ("remote_exec", "remote_project_setup", "remote_worktree_create", "remote_desktop", "remote_local_agent", "remote_local_research", "remote_a2a_run") else None
                metadata = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
                progress_token = metadata.get("progressToken")
                if isinstance(progress_token, bool) or not isinstance(progress_token, (str, int)):
                    progress_token = None
                cancel_event = threading.Event()
                with state_lock:
                    if key in active:
                        send({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32600, "message": "Duplicate in-flight request id"}})
                        continue
                    active[key] = {"token": token, "cancelled": False, "host_stopped": False, "cancel_event": cancel_event}
                calls.submit(dispatch_tool, key, request_id, name, arguments, token, progress_token, cancel_event)
                continue
            elif request_id is not None:
                send({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}})
                continue
            else:
                continue
            if request_id is not None:
                send({"jsonrpc": "2.0", "id": request_id, "result": result})
    finally:
        monitor_stop.set()
        monitor.join(timeout=1)
        with state_lock:
            tokens = []
            for key, state in active.items():
                state["cancelled"] = True
                state["cancel_event"].set()
                cancelled.add(key)
                if state.get("token"):
                    tokens.append(state["token"])
        for token in tokens:
            cancellations.submit(cancel_remote, token)
        calls.shutdown(wait=True)
        cancellations.shutdown(wait=True)
    return 0


def format_status(status: dict[str, Any]) -> str:
    load = status.get("load")
    load_text = ", ".join(map(str, load)) if load else "unavailable"
    battery = status.get("battery")
    battery_text = f"{battery['percent']}% ({battery['state']})" if battery else "not reported"
    lines = [
        f"Worker: {status.get('hostname', '?')} ({status.get('platform', 'Linux')})",
        f"CPU: {status.get('cpu_count', '?')} cores; load avg 1/5/15m: {load_text}",
        f"RAM available: {status.get('memory_available_mib', '?')} MiB / {status.get('memory_total_mib', '?')} MiB; swap free: {status.get('swap_free_mib', '?')} MiB",
        f"Disk free near workspace: {status.get('disk_free_gib', '?')} GiB",
        f"Battery: {battery_text}",
        "Largest processes (observed only; none will be stopped):",
    ]
    for p in status.get("top_processes", []):
        lines.append(f"  PID {p['pid']:>6}  {p['rss_mib']:>7} MiB  CPU {p['cpu_percent']:>5.1f}%  {p['name']}")
    return "\n".join(lines)


def delegations_path() -> Path:
    return Path.home() / ".config" / "compute-handoff" / "delegations.jsonl"


def ledger_append(record: dict[str, Any]) -> None:
    try:
        path = delegations_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except (OSError, TypeError, ValueError):
        # The ledger is advisory; never fail a task because it cannot be written.
        return


def read_delegations() -> list[dict[str, Any]]:
    try:
        lines = delegations_path().read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    records: list[dict[str, Any]] = []
    for line in lines:
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            records.append(value)
    return records


def task_metadata(task: dict[str, Any]) -> dict[str, Any]:
    metadata = task.get("metadata")
    return metadata if isinstance(metadata, dict) else {}


def task_state(task: dict[str, Any]) -> str:
    status = task.get("status")
    state = status.get("state") if isinstance(status, dict) else None
    return state if isinstance(state, str) else ""


def task_goal(task: dict[str, Any]) -> str:
    metadata = task_metadata(task)
    for key in ("goal", "prompt", "description"):
        value = metadata.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    status = task.get("status")
    message = status.get("message") if isinstance(status, dict) else None
    if isinstance(message, str) and message.strip():
        return message.strip()
    for artifact in task.get("artifacts") or []:
        for part in artifact.get("parts") or []:
            if isinstance(part, dict) and isinstance(part.get("text"), str) and part["text"].strip():
                return part["text"].strip()
    name = metadata.get("task_name")
    return name if isinstance(name, str) else ""


def _task_timestamp(task: dict[str, Any]) -> float | None:
    status = task.get("status")
    value = status.get("timestamp") if isinstance(status, dict) else None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value / 1000.0 if value > 1e12 else float(value)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    return None


def format_age(timestamp: float | None) -> str:
    if timestamp is None:
        return "?"
    seconds = max(0, int(time.time() - timestamp))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h"
    return f"{seconds // 86400}d"


def format_task_table(tasks: list[dict[str, Any]]) -> str:
    if not tasks:
        return "No tasks."
    rows = []
    for task in tasks:
        metadata = task_metadata(task)
        project = metadata.get("project_path") or ""
        project_name = str(project).rstrip("/").rsplit("/", 1)[-1] if project else ""
        task_name = metadata.get("task_name") or ""
        where = " / ".join(part for part in (project_name, task_name) if part) or "-"
        goal = task_goal(task).splitlines()[0] if task_goal(task) else "-"
        rows.append([
            str(task.get("id", "?"))[:8],
            task_state(task).replace("TASK_STATE_", "") or "?",
            str(metadata.get("assigned_to") or "-"),
            where,
            goal[:60],
            format_age(_task_timestamp(task)),
        ])
    headers = ["ID", "STATE", "ASSIGNED", "PROJECT / TASK", "GOAL", "AGE"]
    widths = [max(len(headers[i]), *(len(row[i]) for row in rows)) for i in range(len(headers))]
    widths = [min(width, 60) for width in widths]
    lines = ["  ".join(headers[i].ljust(widths[i]) for i in range(len(headers))).rstrip()]
    for row in rows:
        lines.append("  ".join(row[i][:widths[i]].ljust(widths[i]) for i in range(len(headers))).rstrip())
    return "\n".join(lines)


def format_task(task: dict[str, Any]) -> str:
    metadata = task_metadata(task)
    status = task.get("status") if isinstance(task.get("status"), dict) else {}
    lines = [
        f"Task: {task.get('id', '?')}",
        f"Context: {task.get('contextId', '?')}",
        f"State: {task_state(task) or '?'}",
    ]
    if status.get("message"):
        lines.append(f"Message: {status['message']}")
    if status.get("timestamp"):
        lines.append(f"Updated: {status['timestamp']}")
    for label, key in (
        ("Assigned", "assigned_to"), ("Model", "model"), ("Project", "project_path"),
        ("Task name", "task_name"), ("Definition of done", "definition_of_done"),
    ):
        if metadata.get(key):
            lines.append(f"{label}: {metadata[key]}")
    if metadata.get("goal"):
        lines.append(f"Goal: {metadata['goal']}")
    for artifact in task.get("artifacts") or []:
        artifact = artifact if isinstance(artifact, dict) else {}
        lines.append(f"\nArtifact: {artifact.get('name') or artifact.get('artifactId') or '(unnamed)'}")
        for part in artifact.get("parts") or []:
            if not isinstance(part, dict):
                continue
            if isinstance(part.get("text"), str):
                lines.append(part["text"])
            elif part.get("data") is not None:
                data = part["data"]
                if isinstance(data, dict) and isinstance(data.get("diff"), str):
                    lines.append(data["diff"])
                else:
                    lines.append(json.dumps(data, ensure_ascii=False, indent=2))
    if isinstance(metadata.get("diff"), str) and metadata["diff"]:
        lines.extend(["\nDiff:", metadata["diff"]])
    return "\n".join(lines)


def a2a_record_decision(task: dict[str, Any], executor: str, model: str | None, reason: str | None) -> None:
    metadata = task_metadata(task)
    goal = task_goal(task)
    ledger_append({
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "task_id": task.get("id"),
        "task_name": metadata.get("task_name"),
        "executor": executor,
        "model": model or metadata.get("model"),
        "reason": reason,
        "goal_excerpt": goal[:200],
        "project_path": metadata.get("project_path"),
    })


def a2a_record_outcome(task: dict[str, Any]) -> None:
    outcome = {"TASK_STATE_COMPLETED": "completed", "TASK_STATE_FAILED": "failed"}.get(task_state(task))
    if outcome is None:
        return
    task_id = task.get("id")
    if any(record.get("task_id") == task_id and record.get("outcome") for record in read_delegations()):
        return
    metadata = task_metadata(task)
    status = task.get("status") if isinstance(task.get("status"), dict) else {}
    failure = None
    if outcome == "failed":
        message = status.get("message")
        failure = str(message)[:300] if message else None
    files_changed = metadata.get("files_changed")
    if not isinstance(files_changed, list):
        files_changed = None
    ledger_append({
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "task_id": task_id,
        "outcome": outcome,
        "duration_seconds": metadata.get("duration_seconds"),
        "files_changed": files_changed,
        "failure_excerpt": failure,
    })


def cmd_a2a_stats() -> int:
    records = read_delegations()
    if not records:
        print("No delegations recorded yet. Decisions and worker outcomes are appended as they happen.")
        return 0
    decisions: dict[str, dict[str, Any]] = {}
    outcomes: dict[str, dict[str, Any]] = {}
    for record in records:
        task_id = record.get("task_id")
        if not isinstance(task_id, str):
            continue
        if record.get("outcome"):
            outcomes[task_id] = record
        elif record.get("executor"):
            decisions[task_id] = record
    executor_counts: dict[str, int] = {}
    for record in decisions.values():
        executor = str(record.get("executor"))
        executor_counts[executor] = executor_counts.get(executor, 0) + 1
    print("Decisions by executor: " + (", ".join(f"{k} {v}" for k, v in sorted(executor_counts.items())) or "none"))
    by_model: dict[str, list[bool]] = {}
    failures: list[dict[str, Any]] = []
    for task_id, decision in decisions.items():
        if decision.get("executor") != "worker":
            continue
        model = str(decision.get("model") or "?")
        outcome = outcomes.get(task_id)
        if outcome is None:
            continue
        by_model.setdefault(model, []).append(outcome.get("outcome") == "completed")
        if outcome.get("outcome") == "failed":
            failures.append({**decision, "failure_excerpt": outcome.get("failure_excerpt")})
    if by_model:
        print("\nWorker model success rate (observed runs):")
        for model, results in sorted(by_model.items()):
            completed = sum(results)
            print(f"  {model}: {completed}/{len(results)} completed ({100 * completed // len(results)}%)")
    else:
        print("\nWorker model success rate: no completed or failed worker runs recorded yet.")
    if failures:
        print("\nFailures:")
        for record in failures:
            excerpt = (record.get("goal_excerpt") or record.get("failure_excerpt") or "(no goal recorded)").replace("\n", " ")
            print(f"  {record.get('task_id')}: {excerpt[:120]}")
        print("\nAvoid delegating tasks like:")
        seen = set()
        for record in failures:
            excerpt = (record.get("goal_excerpt") or "").strip().splitlines()[0] if record.get("goal_excerpt") else ""
            if excerpt and excerpt not in seen:
                seen.add(excerpt)
                print(f"  - {excerpt[:120]}")
            if len(seen) >= 5:
                break
    else:
        print("\nFailures: none recorded.")
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.config).expanduser()
    if path.exists():
        print(f"Config already exists; left unchanged: {path}", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(default_config(), indent=2) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
    print(f"Created {path}. Edit ssh_host, ssh_port, and remote_workdir before connecting.")
    return 0



def cmd_browser_mcp(config: dict[str, Any]) -> int:
    ssh_cmd = [
        "ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=7",
        "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
    ]
    ssh_cmd.extend(ssh_port_options(config))
    ssh_cmd.extend(ssh_identity_options(config))
    ssh_cmd.extend([
        config["ssh_host"],
        "exec python3 ~/.local/share/compute-relay-browser/relay_browser.py serve",
    ])
    try:
        return subprocess.call(ssh_cmd)
    except FileNotFoundError:
        print("OpenSSH client not found.", file=sys.stderr)
        return 1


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
        "job_token": uuid.uuid4().hex,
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
    elif response.get("resource_stopped") or response.get("cancelled") or response.get("connection_lost"):
        print(response.get("error", "Remote command was stopped."), file=sys.stderr)
    return int(response["exit_code"])


def cmd_project(config: dict[str, Any], repo_url: str, branch: str | None, path: str | None) -> int:
    response = request_worker(config, {
        "op": "project_setup",
        "repo_url": repo_url,
        "branch": branch,
        "path": path,
        "limits": config["limits"],
        "job_token": uuid.uuid4().hex,
    })
    if not response.get("ok"):
        print(response.get("error", "Remote project setup failed."), file=sys.stderr)
        snapshot = response.get("status")
        if snapshot:
            print(format_status(snapshot), file=sys.stderr)
        return 1
    project = response["project"]
    action = "cloned" if project["cloned"] else "verified"
    print(f"Project {action}: {project['path']} ({project['branch']} @ {project['commit'][:12]})")
    return 0



def cmd_worktree(config: dict[str, Any], project_path: str, task_name: str, base_commit: str | None) -> int:
    response = request_worker(config, {
        "op": "worktree_create", "project_path": project_path, "task_name": task_name,
        "base_commit": base_commit, "limits": config["limits"], "job_token": uuid.uuid4().hex,
    })
    if not response.get("ok"):
        print(response.get("error", "Remote worktree creation failed."), file=sys.stderr)
        if response.get("status"):
            print(format_status(response["status"]), file=sys.stderr)
        return 1
    print(json.dumps(response["worktree"], ensure_ascii=False, indent=2))
    return 0


def cmd_models(config: dict[str, Any]) -> int:
    response = request_worker(config, {"op": "ollama_models"})
    if not response.get("ok"):
        print(response.get("error", "Could not list worker models."), file=sys.stderr)
        return 1
    print(json.dumps({"models": response.get("models", [])}, ensure_ascii=False))
    return 0


def cmd_gpu(config: dict[str, Any]) -> int:
    response = request_worker(config, {"op": "gpu_status"})
    if not response.get("ok"):
        print(response.get("error", "Could not read worker GPU status."), file=sys.stderr)
        return 1
    print(json.dumps(response, ensure_ascii=False))
    return 0


def cmd_local_agent(config: dict[str, Any], project_path: str, task_name: str, prompt: str,
                     model: str | None, max_steps: int, timeout: int,
                     local_project_path: str | None = None) -> int:
    if not 1 <= max_steps <= 40:
        print("--max-steps must be between 1 and 40.", file=sys.stderr)
        return 2
    if not 1 <= timeout <= 7200:
        print("--timeout-seconds must be between 1 and 7200.", file=sys.stderr)
        return 2
    request = {
        "op": "local_agent",
        "project_path": project_path,
        "task_name": task_name,
        "prompt": prompt,
        "model": model,
        "max_steps": max_steps,
        "timeout_seconds": timeout,
        "limits": config["limits"],
        "job_token": uuid.uuid4().hex,
    }
    response = request_worker(config, request)
    if not response.get("ok"):
        print(response.get("error", "The worker's local model could not run this task."), file=sys.stderr)
        if response.get("status"):
            print(format_status(response["status"]), file=sys.stderr)
        if response.get("worktree") or response.get("steps"):
            print(format_local_agent(response), file=sys.stderr)
        return 1
    if local_project_path:
        try:
            response["local_handoff"] = fetch_local_agent_branch(config, local_project_path, response.get("handoff"))
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            response["local_handoff"] = {**(response.get("handoff") or {}), "fetch_error": str(error)}
    print(format_local_agent(response))
    return 0


def a2a_response(config: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any] | None:
    response = request_worker(config, payload)
    if not response.get("ok") and not is_a2a_agent_card(response):
        print(response.get("error", "A2A request failed."), file=sys.stderr)
        if payload.get("op") == "a2a_run":
            if isinstance(response.get("task"), dict):
                a2a_record_outcome(response["task"])
                print(format_task(response["task"]), file=sys.stderr)
            if isinstance(response.get("result"), dict):
                print(format_local_agent(response["result"]), file=sys.stderr)
        return None
    return response


def cmd_a2a_dispatch(config: dict[str, Any], args: argparse.Namespace) -> int:
    command = args.a2a_command
    if command == "card":
        response = a2a_response(config, {"op": "a2a_card"})
        if response is None:
            return 1
        print(json.dumps(response, ensure_ascii=False, indent=2))
        return 0
    if command == "list":
        payload: dict[str, Any] = {"op": "a2a_list"}
        if args.state:
            payload["state"] = args.state
        if args.assigned_to:
            payload["assigned_to"] = args.assigned_to
        response = a2a_response(config, payload)
        if response is None:
            return 1
        print(format_task_table(response.get("tasks") or []))
        return 0
    if command == "show":
        response = a2a_response(config, {"op": "a2a_get", "task_id": args.task_id})
        if response is None:
            return 1
        task = response.get("task") if isinstance(response.get("task"), dict) else {}
        a2a_record_outcome(task)
        print(format_task(task))
        return 0
    if command == "decide":
        response = a2a_response(config, {
            "op": "a2a_decide", "task_id": args.task_id, "executor": args.executor,
            "model": args.model, "reason": args.reason,
        })
        if response is None:
            return 1
        task = response.get("task") if isinstance(response.get("task"), dict) else {"id": args.task_id}
        a2a_record_decision(task, args.executor, args.model, args.reason)
        print(format_task(task))
        return 0
    if command == "run":
        current = a2a_response(config, {"op": "a2a_get", "task_id": args.task_id})
        if current is None:
            return 1
        task = current.get("task") if isinstance(current.get("task"), dict) else {}
        if task_state(task) == "TASK_STATE_COMPLETED":
            print(format_task(task))
            return 0
        if task_metadata(task).get("assigned_to") != "worker":
            decided = a2a_response(config, {
                "op": "a2a_decide", "task_id": args.task_id, "executor": "worker",
                "reason": "compute-handoff a2a run",
            })
            if decided is None:
                return 1
            decided_task = decided.get("task") if isinstance(decided.get("task"), dict) else task
            a2a_record_decision(decided_task, "worker", None, "compute-handoff a2a run")
            task = decided_task
        timeout = task_metadata(task).get("timeout_seconds")
        payload = {"op": "a2a_run", "task_id": args.task_id}
        if isinstance(timeout, int) and not isinstance(timeout, bool) and 1 <= timeout <= 7200:
            payload["timeout_seconds"] = timeout
        response = a2a_response(config, payload)
        if response is None:
            return 1
        result_task = response.get("task") if isinstance(response.get("task"), dict) else {}
        a2a_record_outcome(result_task)
        print(format_task(result_task))
        return 0
    if command == "cancel":
        response = a2a_response(config, {"op": "a2a_cancel", "task_id": args.task_id})
        if response is None:
            return 1
        print(format_task(response.get("task") or {}))
        return 0
    if command == "token":
        response = a2a_response(config, {"op": "a2a_token"})
        if response is None:
            return 1
        token = response.get("token")
        if not isinstance(token, str) or not token:
            print("Worker returned no A2A token.", file=sys.stderr)
            return 1
        print(token)
        return 0
    print("Unknown a2a command.", file=sys.stderr)
    return 2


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
        "job_token": uuid.uuid4().hex,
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
    if step.get("error"):
        print(step["error"], file=sys.stderr)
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
    doctor = sub.add_parser("doctor", help="diagnose Mac setup and the SSH connection")
    doctor.add_argument("target", nargs="?", help="optional worker SSH alias or user@host")
    sub.add_parser("mcp", help="serve remote Linux file and command tools to Codex over stdio")
    sub.add_parser("browser-mcp", help="bridge the Linux Firefox MCP server over SSH")
    remote_exec = sub.add_parser("exec", help="run an arbitrary resource-gated Bash command on Linux")
    remote_exec.add_argument("--cwd", help="Linux working directory (default: configured remote workspace)")
    remote_exec.add_argument("--timeout-seconds", type=int, default=3600, help="command timeout from 1 to 86400 seconds")
    remote_exec.add_argument("--stdin", action="store_true", help="send up to 1 MiB from local stdin to the remote command")
    remote_exec.add_argument("remote_command", help="Bash login-shell command to run on Linux")
    project = sub.add_parser("project", help="clone or verify a Git project in the remote workspace")
    project.add_argument("repo_url", help="credential-free Git URL reachable from Linux")
    project.add_argument("--branch", help="optional branch to clone or verify")
    project.add_argument("--path", help="optional project directory under the remote workspace")
    sub.add_parser("models", help="list Ollama models installed on the Linux worker")
    sub.add_parser("gpu", help="print GPU devices and Ollama model placement as JSON")
    agent = sub.add_parser("local-agent", help="run one coding task with the worker's own Ollama model on a fresh branch")
    agent.add_argument("project_path", help="root of a Git checkout inside the remote workspace")
    agent.add_argument("task_name", help="short name for the delegated task")
    agent.add_argument("--prompt", required=True, help="task text for the local model (maximum 8000 characters)")
    agent.add_argument("--model", help="installed Ollama model (default: qwen2.5-coder:3b)")
    agent.add_argument("--max-steps", type=int, default=12, help="maximum model/tool turns (1-40)")
    agent.add_argument("--timeout-seconds", type=int, default=1800, help="wall-clock budget (1-7200 seconds)")
    agent.add_argument("--local-project-path", help="matching Git checkout on this host; fetch the Worker branch into a separate local worktree")
    a2a = sub.add_parser("a2a", help="work with A2A tasks exposed by the Linux worker")
    a2a_sub = a2a.add_subparsers(dest="a2a_command", required=True)
    a2a_sub.add_parser("card", help="show the worker's A2A agent card")
    a2a_list = a2a_sub.add_parser("list", help="list A2A tasks, newest first")
    a2a_list.add_argument("--state", help="filter by exact task state")
    a2a_list.add_argument("--assigned-to", help="filter by assigned executor")
    a2a_show = a2a_sub.add_parser("show", help="show one A2A task with result artifacts and diff")
    a2a_show.add_argument("task_id")
    a2a_decide = a2a_sub.add_parser("decide", help="record who runs an A2A task")
    a2a_decide.add_argument("task_id")
    a2a_decide.add_argument("--executor", required=True, choices=["worker", "host", "reject"])
    a2a_decide.add_argument("--model", help="optional installed Ollama model on the worker")
    a2a_decide.add_argument("--reason", help="short reason for the routing decision")
    a2a_run = a2a_sub.add_parser("run", help="run an A2A task with the worker's local model")
    a2a_run.add_argument("task_id")
    a2a_cancel = a2a_sub.add_parser("cancel", help="cancel an A2A task")
    a2a_cancel.add_argument("task_id")
    a2a_sub.add_parser("token", help="print the A2A shared token for curl or other agents")
    a2a_sub.add_parser("stats", help="summarize delegation outcomes from the local ledger")
    worktree = sub.add_parser("worktree", help="create an isolated Git worktree on the Linux worker")
    worktree.add_argument("project_path", help="root of a Git checkout inside the remote workspace")
    worktree.add_argument("task_name", help="short name for the delegated task")
    worktree.add_argument("--base-commit", help="optional full commit hash present on Linux")
    run = sub.add_parser("run", help="run a named configured recipe on the remote worker")
    run.add_argument("recipe")
    run.add_argument("--project", metavar="PATH", help="clone/use this local Git project at the same commit on the Dell")
    run.add_argument("--yes", action="store_true", help="skip the interactive confirmation")
    ui_cmd = sub.add_parser("ui", help="start the minimal web UI to configure, set up, and monitor")
    ui_cmd.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1)")
    ui_cmd.add_argument("--port", type=int, default=8765, help="port to listen on (default: 8765)")
    app_cmd = sub.add_parser("app", help="start the Host/Worker app with LAN discovery")
    app_cmd.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1)")
    app_cmd.add_argument("--port", type=int, default=8766, help="port to listen on (default: 8766)")
    app_cmd.add_argument("--mode", choices=["host", "worker"], help="initial mode (host or worker)")
    app_cmd.add_argument("--no-browser", action="store_true", help="do not auto-open the browser")
    args = parser.parse_args()
    if args.command == "init":
        return cmd_init(args)
    if args.command == "ui":
        ui_script = str(Path(__file__).resolve().with_name("ui") / "server.py")
        return subprocess.call([sys.executable, ui_script, "--host", args.host, "--port", str(args.port)])
    if args.command == "app":
        app_script = str(Path(__file__).resolve().with_name("app") / "relay_app.py")
        cmd = [sys.executable, app_script, "--host", args.host, "--port", str(args.port)]
        if args.mode:
            cmd.extend(["--mode", args.mode])
        if args.no_browser:
            cmd.append("--no-browser")
        return subprocess.call(cmd)
    if args.command == "doctor":
        command = [sys.executable, str(Path(__file__).resolve().with_name("doctor.py")), "mac"]
        if args.target:
            command.append(args.target)
        command.extend(["--config", args.config])
        return subprocess.call(command)
    if args.command == "a2a" and args.a2a_command == "stats":
        return cmd_a2a_stats()
    config = load_config(Path(args.config).expanduser())
    if args.command == "status":
        return cmd_status(config)
    if args.command == "mcp":
        return mcp_server(config, Path(args.config).expanduser())
    if args.command == "browser-mcp":
        return cmd_browser_mcp(config)
    if args.command == "exec":
        return cmd_exec(config, args.remote_command, args.cwd, args.timeout_seconds, args.stdin)
    if args.command == "project":
        return cmd_project(config, args.repo_url, args.branch, args.path)
    if args.command == "worktree":
        return cmd_worktree(config, args.project_path, args.task_name, args.base_commit)
    if args.command == "models":
        return cmd_models(config)
    if args.command == "gpu":
        return cmd_gpu(config)
    if args.command == "local-agent":
        return cmd_local_agent(config, args.project_path, args.task_name, args.prompt,
                               args.model, args.max_steps, args.timeout_seconds, args.local_project_path)
    if args.command == "a2a":
        return cmd_a2a_dispatch(config, args)
    return cmd_run(config, args.recipe, args.yes, args.project)


if __name__ == "__main__":
    raise SystemExit(main())
