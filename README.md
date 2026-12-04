# Compute Relay

![Cartoon showing a developer connecting a Host computer to a Worker computer](docs/images/compute-relay-overview.png)

**Compute Relay currently exposes aggregate Worker status over a paired Relay-only SSH identity.** This source-stage transport cutover is not yet installed or verified against a live Worker. It supports macOS and Linux Hosts with Linux Workers only; Mac and Termux Worker roles are unavailable. Task execution, project/files, Git, models, browser/desktop, process/GPU, and A2A task operations are disabled until their scoped Worker brokers are integrated.

The Host app prepares a Relay-only ed25519 key and pins the Worker SSH fingerprint. The Host can share its public key through a two-minute, one-use LAN/VPN transfer; the Worker fetches it with an eight-digit code. Compare the Host key fingerprint on both screens before explicit Worker-local approval, then verify the status-only transport from the Host. The transfer sends only a public key over HTTP; fingerprint comparison is required before approval. Active pairing is saved only after the fixed `compute-relay@host` forced command returns a correlated protocol-v1 status response. No owner-account SSH key or password is used.

## How it works

```mermaid
flowchart LR
    A[Host desktop app] --> B[Host MCP / CLI]
    B -->|bounded worker.status JSONL| C[SSH stdio with Relay-only identity]
    C --> D[Worker forced-command dispatcher]
    D --> E[Aggregate status response]
    E --> B
```

The current status response contains Worker platform, CPU count/load, memory totals/free memory, root filesystem free space, and sample time. It does not include battery, process command lines, owner paths, or task results. Unsupported MCP calls return `capability_unavailable` locally without starting SSH. The packaged Worker service does not start an A2A listener; the Host browser, Git branch-fetch, task, process, GPU, model, local-agent, and A2A routes are disabled.

For pairing, compare the displayed Worker SSH fingerprint and prepare the Relay key. On Host, select **Share key for 2 minutes**. On Worker, enter the Host LAN/VPN IPv4 address, share port, and eight-digit code, fetch the key, compare its fingerprint with the Host screen, and approve it locally. Then select **Verify after Worker approval** in Host mode. Manual public-key paste remains available. If authentication fails, the pending pairing remains available for retry and active Worker settings remain unchanged.

`./setup.sh mac` installs the local CLI integration, refreshes the Codex MCP command/args, and installs or updates the Compute Handoff skill. The MCP entry runs Python with `-B` and an absolute path to this checkout's `compute_handoff.py`. Target-based `./setup.sh mac USER@HOST` and Termux pairing are disabled. `doctor.py mac` validates a previously saved Relay pairing through the status transport; it does not perform arbitrary SSH logins.

## Quick start

### Desktop app installation

