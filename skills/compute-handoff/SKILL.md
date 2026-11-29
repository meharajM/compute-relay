---
name: compute-handoff
description: Use the configured SSH-connected Linux laptop to run an approved, resource-gated command from a Mac-side Codex session.
---

# Compute Handoff

Use this skill when the user asks to run a suitable build, batch command, or configured task on the connected Linux laptop.

1. Confirm the current request authorizes remote execution. Run `compute-handoff status` and review RAM, load, disk, battery, and top processes.
2. Choose a configured recipe from `~/.config/compute-handoff/config.json`. For the current Git project, pass `--project <repo-path>` only when requested. The local tree must be clean and its branch/commit pushed to `origin`; the Dell clones it if absent and verifies the checkout before running.
3. Run `compute-handoff run <recipe> [--project <repo-path>]`. The CLI asks for confirmation by default. Don't use `--yes` unless the user requested unattended execution of this trusted recipe.
4. Report the result or the resource/setup blocker. Do not lower resource thresholds to force execution.

The Dell uses its own Bash login environment, PATH, Git credentials, installed CLI tools, and project setup command. Never copy Mac environment variables, credentials, `.env` files, or uncommitted project files. Never kill, pause, resume, or reprioritize unrelated processes. A large process is only diagnostic information. This offloads commands; it does not pool memory or move Codex inference off the Mac.
