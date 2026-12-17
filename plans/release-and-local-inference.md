# Compute Relay delivery plan

**Proposed on 13 December 2026.** Deliver two independently useful releases. First, a newcomer can download matching Host and Worker packages, pair them, and see exactly what their agent can use. Second, that user can submit a subtask from their Host agent to an approved Magnitude model running locally on the Worker machine and see streamed results. The second release earns its performance claims on named hardware.

The [project review](../docs/project-review-2026-12-13.md) records the starting evidence. The [Worker protocol](../docs/worker-protocol.md), [security work packages](../security-plan.md), [sandbox completion plan](sandbox-completion.md), and [installed operating model](../docs/host-worker-operating-model.md) govern implementation.

**Source checkpoint — 17 December 2026:** the bounded Linux text-handoff path is implemented across the private Worker task socket, Magnitude adapter, Host MCP/CLI and desktop UI. H (Host), W (Worker), and V (video) completed parallel source assignments. Focused source and desktop tests pass; the plan at [compact-model-handoff.md](compact-model-handoff.md) captures paths, contracts, ownership and acceptance. The paired Worker at the last check timed out on SSH, so a live model run, package acceptance, latency benchmark and public inference claim remain blocked. Existing installed releases stay status-only.

## Execution order and work packages

Use one coordinator and up to three concurrent agents for independent work. The coordinator owns contracts, shared-file integration, the progress record, and release decisions. Each agent gets one task, its base revision, writable files, acceptance checks, and explicit dependencies. Rotate a freed slot into independent review while other assignments continue. Use isolated worktrees from an agreed commit. The pairing and updater candidate includes uncommitted and untracked files, so a new worktree at HEAD alone does not contain it.

| Stage | Subagent 1 | Subagent 2 | Subagent 3 | Coordinator decision |
| --- | --- | --- | --- | --- |
| Baseline | A1 public guide: implemented, not independently reviewed | A2 package build workflow: source checks added, installed acceptance open | A3 MCP discovery: implemented, focused tests pass, not independently reviewed | Candidate provenance captured in progress record; resolve shared-file ownership before more edits |
| Source implementation | B2 Worker protocol, private task service/socket and tests: implemented | B3 Magnitude adapter and grant path: implemented | B4 Host MCP/CLI and desktop: implemented | Run independent review and cross-platform suites |
| Installed acceptance | B1 fixture ready; physical Worker benchmark pending | C1 live direct and Relay measurements pending | C2 matching packages and two-machine journey pending | Do not publish a working-inference claim until all gates pass |
| Integrated candidate | C1 direct and Relay measurements | C2 clean install and client journey | Independent whole-change review | Resolve discrepancies and identify the exact artifacts that passed |
| Pilot | Prepare reproducible demo and quick start | Triage voluntary trial results | Review fixes and reproduce affected journeys | Decide whether evidence supports wider distribution |

**Critical path.** Release A requires A1–A3 and installed acceptance. For release B, the hardware trial and the authenticated task boundary can proceed together. Usable hardware, approved model access, B2–B4 integration, and C1–C2 all precede a public inference claim. A blocked signing credential or unavailable Worker leaves local source, fixture, and simulated-transport work available.

**Dispatch and merge.** Give each implementer the relevant task below and the agreed interface examples. Ask for changed paths, exact test commands and results, compatibility effects, and unresolved items. Have a fresh reviewer inspect the diff against the acceptance criteria and code quality. Return defects to the owning implementer. Integrate reviewed changes in dependency order and run the combined tests. Track tasks by the IDs below, commit and evidence in the existing project ledger. Check prior sandbox task entries against actual code before reassigning them.

## Baseline selection

- [ ] Record the latest public tag and its assets, public default-branch revision, local HEAD and candidate diff, installed Host/Worker versions, launched paths, and Worker reachability. Preserve unrelated work. Identify which pairing and updater changes belong in the candidate before sharing a base with other agents.
- [ ] Recheck the installed capability response. The review observed a status timeout and a locally rejected agent-card call. Diagnose connectivity and package state separately. Use existing authorized recovery paths and synthetic workspaces. During installed tests, identify the running helper and service executable after restart.
- [ ] Record the source baseline with `python3 -B -m unittest discover -s tests -q`. Previous macOS review ran 326 tests with 26 skips. Record fresh counts and platform skips for the chosen revision.

