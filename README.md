# Compute Relay

![Cartoon showing a developer connecting a Host computer to a Worker computer](docs/images/compute-relay-overview.png)

Compute Relay connects a Host computer to a Worker over SSH. The public release and the source preview use different Worker permissions and pairing screens. Use the guide for the version installed on both computers.

## Public release v0.2.6

[Download v0.2.6](https://github.com/meharajM/compute-relay/releases/tag/v0.2.6) · [Full v0.2.6 guide](https://github.com/meharajM/compute-relay/blob/v0.2.6/README.md#quick-start)

**Before pairing:** v0.2.6 grants the Host access through the selected Worker user account. That account's SSH permissions determine what the Host can access. The Linux integration can read and edit files and run commands with that account's privileges.

1. On Apple silicon macOS, open the v0.2.6 DMG and drag **Compute Relay** to **Applications**. On Debian or Ubuntu amd64, open `compute-relay-desktop_0.2.6_amd64.deb` in the package installer, or install it from your download directory with `sudo apt install ./compute-relay-desktop_0.2.6_amd64.deb`.
2. On the Linux computer, open Compute Relay, select **Worker**, choose **Start Worker**, and approve any system setup prompt. Note the SSH fingerprint shown there.
3. On the Host, open Compute Relay, select **Host**, and choose **Start Host**. Choose **Pair Worker** on the discovered Worker card. Compare the fingerprint in the Host form with the Worker screen before confirming. Supply the Worker account password if requested for initial authorization, then select **Pair Worker** in the form. For an already authorized SSH connection, choose **Use existing SSH access**.
4. Confirm the **Host & Worker Status** card shows the connected Worker and its resources. Use the tagged guide if you also want to [set up Codex on a Mac Host](https://github.com/meharajM/compute-relay/blob/v0.2.6/README.md#2-connect-codex-on-the-mac).

To withdraw a pairing, remove the corresponding Relay-labeled public key from the Worker account's SSH authorized keys and preserve unrelated entries. If you used existing SSH access, that connection uses the account's existing SSH authorization.

## Source preview v0.2.14

The unpublished preview supports macOS and Linux Hosts with Linux Workers. It uses a dedicated SSH identity, five-digit comparison on both computers, and Worker-local approval. Approved Hosts can read aggregate status. [v0.2.14 preview setup](docs/getting-started-0.2.14-preview.md)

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

Related open-source projects address adjacent problems:

- [Ray](https://github.com/ray-project/ray) provides a distributed runtime and AI/ML libraries for scaling Python workloads across machines.
- [EXO](https://github.com/exo-explore/exo) clusters devices for local model inference and can use specialized low-latency links on supported Macs.
- [llama.cpp RPC](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) distributes LLM inference across remote `ggml` devices; that project describes its RPC backend as proof of concept.

## License

[MIT](LICENSE).
