# Compute Relay resource sharing between a Mac and a Linux Worker

**Decision on 18 December 2026 — test the current builds first.** This report consolidates the 15–18 December research on AI handoff, direct cabling, remote builds and storage, distributed inference and remote memory. It records proposals for after the hardware tests. No new feature, hardware purchase or network change is required for the baseline.

**Best use of this pair.** Keep editing, the lead agent and final decisions on the Mac. Send Linux independent work that uses its own CPU, supported GPU, RAM and disk. Keep inputs near the computation and return the smallest useful result. A faster cable can cut transfer time and reduce variability. It cannot add Linux memory to macOS or directly accelerate a cloud model.

[Build test gate](#test-the-current-builds-first) · [Evidence](#evidence-and-limitations) · [Cables and setup](#direct-ethernet-and-hdmi) · [Proposed work](#what-to-build-after-testing) · [Distributed inference and RDMA](#distributed-inference-and-rdma) · [Measurements](#how-to-decide-what-ships)

## Test the current builds first

Use the [Linux hardware test plan](../../plans/single-install-setup.md#hardware-acceptance-and-test-procedures) for the procedures. Its first run describes older candidates. Start a fresh record for the actual Mac and Linux packages and preserve the earlier observations.

- [ ] **N1–N4 — establish the existing connection.** At the Linux console confirm the device, network, power state, service, listening SSH port and firewall scope. Match the saved address to the active interface. Verify the existing pinned identity and obtain a fresh authenticated status sample. If SSH times out, record the failure before changing anything.
- [ ] **Qualify the installed pair.** Record each installer hash, app version, bundled commit and running executable. Verify the Worker sandbox, task socket and service with normal protections. An installed upgrade may leave a previous process running.
- [ ] **Exercise the existing feature.** Pair with visible fingerprint comparison and Worker approval. Check status-only access first, then explicitly grant inference. Discover a model, run the [shared C diagnosis fixture](../inference-fixture/README.md) directly on Linux and through Relay, verify the correction to `return 0;` and confirm where generation ran. Exercise cancellation, revocation, reconnect and cleanup.
- [ ] **Capture the baseline and decide.** Record cold and warm timings, correctness and resource use on the existing network. Keep failures and unavailable counters visible. Resolve or document blockers before evaluating the deferred proposals. If testing stops at SSH, first investigate reachability. Engine tuning cannot explain a pre-authentication timeout.

**Resume here after testing.** Record the real bottleneck in the [decision table](#how-to-decide-what-ships). If small requests wait in the UI, investigate polling. If large transfers dominate, compare Ethernet and caching. If the Mac is under memory or disk pressure, try one isolated Linux job. Revisit model splitting only for a specific model that needs more capacity.

## Evidence and limitations

| Observation | What it establishes |
| --- | --- |
| The Host was a 16 GiB, eight-core M2 MacBook Air, model Mac14,2, running macOS 26.6.2. Its data volume reported under 300 MiB available at inspection. Local desktop build output occupied about 1.4 GiB. | Avoid creating duplicate VM images, weights and artifacts. Recheck free space before testing. Future offloading leaves existing files in place. |
| The previously paired Linux Mint machine was a Dell Inspiron 15-3567. Historical notes mention Intel HD 620 and AMD R5 M330. | Confirm the actual CPU, RAM, swap, disk, graphics devices, drivers, power and thermal limits on Linux. A listed GPU does not establish inference support. |
| The 15 December review at `a6d572d` saw a status-only bridge and work in progress. The 17–18 December source review at `9e88c63` found 0.2.17 source with conditional model tools. The inspected Mac bundle reported 0.2.16. | Separate source, package, live process and session capabilities. Earlier status-only notes describe a different snapshot. See the [protocol](../worker-protocol.md), [project review](../project-review-2026-12-13.md) and [release plan](../../plans/single-install-setup.md#release-and-pilot-evidence). |
| The session exposed only `remote_status`. The saved endpoint timed out on SSH before authentication. Discovery had worked in an earlier check. The Mac had no active wired link during the cable review. | Neither the physical Linux installation nor current two-machine model performance was verified. An advertisement cannot establish SSH identity or service readiness. A stale address, listener, route or firewall remains possible. |
| Earlier [physical runs](../../progress.md) using a different integration completed small README edits with `qwen2.5-coder:1.5b` in 15.1 and 19.9 seconds. A read-only review timed out at 180 seconds and a broader task exceeded 300 seconds. A direct Ollama run showed GPU use. | Start with a small, scored task. The results do not predict Magnitude speed, open-ended review quality or [token savings](../handoff-token-comparison.md). |
| The [local Docker run](../../progress.md#local-docker-verification--2026-12-17) exercised pinned SSH, restricted credentials, authenticated status, denied ungranted inference and rejection of a changed fingerprint. Discovery worked within Docker. | The simulated Worker used a tunnel, a mocked systemd check and privileged sandbox tests. Installed app behavior, physical LAN discovery, systemd lifecycle and real model streaming still need separate verification. |

### What the reviewed source can do

```mermaid
flowchart LR
  A["Mac desktop or lead agent"] --> H["Relay Host"]
  H -->|"Pinned SSH"| D["Linux forced command"]
  D -->|"Status grant"| S["Aggregate status"]
  D -->|"Inference grant"| Q["Private task socket and queue"]
  Q -->|"Loopback"| M["Magnitude on Linux"]
  M --> R["Linux CPU, supported GPU, RAM and disk"]
  Q -->|"Bounded text and task state"| H
```

The [Host bridge](../../compute_handoff.py) requires a running Host session and managed pairing before exposing model tools. `remote_models` checks the approved inventory. Submission binds the selected model and Worker fingerprint. `remote_model_submit`, `remote_task_status` and `remote_task_cancel` depend on capability and authorization. The [dispatcher](../../app/worker_protocol.py) can return status independently of the task service.

The [task service](../../app/task_service.py) accepts text generation, with one active job and up to eight queued. The limits are 16 KiB of input, 1,024 output tokens, 32 KiB of output text and a maximum 300-second deadline including queue time. The [Worker startup probe](../../app/sandbox_runtime.py) requires Bubblewrap 0.9.0. The [Magnitude client](../../app/magnitude_backend.py) contacts `127.0.0.1:10100` on Linux. The separate model process owns inference resources. Passing the sandbox probe does not prove model availability or constrain that process to a task's limits.

The reviewed path has no general project transfer, command execution, file browsing, remote GPU API, distributed model backend or shared memory. The existing [package workflow](../../.github/workflows/desktop-package-smoke.yml) can already build on hosted macOS and Linux runners with publishing off by default.

## Direct Ethernet and HDMI

| Link | Relevance to this pair |
| --- | --- |
| Wi-Fi | Establish the baseline here. Actual throughput may exceed the Dell's built-in Ethernet, while interference and latency vary. |
| Built-in Dell Ethernet | [Dell's specifications](https://dl.dell.com/topicspdf/inspiron-15-3567-laptop_reference-guide_en-us.pdf), pages 9 and 14, list 10/100 Mb/s. Try this first if a Mac adapter and cable are available. |
| 1 Gb/s Ethernet | A USB-C Ethernet adapter on the Mac and a USB 3 Ethernet adapter on the Dell bypass the Dell's 100 Mb/s port. A practical option for repeated builds and file transfer. |
| 2.5 Gb/s Ethernet | A higher ceiling for bulk transfer if both adapters, drivers and storage keep up. The Dell has two left-side USB 3.0 ports and a slower right-side USB 2.0 port. [Example adapter specifications](https://plugable.com/products/usbc-e2500) show USB-A and USB-C support. Check the actual negotiated rate before drawing conclusions. |
| HDMI | The Dell provides HDMI audio/video output. [HDMI Ethernet Channel](https://www.hdmi.org/resource/cables/) requires compatible endpoints on both sides. This pair has no supported HDMI path for Relay, memory or GPU sharing. |
| Thunderbolt | The [M2 Air](https://support.apple.com/en-us/111867) supports Thunderbolt 3 over USB-C. The Dell lacks a matching Thunderbolt link. Apple's Thunderbolt 5 RDMA path is unavailable on this pair. |

**Ideal one-way transfer times.** Decimal GB and nominal link rates, calculated as bytes × 8 ÷ bits per second. Actual time includes protocol overhead, encryption, storage and contention.

| Payload | 100 Mb/s | 1 Gb/s | 2.5 Gb/s |
| --- | ---: | ---: | ---: |
| 1 GB | 80 s | 8 s | 3.2 s |
| 5 GB | 400 s | 40 s | 16 s |
| 10 GB | 800 s | 80 s | 32 s |

At 100 Mb/s, 1 GiB takes about 86 seconds and a 16 KiB prompt about 1.3 ms at line rate. The latter is tiny beside a multi-second polling interval. At `9e88c63`, the tracked tree contained 27,481,168 bytes versus 801,745 for `app/` and `tests/` combined. Excluding unrelated media and generated files can matter more than upgrading the link.

### Direct cable setup for a later comparison

```text
Mac USB-C → Ethernet adapter ─── Cat5e or Cat6 ─── Dell Ethernet or USB 3 adapter
       Wi-Fi for internet                          Wi-Fi for internet
```

1. Use a direct cable without a switch or router. Choose a private subnet that does not overlap either LAN or VPN. On Ethernet only, assign [the Mac](https://support.apple.com/guide/mac-help/use-dhcp-or-a-manual-ip-address-on-mac-mchlp2718/mac) `192.168.77.1` and [Linux](https://networkmanager.dev/docs/api/latest/settings-ipv4.html) `192.168.77.2` as an example, both with mask `255.255.255.0` (/24). Leave gateway and DNS blank on this link and keep Wi-Fi as the default route. The [pairing transfer](../../app/pairing_transfer.py) rejects self-assigned `169.254.x.x` addresses.
2. Confirm the negotiated speed at both ends and the route to the wired peer. Check that SSH listens on the correct interface and is permitted from the Mac's wired address. Preserve existing credentials, firewall protections and recovery access.
3. Check that the Worker card shows the wired IP. The [beacon](../../app/discovery.py) sends one limited broadcast per interval and the scanner keys results by source IP. With two active interfaces the wired card may be missing or duplicated. If needed, isolate discovery by temporarily disconnecting Worker Wi-Fi at its console, provided this leaves a recovery path.
4. Select the wired address and verify the same Worker fingerprint and comparison code on both displays. Complete normal approval and check authenticated status over Ethernet. The Host pins an address and key. Never replace a pin on the strength of an advertisement. Restore Wi-Fi, verify the route again and return to the original settings after the trial.

## What to build after testing

**Example workflow.** While Codex or Claude works on a fix on the Mac, Linux checks the selected commit. It returns a failing test, exit status, revision and short excerpt. With independent inference permission, the Linux model explains the failure. If the Mac has moved on, the UI marks the result stale. The lead reviews the evidence and decides whether to change code.

### 1. Improve handoff and connection reliability

- **AI tasks.** Start with a redacted test failure, affected filenames or two short diagnostics. Give the model only approved text. Treat its output as untrusted. The Mac can proceed in parallel with the one active Worker job. Keep the model resident only within an owner-set memory budget and idle timeout.
- **Response time.** The [desktop](../../app/relay_app.py) has a 2.5-second task timer and the Host starts SSH for each exchange. If presentation delay dominates, try a bounded status read that returns on new text, cancellation or expiry. Measure that before adding a persistent authenticated session. Any session reuse must preserve per-request authorization, revocation, Host stop, pin checks and timeouts. The current protocol allows one request per SSH session.
- **Direct connection mode.** Advertise on each eligible interface and show one Worker with its verified routes. Treat beacons as hints. Verify a new endpoint against the saved key and an authenticated status response before combining routes. Prefer measured reliability and latency for small requests, throughput for large transfers. Show the active path, negotiated speed and why it was selected.
- **Recovery.** On cable loss, attempt an already verified, permitted Wi-Fi path to the same Worker. Resume by request ID and last acknowledged sequence. Reconcile an uncertain submission before retrying. Require a new approval if identity changes. Test unplugging mid-task, conflicting beacons, sleep, address changes, revocation and reconnect without duplicate execution.
- **Backend choice.** Try [Magnitude's CPU path and eligible GPUs](https://github.com/magnitudedev/magnitude/blob/main/inference/docs/compatibility.md) first. Confirm actual placement during generation. If the old Ollama service still works and Magnitude underperforms, evaluate a Worker-selected [Ollama adapter](https://docs.ollama.com/api/openai-compatibility) with the same [readiness check](../../app/setup_ai.py), bounded output and cancellation. Require a verified local model, [cloud features disabled](https://docs.ollama.com/faq), a fixed loopback endpoint and no redirects.

### 2. Check a commit on Linux while the Mac stays interactive

**Smallest useful prototype.** At this revision [the build verifier](../../app/build_info.py) and [its tests](../../tests/test_build_info.py) total 8,880 bytes and use the Python standard library. They fit comfortably within the current 128 KiB non-status request ceiling, including normal encoding overhead. Execution still needs an explicitly authorized task type.

1. Show the selected commit, exact two files, total bytes and paired Worker. Read those committed blobs only. Keep dirty files, credentials, Git metadata, dependencies and generated outputs out of the request. Bind the request to the file hashes, recipe version and Worker identity.
2. Add a distinct execution grant enforced by the [credential registry](../../app/worker_credentials.py), dispatcher and task service. A fixed test command still executes untrusted source. Validate the two fixed names, byte limits and hashes before staging inside a fresh [sandbox](../../app/sandbox_runtime.py). No user shell, network, arbitrary path, Docker socket or owner home. Run a fixed test entry point with a deadline.
3. Return a bounded report with the input digest, runtime, test counts, skips, exit status, duration and failure excerpt. Treat output as untrusted. Require nonzero executed tests and confirmed cleanup for success. Retrying the same request must never start a second job. Reject stale grants and flag stale revisions.
4. Compare a known pass and a deliberately failing disposable fixture with native Linux CI. Check disconnect, cancellation, revocation, oversized input, bad digest, exhausted space and cleanup. Only then expand to a useful Linux suite. Keep systemd, privileged isolation checks and macOS signing on suitable separate runners.

This first pair of files tests the mechanism. A trivial unit test likely finishes faster on the Mac. The payoff comes from native Linux coverage and avoiding emulation for larger jobs. [Docker documents the cost of emulation](https://docs.docker.com/build/building/multi-platform/). Today, the [package workflow](../../.github/workflows/desktop-package-smoke.yml) already builds on hosted macOS and Linux runners with publishing off by default.

### 3. Keep large, reusable state on the Worker

| Workload | What stays on Linux | What comes back |
| --- | --- | --- |
| Repeated tests and builds | Approved source blobs, validated dependency cache and disposable build output | Failures and artifact hashes. Fetch a selected file on demand. |
| Code and log search | An index of approved files keyed by revision and content digest. Start with [SQLite full-text search](https://www.sqlite.org/fts5.html). Add [batch embeddings](https://docs.ollama.com/api/embed) only if retrieval improves. | Ranked paths, line ranges and short matching passages, checked against the Mac revision. |
| Background processing | An approved large dataset, OCR batch or recording already on Linux | A small report, transcript, converted file or preview. Skip repeated transfers of originals. |

The existing sandbox uses a disposable no-swap tmpfs capped at 2 GiB. Its per-run controls limit CPU time to two cores, memory to 4 GiB, swap to zero and processes to 256. Confirm these limits fit the chosen workload. Persistent disk storage needs its own permission, per-owner and per-project isolation, quotas, expiry, deletion and verified chunk transfer. Start with replaceable data. Keep originals safe. Reuse [the planned project import safeguards](../../plans/single-install-setup.md#security-and-deferred-work) and [content-addressed caching](https://bazel.build/remote/caching). Include platform, toolchain, dependencies and recipe in cache keys. Never treat an old passing result as a fresh run.

[Docker users](https://forums.docker.com/t/mapping-a-volume-using-a-remote-docker-context/91657) hit the [remote bind-mount boundary](https://docs.docker.com/engine/storage/bind-mounts/). A [Buildx report](https://github.com/docker/buildx/issues/1377) illustrates repeated input transfers. [Remote developers](https://news.ycombinator.com/item?id=30987770) report both productive remote work and frustrating editing latency. Keep keystrokes local and use [differential transfers](https://mutagen.io/documentation/synchronization/) for jobs. Avoid granting [Docker daemon access](https://docs.docker.com/engine/daemon/remote-access/).

### 4. Schedule only work that benefits from Linux

Estimate remote completion from connection setup, changed input bytes divided by measured throughput, queue delay, execution and result delivery. Compare with a local run of the same job. Use observed timings per workload and display the reason for the recommendation.

- Keep interactive editing and small local tasks on the Mac. Delegate independent CPU batches, native Linux checks or a complete supported GPU workload where useful. macOS signing and platform-specific tests stay on suitable Mac runners.
- Account for Mac memory pressure, swap, free space and competing load alongside Worker headroom and the owner's limits. Collect power, temperature or GPU counters only when available and permitted. The existing aggregate status does not expose all these signals or reserve resources.
- Show where work ran, bytes transferred, cache hits, elapsed time, resource use and any skipped checks. Report a capacity gain separately from a speed gain. Do not estimate saved RAM or battery without a comparable baseline.
- Respect the user's selected machine, privacy policy and deadline. When the Worker is unavailable, surface a clear reason. Never silently send code or prompts to another machine or provider.

## Distributed inference and RDMA

| Goal | Technical requirement | Decision for the M2 Air and Dell |
| --- | --- | --- |
| Use the Linux CPU, RAM, disk or GPU | Run an approved task where those resources live | Validate the existing model handoff first. |
| Run one larger model across devices | A runtime that partitions weights and transfers activations or partial results | Experiment over private Ethernet only for a known capacity need. |
| Fetch selected model blocks into Mac memory | Engine support for remote storage, prefetch, verification, local cache and recovery | Research only. Compare against local SSD and whole-Worker execution. |
| Let arbitrary Mac apps use Linux RAM as ordinary memory | OS-level paging, consistency, failure handling and exceptionally low latency | Outside Relay's practical scope. Ethernet does not combine physical address spaces or give macOS a Linux GPU driver. |

### Mixed Mac and Linux inference

[Prima.cpp research](https://arxiv.org/abs/2504.08791) shows that heterogeneous home clusters can run large models using placement, disk prefetch and pipelining. Its [four-device configuration](https://github.com/OpenCPIL/prima.cpp) included a Mac, two Linux machines with NVIDIA GPUs and a phone. The reported 674 ms per token for a 70B model and 26 tokens/s for a 32B model with speculative decoding describe different workloads on that cluster. Neither figure is a forecast for the Dell.

Pipeline parallelism keeps consecutive layers on each device and sends activations between stages. It can help a model fit, but the slowest stage can dominate. Tensor parallelism splits individual layers across devices and exchanges partial results more often. Start with a layer split, measure against each device alone and include a smaller quantized model that fits locally.

Community results vary. A [Mac and PC trial](https://www.reddit.com/r/LocalLLaMA/comments/1qxzj8a/llamacpp_working_across_pc_and_mac/) improved short generation over the Mac alone but trailed the PC. Other users report [RPC slowdowns](https://github.com/ggml-org/llama.cpp/discussions/9136) and [gains with carefully partitioned layers](https://github.com/ggml-org/llama.cpp/discussions/34826). Hardware, model, partition and workload differ. [llama.cpp RPC](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) can distribute model weights and KV cache, but its [security guidance](https://github.com/ggml-org/llama.cpp/blob/master/SECURITY.md) rules out exposing raw RPC on the LAN or using it as Relay's production transport.

### Apple RDMA and EXO

[Apple TN3205](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt) describes Thunderbolt RDMA on Apple silicon Macs with Thunderbolt 5 and macOS 26.2 or later, enabled in Recovery. Ordinary IP carries SSH and management. The controller transfers data between registered, page-aligned buffers visible through the IOMMU. The documented verbs support two-sided send and receive. The receiver posts buffers in advance. There are no arbitrary one-sided remote reads or writes. [Infiniswap](https://www.usenix.org/conference/nsdi17/technical-sessions/presentation/gu) uses one-sided RDMA in a different cluster design.

[Apple's WWDC session](https://developer.apple.com/videos/play/wwdc2026/233/) describes the layers above transport. JACCL supplies operations such as send, receive, all-sum, all-gather and barrier. [MLX distributed arrays](https://ml-explore.github.io/mlx/build/html/usage/distributed.html) and [model sharding](https://github.com/ml-explore/mlx/blob/main/docs/src/examples/tensor_parallelism.rst) use those operations for inference or training. [Apple's own benchmark](https://machinelearning.apple.com/research/mlx-distributed-inference) reported over 36 generated tokens/s at 8K context for an 816B sparse 4-bit model on four Mac Studios. That is evidence for distributed execution on that hardware.

[EXO](https://github.com/exo-explore/exo) offers discovery, topology-aware placement and an inference API. Its [build compatibility rules](https://github.com/exo-explore/exo#readme) exclude joining a Mac and a Linux machine with different MLX builds. For a separate future two-Mac test, first prove standalone pipeline placement, correctness and teardown, then compare tensor parallelism. Relay would need a verified macOS Worker role, owner-approved membership and scoped start, join and stop operations. Keep shard placement and collectives inside the runtime. Expose only the authenticated task contract and sanitized membership and capacity information to agents.

### Magnitude and remote expert blocks

[Magnitude](https://github.com/magnitudedev/magnitude) can keep shared layers and frequently used experts in GPU memory, other experts in RAM and cold experts on local SSD for supported mixture-of-experts models. The [remote interface](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/remote-access.md) serves inference on the machine running the model. Model management stays there. Keep network access disabled for Relay and use the paired Worker broker. The [0.3.33 release](https://github.com/magnitudedev/magnitude/releases/tag/%40magnitudedev/cli%400.3.33) and documentation reviewed on 15 December exposed no remote expert storage hook.

If the Mac must execute a sparse model with cold experts stored on Linux, a future engine change could work as follows.

1. The owner approves a model digest, read-only blocks and resource budget. Relay binds the Host credential, task ID, permitted block IDs, byte and request limits, expiry and cancellation state to a short-lived session.
2. The inference engine predicts which blocks it needs, keeps hot blocks local and requests cold blocks early. A small pool of bounded staging buffers receives data over authenticated private TCP or, on compatible Macs, posted RDMA receives. Verify identity, length and digest before use. Never accept raw pointers, arbitrary paths, process-wide registration or remote memory ranges.
3. Apply backpressure and per-owner isolation. On pressure, timeout, disconnect, stop, cancellation or revocation, release reservations and buffers. Use a verified local copy only when policy permits. Otherwise report the capability as unavailable.
4. Continue only if this improves usable capacity or hides enough transfers to justify the complexity. Dense models that read most weights every token are poor candidates. This requires upstream work or a maintained engine fork. A Relay HTTP adapter cannot control expert placement.

## How to decide what ships

Use **one cold and at least five alternating warm trials per route**. Keep all failures and report median, range and success count. If a cold start cannot be established, label it unknown. Fix the input, model digest, quantization, context, token limit, runtime, power mode and background load. Record the actual compute backend. Use elapsed time on each machine independently.

| Question | Comparison and measurements | Decision |
| --- | --- | --- |
| Is current AI handoff usable? | Direct Linux loopback vs paired CLI, desktop and agent. Check correct diagnosis and fix, queue time, first visible text, prefill, decode rate, completion, cancellation and revoked access. | Existing interactive targets are a warm median of at most 2 seconds to first visible text and at least 10 generated tokens/s. Report correctness separately. Slower correct work may suit background use. |
| Would Ethernet help? | Same task on Wi-Fi, built-in Ethernet and any available faster adapters. Record negotiated rate, repeated status latency, jitter, drops, bytes/s with disposable data, SSH setup and first visible text. Check simultaneous interfaces and cable removal. | Upgrade only when transfer time or reliability materially affects the real workload. A nominal link rate alone proves no application gain. |
| Do Linux builds free Mac resources? | Same Linux target under Mac virtualization and native Linux. Compare an empty cache, repeat and one-file change. Measure result parity, transfer, queue, total time, peak Mac memory, swap growth, disk writes, responsiveness during a second task and Worker load. | Select Linux for required coverage, shorter completion or demonstrable relief within the user's deadline. Keep cache hits distinct from fresh execution. |
| Does an index or batch job help? | Score retrieval against known relevant lines, freshness after edits, indexing cost, bytes returned and cleanup. Compare text search with embeddings. For batch work include original upload and final download. | Keep the simpler path unless quality or end-to-end cost improves. |
| Does model splitting justify itself? | Compare single-device runs, whole-Worker inference, local SSD placement and a partitioned model. On eligible hardware compare remote blocks over TCP and RDMA and an MLX/EXO cluster separately. Record answer quality, peak RAM/VRAM, SSD reads, remote bytes, cache hit rate and transfer p50/p95 from enough samples. | Name the model that now fits or the measured speed improvement. Require safe teardown and failure recovery before integration. |

**Record for the next review.** Save the date, source SHA, installer hashes, running versions, device aliases, route, granted capabilities, test IDs, raw measurements, failures, limiting factor and recommended next change. Keep credentials, private network identifiers and raw prompts out of the public report. No physical cable benchmark, production feature change or hardware purchase was made as part of this research.