## Release A — a reliable first installation

### A1. Match public instructions to downloadable packages

**Owner:** documentation subagent. Own the public README, versioned getting-started guidance and contributor instructions. Coordinate the later inference demo through the same owner.

- [ ] Compare the public release guide, public main, and candidate screens. At review time these represented v0.2.6 remote command/file access, eight-digit status-only pairing, and five-digit candidate pairing respectively. Describe the platform, permissions, pairing sequence, expected first result, and revocation steps for each version linked from the quick start.
- [ ] Put the stable download and its matching guide first. Label preview instructions by revision or candidate version. Add contributor setup, the existing test command, and a maintainer-verified private security contact or reporting route.
- [ ] **Pass when** a fresh reader can identify the access they grant before installation and reproduce the advertised flow using only that release's guide. Have A2 check the instructions against the packaged screens. Update the stable pointer when its new assets are actually available.

### A2. Verify installation and upgrade using release artifacts

Follow the [single-install setup plan](single-install-setup.md) for package identity, role-specific dependency installation and repair. A clean user machine must reach paired status using only the downloaded apps. Run the AI cases on the inference candidate.

**Owner:** packaging subagent. Own the packaging workflow, desktop build configuration, and packaging tests. Coordinate changes to lifecycle and the Linux helper with the coordinator.

- [ ] Build both platforms from the same candidate revision using the existing desktop build scripts. Record target, version, commit, artifact name, SHA-256 and signing identity. Preserve the prior downloadable artifacts for recovery. Recheck the previously recorded build-dependency findings against the actual lockfile.
- [ ] On Apple silicon, verify signature, notarization, Gatekeeper acceptance of a freshly downloaded artifact, launch from Applications, visible version and app restart. On a clean supported Linux installation, exercise the advertised GUI installation and upgrade from the documented prior version. Capture package-manager history on failure. Recheck the specific Mint removal symptom before promising that path.
- [ ] Restart the packaged Worker and desktop after upgrade. Verify executable paths, service readiness, pairing, successful status, Stop semantics, explicit credential revocation, and preservation of unrelated SSH settings. Exercise a failed or interrupted upgrade and the documented recovery. Use disposable installs for repeated installer tests and the physical Worker for final acceptance.
- [ ] **Pass when** the exact candidate artifacts complete the published journey on each advertised platform. Record simulated installs and CI source results separately. If one platform fails, correct the package or narrow the advertised support and repeat acceptance for the resulting release scope.

### A3. Make MCP discovery and desktop readiness truthful

**Owner:** Host subagent. Own MCP listing and call behavior in `compute_handoff.py`, the integration verifier in `app/relay_app.py`, the handoff skill, and focused Host tests.

- [ ] List only tools supported by the active capability contract. Installed status-only builds expose the status diagnostic; the source candidate conditionally exposes model/task tools after live capability discovery. Preserve typed unavailable responses for stale calls. Keep discovery bounded when the Worker is offline.
- [ ] Give the desktop distinct results for local bridge verification, pairing, live Worker response, and later inference readiness. An offline Worker should leave a working local integration usable for diagnosis. Refresh capability state when pairing, grants, or Worker readiness changes. Scope any capability cache to the applicable Worker and credential.
- [ ] **Pass when** tests cover discovery and direct legacy calls, paired/unpaired/offline states, and a change of Worker. Verify listing and status in a fresh supported client. Source inference discovery is implemented; verify it in the updated installed client.

## Release B — explain a selected build error on the Worker

### B1. Establish one usable configuration and one repeatable fixture

**Owner:** hardware and benchmark subagent. Own the synthetic fixture, benchmark procedure and result table. Reuse them for C1. Read actual runtime documentation for the version under test.

- [ ] Define a small compiler or build error with an unambiguous cause and expected corrective action. Use a fixed, non-sensitive input. Score both cause and remedy. Keep model download, runtime startup, and first generation as separate observations.
- [ ] On each available Worker platform, record CPU, GPUs, driver, free memory, storage type, runtime version, recommended quantization, served context and actual placement. Have the Worker owner select an approved model and account for its download size and memory budget. Run the fixture on CPU and each eligible GPU. Record fallback and its reason. Use the currently reachable Linux Worker first, then validate additional Worker operating systems as their Relay service and sandbox support become available.
- [ ] **Pass when** at least one supported configuration completes the fixture directly, reports its actual backend and fits its resource limits. If hardware is unavailable, continue B2–B4 against synthetic responses. If all configurations fail, record the limiting resource and change the model or tested hardware before making speed claims.

