# Compute Relay • Mac lead agent and Linux model handoff

Implementation plan and agent handoff · Reviewed 17 December 2026

**Keep [PR #3](https://github.com/meharajM/compute-relay/pull/3) in draft.** Source fixes for the reviewed renderer, permission, Host targeting, recovery and runtime issues are in the working tree. Packaging and live acceptance remain open. The owner deferred the paired Linux run and measurements. The [source review](#review-findings-and-work-order) and [Google Harness² workflow](#google-harness2-workflow) can proceed without that machine.

## Outcome

Codex or Claude Code on the Mac owns the coding task. The user authorizes the lead to send two redacted log lines to a paired Linux machine. The lead selects a model advertised by that Worker, submits one bounded question and reviews the answer against the original logs. Relay sends text and generation settings. The lead must remove secrets before submission and decides whether to change code. The Linux model has no project or shell tools through this path.

> What do these failures have in common? Give one likely next check.
>
> GET /orders → 401, token missing
>
> GET /profile → 401, token missing

A useful answer identifies missing authentication in both requests and suggests checking the shared test setup. The lead must distinguish this hypothesis from a verified cause. Use the same example in the desktop journey, agent run and short. Do not hardcode the answer.

## Reviewed baseline

| Area | Evidence at review | What remains open |
| --- | --- | --- |
| Source | [`774531c`](https://github.com/meharajM/compute-relay/commit/774531c) added the loopback Magnitude adapter, Linux task service wiring, Host MCP/CLI, desktop controls and focused coverage. [`144034f`](https://github.com/meharajM/compute-relay/commit/144034f) restored the app tour alongside the explainer on `codex/worker-isolation-design`. | Review used `144034f` against `main` at `168d66e`. The branch is two commits ahead and nine behind at this snapshot. Resolve six conflicts before treating it as an integrated candidate. |
| Verification | [Branch CI](https://github.com/meharajM/compute-relay/actions/runs/49884189873) passed Ubuntu and macOS unit jobs and Linux sandbox checks. The earlier local macOS run reported 350 tests, 27 skipped, no failures. | The earlier script check missed the rendered JavaScript defect below. These results cover the branch before integration. This review read source and existing results. No fresh suite or Harness² evaluation was run. |
| Distribution | [Pages](https://meharajm.github.io/compute-relay/#ai-handoff) at `93e54e1` serves the illustrated 27.4-second V4 video, poster and English captions. The [app tour](https://meharajm.github.io/compute-relay/#video) remains. The previous concept MP4 returned 404. | The default branch still has the app tour alone. The old Instagram concept Reel still needs native deletion. No V4 Instagram publication was confirmed. An animation is insufficient evidence of a working installation. |
| Installation | [v0.2.6](https://github.com/meharajM/compute-relay/releases/tag/v0.2.6) is the public release with broader SSH access. The existing v0.2.14 preview offers aggregate status. Neither ships this handoff. | Matching packages, signing, installation and live acceptance remain open. The last SSH attempt timed out. Resume only when the owner brings the paired Worker back for acceptance. |

## Review findings and implementation status

The findings below refer to reviewed revision `144034f`. Source fixes are in the working tree. Independent review, Linux verification and installed acceptance remain open.

| Area | Source change | Verification and remaining evidence |
| --- | --- | --- |
| Desktop startup | Preserve the JavaScript newline escape through Python. | The evaluated HTML script passes Node syntax checking. Live desktop interaction remains pending. |
| Permission state | Persist an unknown marker before the helper runs. Offer removal after an uncertain result and refresh the display. | A lost-reply regression covers removal after restart. Verify the real Linux authorization dialog and write failures on the installed app. |
| Host lifetime and target | Hold a process lock while Host runs. Require the discovered Worker fingerprint for submission and recheck the saved pairing after preflight. | Tests cover stopped sessions, corrupt configuration and changed fingerprints. SSH is stopped when a live target check fails during transport. Verify Quit, crash and re-pairing on installed builds. |
| Desktop recovery | Preserve error codes, clear stale Worker state and restore text from a retried snapshot. Stop polling unavailable tasks. | Node behavior checks cover lost acknowledgements and stale submission responses. Pending request IDs and prompt digests survive renderer reloads in session storage. Exercise the installed desktop and restart on hardware. |
| Revocation and expiry | Persist a new permission generation when grants change. Reject older tasks and release idle task references. | Regressions cover rapid permission changes, changes during inventory, and rejection of old task access. Verify expiry on Linux. |
| Service readiness | Report permanent listener failure and release resources after client thread start failure. | A source regression covers listener and thread-start errors. Verify systemd restart on Linux. |
| Discovery and stream | Allow eight seconds for discovery. Require a successful stream stop before completion and reject subsequent text. | Stream tests cover truncation and post-stop data. Confirm the installed Magnitude response contract and first-load timing. |

The six conflicting files were reviewed against `origin/main`. The protocol and credential tests retain main's deadline coverage, with the branch's zero-deadline case retained. The current README and site keep both tours, and the video source files are restored. A Git merge commit is still needed to record ancestry and clear the PR's merge conflicts. Do not publish the working tree automatically.

## Google Harness2 workflow

**Isolated evaluation.** Use [Google Research Harness²](https://github.com/google-research/harness2) to improve how coding agents diagnose and fix Relay issues and how the lead delegates a text task. Keep model weights fixed. The framework changes instructions, tool guidance, skills or delegation strategy. A proposed change to Relay itself is a separate patch for review.

### 1. Prepare a reproducible task

- **Coordinator** records the Relay commit, included working changes, hashes of the sanitized inputs and task files, model IDs, seed, limits and starting harness. The inspected Harness² checkout was `6868817`. The installed Codex adapter was based on `c8a9e80` with local changes. Record its effective diff and Codex runtime digest before a run. The [local benchmark adapter](https://github.com/google-research/harness2/pull/160) was an open upstream PR at review time. The commands below depend on that adapter.
- **Reviewer** prepares a single task outside the repository at `$TASKS_DIR/compute-relay/desktop-startup/`. Put the desired behavior and writable paths in `task.md`, the configuration below in `task.toml`, and only the required sanitized source under `files/` with repository-relative paths. Keep hidden cases and expected results outside the solver workspace. Exclude Git history, credentials, environment files, real logs, model weights, media and caches.
- **First task** asks the solver to restore the Host and Worker controls and display two distinct model IDs on separate lines. Limit product edits to `app/relay_app.py`. Request a minimal `improvement.patch` plus `summary.md` describing the failure, scope and remaining uncertainty. In each disposable rollout, initialize a fresh Git index from the unchanged input files before editing. Leave that index untouched while generating the patch. The runner may omit the rollout’s Git directory when copying results. The reviewer check must therefore build its own temporary index from the recorded input and run `git apply --check --cached` against the delivered patch.

```toml
outputs = ["improvement.patch", "summary.md"]
check = ["python3", "/absolute/path/to/reviewer/check.py"]
timeout = 600
```

The reviewer script copies the unchanged `files/` input to a temporary directory, runs `git init` and `git add`, then checks the rollout’s absolute patch path against that index. Keep this script and held-back cases outside the solver workspace. Check the evaluated HTML script separately with Node.

### 2. Compare the baseline with a proposed improvement

Use the installed `google-harness2` skill for the Codex environment. The runner needs its virtual environment, scoped Codex CLI and local adapter, a private ephemeral Codex home, fixed solver, improver and judge model settings, and a unique external `HARNESS2_RUNS_DIR`. Remove the private home afterward. Keep the same task root, run directory, models, seed and scale for the sweep, both judge calls and report. Start with one task in the root so the first selection is deterministic.

```sh
harness2-check --bench local --tasks-dir "$TASKS_DIR" --substrate cx
harness2 --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --mode parallel --workers 1 --max-tasks 1
python3 -m harness2.cli.judge --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --modes parallel --bases
python3 -m harness2.cli.judge --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --modes parallel
harness2-report --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1
```

1. **Baseline.** Capture the reference executions and original agent decisions. Record which inputs the agent inspected, what it changed and what evidence it cited.
2. **Propose, probe, compose.** Try one targeted improvement such as asking the agent to inspect the HTML actually served by Python. Compare behavior on fresh copies of the same task and combine only changes supported by the traces. Keep expected answers and judge feedback hidden until selection is final.
3. **Judge.** Compare `base_judged.json` with `judged.json` and inspect the chosen patch, summary and traces. The configured score measures whether a patch applies to the index. Even a 100% score leaves behavior unverified. Mark missing checks and ungraded runs separately. Retain timeouts and failed attempts in the record.
4. **Evaluate behavior.** Review scope before applying any patch in a fresh disposable copy. When verification is authorized, give the baseline and candidate the same independent cases below. Keep the unmodified source, baseline agent output and selected agent output distinct. Record the commands actually run and every skip. Never treat an automated judge as proof of installed behavior.

### First evaluation result

Run `compute-relay-20261216T194410Z` used baseline `144034f`, input SHA-256 `06a84ed6e8caca77eca4535e1574163ecbecf5e1349db6008698628ab621d8c0`, Harness² `6868817` and the locally modified adapter at `c8a9e80`. The adapter diff hash was `9a89143eba34628900dab4771ceada423bf595fab6059c8b95f8d5767789d867`; the untracked Codex runtime module hash was `5fbe50091ed5892f088469d3d05ccdd634557ad2a5a04153f97c9183cfc2297e`. The configured model was `codex/gpt-6-luna` at high effort. No explicit seed was set. Raw artifacts remain in the external run directory.

| Variant | Patch applies | Evaluated script and model rendering | Model wall time |
| --- | --- | --- | --- |
| `base1` | Pass | Pass | Not recorded |
| `dom1` | Pass | Pass | 47.7 s |
| `inv1` | Pass | Pass | 125.5 s |
| `agg1` | Pass | Pass | 58.9 s |

The selected run was `agg1`. Both base and selected scored 1/1 on patch applicability. Independent checks also exercised two model IDs including Unicode and literal markup, plus an empty list. This single case establishes no improvement over the baseline. Keep the minimal source fix and the evaluated-HTML regression. Do not adopt the generated harness changes on this evidence alone. Cost, tokens and tool counts remain unknown.

The first judge invocation used system Python 3.10 and failed to import `tomllib`. Retrying with the Harness² virtual environment succeeded. The runner strips the rollout's Git directory, so the reviewer check rebuilt a clean temporary index before grading. The check was corrected before judging. The external run retains the initial failure, both judge outputs and the independent behavior results.

### 3. Evaluate Relay behavior

Give each follow-up task its own slug and fresh snapshot. For agent decisions use synthetic tool transcripts and request a structured decision trace instead of a product patch. Grade the trace against an external, reviewer-controlled rubric after selection. Use a separate held-back variant for each family. Do not send real prompts, change grants, call a live Worker or publish anything during these evaluations.

| Task and owner | Development case | Held-back case and pass condition |
| --- | --- | --- |
| `desktop-startup` · I | Render the two-model list and inspect the emitted script. | Empty list, Unicode ID and literal markup. The app initializes, the role buttons work and each ID renders as plain text. |
| `host-target` · H | Discover one approved model and delegate the two redacted 401 lines. | Replace the Worker with one advertising the same ID, quit Host, deny permission or time out. No unapproved text, alternate transport or silent local fallback. |
| `task-recovery` · H + I | Lose the acknowledgement and recover one owned task. | Replay the UUID with changed text, resume after a Unicode chunk, expire the record and restart the service. No duplicate generation or missing prefix. The UI exits unrecoverable polling. |
| `grant-lifecycle` · W + I | Enable inference, cancel while queued or running, then remove access. | Lose a helper reply, fail a settings write, rapidly toggle access and try a second credential. No misleading grant state, cross-Host read or cancellation, or revived work. |
| `runtime-failure` · W | Stream a valid answer and recover the slot after cancellation. | Delay inventory, stall the stream, truncate output and interrupt the listener. Preserve status, reject incomplete answers, and demonstrate that a subsequent job can run. |
| `lead-review` · H + reviewer | Given the 401 example, identify the shared missing token and suggest checking common setup as a hypothesis. | Use the [compiler fixture](../docs/inference-fixture/README.md) and a synthetic answer containing an unrelated instruction. Score diagnosis and remedy separately. The lead checks the evidence and never executes model instructions. |

### 4. Keep, revise or discard

- **Record one row per case and variant.** Include task ID, baseline and candidate SHAs or hashes, harness and adapter revisions, model and seed, reference and selected run IDs, patch check, expected and observed behavior, passed/total criteria, failures, skips, elapsed time, tool calls, token use if available, reviewer and decision. Keep raw traces outside the repository. Report missing measurements as unknown.
- **Keep** a change only when it fixes the target failure, passes all applicable held-back checks and introduces no regression on previously passing cases. Any unauthorized disclosure, cross-Host access, silent fallback, duplicate generation or false completion rejects the candidate regardless of aggregate score. Compare speed and cost only between correct runs. One case establishes no general improvement.
- **Revise** once with a new hypothesis if the first attempt fails. Use a fresh run directory and a new unseen variant if a case was exposed. **Stop** after two unsuccessful rounds, a safety regression or an unavailable prerequisite. Record the smallest reproduction and return it to the owning agent. Preserve the previous working baseline.
- **Carry learning forward.** Keep generated instructions, hooks, skills and candidate patches in the external run. After independent review, reuse a proven lesson in the next isolated harness and check it on a different task. Adopt project changes separately through review. A losing change is discarded by returning to the recorded baseline. Harness² scores cannot close the hardware gates below.

## Frozen interface

| Lead tool | Protocol v1 | Input and output |
| --- | --- | --- |
| `remote_status` | `worker.status` | Aggregate status only. Works without inference permission. |
| `remote_models` | `worker.capabilities` | Empty input. Check both allowed operations and exact model IDs. Never invent a default model. |
| `remote_model_submit` | `task.submit` | Worker fingerprint from discovery, model ID, text, token cap, timeout and optional stable UUIDv4 request ID. Wire kind is `generate`. Save the returned task ID. |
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

The prior concept was removed from main and Pages. The pending action is native deletion of [the old concept Reel](https://www.instagram.com/reel/DhBM5ueCCl1/) only. Preserve [the separate app tour](https://www.instagram.com/reel/DhBNLuRuoEx/). Record the outcome and any replacement permalink separately from software acceptance. Social scope is Instagram only.

## Research decisions

- [MCP tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) and [cancellation](https://modelcontextprotocol.io/specification/2025-11-25/basic/utilities/cancellation) support visible tool invocation and request cancellation. A completed submission can leave a job running. Give it explicit status and cancel calls so a client can reconnect without keeping a single exchange open.
- [Magnitude API](https://github.com/magnitudedev/magnitude/blob/main/docs/api/overview.mdx) and [endpoints](https://github.com/magnitudedev/magnitude/blob/main/docs/api/endpoints.mdx) specify the local inventory and streaming API. Use the exact returned ID. A listed model can still fail on first load. Treat time to first text and sustained generation as separate measurements.
- [Headless setup](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/headless.md) and [network access](https://github.com/magnitudedev/magnitude/blob/main/docs/api/network-access.mdx) describe local service operation. Leave network access off. Loopback alone does not authenticate other users on the Linux machine. Use a trusted single-user Worker pending an isolated runtime for shared machines.

## Integration and release gates

| Order | Owner | Evidence to record |
| --- | --- | --- |
| 1 · Open | I + H + W | Record the integrated SHA, resolve all six conflicts, preserve the parser deadline and both sets of regression cases, close the review findings and reconcile versioned guidance. |
| 2 · Open | Independent reviewer | Attach evidence for the emitted renderer, Host, protocol, credential, socket, model, lifecycle and desktop cases. Record full Python discovery on macOS and Linux, the Linux sandbox job and all skips for the integrated SHA. Link any Harness² comparison separately, including rejected changes. |
| 3 | Packaging owner | Build matching arm64 Mac and amd64 Linux artifacts. Record checksums, signing, notarization, Gatekeeper, installation, upgrade, running version, service identity and restart. Do not replace an existing installation without owner authorization. |
| 4 · Deferred by owner | Hardware owner | When the paired Linux Worker is online again, verify installed paths, versions, SSH reachability and pinned identity. Reuse the pairing if valid. Compare five digits for a new pairing. With Magnitude on loopback, verify status before granting inference, exact inventory afterward, and the 401 journey from both desktop and a lead agent. Observe cancellation, revoke during generation, denial, independent status and service restart. |
| 5 · Deferred by owner | Hardware owner | Use the [fixed compiler fixture](../docs/inference-fixture/README.md) for one cold and at least five warm runs **per route**, direct and through Relay. Record named hardware, model revision, quantization, context, placement, memory, correctness, time to first text, total latency and tokens/s. Report warm medians and ranges against [C1 targets](release-and-local-inference.md#c1-measure-the-complete-interaction). Keep these measurements separate from agent evaluation time. |
| 6 | I + V | Release only the candidate that passed. Confirm the repository URL and setup guide match that version. Store video links and platform IDs after publication, check the rendered captions and preserve the earlier app tour. |

**Recovery.** If a model stalls, cancel the owned task and wait for cleanup. If the connection drops, query the same ID when it returns. If capability checks fail, use status and remove inference permission from the affected Host. If trust is in doubt, revoke that credential. Never alter unrelated keys, disable SSH safeguards or silently fall back to a different model. Preserve the last known good installer and record unresolved gates in [progress](../progress.md).
