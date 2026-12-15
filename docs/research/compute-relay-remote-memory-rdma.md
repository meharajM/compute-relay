# Compute Relay remote memory and RDMA research

- **Research date:** 2026-12-15
- **Status:** Research complete; implementation and hardware validation remain open.
**Question:** Can a Compute Relay Host use Worker RAM, SSD, and accelerators to run models that do not fit locally, in the spirit of Apple RDMA and Magnitude?

## Answer

There are three viable levels, with different amounts of work:

1. **Use the Worker as a remote inference machine.** Run Magnitude on the Worker and submit Host agent requests through the authenticated Relay task broker. For supported models, Magnitude places model data across that machine's GPU memory, RAM, and SSD. The Host receives streamed output. This is the shortest working path and uses Worker capacity, but the Host process does not own or directly address that memory.
2. **Run one distributed model across compatible computers.** Apple MLX Distributed with JACCL over RDMA, or EXO on top of MLX, shards a model and its computation across Macs. This is a demonstrated way to add model capacity and compute. It requires Apple Silicon Macs with Thunderbolt 5 and macOS 26.2+ for Apple's Thunderbolt RDMA path. It is not a shared process address space.
3. **Add a Magnitude remote expert tier.** A new Magnitude inference-engine feature could keep cold MoE experts in Worker RAM/SSD, prefetch selected blocks over an RDMA data path, and copy them into the Host's local execution/cache tiers. This best combines Magnitude's GPU/RAM/SSD placement with RDMA, but no such remote tier is exposed by Magnitude's current documented interfaces. It needs engine-level work, not only a Compute Relay API adapter.

**Recommendation:** Complete path 1 first, prototype path 2 on actual Apple hardware as the RDMA reference, then build path 3 only if measurements show the remote expert tier beats Worker-side inference for the desired workloads. Do not try to make arbitrary host processes transparently allocate remote RAM.

## What “memory as if local” can mean

| Meaning | Feasible? | What it takes |
|---|---|---|
| Host agent selects a Worker model and gets its answer | Yes | Authenticated remote inference API; model stays on Worker |
| One inference is split across machines, so total model capacity and compute contribute | Yes | Distributed inference runtime that partitions weights/activations and coordinates devices |
| Host inference engine fetches specific remote model blocks when needed | Yes, as an application-level tier | Runtime integration, bounded block protocol, prefetch, local cache, RDMA/TCP transport |
| Any Host program allocates ordinary RAM that transparently spills into Worker RAM | Not as a simple Relay feature | Distributed shared memory/OS support, cache coherence, page faults/migration, failure semantics; network memory is much slower than local DRAM |

RDMA is a fast transport for transfers between registered buffers. It does not create a coherent cross-machine heap, merge page tables, or make a remote byte behave like local DRAM. Apple's WWDC session explicitly describes RDMA as raw movement of data; a higher layer such as JACCL supplies collective communication, and MLX uses that to parallelize inference. [Apple WWDC26 session 233](https://developer.apple.com/videos/play/wwdc2026/233/)

## Findings

### 1. Apple's RDMA design is transport plus a distributed runtime

Apple documents RDMA over Thunderbolt 5 for Apple Silicon Macs running macOS 26.2 or later. It must be enabled in Recovery, and RDMA interfaces appear alongside the ordinary IP-over-Thunderbolt interfaces. Apple's documentation recommends IP networking for SSH/HTTPS and RDMA for low-latency data movement. [Apple TN3205](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt)

The Thunderbolt RDMA Verbs API currently supports **two-sided send/receive only**. It does not support hardware-initiated remote reads or writes. Applications register page-aligned buffers that the Thunderbolt controller may access through the IOMMU, then post receive buffers and send messages. Applications still decide which data moves, when it moves, and what it means. This rules out treating the link as an ordinary remote pointer or directly plugging it in as a remote-memory bus. [Apple TN3205: verbs and memory registration](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt)

Apple's working software stack is:

