---
name: compute-handoff
description: Delegate suitable project and command work to the configured Linux laptop through Compute Relay. Codex and its subagents stay on the Mac.
---

# Compute Relay remote workstation

The Codex app and tool bridge run on the Mac. Model inference runs wherever the configured provider runs. Use the connected Linux or Android Termux worker for supported project files and command execution.

## Default workflow

1. Use `remote_status` before substantial work. It checks the active Worker's SSH-backed health and reports RAM, CPU load, disk, battery, and top processes. A successful result confirms the Worker answered at that moment; a failed A2A request is not an empty task list. If setup or SSH fails, run `compute-handoff doctor` on the Mac and, when possible, `./doctor.py worker` on Linux; compare host fingerprints before trusting a new key.
2. When suitable and delegation is allowed, give an independent task to a native Codex subagent. Tell it to use the Compute Relay Linux tools for all project work, identify the Linux path and expected base commit, and report its changes and checks. The subagent is coordinated by Codex on the Mac; do not start another Codex or model process on Linux.
3. If the project is not on Linux and the user provides a Git URL, call `remote_project_setup` to clone or verify it. This tool does not fetch or sync an existing checkout. For a private repository, rely on Linux credentials. Before delegated edits, call `remote_worktree_create` for a separate Linux Git worktree; pass the full intended base commit when known. If the source is dirty, its uncommitted changes are not copied. Never claim the Linux checkout matches Mac uncommitted work.
4. Unless the user explicitly requests another machine, use `remote_list_directory`, `remote_read_file`, `remote_write_file`, and `remote_exec` for project work. Read project instructions and run builds and tests on Linux. Do not use the Mac shell or filesystem tools to inspect, edit, build, or test the project.
5. For sync and build work, report both checkout paths, branches, full commit IDs, and dirty states. A clean checkout may still be stale. Sync only the requested commit or branch using fast-forward semantics; stop on dirty or divergent state instead of resetting or guessing. Build from a recorded commit and verify the installed package version and launched app path before diagnosing missing UI. Return the worktree path, base commit, changes including untracked files, test results, and unfinished work. Do not merge, discard, or transfer uncommitted work without the user's authorization.

## Android Termux worker

Termux workers are explicitly started by the device owner and can go offline when Android stops the session. Check `remote_status` before work and respect its battery, memory, disk, and CPU gates. Use only command-line tools available in Termux and ARM-compatible builds. Do not assume Linux system services, desktop control, browser access, CUDA, or a local model are available. If the device disconnects, report the interruption and wait for the user to restart it.

## A2A task handoff

The current `remote_a2a_*` flow uses SSH stdio. The optional worker HTTP endpoint binds to `127.0.0.1:8767`; `http://<worker>:8767/a2a` is not a reachable LAN endpoint. No tunnel is required for the current workflow. If an external HTTP client becomes a first-release requirement, add a managed localhost SSH tunnel with a restricted key and lifecycle checks; do not expose the token-authenticated endpoint directly to the LAN.

The host agent decides who runs each A2A task and records the outcome locally. Use the `a2a` commands or the `remote_a2a_*` MCP tools; never run a worker model task you have not checked against the agent card and policy.

### Policy

1. Read `remote_a2a_card` (or `compute-handoff a2a card`) first. Check installed models, device, RAM, and limits.
2. Reject with `remote_a2a_decide ... --executor reject` when there is no `project_path`, no verifiable definition of done, a need for credentials/sudo/network installs, files outside the project, or a dirty project that blocks a worktree.
3. Delegate to the worker model when the task is one project, a small localized change (roughly ≤3 files), has a failing test or explicit expected output, needs no cross-module design, and fits an installed model.
4. Assign to `host` when the task is ambiguous, multi-file, architectural, needs repo-wide reasoning, or `a2a stats` shows similar worker failures.
5. After a worker run, verify the returned worktree diff and stated test command yourself. Re-run on the host if verification fails, and record the outcome.
6. Never describe worker output as merged or committed. It is a proposed diff in a worktree.

### Commands

```sh
compute-handoff a2a card
compute-handoff a2a list [--state S] [--assigned-to X]
compute-handoff a2a show <id>
compute-handoff a2a decide <id> --executor worker|host|reject [--model M] [--reason R]
compute-handoff a2a run <id>
compute-handoff a2a cancel <id>
compute-handoff a2a token
compute-handoff a2a stats
```

MCP equivalents: `remote_a2a_card`, `remote_a2a_tasks`, `remote_a2a_task`, `remote_a2a_decide`, `remote_a2a_run`.

### Delegation ledger

Decisions and observed outcomes append to `~/.config/compute-handoff/delegations.jsonl`:

```json
{"at":"2026-01-01T00:00:00+00:00","task_id":"...","task_name":"fix-tests","executor":"worker","model":"qwen2.5-coder:3b","reason":"small localized fix","goal_excerpt":"Fix the failing test","project_path":"~/compute-handoff-work/demo"}
{"at":"2026-01-01T00:05:00+00:00","task_id":"...","outcome":"completed","duration_seconds":300,"files_changed":["demo.py"],"failure_excerpt":null}
```

`a2a stats` reports counts by executor, worker-model success rate, failures with their goal excerpts, and a short "avoid delegating tasks like" list. It only reports recorded data; if the ledger is empty it says so. Ledger writes are best-effort and never fail a task.

## Remote tool behavior

