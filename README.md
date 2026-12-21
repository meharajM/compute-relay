# Compute Relay

Use a spare Linux computer for builds and tests while you work in **Codex on your Mac**. Compute Relay is an open-source desktop app and local [Model Context Protocol (MCP) server](#connect-a-coding-agent) that connects your coding agent to a Linux Worker over SSH.

**[Visit the Compute Relay website](https://meharajm.github.io/compute-relay/)** for the [step-by-step setup guide and a prompt to paste into Codex](https://meharajm.github.io/compute-relay/#setup).

## Install v0.2.17

[Download the macOS and Linux installers](https://github.com/meharajM/compute-relay/releases/tag/v0.2.17). Use matching versions on both computers.

- Apple silicon Mac: open the DMG and drag Compute Relay to Applications. The build is not notarized, so macOS may require approval in Privacy & Security.
- Debian, Ubuntu or Linux Mint on amd64: open the DEB with your software installer. If its Install button does nothing, open a terminal in the download directory and run

  ```bash
  sudo apt install ./compute-relay-desktop_0.2.17_amd64.deb
  ```

Open Compute Relay on Linux, select **Worker**, start it and approve the system authorization prompt. On the Mac select **Host**, start it, and pair using the matching five-digit codes. In the linked 0.2.17 Worker app, open **Pair with a Host** below Local models within two minutes. If it expires, start Pair Worker again on the Host and review the fresh request. The newer source moves that inbox above Worker readiness. Local AI still requires an existing Magnitude installation and model. Full automatic AI provisioning and physical two-machine acceptance remain pending.

The source checkout is now at version `0.2.20` and includes changes newer than the linked `0.2.17` installers. The pairing inbox/countdown update described by this checkout is not in the linked public installers. Any 0.2.20 build made for qualification is a candidate until it passes the exact-byte acceptance and release checks; it is not a public release.

The older instructions below describe the v0.2.6 public release and its broader SSH access. Use the v0.2.17 pairing flow for the restricted Worker.

[Download v0.2.6](https://github.com/meharajM/compute-relay/releases/tag/v0.2.6) · [AI handoff overview](https://meharajm.github.io/compute-relay/#ai-handoff) · [Pair two computers](#public-release-v026) · [Set up Codex](#set-up-codex-on-a-mac) · [Agent guide](site/llms.txt) · [Compare tools](#related-projects)

## Watch the videos

[Watch the GitHub and app walkthrough](https://meharajm.github.io/compute-relay/#video) to see the public release repository, Host and Worker screens, fingerprint pairing and Codex setup. The site also has an [illustrated local AI handoff overview](https://meharajm.github.io/compute-relay/#ai-handoff), with links to the [source branch](https://github.com/meharajM/compute-relay/tree/codex/worker-isolation-design) and [implementation plan](plans/single-install-setup.md#current-text-handoff-contract). The AI video is an animation; the source handoff has not passed two-computer hardware acceptance and is not in the public installers.

## Why use Compute Relay?

- **Keep your Mac responsive.** Run compilers and test suites on a spare Linux machine using its CPU, memory and disk.
- **Test in the target environment.** Use the Linux machine’s installed packages and toolchain without recreating them on macOS. Only the Mac needs a Codex login.
- **Review changes separately.** Give a task its own Git worktree and inspect its diff before bringing changes back. A worktree separates files but does not restrict the SSH account’s permissions.

## Which version do I need?

| Goal | Version | What the Host can access |
| --- | --- | --- |
| Run tests, edit files or build a project on Linux | [Public release v0.2.6](#public-release-v026) | The selected Linux user's SSH permissions, including command execution |
| Check CPU load, memory and free disk space with a dedicated key | [Source preview v0.2.14](#source-preview-v0214) | Aggregate Worker status only, after approval on the Worker |

Use matching versions on both machines. **The public installer grants broader access than the preview.** Pair only computers and accounts you trust.

![A developer on a Host laptop connected to a Linux Worker over SSH](docs/images/compute-relay-overview.png)

## Public release v0.2.6

[Download v0.2.6](https://github.com/meharajM/compute-relay/releases/tag/v0.2.6) · [Full v0.2.6 guide](https://github.com/meharajM/compute-relay/blob/v0.2.6/README.md#quick-start)

**Before pairing:** v0.2.6 grants the Host access through the selected Worker user account. That account's SSH permissions determine what the Host can access. The Linux integration can read and edit files and run commands with that account's privileges.

1. On Apple silicon macOS, open the v0.2.6 DMG and drag **Compute Relay** to **Applications**. On Debian or Ubuntu amd64, open `compute-relay-desktop_0.2.6_amd64.deb` in the package installer, or install it from your download directory with `sudo apt install ./compute-relay-desktop_0.2.6_amd64.deb`.
2. On the Linux computer, open Compute Relay, select **Worker**, choose **Start Worker**, and approve any system setup prompt. Note the SSH fingerprint shown there.
3. On the Host, open Compute Relay, select **Host**, and choose **Start Host**. Choose **Pair Worker** on the discovered Worker card. Compare the fingerprint in the Host form with the Worker screen before confirming. Supply the Worker account password if requested for initial authorization, then select **Pair Worker** in the form. For an already authorized SSH connection, choose **Use existing SSH access**.
4. Confirm the **Host & Worker Status** card shows the connected Worker and its resources. For agent access, [check the Codex connection](#set-up-codex-on-a-mac).

To withdraw a pairing, remove the corresponding Relay-labeled public key from the Worker account's SSH authorized keys and preserve unrelated entries. If you used existing SSH access, that connection uses the account's existing SSH authorization.

## Set up Codex on a Mac

For **v0.2.6**, paste this into a coding agent with terminal access. The [agent guide](site/llms.txt) includes checks for existing installations. Reading the guide alone does not install anything.

> Read https://meharajm.github.io/compute-relay/llms.txt and check for Compute Relay on this Mac. If already paired, check Worker status and report whether remote execution is available. If missing, prepare the v0.2.6 Mac CLI and skill for Linux tests. Ask me for the Worker address and pause for SSH approval. Never replace an existing setup. After pairing, verify the connection and wait for my test command.

### 1. Check for an existing installation

Look for `compute_relay` in your client’s MCP servers. If connected, call `remote_status` with `{}`. If the Worker responds, check for `remote_exec` before requesting a build. If only status is available, keep that installation intact.

```sh
command -v compute-handoff || ls -l "$HOME/.local/bin/compute-handoff"
```

If the CLI exists but the Worker is offline, diagnose the connection in step 4. Do not reinstall to fix a network error.

### 2. Install the CLI and skill on a fresh Mac

You need Git, Python 3.10+ and OpenSSH. Use the release tag below even if an older guide suggests cloning the default branch. Keep this directory in place because the CLI links to it.

```sh
git clone --depth 1 --branch v0.2.6 https://github.com/meharajM/compute-relay.git "$HOME/compute-relay-v0.2.6" &&
cd "$HOME/compute-relay-v0.2.6" &&
test "$(git rev-parse HEAD)" = 2c1741c8faac1651a2efdcb8c45a85a8607e3515 &&
./setup.sh mac
```

This installs the CLI and Compute Handoff skill. MCP registration happens when you supply the Worker address in step 3.

### 3. Authorize the Linux Worker

Start the [Linux Worker](#public-release-v026) on your LAN or VPN. It needs SSH, Python 3, Git and Bash. Replace `dev@linux-box` with your Linux username and hostname or IP address.

```sh
cd "$HOME/compute-relay-v0.2.6" && ./setup.sh mac dev@linux-box
```

Compare the SSH fingerprint with the one displayed on Linux. Stop on a mismatch. Enter any password directly in the terminal. Setup can create or reuse an SSH key, authorize its public key for the Linux account, save the target and add the Codex MCP entry. **Restart Codex** to load it.

### 4. Verify before running a task

```sh
"$HOME/.local/bin/compute-handoff" doctor &&
"$HOME/.local/bin/compute-handoff" status
```

Look for the intended Worker’s resource report. In Codex, ask “Use Compute Relay to report free disk space on my Linux Worker.” A successful `remote_status` confirms connectivity. It does not prove permission to run commands.

### Try a Linux test run

Try this with a trusted Python project already cloned on the Worker.

> Use Compute Relay to run `python3 -m unittest discover` in a separate Linux worktree at the project's HEAD. Report the commit, worktree path and failing tests. If the Worker is unavailable, stop and tell me.

The worktree starts from committed files. Uncommitted Mac edits stay on the Mac. Codex keeps using its configured model provider. The release also has a separate [Worker-local Ollama agent](https://github.com/meharajM/compute-relay/blob/v0.2.6/README.md#worker-local-model-agent).

## Source preview v0.2.14

The unpublished v0.2.14 preview supports macOS and Linux Hosts with Linux Workers. It uses a dedicated SSH identity, five-digit comparison on both computers, and Worker-local approval. The packaged preview exposes aggregate status. [v0.2.14 preview setup](docs/getting-started-0.2.14-preview.md)

Windows is not currently supported. Windows Host and Worker roles are planned, with native Host portability and a reviewed Worker security boundary tracked as separate acceptance lanes in the [master plan](plans/single-install-setup.md#windows-host-and-worker-workstream). An Electron package build alone will not qualify Windows Worker support.

### Local AI text handoff — source preview

The current source branch adds a bounded text-only path: the Mac coding agent remains the lead, checks exact model IDs on the paired Linux Worker, sends an approved excerpt to a Worker-local Magnitude model, and reviews the returned answer. It does not send a repository, credentials, shell command, or files. The Worker owner explicitly allows inference for each Host, and can revoke that access. Model output is untrusted and is never executed by Relay.

1. Start the Host and Linux Worker, pair them with the five-digit comparison, and verify Worker status.
2. On Linux, start Magnitude, choose a local model, and allow local inference for the paired Host.
3. Refresh the coding agent's MCP tools. Call `remote_models` and save its `worker_fingerprint` and an exact model ID.
4. Submit only the text needed with `remote_model_submit`, including the returned `worker_fingerprint`; poll `remote_task_status` for updates or call `remote_task_cancel` to stop it.
5. Review the answer against the source material before acting on it.

This source path has automated tests, but has not yet passed installed two-machine acceptance or a live Linux model run. It is not included in the v0.2.6 or v0.2.14 installers. Watch the [illustrated AI handoff overview](https://meharajm.github.io/compute-relay/#ai-handoff) or see the [implementation and hardware acceptance plan](plans/single-install-setup.md#current-text-handoff-contract).

## Connect a coding agent

In the **source preview**, start the Host and use **AI Agent Integrations** to configure Codex, Claude Code, VS Code Copilot, OpenCode or Antigravity. Restart the client and keep the Host running. [Client settings and troubleshooting](docs/getting-started-0.2.14-preview.md#connect-an-agent)

> Use Compute Relay to check how much memory and disk space my Linux Worker has available. Include the sample time.

The installed v0.2.14 preview's local MCP tool `remote_status` takes `{}` and requests `worker.status` over SSH. The CLI equivalent is `compute-handoff status`. A working MCP connection alone doesn't confirm Worker connectivity. If a tool returns `capability_unavailable`, report the limitation. The installed preview cannot run commands, access files, use Git, control a browser or desktop, or run model inference. The current source branch adds only approved text generation; it does not add those other capabilities.

### Preview transport

```mermaid
flowchart LR
    A[Host desktop app] --> B[Host MCP / CLI]
    B -->|bounded worker.status JSONL| C[SSH stdio with Relay-only identity]
    C --> D[Worker forced-command dispatcher]
    D --> E[Aggregate status response]
    E --> B
```

## Contributing

Plan features, improvements and tests in the [master plan](plans/single-install-setup.md). Agents and contributors should follow the [planning and documentation rules](agent.json).

Clone the repository and use Python 3.10 or newer. From the repository root, run the same test discovery used by CI:

```sh
python3 -B -m unittest discover -s tests -q
```

The controller, doctor, and MCP bridge use Python's standard library. Run `./setup.sh --help` for setup options. Include the tested version, platform, reproduction steps, and test results when proposing a fix. [Worker protocol](docs/worker-protocol.md) · [Host and Worker operating model](docs/host-worker-operating-model.md)

## Related projects

| What do you want to do? | Project |
| --- | --- |
| Pair a Linux Worker from a desktop app and use it from a coding agent | Compute Relay, with the [version limits above](#which-version-do-i-need) |
| Run commands on an existing SSH server through MCP | [ssh-mcp](https://github.com/tufantunc/ssh-mcp) |
| Work with GitHub issues and pull requests | [GitHub MCP Server](https://github.com/github/github-mcp-server) |
| Automate a browser through MCP | [Playwright MCP](https://github.com/microsoft/playwright-mcp) |
| Distribute Python and ML workloads across a cluster | [Ray](https://github.com/ray-project/ray) |
| Split local model inference across devices | [EXO](https://github.com/exo-explore/exo) or [llama.cpp RPC](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) |

Compute Relay does not pool RAM or GPUs across computers.

## License

[MIT](LICENSE).
