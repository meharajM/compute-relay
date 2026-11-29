---
name: compute-handoff
description: Use the configured Linux laptop as Codex's remote working machine. Codex reasons on the Mac; project files and commands are handled on Linux through Compute Relay MCP tools.
---

# Compute Relay remote workstation

The Codex model and conversation stay on the Mac. Use the connected Linux laptop as the working machine for project files and command execution.

## Default workflow

1. Use `remote_status` before substantial work. Check available RAM, CPU load, disk, battery, and top processes.
2. Unless the user explicitly requests another machine, use `remote_list_directory`, `remote_read_file`, `remote_write_file`, and `remote_exec` for project work. Do not use the Mac shell or filesystem tools to inspect, edit, build, or test the project.
3. If the project is not on Linux, create its checkout there with `remote_exec` and the repository URL. Run Git commands on Linux and keep the working tree there across turns.
4. Read the Linux project's instructions and source with the remote tools. Make edits on Linux, then run the requested checks and builds there.
5. Report the remote paths, command results, and any resource gate or connection issue.

## Remote tool behavior

- Relative file paths and command working directories start at the configured Linux workspace.
- `remote_exec` runs a Bash login-shell command as the SSH account. It is suitable for shell tools, Git, builds, tests, and other installed Linux programs.
- Remote commands are resource-gated using the configured RAM, CPU-load, and battery limits. Accepted commands receive `nice +10` and Linux `ionice` idle priority when available. Each command has a timeout and returns its exit code and output.
- Text file reads are limited to 1 MiB; writes are limited to 2 MiB. Use remote shell tools for larger or binary-safe work.
- The Linux laptop supplies its own PATH, environment, credentials, and installed packages. No Mac files, secrets, or environment variables are copied automatically.

## Guardrails

- Never kill, pause, resume, or reprioritize unrelated processes. Process listings are diagnostic only.
- Do not lower resource limits just to force a command through. If a gate declines the command, wait for resources or report the blocker.
- Commands run with the Linux SSH account's permissions. Ask before using `sudo` or running destructive operations unless the user has already authorized that specific action.
- Keep project files on Linux. Transfer Mac-only files only when the user explicitly asks for that transfer.
- If MCP tools are not loaded yet, use `compute-handoff status` and `compute-handoff exec` from the Mac shell to perform the same remote operations. The Mac shell call is only a bridge to Linux; keep project paths and work on Linux. If SSH is disconnected, report the setup issue rather than switching project work to the Mac.
