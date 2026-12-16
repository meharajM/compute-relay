# Compute Relay

Use a spare Linux computer for builds and tests while you work in **Codex on your Mac**. Compute Relay is an open-source desktop app and local [Model Context Protocol (MCP) server](#connect-a-coding-agent) that connects your coding agent to a Linux Worker over SSH.

[Website](https://meharajm.github.io/compute-relay/) · [Download v0.2.6](https://github.com/meharajM/compute-relay/releases/tag/v0.2.6) · [Pair two computers](#public-release-v026) · [Agent guide](site/llms.txt) · [Compare tools](#related-projects)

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
4. Confirm the **Host & Worker Status** card shows the connected Worker and its resources. Use the tagged guide if you also want to [set up Codex on a Mac Host](https://github.com/meharajM/compute-relay/blob/v0.2.6/README.md#2-connect-codex-on-the-mac).

To withdraw a pairing, remove the corresponding Relay-labeled public key from the Worker account's SSH authorized keys and preserve unrelated entries. If you used existing SSH access, that connection uses the account's existing SSH authorization.

### Try a Linux test run

After connecting Codex with the [v0.2.6 instructions](https://github.com/meharajM/compute-relay/blob/v0.2.6/README.md#2-connect-codex-on-the-mac), try this with a trusted Python project already cloned on the Worker.

> Use Compute Relay to run `python3 -m unittest discover` in a separate Linux worktree at the project's HEAD. Report the commit, worktree path and failing tests. If the Worker is unavailable, stop and tell me.

The worktree starts from committed files. Uncommitted Mac edits stay on the Mac. Codex keeps using its configured model provider. The release also has a separate [Worker-local Ollama agent](https://github.com/meharajM/compute-relay/blob/v0.2.6/README.md#worker-local-model-agent).

## Source preview v0.2.14

The unpublished preview supports macOS and Linux Hosts with Linux Workers. It uses a dedicated SSH identity, five-digit comparison on both computers, and Worker-local approval. Approved Hosts can read aggregate status. [v0.2.14 preview setup](docs/getting-started-0.2.14-preview.md)

## Connect a coding agent

In the **source preview**, start the Host and use **AI Agent Integrations** to configure Codex, Claude Code, VS Code Copilot, OpenCode or Antigravity. Restart the client and keep the Host running. [Client settings and troubleshooting](docs/getting-started-0.2.14-preview.md#connect-an-agent)

> Use Compute Relay to check how much memory and disk space my Linux Worker has available. Include the sample time.

The local MCP tool `remote_status` takes `{}` and requests `worker.status` over SSH. The CLI equivalent is `compute-handoff status`. A working MCP connection alone doesn't confirm Worker connectivity. If a tool returns `capability_unavailable`, report the limitation. The preview cannot run commands, access files, use Git, control a browser or desktop, or run model inference.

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
