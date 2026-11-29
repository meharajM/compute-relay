---
name: compute-handoff
description: Use the configured Linux laptop as Codex's remote working machine. Codex reasons on the Mac; project files and commands are handled on Linux through Compute Relay MCP tools.
---

# Compute Relay remote workstation

The Codex app and tool bridge run on the Mac. Model inference runs wherever the configured provider runs. Use the connected Linux laptop as the working machine for project files and command execution.

## Default workflow

1. Use `remote_status` before substantial work. Check available RAM, CPU load, disk, battery, and top processes. If setup or SSH fails, run `compute-handoff doctor` on the Mac and, when possible, `./doctor.py worker` on Linux; compare host fingerprints before trusting a new key.
2. If the project is not on Linux and the user provides a Git URL, call `remote_project_setup` to clone or verify it. Then use the returned Linux path across turns. For a private repository, rely on credentials configured on Linux. Never imply Mac files or uncommitted edits were copied.
3. Unless the user explicitly requests another machine, use `remote_list_directory`, `remote_read_file`, `remote_write_file`, and `remote_exec` for project work. Do not use the Mac shell or filesystem tools to inspect, edit, build, or test the project.
4. Read the Linux project's instructions and source with the remote tools. Make edits on Linux, then run the requested checks and builds there.
5. Report the remote paths, command results, and any resource gate or connection issue.

## Remote tool behavior

- Relative file paths and command working directories start at the configured Linux workspace.
- `remote_exec` runs a Bash login-shell command as the SSH account. It is suitable for shell tools, Git, builds, tests, and other installed Linux programs.
- `remote_project_setup` clones a missing Git checkout under the configured workspace, or verifies the existing origin, branch, and clean state. It leaves mismatched or dirty checkouts untouched.
- Remote jobs are gated by configured RAM, disk, CPU-load, and battery limits. RAM and disk are checked about every two seconds while a job runs; Compute Relay jobs are serialized. Accepted commands receive `nice +10` and Linux `ionice` idle priority when available.
- Timeout, cancellation, and controller disconnect stop the job's process group. Output capture keeps only the last 1 MiB per stream in memory. The resource watchdog is best-effort, not a hard memory cap; a sudden allocation spike can still trigger Linux OOM handling.
- Commands are one-shot and non-interactive: no PTY or persistent shell. Do not start detached/background work expecting to resume it later.
- If MCP progress is available, use streamed output to report long-running work and surface errors early.
- Text file reads are limited to 1 MiB; writes are limited to 2 MiB. Use remote shell tools for larger or binary-safe work.
- The Linux laptop supplies its own PATH, environment, credentials, and installed packages. No Mac files, secrets, or environment variables are copied automatically.

## Guardrails

- Never kill, pause, resume, or reprioritize unrelated processes. Process listings are diagnostic only.
- Tool instructions do not disable other Codex tools. If the user requires Linux-only work and remote tools are unavailable, stop and report the connection/setup issue; do not silently switch project work to the Mac.
- Do not lower resource limits just to force a command through. If a gate declines the command, wait for resources or report the blocker.
- Commands run with the Linux SSH account's permissions. Ask before using `sudo` or running destructive operations unless the user has already authorized that specific action.
- Keep project files on Linux. Transfer Mac-only files only when the user explicitly asks for that transfer.
- If MCP tools are not loaded yet, use `compute-handoff status` and `compute-handoff exec` from the Mac shell to perform the same remote operations. The Mac shell call is only a bridge to Linux; keep project paths and work on Linux. If SSH is disconnected, report the setup issue rather than switching project work to the Mac.
