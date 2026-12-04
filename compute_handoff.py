#!/usr/bin/env python3
"""Host controller for a paired Linux Worker status transport."""

from __future__ import annotations

import argparse
import hmac
import json
import math
import os
import re
import shlex
import selectors
import signal
import subprocess
import sys
import threading
import time
import uuid
import stat
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


CONFIG_PATH = Path.home() / ".config" / "compute-handoff" / "config.json"
WORKER_STATUS_TIMEOUT_SECONDS = 20
WORKER_STATUS_FRAME_BYTES = 16 * 1024


def _validated_worker_status(value: Any) -> dict[str, Any]:
    fields = {
        "platform", "cpu_count", "load", "memory_total_mib", "memory_available_mib",
        "swap_free_mib", "disk_free_gib", "battery", "sampled_at",
    }
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Worker status fields are invalid.")
    platform_name = value["platform"]
    if not isinstance(platform_name, str) or not 1 <= len(platform_name) <= 32 or not re.fullmatch(r"[A-Za-z0-9 ._-]+", platform_name):
        raise ValueError("Worker status platform is invalid.")
    cpu_count = value["cpu_count"]
    if type(cpu_count) is not int or not 1 <= cpu_count <= 4096:
        raise ValueError("Worker status CPU count is invalid.")
    load = value["load"]
    if load is not None:
        if not isinstance(load, list) or len(load) != 3:
            raise ValueError("Worker status load values are invalid.")
        for item in load:
            if type(item) is int:
                valid = 0 <= item <= 1_000_000
            elif type(item) is float:
                valid = math.isfinite(item) and 0 <= item <= 1_000_000
            else:
                valid = False
            if not valid:
                raise ValueError("Worker status load values are invalid.")
    for name in ("memory_total_mib", "memory_available_mib", "swap_free_mib"):
        if type(value[name]) is not int or not 0 <= value[name] <= 2**50:
            raise ValueError(f"Worker status {name} is invalid.")
    if value["memory_available_mib"] > value["memory_total_mib"]:
        raise ValueError("Worker status available memory exceeds total memory.")
    disk = value["disk_free_gib"]
    if disk is not None:
        if type(disk) is int:
            valid_disk = 0 <= disk <= 1_000_000_000
        elif type(disk) is float:
            valid_disk = math.isfinite(disk) and 0 <= disk <= 1_000_000_000
        else:
            valid_disk = False
        if not valid_disk:
            raise ValueError("Worker status disk space is invalid.")
    if value["battery"] is not None:
        raise ValueError("Worker status contains unsupported details.")
    sampled_at = value["sampled_at"]
    if not isinstance(sampled_at, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", sampled_at):
        raise ValueError("Worker status timestamp is invalid.")
    return value


def default_config() -> dict[str, Any]:
    return {
        "ssh_host": "dell",
        "ssh_port": 22,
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
    if data.get("managed_pairing") is not True:
        return data
    try:
        from app.pairing import _host_name

        host = _host_name(data.get("ssh_host"))
    except (ImportError, ValueError) as error:
        raise SystemExit("ssh_host must be a hostname or IP address without a user name") from error
    data["ssh_host"] = host
    ssh_port = data.get("ssh_port", 22)
    if isinstance(ssh_port, bool) or not isinstance(ssh_port, int) or not 1 <= ssh_port <= 65535:
        raise SystemExit("ssh_port must be an integer from 1 to 65535")
    data["ssh_port"] = ssh_port
    identity_file = data.get("identity_file")
    if identity_file is not None and (not isinstance(identity_file, str) or "\x00" in identity_file):
        raise SystemExit("identity_file must be a local SSH private-key path")
    known_hosts_file = data.get("known_hosts_file")
    if known_hosts_file is not None and (not isinstance(known_hosts_file, str) or "\x00" in known_hosts_file):
        raise SystemExit("known_hosts_file must be a local OpenSSH known-hosts path")
    return data


def request_worker(
    config: dict[str, Any],
    payload: dict[str, Any],
    progress_callback: Any | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    if not isinstance(payload, dict) or payload != {"op": "status"}:
        return {"ok": False, "code": "capability_unavailable",
                "error": "Only worker.status is available; task capabilities are not ready."}
    if cancel_event and cancel_event.is_set():
        return {"ok": False, "code": "cancelled", "error": "Worker status request was cancelled."}
    try:
        from app.pairing import HOST_IDENTITY_NAME, SSH_CLIENT, _fingerprint, _host_name, _ssh_options, ssh_directory

        if (config.get("managed_pairing") is not True or
                type(config.get("pairing_protocol")) is not int or config.get("pairing_protocol") != 1):
            raise ValueError("No Relay-managed Worker pairing is active.")
        host = _host_name(config.get("ssh_host"))
        port = config.get("ssh_port", 22)
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("Saved Relay Worker SSH port is invalid.")
        directory = ssh_directory()
        identity = Path(str(config.get("identity_file", ""))).expanduser()
        known_hosts = Path(str(config.get("known_hosts_file", ""))).expanduser()
        if identity != directory / HOST_IDENTITY_NAME or known_hosts.parent != directory or not known_hosts.name.startswith("known-host-"):
            raise ValueError("Saved pairing does not use Relay-managed SSH files.")
        for path in (identity, known_hosts):
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077):
                raise ValueError("Relay SSH identity or pinned host-key file has unsafe ownership or permissions.")
        host_field = host if port == 22 else f"[{host}]:{port}"
        lines = known_hosts.read_text(encoding="utf-8").splitlines()
        if len(lines) != 1:
            raise ValueError("Relay known_hosts file must contain exactly one pinned Worker key.")
        fields = lines[0].split()
        if len(fields) != 3 or fields[0] != host_field or fields[1] != "ssh-ed25519":
            raise ValueError("Relay known_hosts file does not pin this Worker address.")
        expected_fingerprint = config.get("worker_host_fingerprint")
        if (not isinstance(expected_fingerprint, str) or
                not hmac.compare_digest(_fingerprint(" ".join(fields[1:])), expected_fingerprint)):
            raise ValueError("Relay known_hosts key does not match the saved Worker fingerprint.")
        if identity.stat().st_mode & 0o077:
            raise ValueError("Relay Host private key permissions are unsafe.")
        ssh_cmd = [SSH_CLIENT, *_ssh_options(port, known_hosts, identity), f"compute-relay@{host}"]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return {"ok": False, "code": "unpaired", "error": str(error)}

    request_id = str(uuid.uuid4())
    frame = json.dumps({
        "protocol_version": 1, "request_id": request_id,
        "operation": "worker.status", "payload": {},
    }, separators=(",", ":")).encode("utf-8") + b"\n"
    if len(frame) > WORKER_STATUS_FRAME_BYTES:
        return {"ok": False, "code": "request_too_large", "error": "Worker status frame exceeds its size limit."}
    try:
        selector = selectors.DefaultSelector()
    except (OSError, RuntimeError) as error:
        return {"ok": False, "code": "transport_error", "error": f"Could not set up SSH status transport: {error}"}
    try:
        process = subprocess.Popen(
            ssh_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except FileNotFoundError:
        selector.close()
        return {"ok": False, "code": "transport_error", "error": "OpenSSH client not found."}
    except OSError as error:
        selector.close()
        return {"ok": False, "code": "transport_error", "error": f"Could not start OpenSSH: {error}"}

    stdout = bytearray()
    stderr = bytearray()
    oversized = False
    timed_out = False

    def stop_ssh() -> None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError:
            if process.poll() is None:
                process.kill()

    try:
        for stream, buffer in ((process.stdout, stdout), (process.stderr, stderr)):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, ("read", buffer))
        os.set_blocking(process.stdin.fileno(), False)
        selector.register(process.stdin, selectors.EVENT_WRITE, ("write", frame))
        written = 0
        deadline = time.monotonic() + WORKER_STATUS_TIMEOUT_SECONDS
        while selector.get_map():
            if cancel_event and cancel_event.is_set():
                stop_ssh()
                process.wait()
                return {"ok": False, "code": "cancelled", "error": "Worker status request was cancelled."}
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                stop_ssh()
                break
            for key, _ in selector.select(min(remaining, 0.25)):
                operation, value = key.data
                if operation == "write":
                    try:
                        written += os.write(key.fileobj.fileno(), value[written:written + 4096])
                    except BlockingIOError:
                        continue
                    except BrokenPipeError:
                        written = len(value)
                    if written == len(value):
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
                if len(value) + len(chunk) > 16 * 1024:
                    oversized = True
                    stop_ssh()
                elif not oversized:
                    value.extend(chunk)
        try:
            return_code = process.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            stop_ssh()
            process.wait()
            timed_out = True
            return_code = process.returncode
    except (OSError, UnicodeError) as error:
        stop_ssh()
        process.wait()
        return {"ok": False, "code": "transport_error", "error": f"SSH status transport failed: {error}"}
    except KeyboardInterrupt:
        stop_ssh()
        process.wait()
        raise
    finally:
        selector.close()
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream and not stream.closed:
                stream.close()
    if timed_out:
        return {"ok": False, "code": "timeout", "error": "SSH Worker status request timed out."}
    if oversized:
        return {"ok": False, "code": "response_too_large", "error": "Worker protocol response exceeded 16 KiB."}
    if return_code:
        detail = stderr.decode("utf-8", errors="replace")[-1000:].strip() or f"ssh exited {return_code}"
        return {"ok": False, "code": "transport_error", "error": f"Relay Worker transport failed: {detail}"}

    def unique_object(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate response field")
            value[key] = item
        return value

    try:
        output = bytes(stdout)
        if (not output.endswith(b"\n") or b"\n" in output[:-1] or b"\r" in output[:-1]):
            raise ValueError("Worker returned more than one protocol frame.")
        response = json.loads(output[:-1].decode("utf-8", errors="strict"), object_pairs_hook=unique_object)
        if (not isinstance(response, dict) or type(response.get("protocol_version")) is not int or
                response.get("protocol_version") != 1 or
                response.get("request_id") != request_id or type(response.get("ok")) is not bool):
            raise ValueError("Worker protocol response did not match the request.")
        if response["ok"] is False:
            error = response.get("error")
            if (set(response) != {"protocol_version", "request_id", "ok", "error"} or
                    not isinstance(error, dict) or set(error) != {"code", "message", "retryable"} or
                    not isinstance(error.get("code"), str) or not isinstance(error.get("message"), str) or
                    len(error.get("message", "")) > 200 or type(error.get("retryable")) is not bool):
                raise ValueError("Worker returned an invalid protocol error.")
            code = error["code"]
            if not re.fullmatch(r"[a-z_]{1,64}", code):
                raise ValueError("Worker returned an invalid protocol error code.")
            return {
                "ok": False, "code": code, "error": error["message"], "request_id": request_id,
            }
        if set(response) != {"protocol_version", "request_id", "ok", "result"}:
            raise ValueError("Worker returned an invalid protocol success envelope.")
        result = response.get("result")
        if not isinstance(result, dict) or set(result) != {"status"}:
            raise ValueError("Worker status response is malformed.")
        status = _validated_worker_status(result["status"])
        return {"ok": True, "request_id": request_id, "status": status}
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        return {"ok": False, "code": "invalid_response", "error": str(error)}


MCP_INSTRUCTIONS = (
    "This draft exposes only aggregate Worker status over the paired Relay-only SSH protocol. "
    "Only worker.status is enabled; task, file, model, desktop, browser, Git, and A2A capabilities are unavailable "
    "until their scoped Worker brokers are integrated. Unsupported calls return capability_unavailable locally "
    "and do not run remote commands. Pair using the Host Relay public key and the Worker-local approval screen. "
    "Keep the Compute Relay app running in Host mode to use MCP worker.status."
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
        "description": "Read aggregate Worker platform, CPU/load, memory, root filesystem free space, and sample time over the paired Relay-only status transport. Battery and process details are not exposed; all task capabilities are unavailable.",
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

for _tool in MCP_TOOLS:
    if _tool["name"] != "remote_status":
        _tool["description"] = (
            "Unavailable during the status-only protocol cutover. Calling returns capability_unavailable locally; "
            "no remote operation runs."
        )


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
    if name != "remote_status":
        return {
            "content": [{"type": "text", "text":
                "capability_unavailable: Only worker.status is enabled; task capabilities are not ready."}],
            "isError": True,
        }
    response = request_worker(config, {"op": "status"}, cancel_event=cancel_event)
    if response.get("ok") is True:
        status = dict(response["status"])
        status["hostname"] = config.get("ssh_host", "Worker")
        text = format_status(status)
    else:
        text = str(response.get("error") or "Worker status failed.")
    return {"content": [{"type": "text", "text": text}], "isError": response.get("ok") is not True}



def fetch_local_agent_branch(config: dict[str, Any], local_project_path: str,
                             handoff: dict[str, Any] | None) -> dict[str, Any]:
    raise RuntimeError(
        "Worker branch fetch is unavailable until the scoped Git broker is enabled; no SSH or Git command was run."
    )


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
            tool_config = config
            if name == "remote_status" and config_path is not None:
                tool_config = load_config(Path(config_path).expanduser())
            result = mcp_tool_call(name, arguments, tool_config, job_token=token,
                                   progress_callback=report_progress, cancel_event=cancel_event)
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
                        "content": [{"type": "text", "text": "MCP Worker status requires Host mode to be running. Start Host in the Compute Relay app before querying Worker status."}],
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
        f"Worker root filesystem free: {status.get('disk_free_gib', '?')} GiB",
        f"Battery: {battery_text}",
        "Process details: unavailable in the status-only protocol.",
    ]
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
    print(f"Created {path}. Pair a Worker in the Compute Relay app to save managed status connection settings.")
    return 0



def cmd_browser_mcp(config: dict[str, Any]) -> int:
    print("capability_unavailable: Browser access needs a scoped Worker broker; no SSH command was run.",
          file=sys.stderr)
    return 1


def cmd_status(config: dict[str, Any]) -> int:
    response = request_worker(config, {"op": "status"})
    if not response.get("ok"):
        print(response.get("error", "Worker status failed"), file=sys.stderr)
        return 1
    status = dict(response["status"])
    status["hostname"] = config.get("ssh_host", "Worker")
    print(format_status(status))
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
    parser = argparse.ArgumentParser(prog="compute-handoff", description="Pair with a Linux Worker and read aggregate status through Compute Relay.")
    parser.add_argument("--config", default=str(CONFIG_PATH), help=f"config file (default: {CONFIG_PATH})")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="create an example config without overwriting an existing one")
    sub.add_parser("status", help="read aggregate status from the paired Linux Worker")
    doctor = sub.add_parser("doctor", help="check local setup and the saved Relay pairing")
    sub.add_parser("mcp", help="serve status-only Worker tools over stdio")
    sub.add_parser("browser-mcp", help="unavailable: browser access needs a scoped Worker broker")
    remote_exec = sub.add_parser("exec", help="unavailable during the status-only cutover")
    remote_exec.add_argument("--cwd", help="unavailable; no remote working directory is used")
    remote_exec.add_argument("--timeout-seconds", type=int, default=3600, help="unavailable; no remote command runs")
    remote_exec.add_argument("--stdin", action="store_true", help="unavailable; no input is sent to the Worker")
    remote_exec.add_argument("remote_command", help="unavailable; this command is never sent to the Worker")
    project = sub.add_parser("project", help="unavailable during the status-only cutover")
    project.add_argument("repo_url", help="unavailable; no Git URL is opened")
    project.add_argument("--branch", help="unavailable; no project is cloned or checked out")
    project.add_argument("--path", help="unavailable; no remote project path is used")
    sub.add_parser("models", help="unavailable until a scoped model broker is integrated")
    sub.add_parser("gpu", help="unavailable; Worker process and GPU reads are disabled")
    agent = sub.add_parser("local-agent", help="unavailable until scoped task brokers are integrated")
    agent.add_argument("project_path", help="unavailable; no remote project is accessed")
    agent.add_argument("task_name", help="unavailable; no task is submitted")
    agent.add_argument("--prompt", required=True, help="unavailable; no prompt is sent to the Worker")
    agent.add_argument("--model", help="unavailable; model inventory is disabled")
    agent.add_argument("--max-steps", type=int, default=12, help="unavailable; no model/tool turns run")
    agent.add_argument("--timeout-seconds", type=int, default=1800, help="unavailable; no task timeout is started")
    agent.add_argument("--local-project-path", help="unavailable; Worker branches are not fetched")
    a2a = sub.add_parser("a2a", help="unavailable during the status-only cutover")
    a2a_sub = a2a.add_subparsers(dest="a2a_command", required=True)
    a2a_sub.add_parser("card", help="unavailable; Worker model/task inventory is disabled")
    a2a_list = a2a_sub.add_parser("list", help="unavailable; Worker task listing is disabled")
    a2a_list.add_argument("--state", help="filter by exact task state")
    a2a_list.add_argument("--assigned-to", help="filter by assigned executor")
    a2a_show = a2a_sub.add_parser("show", help="unavailable; Worker task results are disabled")
    a2a_show.add_argument("task_id")
    a2a_decide = a2a_sub.add_parser("decide", help="unavailable; Worker task routing is disabled")
    a2a_decide.add_argument("task_id")
    a2a_decide.add_argument("--executor", required=True, choices=["worker", "host", "reject"])
    a2a_decide.add_argument("--model", help="optional installed Ollama model on the worker")
    a2a_decide.add_argument("--reason", help="short reason for the routing decision")
    a2a_run = a2a_sub.add_parser("run", help="unavailable; Worker task execution is disabled")
    a2a_run.add_argument("task_id")
    a2a_cancel = a2a_sub.add_parser("cancel", help="unavailable; Worker tasks cannot be cancelled")
    a2a_cancel.add_argument("task_id")
    a2a_sub.add_parser("token", help="unavailable; the A2A endpoint is disabled")
    a2a_sub.add_parser("stats", help="read locally recorded delegation history")
    worktree = sub.add_parser("worktree", help="unavailable; Worker worktrees are disabled")
    worktree.add_argument("project_path", help="unavailable; no remote project is accessed")
    worktree.add_argument("task_name", help="unavailable; no task is created")
    worktree.add_argument("--base-commit", help="unavailable; no Worker checkout is accessed")
    run = sub.add_parser("run", help="unavailable; Worker recipe execution is disabled")
    run.add_argument("recipe", help="unavailable; no recipe runs")
    run.add_argument("--project", metavar="PATH", help="unavailable; no remote project is used")
    run.add_argument("--yes", action="store_true", help="unavailable; no confirmation is requested")
    ui_cmd = sub.add_parser("ui", help="unavailable; use the Host/Worker app instead")
    ui_cmd.add_argument("--host", default="127.0.0.1", help="unavailable; no legacy UI is started")
    ui_cmd.add_argument("--port", type=int, default=8765, help="unavailable; no legacy UI is started")
    app_cmd = sub.add_parser("app", help="start the Host/Worker app with LAN discovery")
    app_cmd.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1)")
    app_cmd.add_argument("--port", type=int, default=8766, help="port to listen on (default: 8766)")
    app_cmd.add_argument("--mode", choices=["host", "worker"], help="initial mode (host or worker)")
    app_cmd.add_argument("--no-browser", action="store_true", help="do not auto-open the browser")
    args = parser.parse_args()
    if args.command == "init":
        return cmd_init(args)
    if args.command == "ui":
        print("capability_unavailable: The legacy UI is disabled; use the Compute Relay app.", file=sys.stderr)
        return 2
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
        command.extend(["--config", args.config])
        return subprocess.call(command)
    if args.command == "a2a" and args.a2a_command == "stats":
        return cmd_a2a_stats()
    if args.command not in {"status", "mcp"}:
        print(
            f"capability_unavailable: '{args.command}' is disabled during the status-only cutover; no Worker request was sent.",
            file=sys.stderr,
        )
        return 2
    if args.command == "mcp":
        return mcp_server(default_config(), Path(args.config).expanduser())
    config = load_config(Path(args.config).expanduser())
    if args.command == "status":
        return cmd_status(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
