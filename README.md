# Compute Relay

**Keep Codex on your Mac. Let it work on a Linux laptop over SSH.** Compute Relay gives Codex remote file and command tools for a connected Linux machine, so project inspection, edits, builds, and other command-line work can use that machine's CPU, RAM, storage, environment, and installed software.

The Mac remains the agent host. The Linux laptop is its remote workstation. Compute Relay does not pool memory or move Codex model inference onto the worker.

## How it works

```mermaid
flowchart LR
    A[Codex model and conversation<br/>Mac] -->|remote MCP tool call| B[Compute Relay MCP bridge<br/>Mac]
    B -->|SSH over Wi-Fi, Ethernet, or VPN| C[Linux Mint laptop<br/>one-shot worker]
    C --> D[Remote files, Git, shell commands,<br/>build and project tools]
    D -->|result, output, or file contents| C
    C -->|SSH response| B
    B --> A
```

Codex connects to a local stdio MCP server. The bridge sends each request to the Linux worker over SSH and returns its result. There is no persistent Compute Relay daemon on Linux; the regular SSH service starts at boot, and the worker process exits after each request.

## What Codex can do on Linux

Setup registers these MCP tools in Codex's shared configuration on the Mac:

| Tool | Operation |
| --- | --- |
| `remote_status` | Inspect memory, CPU load, free disk, battery, and largest processes. |
| `remote_list_directory` | List a Linux directory. |
| `remote_read_file` | Read a UTF-8 text file from Linux. |
| `remote_write_file` | Create or replace a UTF-8 text file on Linux. |
| `remote_exec` | Run a Bash login-shell command on Linux as the configured SSH user. |

`remote_exec` can run normal Linux development tools, such as Git, compilers, test runners, data-processing tools, and software installed for local inference. It is not limited to small helper scripts. Codex can use the remote file tools to inspect and edit code between command runs; project files remain on Linux across turns.

The server instructions direct Codex to use these tools for project files and commands. Restart Codex after setup so it loads the MCP server. In a new task, ask Codex to use the connected Linux workstation and identify or clone the project there.

## Quick start