### B2. Complete the authenticated task boundary

**Owner:** Worker protocol subagent. Reuse Task 1 in the [sandbox completion plan](sandbox-completion.md). Own protocol, task service/socket and focused tests. The coordinator owns shared credential, lifecycle and package wiring. Check whether another branch already implements the service before writing it.

- [ ] Freeze a small shared contract before B3/B4 begin. Specify sanitized `models.list`; a text-generation task submitted with approved model ID, bounded input and output budget; task get/cancel; sequenced progress; typed terminal state; and one correlated final response. Give both agents the same success, offline, denied, truncated and cancelled examples. Define byte, context, deadline, concurrency and retention limits, retry behavior, and how a client retrieves final state after losing a connection.
- [ ] Route model operations through the existing forced-command identity and private Worker service. Bind grants, tasks, cancellation and results to the authenticated credential. Add Worker-local grant/revoke controls. Preserve existing status-only credentials and the ability to read approved aggregate status when the task service is stopped. Activate model discovery only after the runtime and its grant are ready.
- [ ] Enforce one active generation, bounded queueing, cleanup on Stop/revoke/deadline, and bounded storage. Record operational timings and counts with prompt and generated text excluded from default logs.
- [ ] **Pass when** existing status still works, a second Host cannot read or cancel the first Host's task, and an absent grant, stopped service, full queue, cancelled task, or unavailable model yields its documented result. Verify cancellation during active output and terminal cleanup on Linux. Keep unrelated project, Git, research, desktop and browser milestones on their existing plan.

### B3. Run Magnitude on the Worker machine and submit Host subtasks

**Owner:** inference implementer. Magnitude and every model stay on the machine running the Worker, regardless of whether that is Linux, macOS, or another platform supported by both Magnitude and a verified Compute Relay Worker package. Relay never downloads weights, moves inference to the Host, or combines memory across machines. Keep the model adapter and Worker protocol platform-neutral. Use each platform's existing Worker service, credential and isolation backend. Do not claim a platform works until its package and security boundary pass acceptance.

**Source implementation (2026-12-17):** Linux Worker service starts the private credential-checked task socket and loopback-only Magnitude HTTP adapter. The Worker owner can explicitly grant or revoke inference per Host. The service discovers exact model IDs, streams bounded text, checks grants during generation, and supports cancellation and typed failure. Focused tests pass. The Host MCP/CLI and desktop user flow now support capability discovery, exact model selection, bounded submission, incremental result polling and cancellation. No owner-installed Magnitude runtime or model has been reached for a live run; package acceptance, hardware measurement and non-Linux Worker support remain open. This source change does not make inference a released capability.