- Relative file paths and command working directories start at the configured Linux workspace.
- `remote_exec` runs a Bash login-shell command as the SSH account. It is suitable for shell tools, Git, builds, tests, and other installed Linux programs.
- `remote_desktop` lists Linux applications, inspects accessibility trees, performs verified actions, reads or changes non-password text, and returns screenshots. Use it only for the requested task; screenshots may contain private windows. Password entry is for the user. X11 and accessible applications are required; Wayland and generic mouse or keyboard input are not supported by this bridge.
- If the Linux desktop is locked, pause GUI setup or authorization and ask the user to unlock it; `pkexec` for install or Worker Start/Stop needs the interactive desktop. An already-active `compute-relay-worker@USER.service` is a systemd service and keeps running through screen lock/logout while the laptop is awake. Screen lock is not suspend; suspend pauses CPU/network. Do not change sleep policy without an explicit request. Never wait on a long-running `remote_exec` for GUI authorization or password entry; remote jobs are non-interactive and time-limited.
- Linux project tool transport can fail with `Host is stopped` when the Mac Compute Relay Host is stopped; start the Mac Host and retry. This is separate from the Linux desktop app's Worker-service readiness.
- SSH `remote_exec` has no `DISPLAY` by default. For a user-visible X11 terminal, identify the active local desktop session and its `XAUTHORITY`, set both explicitly, launch GNOME Terminal detached, then verify the terminal in `remote_desktop` before asking the user to enter sudo. `loginctl LockedHint=no` alone does not prove the terminal is visible. Never hold the serialized worker job while waiting for the user.
- When the Linux Firefox MCP server is available, use it for browser tasks. It runs on Linux in a dedicated persistent profile. Ask the user to sign in on the Dell when needed; never inspect unrelated sites or existing profiles.
- `remote_project_setup` clones a missing Git checkout under the configured workspace, or verifies the existing origin, branch, and clean state. It leaves mismatched or dirty checkouts untouched.
- A successful `remote_project_setup` does not mean an existing checkout is current. Compare branch and full commit IDs on both machines; pull only the intended commit with fast-forward semantics, and stop if either checkout has uncommitted work or diverged.
- `remote_worktree_create` creates a separate detached worktree at a committed revision. The checkout's uncommitted and untracked files are not copied. Use `git status --short` and `git diff --stat HEAD` in that worktree when reporting changes.
- `remote_local_agent` hands one task to an Ollama model running on Linux. It creates its own worktree and edits only there; it cannot commit, push, open a PR, or use sudo. Use it only when the user asks the worker to act with its own model. List installed models with `compute-handoff models`; the default is `qwen2.5-coder:3b`. Treat its result as a proposed diff: report the worktree path, changed files, diff, and which tests it ran, and never describe the work as merged.
- Remote jobs are gated by configured RAM, disk, CPU-load, and battery limits. RAM and disk are checked about every two seconds while a job runs; Compute Relay jobs are serialized. Accepted commands receive `nice +10` and Linux `ionice` idle priority when available.
- Timeout, cancellation, and controller disconnect stop the job's process group. Output capture keeps only the last 1 MiB per stream in memory. The resource watchdog is best-effort, not a hard memory cap; a sudden allocation spike can still trigger Linux OOM handling.
- Commands are one-shot and non-interactive: no PTY or persistent shell. Do not start detached/background work expecting to resume it later.
- If MCP progress is available, use streamed output to report long-running work and surface errors early.
- Text file reads are limited to 1 MiB; writes are limited to 2 MiB. Use remote shell tools for larger or binary-safe work.
- The Linux laptop supplies its own PATH, environment, credentials, and installed packages. No Mac files, secrets, or environment variables are copied automatically.

## Install and app identity

- Normal end-user setup stays inside Compute Relay and uses graphical OS authorization for Linux system changes. A user-requested terminal install is a one-time recovery path, not the product setup flow.
- When macOS has Remote Login disabled, Relay can open Sharing settings but must leave the security toggle for the user; error copy should name the actual retry button shown in that mode.
- Treat package metadata validation, package installation, and successful app launch as separate checks. Confirm the installed package version and actual launcher path before concluding that a UI control is missing. Keep the previous app until the new build launches and its version is visible; preserve config, SSH keys, and workspaces.
- On macOS, replacing `/Applications/Compute Relay.app` does not update an already-running process; it may still be running from a mounted DMG. Quit it, eject the stale DMG, relaunch from `/Applications`, and verify the visible version and process path before judging the install or checking its post-launch signature.
- If Worker Start shows a generic local `fetch failed`, inspect the app lifecycle/backend exception before diagnosing SSH or network reachability; confirm the packaged Start response after fixing the local failure.
- If Linux says the protected Worker helper is missing while the package is installed, inspect the helper and every parent directory under `/opt/Compute Relay`: keep them root-owned, with no group/world write bits. Rebuild package permissions instead of weakening the trust check.
- Never claim an install, service start, restart, or old-app removal succeeded without checking resulting system state. Do not read or enter the user's password.

## Guardrails

- Never kill, pause, resume, or reprioritize unrelated processes. Process listings are diagnostic only.
- Tool instructions do not disable other Codex tools. If the user requires Linux-only work and remote tools are unavailable, stop and report the connection/setup issue; do not silently switch project work to the Mac.
- Do not lower resource limits just to force a command through. If a gate declines the command, wait for resources or report the blocker.
- Commands run with the Linux SSH account's permissions. Ask before using `sudo` or running destructive operations unless the user has already authorized that specific action.
- Keep project files on Linux. Transfer Mac-only files only when the user explicitly asks for that transfer.
- If MCP tools are not loaded yet, use `compute-handoff status` and `compute-handoff exec` from the Mac shell to perform the same remote operations. The Mac shell call is only a bridge to Linux; keep project paths and work on Linux. If SSH is disconnected, report the setup issue rather than switching project work to the Mac.