The public repository is [github.com/meharajM/compute-relay](https://github.com/meharajM/compute-relay). Run one setup command from the repository on each machine.

### 1. Set up the Linux worker

On Linux Mint or another Debian/Ubuntu-based distribution:

```sh
git clone https://github.com/meharajM/compute-relay.git
cd compute-relay
./setup.sh worker
```

The worker setup installs Python 3, Git, and OpenSSH server, enables the `ssh` service, creates `~/compute-handoff-work`, and prints the laptop's LAN address. Package installation uses `sudo`. The script does not change firewall rules. No Codex installation is needed on Linux.

### 2. Connect Codex on the Mac

On the Mac, clone the repository and use the Linux username and LAN address from the previous step:

```sh
git clone https://github.com/meharajM/compute-relay.git
cd compute-relay
./setup.sh mac your-linux-user@DELL-LAN-IP
```

The setup links `compute-handoff` into `~/.local/bin`, installs or updates the Codex skill, creates or reuses an SSH key, adds its **public** key to the Linux account, creates the remote workspace, writes the worker config, and registers the MCP server in `~/.codex/config.toml`. The initial SSH connection may ask you to trust the host key and enter the Linux account password once. The private key remains on the Mac.

Restart Codex after setup. The [Codex desktop app, CLI, and IDE extension share this MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=app). If `~/.local/bin` is not on your shell's `PATH`, use `~/.local/bin/compute-handoff` for the CLI.

Keep the Mac clone at the same path because `~/.local/bin/compute-handoff` links to it. To upgrade an existing install, pull the latest repo and rerun `./setup.sh mac your-linux-user@DELL-LAN-IP`, then restart Codex. The Linux machine runs the worker code sent through SSH, so it has no Compute Relay daemon to update.

The Mac needs Python 3.10+, Git, and the OpenSSH client. The worker needs Python 3, Git, Bash, and OpenSSH server. The tools use the worker's Bash login environment and `PATH`.

### 3. Start remote work

In a new Codex task, ask it to work on the Linux laptop, for example:

> Clone `https://github.com/OWNER/PROJECT.git` on the connected Linux laptop and implement the requested change there. Keep all project file operations and commands on Linux.

Codex can clone the repository into the configured remote workspace with `remote_exec`, then inspect, edit, build, and run commands using the remote tools. For a private repository, configure Git credentials on Linux. The Mac's checkout is not synchronized automatically.

## Remote workspace and file limits

- Relative file paths and command working directories start at `remote_workdir`, which defaults to `~/compute-handoff-work`.
- Absolute and `~` paths use the Linux worker's filesystem and SSH account permissions.
- Directory listings return up to 500 entries.
- Text reads are limited to 1 MiB; text writes are limited to 2 MiB. Use `remote_exec` for larger files or binary-safe operations.
- Newly created files use mode `0600`; replacing an existing file preserves its permission bits.
- A command can access anything allowed to the Linux SSH account. `sudo` may require an interactive password and may not work through a non-interactive request.
- Files, Git credentials, environment variables, and installed packages belong to the Linux machine. Compute Relay does not copy Mac files, secrets, or environment variables automatically.

## Resource checks and priorities

Before `remote_exec` or a configured recipe runs, the worker checks:

- At least 1,536 MiB of available memory by default.
- One-minute CPU load divided by logical CPU count is at most `1.0` by default.
- If unplugged, battery is at least 30% by default.

Edit `limits` in `~/.config/compute-handoff/config.json` to tune these thresholds. Accepted commands run at `nice +10`, with Linux `ionice` idle class when installed. Commands have a timeout of up to 24 hours, and the worker returns the last 1 MiB of each output stream. Resource checks are an admission snapshot; they do not cap a process's peak memory use.

Compute Relay reports unrelated process sizes for context. It never kills, pauses, resumes, or reprioritizes other applications.

## CLI recipes

The original named-recipe CLI remains available for explicit, repeatable jobs:

```sh
compute-handoff status
compute-handoff run example
```

For direct terminal access, `exec` runs an arbitrary Bash login-shell command on Linux:

```sh
compute-handoff exec --cwd ~/compute-handoff-work/my-project --timeout-seconds 7200 "make test"
```

Use `--stdin` to send up to 1 MiB of text to the remote command. Codex can use this CLI as a bridge before the MCP tools are loaded; its shell invocation still executes the command on Linux.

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

Project-aware recipe runs (`--project PATH`) remain available for clean, pushed Git checkouts. The MCP workspace flow is intended for iterative work where the agent reads and changes files directly on Linux.

## Network and security

- Wi-Fi works when both devices can reach each other on the LAN. Guest networks may isolate devices; a trusted VPN can connect devices across networks.
- SSH stays private to the LAN or VPN. Setup does not open firewall ports or expose a public service.
- The MCP bridge runs on the Mac and uses the configured SSH key. Git operations execute on Linux and use that machine's Git credentials.
- Remote commands run as the Linux SSH account. Treat `remote_exec` as remote shell access with the same privileges as that account.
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
| MCP tools do not appear | Restart Codex. Check `~/.codex/config.toml` for the `mcp_servers.compute_relay` entry and confirm its command points to `~/.local/bin/compute-handoff`. |
| `Connection refused` | On Mint, run `sudo systemctl status ssh`; confirm the Mac has the current LAN address and the Wi-Fi does not isolate clients. |
| `Permission denied` | Confirm the Linux username, SSH key, and Linux account's `~/.ssh/authorized_keys`. |
| `Resource gate declined the command` | Run `compute-handoff status` and wait for memory, load, or battery to recover. Do not lower the reserve just to force work through. |
| Clone fails | Check the repository URL and branch. Private-repository credentials must be configured on Linux. |
| `compute-handoff: command not found` | Add `~/.local/bin` to `PATH` or run `~/.local/bin/compute-handoff`. |

## Development

The controller and MCP bridge use Python's standard library and have no third-party Python dependencies. Setup help is available with `./setup.sh --help`.

## License

[MIT](LICENSE).