- [ ] Follow the [AI provisioning steps](single-install-setup.md#5-provision-local-ai-from-compute-relay). Reuse a compatible Magnitude service or install the verified runtime when the Worker owner selects AI. Let Magnitude acquire a suitable model after approval. Pairing alone never triggers a download or grants inference. Verify a real paired result and distinguish installation, service, model and permission failures.
- [ ] Keep Magnitude's inference API on Worker loopback. The platform-specific managed Worker broker calls it locally after checking the paired Host's stored inference and operation grants. The Host never receives Magnitude's API key or a routable model endpoint. Do not enable Magnitude's network listener for Relay. Confirm the inference process and model files are inaccessible to unauthorized local users and cannot bypass the Worker task sandbox on every supported platform.
- [ ] Discover model IDs, supported context and available capabilities from Magnitude. Use the exact recommended model configuration and its placement across GPU, RAM and disk. Remove dependence on legacy model-name GPU indices. Let Magnitude perform loading, kernel tuning, placement and supported acceleration. Relay only sends the selected model ID with a bounded subtask and budget.
- [ ] A submitted Host subtask creates one credential-owned Worker task. The Worker sends its prompt to the local Magnitude API, returns bounded sequenced text progress through the authenticated Worker protocol, and retains a typed terminal result for reconnect. Cancellation stops generation. Model errors, output truncation, expired grants, context overflow, and resource exhaustion fail explicitly. Do not launch project tools or execute model-generated commands in this first text-only integration.
- [ ] Keep one model warm only if Magnitude's service policy and measured memory behavior support it. Magnitude owns model load/unload and memory placement. Relay reports loading, busy and unavailable states, and applies queue/time/output limits. Model switching, downloads and device selection remain explicit Worker-owner actions.
- [ ] **Pass when** tests cover missing/stopped runtime, no model, successful discovery and completion, output streaming, disconnect/reconnect, duplicate request, cancellation, timeout, context error, revoked grant and model failure. Verify the Worker broker can reach Magnitude only over loopback. Complete an actual generation initiated from a paired Host on each platform advertised as supported.

### B4. Deliver Worker model choice and streamed subtask results to the Host agent

**Owner:** Host integration subagent, starting from accepted A3 changes. Own the Host transport, MCP/CLI adapters, desktop result presentation and focused Host tests. The coordinator serializes edits to shared app and Worker settings screens.

**Source implementation (2026-12-17):** Host model/task operations use the pinned SSH identity and fresh exact-model preflight. MCP tools are capability-gated; CLI commands expose models, submission from stdin, incremental status and cancellation. The desktop binds task operations to the selected Worker fingerprint, stores only a session task ID for reconnect, renders model text as text, and handles role/connection changes. Focused schema, transport, and desktop-security tests pass. The installed two-machine journey and live streamed result are still pending.

- [ ] Extend the pinned SSH transport for the new operations while retaining the status-specific timeout and frame bounds for status calls. Use the agreed progress framing and enforce request/task correlation and sequence. Coalesce updates within a bounded buffer so slow consumers cannot stall cleanup. Give clients without progress support the same final result.
- [ ] Present model readiness, selected backend, busy/loading state, first visible output, cancellation and final answer. Offer the text tool only when policy and runtime permit. Keep older Host/Worker combinations usable for status. A failed generation with partial text must remain visibly failed.
- [ ] **Pass when** a supported client displays text before generation ends, cancellation stops the Worker job, loss of connection has a deterministic outcome, and reconnection/retry cannot silently duplicate work. Verify with simulated frames first and then the installed two-machine path.

## Acceptance, rollout and adoption

### C1. Measure the complete interaction

- [ ] Use B1's fixture, model revision, quantization, context, input and output cap. Compare direct Worker inference with the full paired Host journey. Record one cold run and at least five warm runs per tested configuration. Document the cold reset method, cache state and power conditions. Keep failed and slower trials in the results.
- [ ] Report per-run time to first visible text, generated tokens/s, total elapsed time, peak RAM/VRAM where available, actual device, and answer correctness. Show warm median and range. Record the Host-observed delay separately from engine throughput. Repeat with a longer context to expose memory or latency regressions.
- [ ] The proposed interactive target is warm first visible text within two seconds and at least ten generated tokens/s on one named configuration with a correct diagnosis. Apply both targets to the reported warm medians and publish the range. A miss triggers investigation of load, prompt processing, transport buffering or decode speed according to the measurements.

### C2. Verify the release from the user's seat

- [ ] Run the full Python suite on both platforms and the Linux sandbox checks, then repeat A2 on the inference candidate built from the reviewed revision. Record source, package digest, installed version, running executable and issues separately. Repeat real pairing, grant, inventory, generation, cancel, revoke, stop/start and one status-only compatibility check.
- [ ] Have an independent reviewer follow the public guide and exercise keyboard-only setup, readable status changes, offline recovery and the agent's final response. If inference fails acceptance, keep capability advertisement disabled in the affected build and retain the verified status release as the public download.
- [ ] Switch release links and publish the two-screen demo only after the exact artifacts and demonstrated configuration pass. Include hardware, model, fixture and measurements. Prepare descriptive topics, a quick-start homepage, and contributor issues for hardware reports, fixtures and onboarding problems.
- [ ] Invite five independent developers with the target hardware to install, pair and complete the fixture using the public guide. Record voluntary completion, time to first answer, the first point of friction, and repeat use one week later. Proposed wider-launch threshold: four of five complete unaided. Fix the most common blocker, retest the affected journey and report the sample size.

**Completion evidence.** The coordinator links the reviewed revisions, test results, release-specific guides, artifact hashes, installed acceptance record, benchmark table, reproducible demo and pilot tally from the existing [progress record](../progress.md). Publish or contact external participants during the authorized rollout. Record unresolved hardware, signing or installed-package checks beside the milestone they block.
