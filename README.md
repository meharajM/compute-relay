# Compute Relay

![Cartoon showing a developer connecting a Host computer to a Worker computer](docs/images/compute-relay-overview.png)

**Keep your AI client on the Host. Connect it to a Linux Worker over SSH.** Compute Relay gives supported clients remote file, Git-project, and command tools. An optional Worker-local model can also take suitable coding and public-research tasks.

[Quick start](#quick-start) · [Architecture](docs/architecture.md) · [Code graph](graphify-out/GRAPH_REPORT.md) · [Review findings](docs/code-review-2026-12-03.md) · [Development](#development)

The Host app and client run on macOS or Linux. Supported client integrations include Codex, Claude, VS Code Copilot, OpenCode, and Antigravity; native subagent visibility depends on each client's agent support. By default, the client's configured provider runs inference. When you choose Worker-local delegation, Ollama runs inference on the Linux Worker. Compute Relay does not pool memory between devices. Linux does not need a Codex installation or login.

## How it works

```mermaid
flowchart LR
    A[Main agent<br/>Host] -->|visible dispatch| F[Native subagent<br/>dispatcher]
    A -->|default model requests| E[Configured provider]
    F -->|routing and result summary| E
    F -->|MCP call| B[Compute Relay bridge<br/>Host]
    B -->|SSH| C[Worker service<br/>Linux]
    C -->|local inference| D[Ollama model]
    C --> W[Worker branch and worktree]
    D --> C
    W -->|Git branch result| C
    C -->|SSH response| B
    B --> F
    F -->|result summary| A
```

The Host client connects to a local stdio MCP server. Compute Relay manages a Linux systemd Worker service that stays available for SSH-backed requests while the machine is awake. The Worker can use its installed Ollama model for delegated tasks or run remote workspace commands through the SSH tool bridge.


## Delegating to the Linux worker

For regular remote-workspace tasks, the main agent or its subagent can use Compute Relay's Linux file and command tools. This path uses the client’s configured model provider; project files and commands run on Linux. The agent creates a separate Linux Git worktree and reports its path, base commit, changed files, and test results. The worktree starts from a committed revision; uncommitted or untracked changes in either checkout are not copied.

For example, ask Codex: “Delegate the tests and implementation to the Linux worker in its own worktree, then report the changes and test results.” To create one manually after cloning a project:

```sh
compute-handoff project https://github.com/OWNER/PROJECT.git --branch main
compute-handoff worktree '~/compute-handoff-work/PROJECT' my-task
```

Optional `--base-commit FULL_COMMIT_HASH` pins a commit already present in the Linux clone. Each invocation creates a new detached worktree under `~/compute-handoff-work/.compute-relay-worktrees/`. Nothing is automatically merged into the Mac checkout; inspect the reported worktree and explicitly choose how to bring the changes back.

Subagents share the host's available tools; instructions guide their choices but cannot force delegation or prevent use of Host tools. Compute Relay serializes resource-intensive Linux commands, so simultaneous jobs may need to retry. If the Worker is unavailable, the skill tells the agent to report the issue instead of silently moving Linux-only work to the Host.

## Worker-local model agent

For Worker-local delegation, a native subagent acts as a visible dispatcher: at the start of a conversation it checks `remote_a2a_card`, sends suitable tasks to the Worker's Ollama model, then returns the result. The dispatcher should not do the delegated task itself. The card reports installed models and device limits, not measured speed or guaranteed task quality; use prior outcomes when available and keep an unbenchmarked model's first task narrow. At the first workspace task in a chat, the agent asks once before sending the workspace path and coding task. Model inference and task execution happen on the Worker; the main agent may still use its provider to route the task and read the result.

Install [Ollama](https://ollama.com) on Linux, pull a coding model such as `qwen2.5-coder:3b`, and ensure Ollama's local service is running (`ollama serve` if it is not already managed by your system). Compute Relay reports installed models so the host agent can choose a suitable one and starts inference when a delegated task arrives.

Start it from the **Worker Local Model Agent** card in the host app, from the CLI, or with the `remote_local_agent` MCP tool:

```sh
compute-handoff models
compute-handoff local-agent '~/compute-handoff-work/PROJECT' fix-tests \
  --prompt 'Read the failing test, fix the code, run the test suite, then send final.'
```

The agent creates a branch and worktree at the selected commit, then lists, reads, edits, and runs commands inside it. Completed changes are committed to that Worker-local branch. If the matching Host checkout is supplied, Relay fetches the branch over SSH and creates a separate Host worktree; Git transfers and verifies repository objects. No central remote is pushed to, and nothing is merged automatically. Review the returned worktree before using its changes. A failed or timed-out task does not create a Host worktree; inspect the Worker base and any retained task worktree before retrying, and change the scope, model, or time budget. Tasks are bounded by `--max-steps` (default 12) and `--timeout-seconds` (default 1800), run under the usual resource gates, and serialize with other resource-intensive Relay jobs.

A 3B model is slow and can loop on ambiguous tasks; the model and step budget are configurable, and the worktree is left in place for inspection.

Without a matching Host checkout, review the Worker branch and diff directly.

For public research that needs no workspace files, `remote_local_research` delegates to the Worker model with public web search. Search terms leave the Worker over HTTPS; the model gets public search results and returns source URLs with a synthesized answer. This path cannot read project files, run shell commands, or write files. Keep private and workspace details out of research prompts.

## A2A task handoff

Compute Relay also supports [A2A](https://a2a-protocol.org) tasks through the `remote_a2a_*` MCP tools and CLI. The normal Host-to-Worker route uses SSH stdio. The optional token-authenticated HTTP endpoint binds to `127.0.0.1:8767` on the Worker, so `http://<worker>:8767/a2a` is not reachable over the LAN. The host agent decides whether the Worker model, host model, or no executor should handle each task.

```sh
compute-handoff a2a card
compute-handoff a2a list --state TASK_STATE_SUBMITTED
compute-handoff a2a show <task-id>
compute-handoff a2a decide <task-id> --executor worker --model qwen2.5-coder:3b --reason "small localized fix"
compute-handoff a2a run <task-id>
compute-handoff a2a cancel <task-id>
compute-handoff a2a stats
```

The same operations are available to agents as the `remote_a2a_card`, `remote_a2a_tasks`, `remote_a2a_task`, `remote_a2a_decide`, and `remote_a2a_run` MCP tools. The Worker runs a delegated task in its own branch and worktree, commits completed changes to that branch, and returns the branch and proposed diff. It never pushes to a central remote or merges. Verify the diff and stated test command yourself before using the result. Decisions and observed outcomes append to `~/.config/compute-handoff/delegations.jsonl`, and `a2a stats` summarizes success rate and past failures to guide future routing.

## What supported AI clients can do on Linux

Setup registers these MCP tools in Codex's shared configuration on the Mac:

| Tool | Operation |
| --- | --- |
| `remote_status` | Inspect memory, CPU load, free disk, battery, and largest processes. |
| `remote_list_directory` | List a Linux directory. |
| `remote_read_file` | Read a UTF-8 text file from Linux. |
| `remote_write_file` | Create or replace a UTF-8 text file on Linux. |
| `remote_project_setup` | Clone a Git repository into the Linux workspace, or verify an existing clean checkout. |
| `remote_worktree_create` | Create an isolated Linux worktree for a delegated task at a committed revision. |
| `remote_local_agent` | Run one coding task with the Worker's Ollama model on a unique branch; optionally fetch it over SSH into a separate host worktree. |
| `remote_local_research` | Run a no-workspace research task with the Worker's Ollama model and public web search. |
| `remote_a2a_card` | Read the worker's A2A capabilities, installed models, devices, and limits. |
| `remote_a2a_tasks` | List A2A tasks, filterable by state or assigned executor. |
| `remote_a2a_task` | Read one A2A task with artifacts and diff. |
| `remote_a2a_decide` | Record an A2A routing decision: worker, host, or reject. |
| `remote_a2a_run` | Run an A2A task with the worker's local model and return its Worker-local branch, commit, and proposed diff. |
| `remote_desktop` | Inspect accessible Linux apps, perform verified actions, and take screenshots. |
| `remote_exec` | Run a Bash login-shell command on Linux as the configured SSH user. |

`remote_exec` can run normal Linux development tools, such as Git, compilers, test runners, data-processing tools, and software installed for local inference. It is not limited to small helper scripts. MCP clients that provide a progress token receive live output snippets and running updates while a command runs. Codex can use the remote file tools to inspect and edit code between command runs; project files remain on Linux across turns.

The shared Compute Handoff skill guides configured clients to use these tools for project files and commands. Restart the selected client after setup so it loads the MCP server and skill. In a new task, provide the Git URL and branch if needed; the client can use `remote_project_setup` to clone a missing project, then inspect and work on that returned Linux path. A dirty or mismatched existing checkout is left untouched and reported.

The tool instructions guide Codex but cannot disable its other Mac tools. For Linux-only project work, tell Codex to stop and report if the remote tools are unavailable.


## Browser and desktop access

If Firefox is installed, worker setup installs Mozilla's [Firefox MCP](https://github.com/mozilla/firefox-mcp) and a pinned private Node runtime in a user-owned Compute Relay directory. Mac setup registers the browser MCP server when that installation is present. It uses SSH stdio, not an exposed debugging port, and starts a separate Firefox profile on Linux when needed. It does not use your normal browser profile. An active, accessible X11 desktop session on the worker is required. To sign in, enter credentials directly in the dedicated browser window on Linux; do not put passwords in chat. The selected profile preserves its own sessions.

When the tools are loaded, ask Codex to browse on Linux or interact with an accessible Linux app. For apps, `remote_desktop` can list applications, inspect their accessibility trees, invoke a verified action, read or set non-password text, and capture a screenshot. Not all apps expose accessible controls. This bridge is tested with X11; it does not provide general mouse/keyboard control or Wayland screenshots. Screenshots may include unrelated private windows, and page content or screenshots sent to the agent may reach its model provider.

The browser is a separate SSH-managed session, limited to one private-profile session at a time. It checks resource reserves before starting and runs at low priority; it is not serialized with command jobs and does not have the command worker's ongoing RAM/disk watchdog. Sign-in and remote desktop handoff from the Mac are not provided by Compute Relay; sign in at the Linux display.

## Quick start

### Desktop app installation

Download the desktop installer for your machine from the [latest Compute Relay release](https://github.com/meharajM/compute-relay/releases/latest). These packages are separate from the command-line setup below.

#### macOS (Apple silicon)

Download the current Apple silicon `.dmg` from the latest release, open it, and drag **Compute Relay** into **Applications**. Quit an older copy before replacing it, then open **Applications → Compute Relay**. The app can run as either Host or Worker.

#### Linux (Debian/Ubuntu, amd64)

Download the current amd64 `.deb` from the latest release, then install it from the download directory:

```sh
sudo apt install ./compute-relay-desktop_VERSION_amd64.deb
```

Replace `VERSION` with the version in the downloaded filename.

Open **Compute Relay** from the applications menu. The package installs its required system dependencies and supports either Host or Worker mode. To upgrade, install the newer `.deb` the same way.

If Worker was active during an upgrade, restart it from the app after any running tasks finish. The systemd service can keep its old process until restarted, even though the installed files have been updated.

The public repository is [github.com/meharajM/compute-relay](https://github.com/meharajM/compute-relay). Run one setup command from the repository on each machine.

### 1. Set up the Linux worker

On Linux Mint or another Debian/Ubuntu-based distribution:

If Git is not installed yet, install it first with `sudo apt-get update && sudo apt-get install -y git`.

```sh
git clone https://github.com/meharajM/compute-relay.git
cd compute-relay
./setup.sh worker
```

The worker setup installs Python 3, Git, OpenSSH server, and Linux accessibility dependencies, enables the `ssh` service, creates `~/compute-handoff-work`, and runs the worker doctor. If Firefox is available it also installs the browser bridge and npm when required; the private browser runtime uses several hundred MiB of disk. Note the worker address and local SSH fingerprint it prints. Package installation uses `sudo`. No Codex installation is needed on Linux.

### Android Termux worker

Compute Relay supports Android as a user-started Termux worker. This uses the existing SSH worker protocol and does not require root or a separate Android APK. Termux commands run inside the Termux app sandbox; this is not a full Linux desktop and Android may stop background work.

Install [Termux](https://github.com/termux/termux-app#installation) and the [Termux:API](https://github.com/termux/termux-api) companion app from the same distribution source. In Termux:

```sh
git clone https://github.com/meharajM/compute-relay.git
cd compute-relay
./setup.sh termux-worker
passwd
./termux/worker.sh
```

Keep the worker session active when you want the phone available. It holds a wake lock, starts the SSH server on Termux's standard port `8022`, and broadcasts the worker on the LAN. The Android worker page runs locally at `http://127.0.0.1:8766`; it shows the address and SSH fingerprint. Android manufacturers can still stop background processes, so this is an explicit available session, not an always-on guarantee.

On the Mac, compare the fingerprint shown on Android with the preflight fingerprint, then pair the device:

```sh
./setup.sh mac --termux TERMUX_USER@ANDROID_IP
```

Pairing adds the Mac SSH key, disables Termux password login, and stores port `8022` in the host config. After pairing, future connections use key authentication. Install `Termux:API` and `pkg install termux-api` for battery-aware resource gating; without battery data, Android jobs fail closed when the configured battery reserve is enabled. The worker supports command-line tasks, Git, and builds compatible with Android's ARM userland; it does not provide Linux desktop control, system services, or CUDA GPU support.

If UFW blocks SSH, the Mac doctor below prints a command that permits only the Mac's current IP. You can also rerun worker setup with that address to add the same rule:

```sh
./setup.sh worker --allow-from MAC_IP
```

Replace `MAC_IP` with the Mac's actual address. Setup does not enable or disable UFW and changes no firewall rules unless `--allow-from` is supplied. A rule tied to an address must be updated if the Mac receives a different IP.

### 2. Connect Codex on the Mac

On the Mac, clone the repository and use the Linux username and LAN address from the previous step:

```sh
git clone https://github.com/meharajM/compute-relay.git
cd compute-relay
./setup.sh mac your-linux-user@DELL-LAN-IP
```

Setup first checks reachability and shows the network SSH fingerprint. Compare it with the local fingerprint printed on Linux. If the SSH prompt shows the same fingerprint, confirm it; do not accept a different fingerprint. The first login may also ask for the Linux account password in the Mac terminal.

Setup links `compute-handoff` into `~/.local/bin`, installs or updates the Codex skill, creates or reuses an SSH key, adds its **public** key to the Linux account, creates the remote workspace, writes the worker config, and registers the MCP server in `~/.codex/config.toml`. The private key remains on the Mac. Supplying a new worker address updates the saved target after SSH succeeds while preserving recipes and limits.

The desktop app's **AI Agent Integrations** card installs the shared Compute Handoff skill and configures the MCP server for Codex, Claude, VS Code Copilot, OpenCode, or Antigravity. It preserves existing client settings and verifies the MCP server; restart the selected client to load the changes. The app writes to each client's global configuration locations on both macOS and Linux:

- Codex: `~/.codex/skills/compute-handoff` and `~/.codex/config.toml`
- Claude Code: `~/.claude/skills/compute-handoff` and `~/.claude.json`
- VS Code Copilot: `$COPILOT_HOME/skills/compute-handoff` and `$COPILOT_HOME/mcp-config.json` (`~/.copilot` when `COPILOT_HOME` is unset)
- OpenCode: `~/.config/opencode/skills/compute-handoff` and `~/.config/opencode/opencode.json`
- Antigravity: `~/.gemini/config/skills/compute-handoff` and `~/.gemini/config/mcp_config.json`

Native subagent dispatch depends on the client's support and configuration.

Restart Codex after CLI setup. The [Codex desktop app, CLI, and IDE extension share this MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=app). If `~/.local/bin` is not on your shell's `PATH`, use `~/.local/bin/compute-handoff` for the CLI.

For an existing Linux installation, pull the latest repository and run `./setup.sh browser` on Linux to install the browser bridge. Then rerun Mac setup with the worker address so it registers the browser MCP server, and restart Codex. `./doctor.py worker` reports whether browser and accessibility prerequisites are present.

Keep the Mac clone at the same path because `~/.local/bin/compute-handoff` links to it. To upgrade the CLI bridge and skill, pull the latest repo and rerun `./setup.sh mac your-linux-user@DELL-LAN-IP`, then restart Codex. Upgrade the desktop app's Linux Worker service separately by installing the newer Linux package and restarting Worker in the app after active tasks finish.

The Mac needs Python 3.10+, Git, and the OpenSSH client. The worker needs Python 3, Git, Bash, and OpenSSH server. The tools use the worker's Bash login environment, environment variables, Git credentials, and `PATH`.

### Check or troubleshoot setup

Run the doctor from the repository on Linux:

```sh
./doctor.py worker
```

It reports SSH service and listener status, network addresses, a local host fingerprint, and UFW status when available. It does not change keys or firewall rules. If UFW status requires a password, run `sudo ufw status` separately.

On the Mac, use the saved target or provide one explicitly:

```sh
compute-handoff doctor
compute-handoff doctor your-linux-user@DELL-LAN-IP
```

The Mac doctor checks the SSH route and port, displays an **unverified** network fingerprint to compare with the Linux doctor, and checks key-based login. After login, it checks the Codex MCP entry and worker resources. It never accepts a host key or installs credentials. A nonzero exit means setup needs attention; an absent or disabled MCP entry also requires attention. A restart may still be needed to load an existing entry into Codex.

### 3. Start remote work

In a new Codex task, ask it to work on the Linux laptop, for example:

> Use the Linux worker for this task. Clone `https://github.com/OWNER/PROJECT.git` on Linux if it is not there, then implement the requested change there. Keep project files and commands on Linux; if the remote tools are unavailable, stop and tell me.

Codex can clone the repository into the configured remote workspace with `remote_project_setup`, then inspect, edit, build, and run commands using the remote tools. For a private repository, configure Git credentials on Linux. The Mac's checkout is not synchronized automatically.

### 4. Host / Worker App (LAN Discovery & Monitor)

You can also run the built-in web app on both machines to discover workers on the same network, configure the connection, and monitor active processes:

1. **On the Linux Worker**, start the app in Worker mode:
   ```sh
   python3 app/relay_app.py --mode worker
   ```
   This broadcasts the worker's IP, SSH user, and ED25519 fingerprint on the local network (UDP port `45454`).

2. **On the Mac Host**, start the app in Host mode:
   ```sh
   compute-handoff app
   ```
   Open `http://127.0.0.1:8766` (it opens automatically), select the discovered worker under **Discovered Workers on LAN**, and click **Connect & Setup** to save the target and register the MCP server.

   The host view also includes a **Worker GPUs** card, refreshed with the same 3-second poll as the status and process cards. For each worker GPU it shows the device name, vendor/type badge, memory used and total, and current utilization. Unified-memory devices show "Unified memory" instead of a used/total figure, and utilization shows `n/a` when the worker cannot read it. When Ollama has a model loaded into GPU memory, the card marks the device and lists the loaded model names with their VRAM. The newest worker note appears in muted text below the devices.

## Remote workspace and file limits

- Relative file paths and command working directories start at `remote_workdir`, which defaults to `~/compute-handoff-work`.
- Absolute and `~` paths use the Linux worker's filesystem and SSH account permissions.
- Directory listings return up to 500 entries.
- Text reads are limited to 1 MiB; text writes are limited to 2 MiB. Use `remote_exec` for larger files or binary-safe operations.
- Newly created files use mode `0600`; replacing an existing file preserves its permission bits.
- A command can access anything allowed to the Linux SSH account. `sudo` may require an interactive password and may not work through a non-interactive request.
- Files, Git credentials, environment variables, and installed packages belong to the Linux machine. Compute Relay does not copy Mac files, secrets, or environment variables automatically.

## Resource checks, priorities, and cancellation

Before `remote_project_setup`, `remote_worktree_create`, `remote_exec`, or a configured recipe runs, the worker checks:

- At least 1,536 MiB of available memory by default.
- At least 2 GiB of free disk space near the workspace by default.
- One-minute CPU load divided by logical CPU count is at most `1.0` by default.
- If unplugged, battery is at least 30% by default.

Edit `limits` in `~/.config/compute-handoff/config.json` to tune these thresholds. During a command, the worker rechecks available RAM and free disk about every two seconds and stops that command's process group if either reserve is crossed. It serializes Compute Relay jobs so simultaneous tool calls cannot all pass the same admission snapshot. Accepted commands use `nice +10` and Linux `ionice` idle class when available. Each command or recipe has a timeout of up to 24 hours; a recipe timeout covers its prepare and run steps together. The worker retains only the last 1 MiB per output stream in memory.

Timeouts, MCP cancellation, and SSH disconnect cleanup target only the command's process group; unrelated processes are never selected. Background children in that group are stopped when their command exits. Detached descendants that deliberately leave their process group cannot be managed this way. The RAM/disk watchdog is best-effort and checks every two seconds; it is not a hard memory cap, so a sudden allocation spike can still trigger Linux OOM handling. Compute Relay does not kill, pause, resume, or reprioritize unrelated applications.

Each remote command is a one-shot non-interactive process. It has no PTY, persistent shell, or pause/resume handle; start long work with a suitable timeout and let it finish or cancel it.

## CLI recipes

The original named-recipe CLI remains available for explicit, repeatable jobs:

```sh
compute-handoff status
compute-handoff project https://github.com/OWNER/PROJECT.git --branch main
compute-handoff run example
```

For direct terminal access, `exec` runs an arbitrary Bash login-shell command on Linux:

```sh
compute-handoff exec --cwd '~/compute-handoff-work/my-project' --timeout-seconds 7200 "make test"
```

Quote Linux `~` paths so the Mac shell does not expand them locally. Use `--stdin` to send up to 1 MiB of text to the remote command. Codex can use this CLI as a bridge before the MCP tools are loaded; its shell invocation still executes the command on Linux.

Recipes live under the `recipes` object in `~/.config/compute-handoff/config.json`. For example:

```json
{
  "description": "Build this project on Linux",
  "prepare_argv": ["uv", "sync", "--locked"],
  "argv": ["./ci/build-linux.sh"],
  "timeout_seconds": 7200
}
```

Add that object under a name such as `build`. `prepare_argv` runs before the recipe on every invocation, so use an idempotent preparation command. `compute-handoff run <recipe>` asks for confirmation by default; `--yes` skips the prompt for trusted unattended runs.

Project-aware recipe runs (`--project PATH`) remain available for clean, pushed Git checkouts. The worker verifies a reused recipe checkout's origin, branch, commit, and tracked/untracked cleanliness. The MCP workspace flow is intended for iterative work where the agent reads and changes files directly on Linux.

## Network and security

- Wi-Fi works when both devices can reach each other on the LAN. Guest networks may isolate devices; a trusted VPN can connect devices across networks.
- SSH uses the configured network. Setup changes UFW rules only when `worker --allow-from MAC_IP` is explicitly supplied; keep SSH restricted to trusted networks.
- The MCP bridge runs on the Mac and uses the configured SSH key. Git operations execute on Linux and use that machine's Git credentials.
- Remote commands run as the Linux SSH account. Treat `remote_exec` as remote shell access with the same privileges as that account.
- MCP cancellation, timeout, resource guard, and disconnect cleanup stop only the Compute Relay command process group. They do not sandbox the SSH account or constrain shell commands to the workspace.
- Codex's configured MCP approval behavior remains in effect; Compute Relay does not disable it.

## Scope

Compute Relay provides one Mac controller and one SSH-connected Linux workstation. It does not schedule a device cluster, pool RAM, move Codex inference, or support phones yet. Wi-Fi is ordinary network transport; it does not create shared memory.

Related open-source projects address adjacent problems:

- [Ray](https://github.com/ray-project/ray) provides a distributed runtime and AI/ML libraries for scaling Python workloads across machines.
- [EXO](https://github.com/exo-explore/exo) clusters devices for local model inference and can use specialized low-latency links on supported Macs.
- [llama.cpp RPC](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) distributes LLM inference across remote `ggml` devices; that project describes its RPC backend as proof of concept.

Compute Relay focuses on giving the Mac-hosted agent remote files and command execution on one Linux laptop.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Setup times out at `ssh-copy-id` | Run `compute-handoff doctor user@WORKER_IP` on the Mac and `./doctor.py worker` on Linux. Check the reported address and UFW rule; do not disable the firewall. |
| SSH host key is unknown or changed | Compare the Mac's fingerprint with the worker doctor's local fingerprint. Investigate a changed key before accepting it. |
| MCP tools do not appear | Restart Codex. Check `~/.codex/config.toml` for the `mcp_servers.compute_relay` entry and confirm its command points to `~/.local/bin/compute-handoff`. |
| `Connection refused` | On Mint, run `sudo systemctl status ssh`; confirm the Mac has the current LAN address and the Wi-Fi does not isolate clients. |
| `Permission denied` | Confirm the Linux username, SSH key, and Linux account's `~/.ssh/authorized_keys`. |
| `Resource gate declined the command` | Run `compute-handoff status` and wait for memory, load, or battery to recover. Do not lower the reserve just to force work through. |
| Clone fails | Check the repository URL and branch. Private-repository credentials must be configured on Linux. |
| `compute-handoff: command not found` | Add `~/.local/bin` to `PATH` or run `~/.local/bin/compute-handoff`. |

## Development

The controller, doctor, and MCP bridge use Python's standard library and have no third-party Python dependencies. Run local tests with `python3 -m unittest discover -s tests`. Setup help is available with `./setup.sh --help`.

## License

[MIT](LICENSE).
