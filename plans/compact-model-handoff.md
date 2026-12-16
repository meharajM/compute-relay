# Compute Relay • Mac lead agent and Linux model handoff

Implementation plan and agent handoff, 17 December 2026

## Outcome

Codex or Claude Code on the Mac owns the coding task. The user authorizes the lead to send two redacted log lines to a paired Linux machine. The lead selects a model advertised by that Worker, submits one bounded question and reviews the answer against the original logs. The Worker never receives a repository, API key or shell command. The lead decides whether to change code.

> What do these failures have in common? Give one likely next check.
>
> GET /orders → 401, token missing
>
> GET /profile → 401, token missing

A useful answer identifies missing authentication in both requests and suggests checking the shared test setup. The lead must distinguish this hypothesis from a verified cause. Use the same example in the desktop journey, agent run and short. Do not hardcode the answer.

## Implementation checkpoint — 17 December 2026

- **W completed source:** private Linux task socket and lifecycle; exact local Magnitude inventory; bounded streamed generation; Host-bound grants; cancellation, deadlines and cleanup. Existing status access remains independent. New Worker/task and adapter suites pass.
- **H completed source:** pinned-SSH Host model operations, fresh capability/model preflight, strict response validation, MCP discovery/call tools, CLI inventory/submit/status/cancel commands, and agent instructions.
- **I completed source integration:** Worker local-model readiness and grant UI; Host exact-model selector and bounded text form; fingerprint-bound task APIs; incremental polling, cancellation and reconnect; model text is inserted as text, not HTML.
- **V produced an explainer:** the 27.4-second 1080×1920 render illustrates the Mac → Compute Relay → Linux local model → Mac review path and shows `github.com/meharajM/compute-relay`. It uses designed illustrations and a simplified UI, not live two-machine footage. Captions are available as VTT/SRT.
- **Verification:** full macOS source suite passes, 350 tests with 27 platform skips; Python compilation, Electron syntax and whitespace checks pass. Desktop-package resource configuration includes all `app/` modules.
- **Still required:** the paired Linux Worker times out on SSH. The user asked to defer live acceptance until they bring the Worker online and continue with the source-preview work meanwhile. No updated package, live Magnitude inventory or generation, on-device cancellation/revocation, benchmark, or two-machine acceptance has passed. Keep the source preview clearly labeled and do not claim a released capability. Remove the old Instagram Reel through the native app; the connected API cannot delete it.

## Start here

1. Read [project learning](../skills/project-learning/SKILL.md), [the latest checkpoint](../progress.md), [the operating model](../docs/host-worker-operating-model.md), [protocol v1](../docs/worker-protocol.md) and [the release plan](release-and-local-inference.md). Inspect the working tree before changing it. This slice covers the Linux text path in B2–B4 and its installed acceptance in C1–C2.
2. The starting checkout was `a6d572d` with uncommitted Worker startup, Magnitude adapter, lifecycle and test changes. A checkout of that commit alone lacks those changes. Have the integrator capture the complete candidate before splitting into worktrees. Preserve the request read deadline from main (`77c27f6`). Keep the public media removal separate.
3. Confirm the running Host version, Linux package, actual executable paths and active Relay pairing. A local MCP handshake, a status reply, an inventory and a completed generation are four different observations. If the Worker is offline, continue the independent source work. Never switch to an owner SSH login or quietly run on the Mac.
4. Use one owner per file below. Start H, W and V in parallel. I owns the app, guide and merges. Each owner reports files, decisions, evidence and open problems to I. Keep unrelated edits, private paths, prompt contents and generated caches out of commits.

## Frozen interface

| Lead tool | Protocol v1 | Input and output |
| --- | --- | --- |
| `remote_status` | `worker.status` | Aggregate status only. Works without inference permission. |
| `remote_models` | `worker.capabilities` | Empty input. Check both allowed operations and exact model IDs. Never invent a default model. |
| `remote_model_submit` | `task.submit` | Model ID, text, token cap, timeout and optional stable UUIDv4 request ID. Wire kind is `generate`. Save the returned task ID. |
| `remote_task_status` | `task.get` | Owned task ID and optional `after`. Append only new text. Advance to returned `sequence` in Unicode code points. Use the full `result` only on success. |
| `remote_task_cancel` | `task.cancel` | Owned task ID. Wait for terminal state and cleanup before reporting cancellation. |

The authenticated forced command chooses the credential. Every response must match the request ID and expected schema. The Worker owns 32-character lowercase hex task IDs. One active generation, eight waiting tasks and 64 retained records limit load. Input is at most 16 KiB UTF-8, output 32 KiB, token cap 1–1024, deadline 1–300 seconds including queueing. Finished records expire after five minutes. A retry with the same credential, request ID and payload returns the original record while retained. Changed payload must fail. A restart or expiry loses the record. Never automatically resubmit after an ambiguous failure.

## Parallel assignments

### H — Host transport, CLI and agent skill

Own `compute_handoff.py`, `app/host_inference.py` and `skills/compute-handoff/`.

- Reuse the pinned SSH identity, deadline, bounded reads and role checks. Validate schemas both ways. Never concatenate a prompt into a command. Require the active managed pairing and inference capability before sending text. Keep unrelated legacy operations disabled.
- Expose the five tools above through existing MCP negotiation. Distinguish tool availability from readiness. Return structured failures for bad grants, unsupported Workers, missing models and invalid responses. Keep polling and cancellation possible when inventory is temporarily down.
- Support CLI inventory, submission from standard input, incremental status and cancellation. Document the client restart after integrations or permission changes. Teach the lead to minimize context, preserve a request ID, wait for terminal status and treat model output as untrusted text.
- **Exit evidence** — Capture the tool list before and after permission, an exact ID selection, a partial chunk and final answer, plus cancellation and a wrong-credential denial. Do not log private input.