Download the desktop installer for your machine from the [latest Compute Relay release](https://github.com/meharajM/compute-relay/releases/latest). These packages are separate from the command-line setup below.

#### macOS (Apple silicon)

Download the current Apple silicon `.dmg` from the latest release, open it, and drag **Compute Relay** into **Applications**. Quit an older copy before replacing it, then open **Applications → Compute Relay**. In this staged cutover, macOS supports Host mode only.

#### Linux (Debian/Ubuntu, amd64)

Download the current amd64 `.deb` from the latest release, then install it from the download directory:

```sh
sudo apt install ./compute-relay-desktop_VERSION_amd64.deb
```

Replace `VERSION` with the version in the downloaded filename.

Open **Compute Relay** from the applications menu. The package installs its required system dependencies and supports Host mode or Linux Worker mode. To upgrade, install the newer `.deb` the same way.

If Worker was active during an upgrade, restart it from the app after any running tasks finish. The systemd service can keep its old process until restarted, even though the installed files have been updated.

This checkout contains the status-only transport cutover. Mac Host `0.2.11` is built, signed, installed, and visibly launched; the Linux `0.2.11` package and live Worker pairing are still pending. The physical Worker remains `0.2.10`. Do not use target-based `./setup.sh mac USER@HOST` or Termux pairing. `./setup.sh mac` installs or refreshes the local CLI integration, Codex MCP command/args, and skill. `doctor.py mac` checks a saved Relay-managed pairing and does not log in to arbitrary SSH targets.

The current Host key-transfer UI has not been installed on the physical Worker. If run, `./setup.sh worker` may install Python 3 and the OpenSSH server and enable the SSH service; it changes UFW only when explicitly given `--allow-from`. Worker-local credential approval invokes the root helper to enforce the dedicated account's sshd policy, then create or validate the `compute-relay` account and credential registry. The short-code transfer and a live status roundtrip still need Worker `0.2.11`.

The desktop app's **AI Agent Integrations** card installs the shared Compute Handoff skill and configures the MCP server for Codex, Claude, VS Code Copilot, OpenCode, or Antigravity. It preserves existing client settings and verifies the MCP server; restart the selected client to load the changes. The app writes to each client's global configuration locations on both macOS and Linux:

- Codex: `~/.codex/skills/compute-handoff` and `~/.codex/config.toml`
- Claude Code: `~/.claude/skills/compute-handoff` and `~/.claude.json`
- VS Code Copilot: `$COPILOT_HOME/skills/compute-handoff` and `$COPILOT_HOME/mcp-config.json` (`~/.copilot` when `COPILOT_HOME` is unset)
- OpenCode: `~/.config/opencode/skills/compute-handoff` and `~/.config/opencode/opencode.json`
- Antigravity: `~/.gemini/config/skills/compute-handoff` and `~/.gemini/config/mcp_config.json`

Native subagent dispatch depends on the client's support and configuration.

Restart Codex after CLI setup. The [Codex desktop app, CLI, and IDE extension share this MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=app). If `~/.local/bin` is not on your shell's `PATH`, use `~/.local/bin/compute-handoff` for the CLI.

The Host's browser MCP route is disabled. Do not install or register the legacy browser SSH bridge for this status-only cutover.

The Host MCP bridge requires the Compute Relay app to be running in **Host** mode. Stopping the Host app makes MCP status calls unavailable; it does not revoke approved Worker credentials. Stopping the Linux Worker service leaves approved credentials able to read aggregate status until each credential is explicitly revoked in the Worker app.

Keep the Mac clone at the same path because `~/.local/bin/compute-handoff` links to it. To update the local CLI bridge and skill, pull the latest repo and rerun `./setup.sh mac`, then restart Codex. The desktop app and installed Linux Worker package remain separate release artifacts.

The Host CLI needs Python 3.10+ and the OpenSSH client. Status requests use the fixed `compute-relay` account and do not use the owner's shell, Git credentials, or workspace paths.

### Check or troubleshoot setup

Run the doctor from the repository on Linux:

```sh
./doctor.py worker
```

It reports SSH service and listener status, network addresses, a local host fingerprint, and UFW status when available. It does not change keys or firewall rules. If UFW status requires a password, run `sudo ufw status` separately.

On the Host, check a previously verified pairing:

```sh
compute-handoff doctor
```

The Host doctor uses only the saved Relay-managed identity and pinned known_hosts file to read `worker.status`. It does not accept arbitrary targets or inspect process command lines.

### Host / Worker status flow

Use the desktop app on macOS or Linux as Host and the packaged Linux app as Worker. Start the Worker from its app, confirm the Worker SSH fingerprint shown on its screen, then prepare a Relay-only Host key. Share it with the one-time code, fetch it on the Worker, compare the Host key fingerprint on both screens, approve it there, and verify from the Host app.

After verification, the Host status card displays aggregate platform, CPU/load, memory, root filesystem free space, and sample time. The dashboard explicitly marks task capabilities as unavailable. Worker credential enrollment/revocation is shown only in Linux Worker mode. Mac and Termux Worker roles are unavailable until their credential and sandbox brokers are implemented.

Stopping the Linux Worker stops its background service but does not revoke approved Relay credentials. Approved Hosts can continue reading aggregate `worker.status` until each credential is explicitly revoked in the Worker app's **Approved Hosts** list.

The Host routes for task submission, remote files/commands, model inventory, browser/desktop, process/GPU reads, Git branch fetch, and A2A tasks return `capability_unavailable`. The packaged Worker service starts no local A2A HTTP endpoint. `compute-handoff status` and `remote_status` are the only Worker operations currently enabled.

## Network and security

- Wi-Fi works when both devices can reach each other on the LAN. Guest networks may isolate devices; a trusted VPN can connect devices across networks.
- SSH uses the configured network. Setup changes UFW rules only when `worker --allow-from MAC_IP` is explicitly supplied; keep SSH restricted to trusted networks.
- The MCP bridge uses the paired Relay-only identity and pinned Worker host key. The current transport sends only aggregate `worker.status` over SSH stdio; it supplies no remote command.
- Task execution, files, Git, browser/desktop, models, processes/GPU, and A2A tasks are unavailable until their scoped Worker brokers are integrated.
- The legacy owner-account pairing and remote shell routes are disabled. The Host status-only change is installed in Mac `0.2.11`; Worker `0.2.11` and live verification remain pending.
- Codex's configured MCP approval behavior remains in effect; Compute Relay does not disable it.

## Scope

This staged release verifies one Host-to-Worker identity and reads aggregate Worker status. Task delegation and phone/Termux pairing are unavailable. Wi-Fi is ordinary network transport; it does not create shared memory.

Related open-source projects address adjacent problems:

- [Ray](https://github.com/ray-project/ray) provides a distributed runtime and AI/ML libraries for scaling Python workloads across machines.
- [EXO](https://github.com/exo-explore/exo) clusters devices for local model inference and can use specialized low-latency links on supported Macs.
- [llama.cpp RPC](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) distributes LLM inference across remote `ggml` devices; that project describes its RPC backend as proof of concept.

Compute Relay currently lets a macOS or Linux Host read aggregate status from an approved Linux Worker.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Host pairing fails | Compare the Worker SSH fingerprint with the Worker screen. Share the Host key with the two-minute code, fetch it on the Worker, compare the Host key fingerprint on both screens, approve it, then verify from the Host app. Manual paste is also available. Do not use an owner SSH username/password. |
| Worker status cannot be read | Check the saved Relay pairing, Worker SSH service, Worker-local credential approval, and whether the installed Worker package includes the fixed forced-command dispatcher. |
| MCP tools do not appear | Restart Codex. Check `~/.codex/config.toml`: `mcp_servers.compute_relay.command` should be the Python executable, and `args` should include `-B`, the absolute path to this checkout's `compute_handoff.py`, `--config`, the config path, and `mcp`. |
| `Connection refused` | On Mint, run `sudo systemctl status ssh`; confirm the Mac has the current LAN address and the Wi-Fi does not isolate clients. |
| `capability_unavailable` | Only aggregate worker.status is enabled. Task execution and other capabilities are intentionally disabled. |
| `compute-handoff: command not found` | Add `~/.local/bin` to `PATH` or run `~/.local/bin/compute-handoff`. |

## Development

The controller, doctor, and MCP bridge use Python's standard library and have no third-party Python dependencies. Run local tests with `python3 -m unittest discover -s tests`. Setup help is available with `./setup.sh --help`.

## License

[MIT](LICENSE).
