# Compute Relay

**Hand a configured command from your Mac to a Linux laptop over SSH.** Keep Codex on the Mac; use the Linux machine's CPU, RAM, project checkout, environment, and installed tools for the selected command.

Compute Relay is a small, single-worker CLI for developers with a spare Linux laptop. It is designed for builds, batch jobs, indexing, and other commands that can run independently on that laptop.

> Compute Relay runs work on a second computer. It does not combine the two machines' RAM into one shared memory pool or move Codex model inference to the worker.

## What it does

- Connects from macOS to a Linux laptop using SSH. Wi-Fi works when both devices can reach each other on the LAN; a trusted VPN can connect devices on separate networks.
- Inspects the worker's available RAM, CPU load, free disk, battery, and largest processes before dispatch.
- Runs only named recipes from the Mac's local configuration. Recipes are argument arrays, with an interactive confirmation by default.
- Gives accepted jobs lower CPU priority (`nice +10`) and Linux I/O idle priority (`ionice`) when available.
- Can clone a clean, pushed Git project on the worker when a project-aware run finds no checkout there.
- Uses the worker's Bash login environment and installed CLI tools. The Mac's environment variables and credentials are not copied to it.
- Reports process sizes for context. It never kills, pauses, resumes, or reprioritizes unrelated applications.

## How it works

```mermaid
flowchart LR
    M[Codex agent and CLI<br/>Mac] -->|SSH request over Wi-Fi, LAN, or VPN| W[Mint laptop<br/>SSH server + one-shot worker]
    W -->|if project is missing:<br/>clone pushed branch with Dell Git access| G[Git origin]
    W -->|resource check, prepare command,<br/>configured recipe| P[Project tools on Linux]
    W -->|exit status and output over SSH| M
```

The Mac CLI sends a small request through SSH. The worker code runs for that request and exits when the job finishes; there is no always-on Compute Relay service on Linux. The Mint SSH service is enabled at boot so the Mac can connect after the laptop starts.

## Quick start