```text
Thunderbolt 5 RDMA transport
        ↓
JACCL collectives and point-to-point communication
        ↓
MLX distributed arrays / model parallelism
        ↓
MLX-LM inference or training
```

The current MLX docs describe JACCL operations such as all-sum, all-gather, send, receive, and barrier. Tensor parallelism changes model layers so each node holds a shard and exchanges partial results. Pipeline parallelism places successive layer ranges on different machines and transfers activations at stage boundaries. [MLX distributed communication](https://ml-explore.github.io/mlx/build/html/usage/distributed.html) · [MLX tensor-parallel example](https://github.com/ml-explore/mlx/blob/main/docs/src/examples/tensor_parallelism.rst)

Apple's October 2026 research post reports a four-Mac Studio setup running an 816B-parameter sparse model in 4-bit precision, with over 36 generated tokens/second at an 8K context. The same post explains that two-machine pipeline parallelism stores different halves of a model on different systems, while tensor parallelism shards each layer. These results demonstrate distributed model capacity and execution; they do not demonstrate generic shared RAM. Results are Apple's own benchmark and hardware configuration. [Apple ML Research: distributed MLX inference](https://machinelearning.apple.com/research/mlx-distributed-inference)

### 2. EXO is a practical Apple-cluster prototype

The EXO project advertises automatic device discovery, topology-aware model placement, tensor parallelism, MLX/JACCL, RDMA over Thunderbolt 5, and OpenAI-compatible APIs. Its README says its macOS app needs Apple Silicon and that RDMA over Thunderbolt needs macOS 26.2+. EXO can also run from source on macOS or Linux, but Apple's Thunderbolt RDMA transport remains Mac-specific. [EXO repository](https://github.com/exo-explore/exo)

EXO is the best existing prototype to test the Apple-specific cluster path before writing a scheduler or collective library. It can potentially serve a distributed model behind a normal inference endpoint, leaving Compute Relay responsible for pairing, permissions, lifecycle, and exposing a bounded model task to the Host agent. EXO should first be tested as a standalone two-node cluster; its current integration, lifecycle, and security fit with Relay have not been verified here.

### 3. Magnitude's tiering is local to the machine running Magnitude

Magnitude documents a local hierarchy for supported models, especially sparse MoE models: GPU memory holds shared layers and hot experts, system RAM holds another expert cache, and NVMe SSD stores cold experts. It predicts and prefetches experts into faster tiers. This is an application-managed model/data hierarchy, not OS swap and not network-shared RAM. Magnitude also supports local memory limits and describes broad hardware support; feature and speed still depend on model family and hardware. [Magnitude repository](https://github.com/magnitudedev/magnitude)

Magnitude's remote-access documentation exposes **inference endpoints** on the machine where its server runs. Network access is off by default; an owner can enable it with an API key or use an SSH tunnel. Model management still happens on the server. The documented remote interface is a whole inference service, not an API for borrowing RAM, reading arbitrary process memory, or retrieving expert blocks. [Magnitude remote access](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/remote-access.md)

As of this research date, upstream's latest release is Magnitude CLI 0.3.33. The checked README, release page, and remote-access docs describe local GPU/RAM/SSD placement plus remote inference serving; they do not advertise a multi-machine placement or RDMA remote-tier API. That means a Magnitude+RDMA memory tier is a new engine capability. An HTTP adapter in Compute Relay alone cannot implement it because the inference engine must decide which weights/experts to fetch and coordinate those reads with execution. [Magnitude 0.3.33 release](https://github.com/magnitudedev/magnitude/releases/tag/%40magnitudedev/cli%400.3.33)

### 4. Existing generic RPC is not a safe production shortcut

`llama.cpp` has an RPC backend that can distribute model weights and KV cache over local and remote devices, and supports explicit tensor splits. The project's own RPC documentation labels the feature proof-of-concept, fragile, and insecure; its security guide says not to use it on an open network or in a sensitive environment. It is useful only as an isolated lab comparison, not as Relay's production transport. [llama.cpp RPC README](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) · [llama.cpp security guidance](https://github.com/ggml-org/llama.cpp/blob/master/SECURITY.md)

### 5. Compute Relay already has the right control-plane direction, but no released inference flow

The repository's target Worker protocol uses a forced-command SSH credential, Worker-side grants, bounded task frames, model discovery, submit/get/cancel, and a Worker-local inference service. The checked-in protocol document still describes the installed Host transport as `worker.status` only and says model/task routes are unavailable until their scoped brokers pass acceptance. `compute_handoff.py` likewise exposes only `remote_status` to MCP.

At research time, the reviewed `codex/worker-isolation-design` worktree was at `a6d572d` and had additional uncommitted source edits. It contained `app/task_service.py`; local edits in `app/task_socket.py` and `app/relay_app.py` wired task dispatch, and an untracked `app/magnitude_backend.py` called Magnitude on `127.0.0.1`. This docs-only commit does not include those uncommitted or untracked source changes. The protocol document and Host MCP still describe status-only installed behavior, and no package or real Magnitude model run was validated. Relevant local evidence: [Worker protocol](../worker-protocol.md), [project review](../project-review-2026-12-13.md), [release and inference plan](../../plans/release-and-local-inference.md), [progress record](../../progress.md), and the source files named above.

Current platform boundary matters: the protocol document describes Linux Worker pairing, while Mac Worker roles remain unavailable. Apple MLX/JACCL therefore cannot be plugged into the currently installed Linux Worker path. A supported Apple RDMA cluster needs a verified macOS Worker role and an orchestration approach that keeps Relay's identity/grants in control.

## Proposed design

### Near-term: Worker inference node

Keep Magnitude and model files on the Worker. The Host agent asks Relay for a model and bounded generation task; Relay submits through the paired, credential-bound Worker broker; the Worker checks owner grants and local model availability; Magnitude performs the inference using that machine's GPU/RAM/SSD placement; Relay returns bounded progress and final text. The Host sees a remote model capability, not a mount of Worker memory.

```mermaid
flowchart LR
  A[Host agent] --> B[Host MCP / Relay]
  B -- authenticated task control --> C[Worker forced-command broker]
  C --> D[Worker task service]
  D -- loopback only --> E[Magnitude]
  E --> F[Worker GPU / RAM / SSD]
  D --> C --> B --> A
```

This is already aligned with the repo's task-service and Magnitude adapter work. Finish and accept this path first. Do not enable Magnitude's LAN listener for Relay; keep the runtime on loopback and make Relay the only caller. That preserves Magnitude's own memory strategy while keeping Host approval, task ownership, cancellation, output limits, and access revocation in Compute Relay.

### Apple RDMA cluster backend

For Apple hardware, add a distributed-inference backend behind the same Relay model-task contract. Test EXO or MLX/JACCL on two supported Macs connected directly by Thunderbolt 5. Use pipeline parallelism for the simpler model-capacity proof; test tensor parallelism when decode speed matters and the link latency is low. The distributed runtime, not the Relay protocol, owns layer/tensor placement and collective operations.

Compute Relay would need a verified macOS Worker service and a safe way to start/join/stop a cluster job under the local owner-approved grant. The Host agent should call Relay's authenticated model API; it should not receive raw RDMA queue-pair metadata or direct unauthenticated access to every Worker. Keep status/model inventory sanitized and report actual cluster membership, model shards, backend, and resource headroom.

### New hybrid: Magnitude Remote Expert Tier

If the desired behavior is specifically “Magnitude on the Host uses Worker RAM/SSD as another tier,” add a bounded model-block store to Magnitude's inference engine. Call the concept **Remote Expert Tier** (working name):

1. Worker owner approves a specific model digest and a memory/storage budget. The Worker serves only read-only blocks for that approved model, never arbitrary memory addresses or paths.
2. Host-side Magnitude continues to execute with its local GPU/CPU and local tiers. Its placement/prefetch policy may request a cold expert block from the Worker by model digest plus expert/block ID.
3. On Apple TB5, the data path uses a small pool of registered buffers and posted receives. The Worker sends requested blocks over RDMA; the Host verifies the block digest and places it in the normal local staging/cache path. Use TCP over a private link as the fallback transport.
4. Magnitude's scheduler learns measured remote latency/bandwidth and treats the Worker as a slower backing tier. It must prefetch early enough to hide misses, retain hot blocks in local RAM/VRAM, handle worker pressure/revocation/disconnects, and fall back cleanly to local SSD or an explicit unavailable result.
5. Relay remains the control plane: it authenticates the Host, checks a distinct model-data grant, creates/revokes short-lived sessions, enforces model identity/byte budgets/rate limits, and streams task results. RDMA is only the session data plane.

This design matches Magnitude's expert-streaming workload better than mapping a whole remote RAM space. Magnitude already predicts expert demand and stages blocks; a remote tier could satisfy some cold reads from Worker RAM instead of the Host SSD. It may improve capacity, and may improve speed only when measured remote reads beat the Host's local storage path and prefetch hides transfer time. Dense models that read most weights every token are a poor first target; start with supported sparse MoE models.

Apple's TB5 API is two-sided send/receive only, so this tier must send explicit bounded blocks into posted receives; it cannot let the Host GPU issue arbitrary remote loads. Do not implement remote `mmap`, expose physical pointers, or register an entire Worker process. Apple's docs also require IOMMU-visible registered buffers, which reinforces a narrow buffer protocol. [Apple TN3205](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt)

No documented Magnitude plugin currently provides this hook. Expect an upstream Magnitude contribution or a maintained fork touching the expert storage/prefetch/planning path. Keep the Relay adapter generic so Worker-side inference remains available even if the remote-tier experiment is dropped.

## Implementation sequence

| Stage | Deliverable | Gate |
|---|---|---|
| 1 | Finish Worker-local Magnitude inference via the existing authenticated task broker | Paired Host can list approved models, stream a response, cancel it, handle revocation, and pass a real installed Linux Worker generation |
| 2 | Benchmark direct Worker Magnitude against the same request through Relay | Record model revision/quant/context, cold and warm load, first token, output rate, peak RAM/VRAM, Worker SSD reads, and task success; do not claim speed until measured |
| 3 | Separate two-Mac MLX/JACCL or EXO prototype over TB5 RDMA | Prove model sharding, stable cluster membership, output correctness, teardown, and measured performance before integrating app lifecycle |
| 4 | Add macOS Worker support and a distributed backend to Relay | Owner-approved membership, fixed brokered launch/stop, scoped grants, no general shell or unauthenticated cluster endpoint |
| 5 | Prototype Magnitude Remote Expert Tier only if needed | Verify Magnitude engine hook, RDMA/TCP data protocol, hash-bound block reads, bounded pinned buffers, cache hit rate, disconnect behavior, and performance over local SSD |

### Measurements required for the hybrid

Use the same model revision, quantization, prompt, context, output cap, and hardware load for all comparisons. Report separately:

- direct Magnitude on Worker (baseline for off-machine inference);
- Magnitude through Relay on Worker (network/control overhead);
- local Magnitude with local SSD tier (baseline for the remote-tier hypothesis);
- local Magnitude with Remote Expert Tier over RDMA, then over TCP;
- MLX/EXO distributed inference (baseline for true model sharding).

Capture time-to-first-token, prefill and decode tokens/second, total time, quality/correctness, worker/host RAM and GPU memory, SSD bytes read, remote bytes, cache-hit ratio, queueing, and p50/p95 transfer latency. A model fitting across two machines is a capacity win even if it is slower; report capacity and speed separately.

## Security and failure boundaries

- Keep worker status separate from a reservation: total/free RAM is only an estimate. The Worker owner must grant an explicit inference or model-data budget; the Worker enforces it and may revoke it under pressure.
- Add a distinct owner-approved grant for remote model data or cluster participation. `worker.status` and normal inference approval must not imply permission to expose model files or RDMA buffers.
- Bind sessions to the paired Host credential, model digest, block IDs, task ID, byte budget, expiry, and cancellation state. Never accept a Host-supplied raw path, pointer, or arbitrary memory range.
- Register only bounded staging buffers. Verify block identity and length, cap outstanding requests, apply backpressure, and release registrations/buffers on completion, cancellation, stop, revoke, and disconnect.
- Keep the Worker service and Magnitude API private. RDMA link setup is not a substitute for Relay authorization; the reviewed Apple docs explain transport setup but do not define Relay's application-level identity/grant model.
- Handle unavailable RDMA as a typed capability result and use secure TCP or Worker-side inference only when policy permits. Do not fall back to unsafe llama.cpp RPC.
- Preserve existing per-Host task ownership and output limits. A remote tier must not let one Host inspect another Host's jobs, model blocks, or resource reservations.

## Decision

The project can deliver a working user benefit without pretending remote RAM is local: route inference to Magnitude running on the Worker. This directly uses the Worker machine's RAM, SSD, and compute for larger models, and fits the current Relay security architecture.

For Apple RDMA, the demonstrated route is MLX/JACCL distributed inference, with EXO as the first prototype. It pools model capacity through sharding, not shared address space, and requires new macOS Worker support in this repo.

For the requested Magnitude-plus-RDMA hybrid, Remote Expert Tier is a feasible new design. It is not implemented by Magnitude today and needs changes in Magnitude's inference engine. Build a minimal two-Mac prototype around explicit expert-block requests before productizing. The project should not advertise memory pooling until that prototype passes real hardware and disconnect/security tests.

## Research log

1. Read repository instructions, `skills/project-learning/SKILL.md`, current `progress.md`, Host/Worker operating notes, protocol, security-plan inference requirements, current inference plan, and current task/adapter source. Queried the existing Graphify index rather than rebuilding it.
2. Confirmed the checked-in Host MCP path still exposes only `remote_status`; the Worker protocol describes task/model operations as unavailable until their broker gates pass. Found in-progress local task-service, private socket, and loopback Magnitude adapter code; no package or real model run was validated as part of this research.
3. Read Apple's RDMA-over-Thunderbolt technical note, WWDC26 distributed MLX session, and Apple Machine Learning Research's October 2026 distributed-inference report.
4. Checked current MLX Distributed docs and EXO's repository for JACCL collectives, sharding, topology, and Thunderbolt requirements.
5. Checked Magnitude's current repository, remote-access guide, and latest release (0.3.33 on 2026-12-15); distinguished its local GPU/RAM/SSD model tiers from its whole-inference remote API.
6. Checked llama.cpp RPC and its security guidance; rejected it as a production path because upstream explicitly calls it fragile and insecure.

## Sources

- [Apple TN3205: Low-latency communication with RDMA over Thunderbolt](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt)
- [Apple WWDC26 session 233: Explore distributed inference and training with MLX](https://developer.apple.com/videos/play/wwdc2026/233/)
- [Apple Machine Learning Research: Local and Distributed Large LLM Inference with MLX and RDMA on Mac Studio](https://machinelearning.apple.com/research/mlx-distributed-inference)
- [MLX Distributed Communication documentation](https://ml-explore.github.io/mlx/build/html/usage/distributed.html)
- [MLX distributed tensor-parallel example](https://github.com/ml-explore/mlx/blob/main/docs/src/examples/tensor_parallelism.rst)
- [EXO repository](https://github.com/exo-explore/exo)
- [Magnitude repository](https://github.com/magnitudedev/magnitude)
- [Magnitude remote-access guide](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/remote-access.md)
- [Magnitude 0.3.33 release](https://github.com/magnitudedev/magnitude/releases/tag/%40magnitudedev/cli%400.3.33)
- [llama.cpp RPC documentation](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc)
- [llama.cpp security guidance](https://github.com/ggml-org/llama.cpp/blob/master/SECURITY.md)
- [Compute Relay Worker protocol](../worker-protocol.md)
- [Compute Relay project review](../project-review-2026-12-13.md)
- [Compute Relay inference delivery plan](../../plans/release-and-local-inference.md)