### W — Worker authorization, inference and cancellation

Own `app/worker_protocol.py`, `app/worker_credentials.py`, `app/task_socket.py`, `app/task_service.py`, `app/magnitude_backend.py` and the Linux helper.

- Keep status as the initial grant. Only the local owner can enable generation per Host. Recheck grants at dispatch, execution and during generation. Never accept a credential, URL, local path, additional tools or arbitrary task kind from the model prompt.
- Verify service identity and private socket ownership. Continue to reject symlinks, unexpected peers, unsafe modes and an existing listener. Resolve inventory on Worker loopback only. Disable proxy use and redirects. Cap inventory time below the socket deadline. Separate empty inventory, service failure and unauthorized access.
- Keep preparation and model acquisition with the Worker owner. Stream bounded chat completions. Handle first-load delays, malformed streams, missing completion, token truncation, cancellation while blocked, timeout and revocation. Release the execution slot and clear input on all terminal paths.
- **Exit evidence** — Show a real model ID, streamed result and first-token/total time. Demonstrate status without a grant, isolation across two credentials, denial after revoke, idempotent retry and no leaked active slot after failure.

### I — Desktop and integration

Own `app/relay_app.py`, the desktop IPC allowlist, user instructions and this checkpoint.

- Add Worker runtime discovery and explain that granting inference covers all models exposed by Magnitude, including later additions. Keep pairing independent. Show steps for absent runtime, empty inventory, owner approval, Host reconnect and first load.
- Use H's validator for the Host screen. Bind selection and actions to the displayed Worker fingerprint. Show model choice, explicit text submission, progress, cancel, reconnect and final answer. Never render model text as HTML. Clear stale controls on role or pairing changes. No project execution through the old local-agent endpoint.
- Bring W's service up before readiness and shut it down on failure or stop. Check that app files and skill are included in the packaged build. Reconcile the README, protocol and operator guidance against the exact downloadable version.
- **Exit evidence** — Complete the same question from the desktop and from Codex or Claude Code. A disabled or offline runtime must not prevent status access. Confirm no re-pairing is needed after grant changes.

### V — Replacement short and distribution

Own the new composition, narration, caption timing, cover and vertical MP4. Use the two-line example, illustrate the Mac → Relay → Linux → Mac path, and show [github.com/meharajM/compute-relay](https://github.com/meharajM/compute-relay) long enough to read. Keep the separate app tour. Avoid simulated latency, screenshots presented as live evidence or unsupported release claims.

Remove the prior compact-model post by exact ID. Remove only its README links, site navigation, structured metadata, captions, poster and video. Check the deployed media path and live social account. Preserve unrelated content and Git history. A replacement render and a public release are separate deliverables.

## Research decisions

- [MCP tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) and [cancellation](https://modelcontextprotocol.io/specification/2025-11-25/basic/utilities/cancellation) support visible tool invocation and request cancellation. A completed submission can leave a job running. Give it explicit status and cancel calls so a client can reconnect without keeping a single exchange open.
- [Magnitude API](https://github.com/magnitudedev/magnitude/blob/main/docs/api/overview.mdx) and [endpoints](https://github.com/magnitudedev/magnitude/blob/main/docs/api/endpoints.mdx) specify the local inventory and streaming API. Use the exact returned ID. A listed model can still fail on first load. Treat time to first text and sustained generation as separate measurements.
- [Headless setup](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/headless.md) and [network access](https://github.com/magnitudedev/magnitude/blob/main/docs/api/network-access.mdx) describe local service operation. Leave network access off. Loopback alone does not authenticate other users on the Linux machine. Use a trusted single-user Worker pending an isolated runtime for shared machines.

## Integration and release gates

| Order | Owner | Evidence to record |
| --- | --- | --- |
| 1 | I + H + W | Candidate commit, preserved desktop changes, parser deadline, package manifest, schema alignment, version compatibility. |
| 2 | Independent reviewer | Run focused Host, protocol, credential, socket, model, lifecycle and desktop suites on the candidate and full Python discovery on both OSes. Record failures and skips separately. Exercise invalid frames, over-limit Unicode text, delayed responses, duplicate submissions, role switches, and stale fingerprints. |
| 3 | Packaging owner | Build matching arm64 Mac and amd64 Linux artifacts. Record checksums, signing, notarization, Gatekeeper, installation, upgrade, running version, service identity and restart. Do not replace an existing installation without owner authorization. |
| 4 | Hardware owner | On a trusted Linux machine run Magnitude, select a recommended compact model, leave network access off. Pair by matching five-digit codes. Verify status before approval, grant one Host, refresh inventory, complete the example, then cancel another request and revoke access while running. Observe the service stop and restart. |
| 5 | Hardware owner | Use the [fixed benchmark plan](release-and-local-inference.md) for one cold and five warm runs direct and via Relay. Report actual hardware, model ID, revision, quantization, context, memory, first text, total latency and correctness. No speed claim without measured evidence. |
| 6 | I + V | Release only the candidate that passed. Confirm the repository URL and setup guide match that version. Store video links and platform IDs after publication, check the rendered captions and preserve the earlier app tour. |

**Recovery.** If a model stalls, cancel the owned task and wait for cleanup. If the connection drops, query the same ID when it returns. If capability checks fail, use status and remove inference permission from the affected Host. If trust is in doubt, revoke that credential. Never alter unrelated keys, disable SSH safeguards or silently fall back to a different model. Preserve the last known good installer and record unresolved gates in [progress](../progress.md).