The public repository is [github.com/meharajM/compute-relay](https://github.com/meharajM/compute-relay). Run one setup command from the repository on each machine.

### 1. Set up the Linux worker

On Linux Mint or another Debian/Ubuntu-based distribution:

```sh
git clone https://github.com/meharajM/compute-relay.git
cd compute-relay
./setup.sh worker
```

The worker setup installs Python 3, Git, and OpenSSH server, enables the `ssh` service, creates `~/compute-handoff-work`, and prints the laptop's LAN address. Package installation uses `sudo`. The script does not change firewall rules.

### 2. Connect the Mac controller

On the Mac, use the Linux username and LAN address from the previous step:

```sh
git clone https://github.com/meharajM/compute-relay.git
cd compute-relay
./setup.sh mac your-linux-user@DELL-LAN-IP
```

The setup links `compute-handoff` into `~/.local/bin`, creates the local config, creates or reuses an SSH key, adds its **public** key to the Linux account, creates the remote workspace, and checks worker status. The initial connection may ask you to trust the host key and enter the Linux account password once. The private key remains on the Mac.

The Mac needs Python 3.10+, Git, and the OpenSSH client. The worker needs Python 3, Git, Bash, and OpenSSH server. No Codex installation is needed on Linux.

### 3. Check the worker and run the example

```sh
compute-handoff status
compute-handoff run example
```

`status` reports the worker's resources and largest processes. The example recipe runs `python3 --version` on Linux. If `~/.local/bin` is not on your shell's `PATH`, use `~/.local/bin/compute-handoff`.

## Run a project command

Add a recipe under the `recipes` object in `~/.config/compute-handoff/config.json`. Keep the connection settings written by setup and add a recipe like this:

```json
"recipes": {
  "build": {
    "description": "Build this project on Linux",
    "prepare_argv": ["uv", "sync", "--locked"],
    "argv": ["./ci/build-linux.sh"],
    "timeout_seconds": 7200
  }
}
```

From the Mac project directory, run:

```sh
compute-handoff run build --project .
```

The CLI checks that the local Git checkout is clean, then records its `origin`, branch, and commit. The worker clones that branch into `~/compute-handoff-work/<project>` if it is missing. It checks that the remote origin, branch, and commit match before running the recipe from the remote project directory.

The branch and commit must already be pushed. For private repositories, configure Git access on the Linux laptop itself. Compute Relay does not send uncommitted or untracked files, `.env` files, credentials, or local environment variables. If a checkout already exists but does not match, the worker stops without pulling, switching branches, or overwriting it.

`prepare_argv` is optional and runs before the recipe on **every invocation**. Use an idempotent command that prepares the Linux environment, such as `uv sync --locked`. Both `prepare_argv` and `argv` run with the Linux login environment and `PATH`; they do not inherit the Mac's shell variables.

## Resource checks and priorities

Before dispatch, the worker checks:

- Available memory is at least 1,536 MiB by default.
- One-minute CPU load divided by logical CPU count is at most `1.0` by default.
- If the laptop is unplugged, battery is at least 30% by default.

Edit `limits` in the config to tune these admission thresholds. The worker doesn't try to free RAM by stopping processes. Accepted commands run at `nice +10`, with `ionice` idle class when installed. Recipe timeouts default to one hour and may be configured up to 24 hours. The worker returns the last 1 MiB of each output stream.

## CLI reference

```text
compute-handoff init
compute-handoff status
compute-handoff run <recipe> [--project PATH] [--yes]
```

- `init` creates an example config and does not overwrite an existing one.
- `status` shows resource and process information for the configured worker.
- `run <recipe>` runs the configured recipe in `remote_workdir`.
- `--project PATH` requires a clean local Git checkout; it clones the project if needed and runs from the matching remote branch and commit.
- `--yes` skips the run confirmation. Use it only for a trusted recipe when unattended execution is intended.

Commands are configured as argv arrays and launched without shell interpolation. Treat each recipe as trusted code: it runs with the privileges of the Linux SSH account. Optional preparation commands should also be reviewed and safe to repeat.

## Network and security

- The SSH connection can use Wi-Fi, Ethernet, or a trusted VPN. Both devices need network reachability; some guest Wi-Fi networks isolate clients.
- Keep SSH private to your LAN or VPN. The setup script does not open firewall ports or expose a service to the public internet.
- SSH sends the worker request over the authenticated connection. Git clone runs on Linux and uses that machine's Git credential configuration.
- The Mac's private SSH key stays on the Mac. The setup only installs its public key in the Linux account's `authorized_keys`.
- Project-aware runs require a clean local worktree and an already-pushed branch. Local changes are not silently copied.

## Scope

Compute Relay is a single-worker synchronous command runner. It does not schedule multiple workers, transfer arbitrary project files, expose shared memory, or run Codex on the laptop. Phone workers are not implemented.

Related projects cover adjacent problems:

- [Ray](https://github.com/ray-project/ray) provides a distributed runtime and AI/ML libraries for scaling Python workloads across machines.
- [EXO](https://github.com/exo-explore/exo) clusters devices for local model inference and can use specialized low-latency links on supported Macs.
- [llama.cpp RPC](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) distributes LLM inference across remote `ggml` devices; its RPC backend is marked proof-of-concept by that project.

Compute Relay is narrower: it hands one explicitly configured command to one SSH-connected Linux laptop. It does not implement a general distributed scheduler or model-sharding runtime.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `Connection refused` | On Mint, run `sudo systemctl status ssh`; confirm the Mac has the current LAN address and the Wi-Fi doesn't isolate clients. |
| `Permission denied` | Confirm the Linux username and rerun `./setup.sh mac user@host` from the repo. Check the Mac's configured key and the Linux account's `~/.ssh/authorized_keys`. |
| Clone fails | Check the branch is pushed and the Linux account can access the Git origin. Private-repo credentials must be configured on Linux. |
| Resource gate declines a job | Run `compute-handoff status` and wait for RAM, load, or battery to recover. |
| `compute-handoff: command not found` | Add `~/.local/bin` to `PATH` or run `~/.local/bin/compute-handoff`. |

## Development

The controller uses Python's standard library and has no third-party Python dependencies. Setup command help is available with `./setup.sh --help`.

## License

[MIT](LICENSE).
