# Getting started with the v0.2.14 source preview

Use matching v0.2.14 candidate packages built from the [same source revision](host-worker-operating-model.md#source-build-and-machine-sync). This guide applies to the five-digit comparison flow in the preview. For public v0.2.6 installers and their SSH setup, use the [public release quick start](../README.md#public-release-v026).

## What you grant

A macOS Apple silicon or Linux amd64 Host can read aggregate status from a Linux amd64 Worker. Approving a Host grants only `worker.status` to the Host's dedicated Relay SSH key. Each request uses the pinned Worker identity and the fixed `compute-relay` account. The Host uses neither an owner-account key nor a password. Task execution, files, Git, model inventory and inference, browser and desktop control, process and GPU details, and A2A are unavailable.

## Install and pair

The local v0.2.14 macOS candidate was signed with Apple Development and failed Gatekeeper. A candidate that passes the release signing checks is still pending. [Installed acceptance record](../progress.md#0214-end-to-end-release-acceptance--2026-12-09)

1. On macOS, quit any running copy, open the candidate DMG and drag **Compute Relay** to **Applications**. On Linux, install the matching candidate DEB only on a disposable test system until the supported installer flow is verified. A prior Mint package-installer attempt removed the prior app and left its service running from missing executable paths. The verified DEB and recovery steps are recorded in the [acceptance log](../progress.md#0214-end-to-end-release-acceptance--2026-12-09). Relaunch any running desktop app after an upgrade.
2. On the Linux computer, select **Worker**, then **Start Worker**. Approve any graphical system setup prompt and wait for Worker readiness.
3. On the other computer, select **Host**, then **Start Host**. With both computers on the same LAN, choose **Pair Worker** beside the Linux computer you intend to use.
4. Under **Pair with a Host** on the Worker, choose **Review Host request from …**. Compare the five-digit codes shown on both screens. If they match, confirm on the Worker and select **Approve Host**. If the codes differ or the request expires, start a new request from the Host.
5. On the Host, confirm the codes matched and you approved the request, then choose **Verify Worker status**. The status card shows the Worker's platform, CPU count and load, memory, root filesystem free space, and sample time. The app saves the active pairing after status verification succeeds.

To withdraw access, open **Approved Hosts** on the Worker and select **Revoke** beside the credential. Stopping the Worker service leaves approved Hosts able to read aggregate status through OpenSSH.

## Connect an agent

The desktop app's **AI Agent Integrations** card installs the shared Compute Handoff skill and configures the MCP server for Codex, Claude, VS Code Copilot, OpenCode, or Antigravity. It preserves existing client settings and checks the local MCP bridge. Restart the selected client to load the changes. The app writes to each client's global configuration locations on both macOS and Linux:

- Codex: `~/.codex/skills/compute-handoff` and `~/.codex/config.toml`
- Claude Code: `~/.claude/skills/compute-handoff` and `~/.claude.json`
- VS Code Copilot: `$COPILOT_HOME/skills/compute-handoff` and `$COPILOT_HOME/mcp-config.json` (`~/.copilot` when `COPILOT_HOME` is unset)
- OpenCode: `~/.config/opencode/skills/compute-handoff` and `~/.config/opencode/opencode.json`
- Antigravity: `~/.gemini/config/skills/compute-handoff` and `~/.gemini/config/mcp_config.json`

Native subagent dispatch depends on the client's support and configuration.

Keep Compute Relay running in **Host** mode when using the `remote_status` MCP tool. Successful local bridge verification and a successful Worker status request are separate checks. Codex's configured MCP approvals apply.

## CLI and troubleshooting

The Host CLI needs Python 3.10+ and the OpenSSH client. From this checkout, run `./setup.sh mac` to link `compute-handoff` into `~/.local/bin`, install or update the Compute Handoff skill, and refresh the Codex MCP entry. Restart Codex after setup. Keep the checkout at the same path while using that CLI link. The MCP command runs Python with `-B` and the absolute path to `compute_handoff.py` in this checkout. The desktop app and Linux Worker are separate packages.

Use `compute-handoff status` to read status. Use `compute-handoff doctor` to check the saved pairing. If the command is outside your PATH, run `~/.local/bin/compute-handoff`. `./doctor.py worker` reports SSH service and listener status, network addresses, the local host fingerprint, and UFW status without changing keys or firewall rules.

| Symptom | Check |
| --- | --- |
| No Worker appears | Start the Linux Worker and keep both computers on a LAN that allows device discovery. Guest Wi-Fi can isolate devices. |
| Pairing request expired or codes differ | Resend from the Host and compare the fresh codes on both computers. |
| Worker status fails | Check the saved pairing, Worker SSH service, approved Host credential, and whether the installed Worker package includes the fixed dispatcher. |
| MCP status tool does not appear | Keep the Host app running and restart the configured client. For Codex, check that `mcp_servers.compute_relay` in `~/.codex/config.toml` points to the intended bridge. |
| `capability_unavailable` | The v0.2.14 preview grants aggregate Worker status only. |

Optional terminal setup on Linux uses `./setup.sh worker` to install prerequisites and enable SSH. It changes UFW only when the Worker owner explicitly supplies `--allow-from HOST_IP`. The preview uses Relay-managed pairing. Retire any legacy browser MCP registration or owner-account target when migrating to the status-only workflow.

## Preview updates

Version 0.2.13 introduced in-app update checks. The preview checks at launch and every six hours while its window is open. If offered an **Update**, Linux requires administrator authorization and restarts an active Worker service. Status may be briefly unavailable. Pairing and settings are carried over by the updater.

For release preparation, use the expected macOS ZIP and Linux DEB asset names on the matching stable `vX.Y.Z` release. The updater requires GitHub's asset digest. Keep the macOS signing identity compatible with the installed app. See the [release plan](../plans/release-and-local-inference.md#release-a--a-reliable-first-installation) for installed acceptance.
