# Compute Relay

Compute Relay is a small Mac-side CLI for handing configured commands to a Linux laptop over SSH. Codex stays on the Mac; the Dell runs the selected command with its own CPU, RAM, exported environment, PATH, Git, and project tools. The project name follows the relay/worker naming used by other open-source compute and agent tools while describing this narrower SSH-based handoff.

Each machine keeps its own memory. This runs a command remotely; it does not make the Dell's RAM addressable by Mac applications. No Codex process, model server, or persistent Compute Relay daemon is installed on the Dell. SSH is enabled at boot so the Mac can reach it.

## One-time setup

The repository is public. Run one setup command from the repo on each computer.

### On the Dell (Mint)

```sh
git clone https://github.com/meharajM/compute-relay.git && cd compute-relay && ./setup.sh worker
```

The worker setup uses `sudo` to install Python 3, Git, and OpenSSH server, enables SSH at boot, and creates `~/compute-handoff-work`. It prints the Dell's LAN address. It does not enable or change firewall rules.

### On the Mac

```sh
git clone https://github.com/meharajM/compute-relay.git && cd compute-relay && ./setup.sh mac your-linux-user@DELL-LAN-IP
```

Replace the username and address with the Mint account and LAN address printed on the Dell. The setup installs a `compute-handoff` symlink under `~/.local/bin`, installs the Codex skill if one is not already present, creates or reuses an SSH key, adds its public key to the Dell account, writes `~/.config/compute-handoff/config.json`, creates the remote workspace, and checks worker status. SSH may ask to trust the Dell's host key and for the Linux account password once. If the Mac already has a matching key-based connection, it reuses it.

The SSH link works over Wi-Fi when both devices can reach each other on the LAN. Guest Wi-Fi may block device-to-device traffic. For another network, connect both machines through a trusted VPN or mesh network. Do not expose SSH to the public internet.

The default config keeps recipes explicit. Start with:

```sh
compute-handoff status
compute-handoff run example
```

`status` reports remote RAM, CPU load, disk, battery, and largest processes. `example` checks Python on the Dell. The CLI asks before running a recipe unless `--yes` is passed.

## Hand off a project

Add a named recipe in `~/.config/compute-handoff/config.json`:

```json
"unity-build": {
  "description": "Build this project on the Dell",
  "prepare_argv": ["uv", "sync", "--locked"],
  "argv": ["./ci/build-linux.sh"],
  "timeout_seconds": 7200
}
```

From the Mac project directory, run:

```sh
compute-handoff run unity-build --project .
```

For project-aware runs, the Mac checks the Git checkout is clean and records its origin, branch, and commit. The Dell clones that branch into `~/compute-handoff-work/<project>` if the directory is missing. It verifies the origin, branch, and commit before running. A matching existing checkout is reused; a mismatch stops safely without pulling, switching branches, or overwriting it. The branch and commit must be pushed before the run, and Git authentication for private repositories must be configured on the Dell.

The project command and optional `prepare_argv` run on the Dell through a Bash login shell. This loads the Dell user's exported environment and `PATH`, so installed tools such as `uv`, `python3`, `make`, or a project build CLI are found there. `prepare_argv` runs on every invocation; make it idempotent. The Mac's environment variables, credentials, `.env` files, uncommitted changes, and untracked files are not copied.

Before each job, the worker checks available RAM, CPU load per core, and battery reserve. Defaults keep 1.5 GiB RAM available, require load below one per logical CPU, and avoid running below 30% battery while unplugged. Accepted jobs get CPU niceness `+10` and Linux `ionice` idle priority when available. Process listings are observational; unrelated processes are never stopped. Job timeouts apply to the job started by the CLI.

## CLI

```text
compute-handoff status
compute-handoff run <recipe> [--project PATH] [--yes]
```

Without `--project`, the recipe runs in the configured remote workspace. With it, the recipe runs from the matching remote Git checkout. Recipes are explicit argv arrays in the Mac config; they are executed on the Dell without shell interpolation. Treat configured recipes as trusted code running as the remote Linux user.

## Development

No third-party Python packages are required. The Mac controller uses Python 3.10+, Git, and OpenSSH. The Dell needs Python 3, Git, Bash, and OpenSSH server. `./setup.sh --help` lists the two setup modes.

## License

MIT; see [LICENSE](LICENSE).
