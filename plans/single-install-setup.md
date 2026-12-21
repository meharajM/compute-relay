# Compute Relay master plan and implementation tracker

**19 December 2026 · Implementation in progress · Installed testing pending**

**Success means** someone with a supported Mac and Linux laptop downloads only Compute Relay on each computer. The desktop app detects existing components, installs anything missing for the selected role, starts the services and verifies the connection. A user who chooses local AI can get a first answer without finding another installer, cloning a repository, opening a terminal, editing configuration or knowing which model fits.

The first target is an Apple silicon Mac Host and a Linux amd64 Worker on the same trusted LAN. Keep Linux Host support. Qualify exact Ubuntu, Mint and Debian releases individually. Use the [hardware test plan](#hardware-acceptance-and-test-procedures) to record results. The last physical check stopped before SSH authentication. Recheck the actual installed builds before drawing conclusions.

## Implementation tracker

**18 December Mac pairing retest.** The Mac app was built and installed from `e5c72d0`. Its desktop backend started. The Worker answered ping, but TCP/22 and the Relay status request timed out before authentication. Check the Linux listener, firewall and return route, then retry fingerprint verification and Worker approval. Physical pairing and handoff remain open. See [the retest record](../progress.md#mac-pairing-retest--2026-12-18).

**18 December Worker firewall finding.** The Linux kernel log recorded UFW dropping TCP SYNs from the Mac to Worker port 22; the service listened and the local key scan matched. The five-digit code cannot appear until SSH verification and Worker request review succeed. On 19 December, local authorization added a peer-scoped rule; Host SSH authentication and mDNS request discovery then passed. Worker code review and fresh status remain open; see the [hardware retest](#run-record).

**19 December pairing-request UX.** The Host reached SSH and announced the request; a Worker screenshot showed the review action, but the two-minute window expired before it was opened and the Host continued to wait. **Source complete:** the request inbox now appears before Worker readiness, both screens show expiry timing, expired requests explain how to restart, and a stale review cannot be approved. The fingerprint check, five-digit comparison, explicit Worker approval and fresh Host status verification remain required. Full suite: 456 tests pass. Source Electron relaunched at 15:15:57 IST; its UI backend started and installed Worker service remained active. No fresh Host request has appeared yet in the current 120-second discovery watch. Complete a fresh physical pair; package/installed verification remains open.

**19 December source helper path.** The launched source app looked for `linux_worker_helper.py` at the checkout root, where it does not exist. The credential controls therefore failed before PolicyKit; the trusted installed helper is at `/opt/Compute Relay/resources/relay/linux_worker_helper.py`. An inference permission change was marked pending, so its previous outcome is uncertain. The source now selects a helper only after checking the root-owned file and parent chain; it never executes the checkout's writable helper as root. This enables source-run Host approval, inference removal and full revoke; it does not affect request discovery. Lifecycle (31), desktop security (50), and full suite (457) pass. The source app relaunched at 16:44 IST; a separate read-only check of the same resolver selected the installed helper. Explicit owner retry remains pending. Do not clear or revoke the saved grant automatically.

**18 December preview release.** [v0.2.19-preview.1](https://github.com/meharajM/compute-relay/releases/tag/v0.2.19-preview.1) contains the Mac and Linux builds from `d900de9`. [Source CI](https://github.com/meharajM/compute-relay/actions/runs/50281491902) and [package CI](https://github.com/meharajM/compute-relay/actions/runs/50281492098) passed. Clean Ubuntu installation and a Debian desktop upgrade and same-build reinstall passed in containers. The old relaunch prompt disappeared after upgrading. Physical Linux pairing, Worker handoff and signed release acceptance remain open.

**18 December physical-device UX follow-up.** This task is checking the latest `main` build on Linux Mint 22.2, including the installed desktop and Worker experience, then repairing confirmed regressions and checking Mac/shared paths. Keep package, running app/backend and Worker identities separate. The v0.2.19 baseline at `d900de9` had ten detached desktop backends. An isolated parent-death test reproduced the orphan listeners; source now passes the regression test. Installed package verification and Mac CI remain open.

**19 December Linux utility selection.** `SYS-01` checks existing Linux Mint options before building a duplicate cleaner. The community and upstream review selected the maintained Nexis AppImage for Mint 22 x86_64. Verify its published digest, install and launch it, then use its resource view and cleaner preview without running any deletion. Record the device baseline and install evidence in [progress](../progress.md#linux-system-utility-review-and-resource-baseline--2026-12-19).

**19 December background resource helper.** `SYS-02` checked for a safe automatic pause/reclaim option compatible with this Mint 22.2 Cinnamon/X11 desktop. The RAM-aware FrostByte project requires GNOME Shell, and systemd-oomd kills configured cgroups rather than pausing and restoring them. Installed Spry 0.7.0 as a CPU helper after verifying the official x64 release digest; enabled its per-user start-at-sign-in entry at the user's request. Spry does not reclaim app RAM. Current session status and limitations are recorded in [progress](../progress.md#linux-background-workload-helper--2026-12-19).

**18 December packaging regression check.** Source now binds the desktop archive to the installed manifest and checks packaged metadata in both platform builds. Automated checks cover mismatched archives and repeated identity reads. Keep physical Linux upgrade and relaunch acceptance open until observed on the device.

**18 December clean Linux install check.** A disposable Debian container exposed missing `libgbm1`. The package now declares it and the package checks require it. Verify clean installation and launch again with the rebuilt package. Physical hardware acceptance remains open.

The clean Ubuntu check exposed an incompatible OSS ALSA substitute. The package now prefers `libasound2t64` with `libasound2` as the fallback. System `python3` is already declared for the post-install script.

**18 December desktop identity fix.** [Source CI](https://github.com/meharajM/compute-relay/actions/runs/50255186537) passed at `167793c`. The Linux relaunch prompt compared Electron's virtual `app.asar` inode, which changed across reads of the same archive. Source now embeds the build commit in the packaged app and compares it with the installed manifest. Linux relaunch targets the installed executable. Version 0.2.19 is prepared in source. Verify a same-build reinstall and a real upgrade on physical Linux before promoting a signed release. See the [installation flow](../docs/host-worker-operating-model.md#desktop-installation-and-relaunch-flow).

**Start here.** [Researched implementation decisions](#implementation-decisions-for-the-remaining-work) · [First assignments](#first-work-session) · [Launch findings](#review-outcome) · [Evidence and external dependencies](#parallel-implementation-checkpoint) · [Luna handoff](#luna-handoff) · [Execution sequence](#execution-sequence) · [Work queue](#work-queue) · [Launch checklist](#launch-checklist) · [Detailed requirements](#implementation-order) · [Harness²](#google-harness2-workflow) · [Hardware cases](#hardware-acceptance-and-test-procedures) · [Run record](#run-record) · [Deferred work](#deferred-capabilities)

**18 December review — full launch withheld.** No signed candidate has passed acceptance. The immediate source priorities are reviewed package changes, isolation of the local model and recovery without replay. Resolve these in parallel, then prove a clean Mint setup, one verified Mac pairing and a no-op repeat with AI declined. Full acceptance also requires local model acquisition and a real, revocable handoff.

**18 December source checkpoint.** [Source CI](https://github.com/meharajM/compute-relay/actions/runs/50235506746) passed at `ff155de` after socket, package approval, receipt and OpenCode fixes. [Follow-up CI](https://github.com/meharajM/compute-relay/actions/runs/50235796479) passed at `b5c18f7`. The installed Mac preview predates those fixes. The [public prerelease](https://github.com/meharajM/compute-relay/releases/tag/v0.2.18-preview.1) was built from `b5c18f7` and lacks Mac notarization and a signed Linux release manifest. It is ineligible for promotion. Use the [new implementation decisions](#implementation-decisions-for-the-remaining-work) for open work.

**18 December preview checkpoint.** [CI](https://github.com/meharajM/compute-relay/actions/runs/50230041308) and [Mac/Linux packaging](https://github.com/meharajM/compute-relay/actions/runs/50230041685) passed on `afa550b`. The Mac preview was installed and launched. A Debian Docker install verified dependency resolution, executable libraries and packaged resources. The Linux device still timed out on SSH before authentication. Physical pairing and model handoff remain open, as do runtime identity isolation and signed release acceptance. See [the progress record](../progress.md#update-socket-and-refresh-safety--2026-12-18).

### Luna handoff

Paste this into GPT Luna at the repository root when resuming implementation from a clean context.

> Implement the Compute Relay milestone in `plans/single-install-setup.md` through RLY-23. Act as coordinator. Read `AGENTS.md`, `agent.json`, the project learning skill, the tracker, the relevant requirements and their test procedures. Inspect the actual checkout. Revalidate recorded evidence and resume the earliest open packet without repeating checks whose environment has not changed. This is an execution task. Keep implementing, testing, reviewing and fixing until the launch decision is supported or every remaining path has a specific external blocker.
>
> Use up to three parallel subagents with separate ownership. Resume RLY-03 using the [research and assignments](#first-work-session). Keep RLY-02 and RLY-04 open until the console and evaluator are available. Give each the dispatch template below. Integrate their work, obtain independent review, run the Google Harness² evaluation loop and verify the combined result. When a worker, tool or credential is unavailable, record what it blocks and immediately continue the next independent assignment. Preserve local edits. Keep this file as the only tracker.
>
> Deliver the graphical Mac Host and Linux Worker journey from clean downloads through verified pairing, optional local model setup, a real desktop, CLI and agent handoff, cancellation, revocation, repair and safe removal. Keep Linux Host support. Follow the launch checklist, including real hardware, signed downloads, rollback and an independent first-use test. Never count a simulation as installed evidence. Do not drop a failing platform, client or test to get a pass.
>
> Prepare the release materials and rehearse promotion privately. Stop before public release or pilot outreach unless separately authorized for RLY-24 or RLY-25. Keep NEXT work deferred. End with the decision, evidence for each claim, unresolved risks and the precise next action. A completed plan, merged diff, green CI job or successful preview is an intermediate result.

Use GPT Luna when selectable. Record the actual model used by each agent and evaluator. If Luna is unavailable, flag the affected evaluation and preserve its inputs. With fewer agents, execute the same assignments in sequence. A separate reviewer still has to verify the result. Never record self-review as independent acceptance.

### How to resume and track work

1. Read the [current evidence](#current-evidence) and claims below. Check local changes, the base SHA, upstream and each active assignment before restarting work. If an agent stopped, inspect its partial diff and last check before reassigning. Reconcile earlier decisions against the actual checkout. A new worktree includes committed files only. If this reviewed plan is still modified locally, preserve it and give agents the current text before dispatch. Do not stage unrelated files or let a clean checkout overwrite the tracker.
2. Each RLY or NEXT checkbox tracks one deliverable. The checkboxes under [implementation order](#implementation-order) and [verification](#delivery-and-verification) are its detailed requirements. A source packet can finish while installed checks stay open. For every requirement that spans both, name its source packet and installed case in the evidence row. Update each applicable box once its own outcome is demonstrated. Keep incomplete or blocked items unchecked and add a dated reason and next action.
3. Claim a packet by adding a row to the table below. Use **active**, **review**, **blocked**, **done** or **reopened**. Record an owner, base SHA, paths, dependency or failure, next action and sanitized evidence. Retain the first failure and link its retest. Close a packet only after independent review and the checks specified for that stage. Reopen affected entries when a changed contract, binary, grant, environment or test invalidates evidence.
4. Keep new priorities, work and decisions in this file. The [history](../progress.md) records dated lessons. Keep raw device logs and evaluation traces private. For hardware, copy only redacted outcomes into the [run record](#run-record) and link the applicable IDs from the packet row.
5. For each integrated change, check affected setup, protocol, README, site, agent instructions and release claims. Update only what changed. Review staged paths and commit and push the authorized scope through the coordinator. Record the resulting revision in the next checkpoint. Publishing a build, contacting pilot users and changing an owner's machine are distinct operations.

| Packet and date | State and owner | Base and files | Finding or next action | Evidence or retest |
| --- | --- | --- | --- | --- |
| RLY-00 · 18 Dec 2026 | done · coordinator | `c798909` · plan and references | Source and acceptance review integrated. | Three parallel reviews covering setup, handoff and acceptance. Offline Harness² selection only. |
| RLY-01 · 18 Dec 2026 | done · coordinator | `21d9953` · Mac, Linux and Docker baseline | Baseline recorded; all unavailable checks remain assigned below. | Mac source suite reported 424 tests and 27 skips; Linux focused suite 177 passed. Disposable Docker pairing and authenticated status passed. Full Docker Linux run hit container namespace limits. |
| RLY-02 · 18 Dec 2026 | blocked · hardware operator | Last Linux console v0.2.17, Mac preview `afa550b` | Recheck N1–N3 at the console, then N4. Preserve the saved pin. | Earlier Linux process predated reinstall. Mac TCP timed out before SSH authentication. Current Linux identity and route remain unknown. |
| RLY-03 · 18 Dec 2026 | active · coordinator | `167793c` · contracts and scope | Freeze the [consumer fixtures](#first-work-session) and confirm the [candidate matrix](#parallel-implementation-checkpoint). | Research complete. Consumer sign-off, first-install trust, supported images and resource limits remain open. |
| RLY-04 · 18–19 Dec 2026 | review · evaluator | External runs `compute-relay-role-20261217T200214Z` and `local-6a067b05-cx-agg1-s7` | Review the role-reconcile suggestion independently and continue with held-out cases. | The old run's 401 is retained. The new base patch scored 1/1 for applicability; Harness² produced no selected artifact, so its selected result is ungraded. The base and INV suggestions passed the independent behavior cases. |
| RLY-05 · 18 Dec 2026 | review · packaging | Build, promotion and manifests | Prove trusted graphical first install, restricted artifact storage and independent approval over exact bytes. | [Release prerequisites](#trusted-installation-and-release) remain unverified. The preview environment alone cannot restrict artifact readers. |
| RLY-06 · 18 Dec 2026 | review · desktop | `app/setup_operations.py`, desktop bridge | Reattach to one private journal, serialize mutations and make cancellation safe at each stage. | Operations disappear on exit. Separate the lifetime of the window from a package commit. |
| RLY-07 · 18 Dec 2026 | review · pairing | Discovery, pairing and transfer | Expire pending state, preserve the pin on address changes and finish the direct invitation. | SSH failure guidance changed. The active pairing is saved after status, but pending state can outlive review. |
| RLY-08 · 18 Dec 2026 | review · Linux | `worker_helper.py`, `lifecycle.py` | Test a pre-unpack check across all package paths and preserve uncertain service state. | `ff155de` checks empty approvals and changed simulations. Real transaction drift and stock Mint remain open. |
| RLY-09 · 18 Dec 2026 | review · runtime security | Broker, backend and setup probes | Prove [private serving, identity and teardown](#private-local-inference) before sending user text. | A broker exists outside the live call path. Direct loopback still bypasses it. |
| RLY-10 · 18 Dec 2026 | review · Worker | Registry, protocol, task service and socket | Reconcile orphaned approvals, negotiate lookup, verify drain ownership and confirm engine idle. | Lookup checks identity and permission generation in memory. Missing socket defers refresh. |
| RLY-11 · 18 Dec 2026 | review · Host | Host bridge, task schema and skill | Persist a private receipt before sending. Align CLI, MCP and desktop recovery, including peer version checks. | `ff155de` corrects the renderer replay path. Reload and process loss remain open. |
| RLY-12 · 18 Dec 2026 | review · desktop | Desktop backend, Electron and renderer | Show observed lifecycle state, resume interrupted operations and preserve accessible focus. | Reviewed Start exists. Test local network denial and recovery on installed builds. |
| RLY-13 · 18 Dec 2026 | review · integrator | Host/Worker discovery and setup | Exercise controlled success and denial, then rehearse clean Mint with a Mac. | Docker proved synthetic status. Physical SSH blocks RLY-21 but does not block source integration. |
| RLY-14 · 18 Dec 2026 | review · inference/Linux | Magnitude package, broker and desktop | Stage after consent, review dependencies before installation and finish approved model acquisition after 09. | Package verification exists. No end-to-end model download, load or real generation evidence. |
| RLY-15 · 18 Dec 2026 | review · client integration | Desktop, CLI and MCP | Run independent protocol transcripts, check actual client reloads and safely update config and skill together. | `ff155de` preserves OpenCode entries. Real client J1–J3 and [MCP compatibility](#receipts-and-real-agent-clients) remain open. |
| RLY-16 · 18–19 Dec 2026 | review · recovery | Updater, helper, lifecycle and UI | Recover abandoned drains and failed restarts. Expose exact-version repair and test safe removal. | Linux setup now reconciles a lost helper reply only when the read-only setup plan is ready and systemd reports active. Updater and other uncertain service states remain open. |
| RLY-17 · 18 Dec 2026 | review · coordinator and Worker reviewer | Through `167793c` · [CI evidence](#parallel-implementation-checkpoint) | Pin every socket peer role and repeat P1 on the final integrated revision with both Python versions. | Ubuntu regression fixed. All three source jobs passed. Signed acceptance remains separate. |
| RLY-18 · 18–19 Dec 2026 | active · evaluator | Harness² role-reconcile task, seed 7, k=1 | Continue the held-out evaluation families; do not infer a general improvement from one case. | One baseline patch scored 1/1 for applicability and passed the independent behavior checks. No adapted selection was produced; keep the score and selection outcome separate. |
| REL-01 · 19 Dec 2026 | done · coordinator | `0efb414` · desktop version 0.2.20 | Review Host and Worker flows across UI, API, discovery, helper, tests and package paths. Run the suite. Build Mac and Linux candidate packages; promote only if signing and independent acceptance of the exact bytes pass, otherwise install the Linux candidate locally. | Review found no regression; all 457 tests pass. [CI run 50483215988](https://github.com/meharajM/compute-relay/actions/runs/50483215988) built and verified both platform packages. Linux 0.2.20 is installed and launched locally; package SHA-256 is `9a91cfea942ffb778488a0810e400d584802b0fd8513104faf183e3cb7a1467b`. Public promotion remains open because signed exact-byte acceptance and physical two-device handoff are missing. |
| LOCAL-RUN · 19 Dec 2026 | active · coordinator | `74198ca` · Harness² `6868817`, Linux desktop and existing Worker | Keep the source fix separate from installed acceptance. Pair with the user's selected Host on another device when it is online; verify the packaged build and pairing there. | Source desktop was opened using a user-local Node 22.24.0 runtime. The source fix passes 455 tests. Harness² base patch scored 1/1; adapted selection is ungraded. The 0.2.20 Linux candidate from `0efb414` is now installed and launched; its build manifest verifies and the Worker service remains active. The other Host is not controlled in this session, so live pairing and acceptance remain open. |
| DEVICE-QA · 18 Dec 2026 | active · coordinator | `3923c97` · Mint 22.2 x86_64 | Build and install the latest main package, exercise installed Linux Host/Worker setup and status, verify backend cleanup and title fixes, and run cross-platform regression checks. | Parent-death leak and duplicate backend on window reopen reproduced; source fixes are pushed. Linux suite: 451 passed; Node suite: 4 passed. The final Mac regression and final package install/lifecycle checks remain open. Worker service remains active and untouched while idle state is uncertain. |
| SYS-01 · 19 Dec 2026 | review · coordinator | Mint 22.2 x86_64 · Nexis v2.16.2 | Check existing community options; install and use the best fit rather than duplicating it in Compute Relay. Review the resource metrics and cleaner preview. | Official AppImage digest matches GitHub release metadata; user launcher created and Nexis Dashboard window is open. App metrics and cleaner preview still need visual review. No cleanup has been run. |
| SYS-02 · 19 Dec 2026 | review · coordinator | Mint 22.2 x86_64 · Cinnamon/X11 | Select a compatible automatic resource helper and distinguish CPU pausing from RAM reclamation. | Spry 0.7.0 installed per-user from the official x64 archive after the published digest matched. It is running in Saver mode and starts at sign-in. Latest status: five `magnitude` processes are eased; no process is frozen. CPU was 18%, available RAM about 2.9 GiB, memory PSI `some avg10=0.01`, and I/O PSI `some/full avg10=4.42/3.58`. It does not free app memory. |

### Current evidence

- [x] **RLY-00 — Planning baseline.** Reviewed the repository at `c798909` with desktop metadata 0.2.17. The following source and historical observations establish starting points only.
- **RLY-01 evidence — Implementation baseline.** Source work started at `21d9953` and was integrated in `3447cde`. The Linux-focused Docker run covered 192 tests as an unprivileged user. The full local container run hit a Bubblewrap network namespace restriction. The [supported CI run and skips](#parallel-implementation-checkpoint) are recorded separately.
- [x] **Source** — [manifest generation](../scripts/generate-build-info.py) checks the checkout and selected packaged scripts. [Setup checks](../app/setup_checks.py) include read-only inventory. [The Linux helper](../packaging/linux/worker_helper.py) simulates an allowlisted package transaction. [Host timeout diagnostics and pkexec validation](https://github.com/meharajM/compute-relay/commit/c798909) are present. Repeat on the final integrated source in RLY-17.
- [x] **Source** — [failed Stop handling](../tests/test_desktop_security.py), the [single pairing action and key scan recovery](../progress.md#pairing-flow-clarification--2026-12-17), the [bounded task service](../app/task_service.py) and [fragmented LF/CRLF regressions](../tests/test_magnitude_backend.py) exist. Retest these paths when extending them.
- [x] **Historical simulation** — [Docker checks](../progress.md#local-docker-verification--2026-12-17) covered an isolated SSH route, restricted status, denial and discovery inside Docker. The setup used a tunnel and a simulated systemd check.
- **Earlier physical evidence** — On 18 December the Mac installation reported v0.2.17, commit `9e88c63`. A fresh status call timed out at TCP connection before authentication. This supersedes the [earlier Mac version observation](../progress.md#v0216-app-and-worker-connectivity-check--2026-12-17). The [separate Linux console record](../progress.md#linux-worker-upgrade-and-version-mismatch--2026-12-18) shows a v0.2.17 package and reopened window, local SSH reachability on port 22 and an older Worker process. It does not establish a working route from the Mac. The Linux v0.2.18 installation was canceled before authorization. A later read of the installed Mac bundle identified v0.2.18 arm64 at `afa550b`. Verify the running process separately.
- **Disposable integration evidence** — a fresh Colima container pair completed pinned Worker pairing and authenticated `worker.status` through the Host API. It did not use the physical Linux machine or test model inference.
- **Harness² evidence** — the role-reconcile task and checker controls pass selection checks. The Codex solver call returned 401 (revoked token), so there is no patch or Harness score. Do not treat this as a product evaluation.

### Decisions for implementation

The model grant and preview channel below are working assumptions pending owner feedback. Confirm their scope at RLY-03 and update A3, T4 or the promotion rules if the owner changes either decision. The owner explicitly authorized an attempt to publish for REL-01; promotion still requires every signed-candidate and exact-byte acceptance gate below.

| Question | Working decision and consequence |
| --- | --- |
| What goes first? | Start with the current builds and capture their failures before changing the machines. Work on the shared contract and simulated failures in parallel. Separate first pairing from reconnect and a live status sample from a live model answer. |
| Which permission does a download confer? | None. The Worker owner approves model acquisition separately. The existing per-Host inference grant covers current and future exposed models. Disclose the full scope before granting. A narrower policy would require registry, protocol, UI and A3/T4 changes together. |
| What runs after logout? | The enabled Worker service may persist. Owner-session AI may require sign-in. Qualify unattended AI separately with an explicit opt-in. A stopped task service can still leave approved aggregate status available over SSH until revocation. |
| What can ship? | [Packaging](../.github/workflows/desktop-package-smoke.yml) and [promotion](../.github/workflows/promote-candidate.yml) are separate. Keep new qualification builds private and all previews ineligible for promotion. The existing public prerelease is historical test material. Require signed native artifacts, verified independent acceptance of the exact bytes and explicit release authorization. |
| What if an acknowledgement is lost? | Recover an existing task using its original verified target and credential. If the ID is unknown, a lookup must be read-only. A retention timer alone cannot establish that the Worker process survived. An indeterminate result requires explicit review before any new generation. |

### Parallel work rules

- **Ownership** — use separate worktrees from one reviewed commit when available, otherwise enforce disjoint files in the shared workspace. Give one writer each to the desktop backend and renderer, Linux helper, Host bridge, credential registry and build workflow. The packet editing a module owns its matching tests. Hand overlapping edits back to that owner, including shared mocks, docs and package wiring. Serialize writes to `app/relay_app.py` and `tests/test_desktop_security.py` through the desktop integrator. Only the hardware operator changes the test pair.
- **Coordination** — agents return a diff or a reviewed local commit for their own paths. No independent pushes, tags, deployments or tracker edits. Integrate in dependency order. Recheck consumers after merging shared contracts. Reject unrelated edits, preserve local work and send failures back to the owner with the smallest reproduction. A fresh reviewer checks behavior, denied paths, data preservation and rollback.
- **Blocked work** — release a blocked agent's slot. Continue disjoint packets with explicit fixtures. Record real evidence as pending. If a shared interface must change, pause its consumers, document the change here, update producer and consumer fixtures together, then resume. Run the smallest affected checks before full integration.

**Dispatch template**

```text
Packet / base SHA / model / owner:
Prerequisites satisfied and relevant decision:
Writable files including tests / shared files owned by others:
Inputs, fixtures and expected outputs:
First failing case / implementation steps / required denied paths:
Focused checks, hardware case IDs and review criteria:
Return changed paths, evidence, skipped checks, residual risks, rollback and next dependency.
```

### Execution sequence

The **after** clauses in the [work queue](#work-queue) control completion. This table shows which work to start when a slot opens. A wave does not have to finish before its successors start.

| When ready | Assign in parallel | Coordinator checks before integration |
| --- | --- | --- |
| RLY-01 recorded | 02 existing pair, 03 shared contracts, 04 evaluation baseline | Keep the original machines unchanged. A blocked console or evaluator frees a slot. |
| 03 reviewed | Continue 06 then 08, 09, and 10 then 11 in three slots. Start 05 and 07 as slots free up. | The coordinator checks release prerequisites early. The [first experiments](#first-work-session) can use isolated contract fixtures during 03. |
| 06 or 10 integrated | Start 08 and 12 after 06, and 11 after 10, within the slot limit. | Exercise producers and consumers together. Keep previews in restricted storage. |
| Producers integrated | 13 status after 05/07/08/12, 14 AI after 06/08/09, 15 clients after 11/12, 16 recovery after 05/06/08 | Serialize 13 and 15 edits to the desktop. Serialize 08/13/14/16 helper edits. Integrate real 14 results into 15 before 17. |
| Source paths converge | 17 combined checks, 18 independent evaluation starting as early as 04, staged guide and release rehearsal | Feed regressions back to the owner. Repeat 17 after the last accepted fix. Use synthetic release records for 18. |
| 17 and 18 reviewed | 19 signed candidate → 20 disposable installs → 21 physical status → 22 physical handoff → 23 independent acceptance | 21 also needs 02. Prepare fixtures, guides and reviewers early. Keep these acceptance steps in order. |
| Decision recorded | 24 publication when authorized → 25 voluntary pilot when authorized | Verify the exact accepted downloads before outreach. Keep wider rollout a separate decision. |

**If work stops mid-session**, finish safe cleanup first. In the packet row record the integrated SHA, unmerged worktree or branch and owner, last command and result, first remaining failure, next executable check and which packets can still run. On resume, inspect those changes and recheck the failed condition before trusting any old status. Continue independent source work while device access is pending.

### How to test each change

1. **Reproduce.** The packet owner reads the affected callers, tests and detailed checkboxes. Record the smallest failing test or observed unmet requirement on the starting SHA. For an already working path, preserve the passing behavior and add coverage only where missing.
2. **Fix and verify.** Run the focused tests named in the packet, including the nearest denial, interruption and recovery cases. Verify effects as well as messages. For example, a changed pairing must send zero task data to the new Worker, and repeat setup must perform zero extra installations. Capture command, platform, counts, exit status and first failure.
3. **Review and integrate.** A different reviewer checks the diff, reproduces the failure when safe and reruns the regression. Inspect new skips, disabled assertions, changed expectations and dropped cases against the baseline. Merge the smallest complete fix, then rerun affected producer and consumer tests together. Reopen dependencies on a regression.
4. **Verify the combined revision.** At RLY-17 run the following from a clean repository root on each platform. Require Node for emitted UI behavior. Run the extra Linux command in the dedicated sandbox environment. Check the [CI jobs](../.github/workflows/tests.yml) for this SHA through completion. A queued, canceled or unrelated green run supplies no pass.

```sh
set -e
python3 -B -m py_compile compute_handoff.py compute_relay_worker.py doctor.py
node --check desktop-app/main.js
node --check desktop-app/preload.js
python3 -B -m unittest tests.test_desktop_security -v
python3 -B -m unittest discover -s tests -v
```

```sh
# Linux isolation job only. Verify the namespace probe and zero skips.
python3 -B -m unittest tests.test_sandbox_runtime -v
```

Compare discovered counts, errors, failures and named skips with RLY-01. Require each platform-specific check to pass on its intended platform. Keep CI policy adjustments confined to disposable runners. The installed systems must work under normal policy. For intermittent failures retain the failed run, isolate the trigger, fix it and repeat the original conditions plus a clean run. A retry alone cannot close a defect. The two-round limit in Harness² applies only to an optimization experiment. Continue product fixes and regression testing independently.

### Work queue

Each packet lists its prerequisites. Packets on the same line of work can use fixtures while waiting for a producer. Close them only against the agreed interface. Test names below are suffixes of `tests/test_<name>.py`. From the repository root use, for example, `python3 -B -m unittest tests.test_lifecycle tests.test_linux_worker_helper -v`. Record platform skips. Run the full matrix in P1.

#### Establish the baseline

- [x] **RLY-01 · Coordinator · done 18 Dec 2026.** Recorded the source and Docker baseline and the [subsequent CI evidence](#parallel-implementation-checkpoint). Physical access, stock-policy graphical installation, signing and real model runs remain separate checks.
- [ ] **RLY-02 · Hardware operator · after RLY-01.** Follow N1–N4 using existing installations, preserve configuration and establish the first failing layer. Keep one row per device and version. If SSH fails, inspect listener, route, permission, firewall and return path locally before attempting pairing repair. A missing pairing or broken install is a recorded starting condition. Never require a successful old installation to begin recovery. Close after documenting the baseline and recovery route, with fresh authenticated status still required at RLY-21.
- [ ] **RLY-03 · Contract owner · after RLY-01.** Freeze the [setup contract](#setup-contract), [text handoff](#current-text-handoff-contract) and interfaces below. Specify the first supported Mac and Mint combinations and list remaining distributions as unqualified. Add shared, synthetic success and denial examples to the respective test fixtures. Have desktop, Linux and Host owners confirm they can consume them. Record the version and affected consumers here. Freeze the [launch scope](#launch-checklist) and enumerate each required configuration and test variant before results are known. Use the disclosed defaults above for reversible work. Escalate only a material unresolved decision and continue unaffected work.
- [ ] **RLY-04 · Evaluator · after RLY-01.** Prepare the [Harness² task](#google-harness2-workflow) for ambiguous Worker startup. Freeze an unchanged snapshot, evaluator and held-back cases. Confirm the intended task is selected, establish a reference result and record failures before comparing variants. This evaluation can run outside the source worktrees. If the runner is missing, prepare the fixtures and continue source work and preview tests. Keep the required evaluation open.

#### Contracts to freeze in RLY-03

| Boundary | Producer and consumer | Required examples and invariants |
| --- | --- | --- |
| Component inspection | Setup → desktop and installer checks | Stable component ID, role, observed state, version, readiness, action, estimated bytes or unknown, privilege and safe reason. Test missing, compatible, declined, stopped, unsupported and inconclusive states. Discovery must have no side effects. |
| Local operations | Desktop → setup → protected helper | Bind opaque operation ID, revision, initiating session, selected use, build and approved changes. The helper independently validates fixed actions. Return stage, bounded progress, cancellation state, safe error and observed result. Fixture a lost response, changed inputs, stale event and resume after crash. |
| Identity and lifecycle | Linux and pairing → desktop and Host | Report requested versus observed service state, readiness, verified endpoint, pin and authorization separately. A stale beacon never commits a target. Unknown state cannot authorize a restart. Test missing files with active PID and failed Stop. |
| Runtime and grants | AI setup → Worker broker → Host | Provide a verified owner, instance identity, local transport, exact model IDs, grant generation and capability result. Do not expose owner paths or management tokens. Show denial before approval, listener replacement, stale grant and approved empty inventory. |
| Task recovery | Worker ↔ Host ↔ desktop, CLI and MCP | Preserve protocol v1 framing and existing status. Correlate request, task, target, grant, cursor, terminal state and cleanup. Negotiate any new operation explicitly and deny unsupported requests. Exercise identical retry, changed payload, lost reply, restart and revocation. |

#### Build the status path and text handoff

- [ ] **RLY-05 · Packaging · after RLY-03.** Own `desktop-app/package*.json`, `electron-builder.config.js`, `scripts/`, `app/build_info.py`, the DEB hook and package workflow. Implement [package requirements](#1-make-the-release-reproducible). Resolve DEB versus helper ownership with RLY-08. Extend manifest coverage to required runtime, skills and helpers. Separate generating preview artifacts from promoting existing signed hashes. Reject missing or substituted assets, reused tags, wrong publishers and changed commits. Check `build_info`, `packaging_config` and extracted payloads. Defer native proof to P2–P4.
- [ ] **RLY-06 · Setup · after RLY-03.** Own `app/setup_checks.py`, `app/config_io.py` and the smallest operation coordinator needed for [setup and repair](#2-add-one-shared-setup-and-repair-flow). Compute the change list from observations, serialize writers, persist private checkpoints and re-probe after every side effect. Test no-op repeat, package lock, stale approval, invalid preferences, concurrent edits, interrupted write and cancellation at each boundary. Check `setup_checks`, `setup`, `app_config` and MIX-01/02 with fake providers. Deliver an operation interface RLY-12 can drive without privilege.
- [ ] **RLY-07 · Pairing · after RLY-03.** Own `app/discovery.py`, `app/pairing.py` and `app/pairing_transfer.py`. Implement [connection recovery](#4-make-connectivity-diagnosable-from-both-screens). Deduplicate candidates, verify a changed address before saving, and support a temporary invitation when multicast fails. Reuse the same comparison and approval. Reject expired, replayed, mismatched or unsupported routes. Keep the old pairing until authenticated status succeeds. Check `discovery`, `pairing`, `pairing_transfer` and MIX-03. Hand route errors to RLY-12.
- [ ] **RLY-08 · Linux · after RLY-03 and RLY-06.** Own `packaging/linux/worker_helper.py`, `app/lifecycle.py`, `app/sandbox_runtime.py` and `app/sandbox_policy.py`. Revalidate package plans as root. Preserve existing SSH policy, restrict any prior Relay account before package installation and verify the actual service, socket and sandbox. Replace ambiguous boolean observations with explicit unknown state. Reconcile a slow Start before rollback and avoid restarting a healthy service. Persist deliberate Stop. Check `linux_worker_helper`, `lifecycle`, `sandbox_runtime`, including OpenSSH 9.2 and failed authorization. Require [all Linux criteria](#3-provision-and-verify-the-linux-worker) on the installed path later.
- [ ] **RLY-09 · Runtime identity · after RLY-03.** Own `app/magnitude_broker.py`, `app/setup_ai.py` and `app/magnitude_backend.py`. Coordinate protected binding and desktop calls with the Linux and desktop owners. Establish how the restricted service can verify the selected owner and actual serving process through connection and use. Prove the managed isolated instance first. Reuse an existing provider only if it satisfies the same constraints. Record the supported mechanism and why other local users cannot substitute or access it. Block prompts if this cannot be demonstrated. Exercise endpoint takeover, restart and proxy/redirect denial with `setup_ai` and `magnitude_backend`. MIX-06 must withhold text. No automatic acquisition until this design passes review.
- [ ] **RLY-10 · Worker tasks · after RLY-03.** Own `app/worker_credentials.py`, `app/worker_protocol.py`, `app/task_service.py` and `app/task_socket.py`. Keep status independent. Recheck grants and epochs, reject mismatched peers and enforce byte, queue, deadline and retention limits. Specify an authenticated read-only receipt lookup for a lost acknowledgement, scoped to the original credential, grant and request. On a missing or expired record, return an uncertain outcome without starting work. Preserve compatibility with older status-only peers. Check `worker_credentials`, `worker_protocol`, `model_task_service`, `worker_service_status_only` and T1–T6 using a controlled backend. Confirm physical engine idle separately.
- [ ] **RLY-11 · Host transport · after RLY-03 and RLY-10.** Own `compute_handoff.py`, `app/host_inference.py`, `app/host_session.py` and `skills/compute-handoff/`. Bind CLI and MCP poll/cancel to the original fingerprint as well as task ID. Check the active pairing and session before transport. Use a negotiated receipt lookup after a lost submit response. On unsupported peers, return uncertainty instead of replaying. Bound Unicode progress, reject wrong IDs and keep valid controls usable during inventory outages. Update J2/J3 and client examples through the coordinator at cutover. Check `host_inference`, `host_status_transport`, `host_handoff_recovery` and `compute_relay` for D1–D4, T3 and R1/R2.
- [ ] **RLY-12 · Desktop setup · after RLY-06.** Own `app/relay_app.py`, `desktop-app/main.js`, `desktop-app/preload.js`, `tests/test_desktop_security.py` and desktop interaction tests. Connect the authenticated local routes to reviewed setup actions. Display changes, progress, cancellation and retry. Provide backend-independent startup recovery. Preserve focus, accessible announcements and redacted diagnostics. Exercise emitted JavaScript, denied origins, duplicate clicks, read-only paths, role switches and stale replies with `desktop_security` and `desktop`. Keep only one pairing action per discovered Worker.
- [ ] **RLY-13 · Status integration · after RLY-05, RLY-07, RLY-08 and RLY-12.** Desktop integrator connects the Linux and pairing results, including listener, return route, pending review, pin and authenticated status. Linux owner handles any fixed helper changes for a supported scoped firewall exception. Close source integration after exercising the complete status path and its denied cases with controlled providers. Rehearse on a clean disposable Mint desktop and Mac with an early nonpublishing build as soon as available. Demonstrate setup, pairing, Stop/Start, preserved SSH and zero changes on repeat. Record exact artifacts and INSTALL-01/02/05 findings. Track an unavailable rehearsal under RLY-20. Always repeat on the signed pair there. RLY-13 never needs the later RLY-19 build to close.
- [ ] **RLY-14 · AI setup · after RLY-06, RLY-08 and RLY-09.** Runtime owner implements [local AI provisioning](#5-provision-local-ai-from-compute-relay). Linux owner alone writes the fixed installer action in the helper. Reuse a verified service or verify and stage the approved package. Obtain informed model approval, handle interruptions, prove loading and execute a visible local sample. Preserve existing weights and status when AI fails. Exercise `setup_ai`, `magnitude_backend`, `setup_checks` and `linux_worker_helper`, including 64-ID limits, cold loads, revoked access, low disk, incompatible models and MIX-04/06. The clean-machine proof belongs to RLY-20/22.
- [ ] **RLY-15 · Desktop handoff and clients · after RLY-11 and RLY-12.** Desktop integrator owns `integrate_agent` and the model screen. Integrate RLY-14 when available. Follow [Host setup](#6-finish-host-and-agent-setup). Bind model, exact text and task controls to the current target. Recover sequenced output, render it as plain text and stop polling on unrecoverable state. Separate file configuration, bridge startup, tool discovery and actual client use. Fixture each offered client, malformed/managed files, rollback of owned entries and access changes. Check `app_config`, `desktop_security` and `host_handoff_recovery`. Leave actual client qualification to J3.
- [ ] **RLY-16 · Repair and removal · after RLY-05, RLY-06 and RLY-08.** Recovery owner edits `app/release_update.py` and `tests/test_release_update.py`. Route helper and UI changes through their owners. Implement [distinct recovery paths](#7-protect-upgrades-repair-and-removal) for a damaged current version, missing package, interrupted upgrade and removal. Reconcile a running process with missing files before any restart. Block unsafe schema rollback, retain Stop and never restore a revoked grant. Check `release_update`, `packaging_config` and `linux_worker_helper` with both peer orders and MIX-05. Schedule changes to the helper after any RLY-14 edits.

#### Validate and deliver

- [ ] **RLY-17 · Integration and security · after RLY-13–16.** The v0.2.19 preview was built at `d900de9` and passed package checks. The earlier v0.2.18 preview predates the relaunch fix. Close the source defects in the [review findings](#launch-blockers-and-fixes) and collect fresh integration evidence before freezing a candidate. Leave signed artifact, installation and independent acceptance evidence to RLY-19–23. Audit each [required boundary](#required-for-this-milestone), including old HTTP, MCP, CLI and disabled task paths. Confirm no privilege or unrestricted fallback. Run P1 on the final integrated SHA, Electron syntax and evaluated renderer checks, packaged dependency review and the no-skip Linux sandbox job in [CI](../.github/workflows/tests.yml). The sandbox job passed on `3447cde`; reproduce the [Docker baseline](../progress.md#local-docker-verification--2026-12-17) in isolated accounts with synthetic fixtures where useful. Record simulated services and policy exceptions. Resolve release-blocking failures and rerun affected suites. Integrate the packaged skill, client configuration, support matrix, notices and version metadata before the final P1 run. Stage the versioned first-use guide, release notes, troubleshooting, site and update instructions privately for RLY-20/23. Prepare the documentation corrections listed under RLY-24 now. Rehearse the [launch checklist](#launch-checklist) without changing the public channel.
- [ ] **RLY-18 · Independent evaluator · after RLY-04, alongside RLY-05–17.** Use simulated artifact and acceptance records for the release decision exercise before real packaging. Run each applicable [evaluation family](#3-evaluate-relay-behavior) against frozen copies, with a separate reviewer controlling held-back variants. Record baseline versus candidate outcomes and keep, revise or discard decisions. Feed adopted fixes back through their source packet and repeat RLY-17 on the final SHA. Record any unavailable evaluation, its effect and the pending retest. Keep missing required evidence open. A high score cannot authorize a release.
- [ ] **RLY-19 · Candidate packaging · after RLY-17 and RLY-18.** Freeze a clean source SHA, unique version, matrix and compatible recovery build. Follow P2 with native arm64 Mac DMG and updater ZIP plus Linux amd64 DEB. Capture trusted digests, signing and notarization evidence, inventory, notices and the running build identification method. Download the staged artifacts again, verify and retain the same bytes through acceptance. Untrusted artifacts cannot qualify.
- [ ] **RLY-20 · Disposable systems · after RLY-19.** Use separate Mac, Linux and paired fixtures. Parallelize across operators when available. Execute P3/P4, S1–S3, 46 INSTALL variants (01a through 09c) and six MIX cases per applicable configuration. Reserve the 47th, INSTALL-09d, for the independent first-use test in RLY-23. Run destructive, overload, expiry, bad-identity and fault injection variants here, never on the owner's only working pair. Include all affected A/D/J/T/R cases. Record pass, failure, blocked or justified N/A for each variant. A skipped required case blocks its claim. Restore disposable fixtures and prove recovery before touching the physical pair.
- [ ] **RLY-21 · Physical status · after RLY-02 and RLY-20.** Owner checks recovery and console access, then approves any installation. Repeat N1–N4, the applicable P3 journey and safe S1–S2 observations on the exact artifacts under normal OS policy. Keep invasive isolation checks on disposable systems. Compare running identities, pair or reconnect, repeat setup and verify status with AI declined. Use a temporary profile for fresh-pair tests. Confirm unrelated SSH survives. Record any blocker at its actual layer and carry out C2 even if the session ends here.
- [ ] **RLY-22 · Physical AI and recovery · after RLY-21.** Prove M1–M3, A1–A4, D1–D4 and J1–J3, with suitable disposable fixtures for negative cases. Include each client/version to be advertised. Confirm safe T/R paths on hardware, especially cancellation to actual engine idle, revocation and reconnection. Match each disruptive variant to RLY-20 evidence. Run B1–B3 on eligible configurations. Complete C2 on every exit. Record correctness, resource usage and speed separately.
- [ ] **RLY-23 · Independent acceptance · after RLY-20–22.** A first-time user completes INSTALL-09d on fresh disposable desktops using the signed downloads and staged guide, with keyboard and screen-reader checks. Include repair of a missing dependency. An independent reviewer reconciles the [launch checklist](#launch-checklist) against the frozen matrix and records the decision before publication. Check C1 and C2 and the [release criteria](#release-decision). Record separate verdicts for status, desktop AI, CLI, each external client, each platform, performance and distribution. Any unresolved security or data-loss failure blocks its release. A partial result must state exactly what worked and what remains disabled.
- [ ] **RLY-24 · Release owner · after RLY-23 and authorization.** Publish the reviewed README, versioned setup, site, agent guide, in-app update feeds and troubleshooting together with the accepted build. The staged documentation must correct the older status-only diagram in `docs/architecture.md`, distinguish active protocol limits from future operations in `docs/worker-protocol.md` and retain the registry and service-home distinction in `docs/host-worker-operating-model.md`. Promote only the P2 hashes approved in C1. Complete [public verification and recovery](#launch-checklist) before recording RELEASED.
- [ ] **RLY-25 · Pilot owner · after RLY-24 and authorization.** Use the [pilot criteria](#release-and-pilot-evidence) for a separately authorized voluntary trial. Record the denominator, unaided completion, time and common failure. Prioritize the largest observed blocker before wider rollout and rerun its acceptance paths. Keep pilot data private.

**Coverage index.** N1–N4 establish the starting point. P1–P4, S1–S3, M1–M3, A1–A4, D1–D4, J1–J3, T1–T6, R1–R6, B1–B3 and C1–C2 supply 38 further checks. Adding 47 INSTALL variants and six MIX cases gives 95 named cases before platform, client and retry variants. The [case catalog](#installation-case-catalog) and [run tables](#run-record) are part of this tracker.

## Completion order and scope decisions

The [work queue](#work-queue) sets the execution order. The sections below give the complete requirements and acceptance procedures for those assignments. The [progress record](../progress.md) preserves historical evidence and the [operating model](../docs/host-worker-operating-model.md) describes current behavior. Research remains in [the resource-sharing report](../docs/research/mac-linux-resource-sharing.md).

### Planning and tracking rules

Follow [agent.json](../agent.json) for new features, improvements, implementation work and tests. Tell the user when new work is added or priorities change. Compare it with the existing plan, resolve contradictions and identify prerequisites before assigning its place in the completion order.

Use checkboxes for implementation and acceptance. Mark an item complete only with evidence, keeping source work and installed verification distinct. Remove obsolete items after recording the decision. Keep blockers and deferred work here. Update affected documentation and links in the same change, then review, commit and push authorized changes.

| Order | Work | Exit and parallel work |
| --- | --- | --- |
| 1 | Establish the current Mac and Linux baseline using N1–N4. | Record package and running identities and the failing layer. Source checks and preview packaging can proceed independently. |
| 2 | Finish reproducible packages and the shared setup contract, including the restricted identity and lifecycle. | Run packaging and security checks on disposable systems. Linux provisioning, discovery and AI setup can be developed independently against the same contract. |
| 3 | Complete Worker setup, pairing and verified local AI provisioning, then Host and agent handoff. | Prove status without AI first. Verify real generation and cancellation with an approved model. Agent configuration and desktop recovery can be tested with fixtures in parallel. |
| 4 | Run installed hardware acceptance and failure tests. | Follow the catalog below, including INSTALL-01–09, isolation, revocation, recovery and benchmarks. Record platform skips and exact artifact identities. |
| 5 | Review and release the verified pair. | Require independent review, matching signed artifacts and a public-guide walkthrough. Measure pilot adoption before wider promotion. |

**Trust decision.** Require fresh restricted pairing for legacy owner-account connections. Preserve unrelated SSH settings and keys. Support verified upgrades between compatible restricted builds, with explicit recovery for unsupported versions. No silent legacy conversion or unrestricted fallback. This resolves the earlier conflict between clean-only security work and general upgrade proposals.

**Scope decision.** The current milestone is a Mac Host and Linux Worker for bounded text generation. Linux Host support remains. A saved pairing, a running process or a passing source test alone cannot establish installed readiness. Broader task execution stays in the deferred section below.

**Windows scope decision · 21 December 2026.** The user requested both Windows Host and Worker roles, with one active role per computer. The first engineering target is Windows x64, with the exact Windows edition/build pinned before release qualification. Existing macOS/Linux Host and Linux Worker behavior stays in its current acceptance matrix. Windows is not currently supported: source now has Windows Host storage, ACL, OpenSSH client, bounded pipes and DNS-SD code, plus an x64 NSIS build path and an install/reinstall CI job, but that package path has not yet passed hosted CI or installed pairing. The Worker role remains unavailable on Windows and needs its own service, SSH dispatch and task-boundary design. Magnitude's upstream FAQ lists Windows, but that does not establish Relay's owner-bound broker, service identity or isolation there.

### Windows Host and Worker workstream

This work is ordered after the existing shared Host/pairing contracts are stable enough to serve as the compatibility baseline. It does not close or weaken Linux acceptance. Use separate Windows-native service and helper code; do not route Windows Worker operations through the Linux helper.

- [x] **WIN-01 · Windows architecture and CI · done for the hosted smoke baseline.** The `windows-2025` x64 job compiles/imports the backend, launches the Host and queries its authenticated local state, checks Windows locks/manifests, config/SSH paths, current-user ACL operations and Electron build identity. Run `50748158628` fixed a symlinked-manifest status mismatch; run `50749674110` passed startup and platform regressions; run `50751973987` passed the real Windows ACL integration test plus Ubuntu, macOS and sandbox checks. The physical Windows edition/build and release signing identity remain release prerequisites tracked under WIN-05.
- [ ] **WIN-02 · Windows Host · active after WIN-01.** Implement in this order: (1) move Relay config and private Host identity into Windows user-data locations with reviewed ACL checks; (2) resolve the installed OpenSSH client/key tools and replace POSIX-only SSH pipe, timeout and process handling with a bounded Windows path; (3) publish the existing pairing TXT record through a Windows DNS-SD provider that the Linux Worker's Avahi browser can discover; (4) stage the pinned Windows Python runtime and produce a Windows x64 NSIS package with build-manifest identity; (5) add Windows package/update/reinstall CI. Steps 1 and 2 passed in `50754705210`, including the real current-user ACL check and a Windows SSH transport test using actual Windows pipes. The first transport run `50754338398` correctly rejected a CRLF test fixture; the LF-only fixture then passed. Step 3 now has a `zeroconf` provider, hashed Windows runtime dependencies and a contract test showing the published TXT record is accepted by the Linux Avahi parser. Step 4 adds a pinned, relocatable CPython staging script, Windows icon and per-user NSIS target. Package run `50760404145` built and verified Mac/Linux preview packages, but the Windows build exposed a second uv CLI mismatch: this pinned uv uses `--requirements`, not `--requirements-file`. The staging command and regression assertion are corrected; rerun is required before recording a Windows artifact. Source run `50760381891` passed Windows Host smoke, Linux sandbox, and Ubuntu's full suite after the Python 3.10 fixture correction; macOS is still queued. Earlier source run `50759531019` failed for that test portability issue, now fixed. Linux local suite: 477 passed, 2 platform skips in 91.1 seconds. No real Windows Host ↔ Linux Worker pairing, Windows release update, upgrade, public package or Worker service has passed. Keep this item open until CI and installed pairing prove discovery, pinning, status, permission, revocation and recovery.
- [ ] **WIN-03 · Windows Worker security design · after WIN-01, before Worker implementation.** Review the bounded-inference candidate in [Worker isolation](../docs/worker-isolation.md#windows-worker-design-candidate). It mirrors the current supported Worker protocol only; arbitrary Host-supplied code remains out of scope. Specify a UAC-approved fixed helper, dedicated SSH identity, per-key forced dispatcher with credential-ID separation, restricted service SID, explicit named-pipe DACL, credential and model ACLs, firewall scope, and rollback/recovery. Verify OpenSSH behavior on the exact supported Windows image. Microsoft documents that `DefaultShell` is a machine-wide registry setting, `ForceCommand` works only for non-PTY sessions, and `ChrootDirectory` applies only to SFTP; don't alter the global shell or assume Unix-style SSH chroot. The Win32-OpenSSH wiki says `AuthorizedKeysCommand` is unsupported, while recent reports conflict; keep static ACL-protected keys as the baseline until exact-version proof says otherwise. Microsoft's default named-pipe DACL grants read to Everyone and anonymous users, so the Relay pipe must use an explicit descriptor. Current bounded text inference may use a restricted service boundary; arbitrary code execution still needs its own OS sandbox. Windows Job Objects manage resources but cannot serve as the sole security boundary. If the service cannot read model files without reaching owner data or needing broad network access, keep Worker unavailable. Design references: [Windows OpenSSH configuration](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh-server-configuration), [Win32-OpenSSH configuration](https://github.com/PowerShell/Win32-OpenSSH/wiki/sshd_config), [named-pipe security](https://learn.microsoft.com/en-us/windows/win32/ipc/named-pipe-security-and-access-rights), [service user accounts](https://learn.microsoft.com/en-us/windows/win32/services/service-user-accounts), and [service SID information](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/ns-winsvc-service_sid_info).
- [ ] **WIN-04 · Windows Worker implementation · after WIN-03 review.** Implement the protected fixed helper and native service lifecycle; keep the SSH pairing protocol and Worker approval semantics compatible; support status first, then bounded tasks and Magnitude only after private serving and per-Host grant binding are proven. Preserve existing OpenSSH configuration, host keys, firewall rules and unrelated services. Add rollback and recovery for interrupted install, update, Stop, revoke and uninstall.
- [ ] **WIN-05 · Windows release acceptance · after WIN-02 and WIN-04.** On the pinned physical Windows system, install, upgrade, same-build reinstall, repair, reboot, login/logout, lock, sleep/resume, pair in both peer directions, verify code and fingerprint checks, revoke both status and inference, test firewall and SSH conflicts, and run real model generation only after Worker isolation passes. Record exact Windows build, artifact digest/signature, service identity, app process, result and failures. Keep Windows release unavailable until these checks and independent review pass.

## Implementation decisions for the remaining work

**18 December 2026 · Researched against [`b5c18f7`](https://github.com/meharajM/compute-relay/tree/b5c18f72afd5161050a55d6319ab5bfebfe20599) and reconciled with [`167793c`](https://github.com/meharajM/compute-relay/commit/167793c2920df862edf49b37abf1c5cf304dd24e).** These are proposed implementation choices and acceptance tests. Use the [packet checkboxes](#work-queue) for status and the [run record](#run-record) for measurements. The older review preserves the first failures. The [fix checkpoint](#fix-checkpoint--18-december) and the decisions below take precedence for new work. Source inspection, upstream documentation and CI answer different questions from an installed trial.

### First work session

**RLY-03 coordinator.** Record the checkout, collect the five sets of [contract examples](#contracts-to-freeze-in-rly-03) in existing test fixtures and have each consumer reject one changed field before accepting a producer change. Freeze protocol examples now. Keep unknown Mint, client, CPU, model and signing details marked unqualified until measured. Validate the release channel and first-install trust approach early, before spending time on a candidate. No publication, credential changes or changes to the existing pair during fixture work.

| Concurrent owner | First experiment on disposable fixtures | Deliverable that lets the next owner start |
| --- | --- | --- |
| Setup and Linux · 06 then 08 | Lose the window during authorization, after download and during package configuration. Inject a changed dependency after the last review. | Reattach to the same operation, show its true outcome and reject drift before unpack. Give 12/14/16 the same approval examples. |
| Runtime · 09 | Use synthetic text and an already provisioned test model. Start a competing listener, then launch the vendor desktop and interrupt a stream. | Prove which instance received the request and when compute stopped. Give 10/14 the broker contract and negative traces. |
| Worker and Host · 10 then 11 | Drop both submit and lookup replies, close the Host, restart the Worker and reconnect from the same and a replacement credential. | Count exactly one submit at the dispatcher. Give 15 capability, receipt and expiry fixtures including an old Worker. |

While 03 is open these are contract experiments only. Start production edits after review. Take 05 and 07 in the first free slots. Hand off shared files once per packet under the [ownership rules](#parallel-work-rules). Run 02 independently when the console is available and 04 when the evaluator is authorized. If one experiment fails, keep its safe denial in place and proceed with independent work. Each handoff includes the first failing case, candidate diff, retest, negative control, untested cases and reviewer verdict.

### Linux setup and upgrades

**RLY-06/08 · One writer that survives a closed window.** Extend [SetupOperations](../app/setup_operations.py), [lifecycle](../app/lifecycle.py) and the [installed helper](../packaging/linux/worker_helper.py). The current in-memory operation and short-lived authorization wrapper cannot own a long package commit. On a supported systemd host, authorize a fixed action once and start a narrowly scoped [system service](https://manpages.debian.org/bookworm/systemd/systemd-run.1.en.html) with fixed executable, environment and arguments. Never accept a unit definition, URL, package path or executable from the renderer. Keep Polkit checks on mutations. A restarted desktop can read sanitized status for its own operation. New or changed work requires fresh consent.

1. Claim one system-wide mutation lock for setup, AI install, repair, update or removal. Store a root-private atomic journal with operation ID, initiating user, revision, selected actions, approval digest, stage, unit identity and last verified result. Keep prompts, package-manager configuration, tokens and raw output out. Drain verbose output continuously, bound the displayed tail and separate the control reply from logs. Test slow mirrors, no network, low disk and output far beyond the current 16 KiB control limit.
2. Advance through review, staging, revalidation, commit, verification and a terminal outcome. Before commit, cancel and remove only operation-owned temporary files. During package mutation show “Finishing installation” and allow closing the window. Never kill active dpkg because the desktop timed out. On reopen or reboot compare journal, unit, installed packages and running build. A dead writer with incomplete dpkg state leads to reviewed repair. Never replay a completed or ambiguous commit.
3. Avoid a lock cycle. The update helper can hold the Relay lock while APT invokes [the package hook](../packaging/linux/after-install.sh). The hook must only record an idempotent pending refresh and arrange reconciliation after package management releases its locks. The existing writer reconciles its own update. A later coordinator handles externally installed packages. Test both routes, repeated post-install, stopped service, package failure and crash between commit and journal update. Follow [Debian maintainer-script rules](https://www.debian.org/doc/debian-policy/ch-maintainerscripts.html#maintainer-scripts-idempotency).

**RLY-08/14/16 · Review the transaction APT will actually execute.** Keep the empty-approval guard in `ff155de`. A second [simulation](https://manpages.debian.org/bookworm/apt/apt-get.8.en.html#OPTIONS) still leaves a race because it disables locking. Cover missing prerequisites, runtime DEB dependencies, upgrades and exact-version repair through one policy. Keep detection read-only. Obtain download consent before staging an external package, then request final installation approval once its dependency closure is known. Present additions, upgrades, reconfigurations, bytes, service exposure and any restart. Bind installed and target versions, architecture, action, approved origin, archive hashes and local package identity to the operation, including an empty set. Reject dirty state, removals, downgrades, held-package changes and unknown actions by default.

- First try APT's invocation-scoped [pre-install hook](https://manpages.debian.org/bookworm/apt/apt.conf.5.en.html#HOW_APT_CALLS_DPKG(1)) with a fixed root-owned executable. Request protocol 3 and require the actual version header. Discard the configuration preamble without logging. Compare ordered package actions including configure-only actions and staged archive identities before mutation. Reject stale approval, unrecognized syntax, unexpected architectures and extra archives. Do not install a global hook. This check cannot constrain arbitrary maintainer scripts. Inspect their effects separately, especially SSH auto-start.
- Prove on each target image that a bad plan aborts **before the first unpack**, including a multi-batch transaction. Instrument a disposable package with an observable pre-install marker. Change a transitive dependency, swap bytes, interrupt the mirror and race a second updater. Require zero marker writes on rejection and a fresh review. If the hook cannot inspect the full plan in time, use one system-native [libapt lock, solve and commit](https://apt-team.pages.debian.net/python-apt/library/apt_pkg.html#apt_pkg.SystemLock) process on that image. This adds a distro Python ABI requirement. Never hold its lock while starting a nested APT command. Block unsupported images if neither path is safe.
- Test a stock Mint image first. Record installer, CPU, base release, AppArmor, user namespaces, package versions and systemd. [Sandbox validation](../app/sandbox_runtime.py) pins bubblewrap 0.9.0, while [Debian 12](https://packages.debian.org/bookworm/bubblewrap) and [Debian 13](https://packages.debian.org/trixie/bubblewrap) ship different versions. Test each proposed allowlist entry with the full isolation suite, including setuid refusal, namespace and syscall restrictions. Retain default host policy. A [CI run](../.github/workflows/tests.yml) that relaxes namespace policy cannot qualify the stock desktop. Test whether a failed optional check should leave status available under the existing role policy. Never widen execution permission.

**RLY-10/16 · Drain and restart safely.** Missing socket already blocks refresh. Replace the one-shot ready reply with bounded, authenticated prepare, query, abort and commit messages tied to the operation, boot and service invocation. Check peer credentials, MainPID and invocation identity, stop admission atomically, count queued and running jobs and require confirmed engine idle. A partial reply, changed PID, service-manager error or unreachable socket leaves refresh pending. An abandoned pre-commit reservation may release admission only after confirming no commit. After commit, recover from observed state, never from a timer. If restart fails query the original instance and abort its reservation only if still valid. Preserve an explicit Stop. Clear pending only after verifying the intended running build, socket health and fresh admission, or explicitly recording the verified stopped state and next-start requirement. Exercise 07f–g, MIX-05 and P3/P4 including loss of each reply and a second updater. See [systemctl state inspection](https://manpages.debian.org/bookworm/systemd/systemctl.1.en.html).

### Private local inference

**RLY-09 · Prove the runtime boundary before building the download UI.** [Magnitude 0.3.37](https://magnitude.dev/api/installer?os=linux&arch=x64&package=deb&version=0.3.37&offer=1) is a trial version. The publisher offer names desktop package `0.3.37-108`. Record CLI, package revision and verified binary separately. The pinned [headless guide](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/cli/src/agent-docs/topics/headless.md#L45-L75) describes desktop takeover and the [server implementation](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/packages/acn/src/server.ts#L598-L605) permits unauthenticated local access. Inventory success on port 10100 cannot establish ownership. The existing [broker](../app/magnitude_broker.py) is disconnected, and its current UID check and private network alone leave same-user and filesystem access unresolved.

1. **Smallest safe prototype.** Reuse the broker as a restricted supervisor under a dedicated non-login identity with an owner-approved binding. Let the installed helper manage that binding and expose a sanitized check to the owner. Keep the protected file inaccessible to the desktop. Use a fixed [systemd service](https://manpages.debian.org/bookworm/systemd/systemd.exec.5.en.html) with private networking, private state and temporary storage, hidden homes, a minimal read-only runtime and model mount, and no host bus, agent sockets, host runtime directory or proxy environment. Give it only the one required protected socket directory. Keep acquisition separate. Start only for an authorized owner session and stop on logout under the default policy. Never commandeer or kill the user's desktop runtime.
2. **Trust each connection.** Have the supervisor bind a pathname socket directly in a protected directory. Check [peer credentials](https://man7.org/linux/man-pages/man7/unix.7.html) in both directions against the permitted service identities, protected binding generation and live invocation. A [socket-activated listener](https://manpages.debian.org/bookworm/systemd/systemd.socket.5.en.html) may identify the listener creator. A UID alone cannot identify an instance. Restrict clients to the Worker service. Route [setup readiness](../app/setup_ai.py), [inventory and generation](../app/magnitude_backend.py) and the desktop's synthetic test through that same verified Worker path. Expose only fixed operations and whitelisted fields. No generic proxy or direct localhost fallback.
3. **Falsify the design.** Try an impostor before startup and after inventory, a second owner, copied socket, service restart, inherited proxy, redirect, vendor desktop launch, lock, logout and suspend. Check the serving executable, namespace and approved binding throughout. Require zero synthetic payload bytes at every wrong endpoint, no access to unrelated local services and a visible unavailable state on ambiguity. If the packaged CLI still delegates outside isolation, keep AI unavailable and investigate upstream support. Leave verified status usable. MIX-06 must pass before any real prompt.

**RLY-14 · Stage one reproducible model.** Check [CPU and libc requirements](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/inference/docs/compatibility.md#L27-L31) on the actual Worker, including x86-64-v2 features and glibc 2.35 for the candidate CPU path. Verify publisher signature, pinned key, version, size, digest and reviewed package dependencies. Measure RAM pressure, peak temporary disk plus final files, cold load and first answer with the smallest suitable licensed text model. Record the exact weights revision, quantization, tokenizer, template, ancillary files, license and hashes. Show resource costs and download source before consent. Declining must skip downloads and leave status working.

- Use Magnitude as the only downloader. Prefer already verified immutable artifacts and [private folder import](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/cli/src/agent-docs/topics/custom-models.md#L115-L122) into a clean offline profile. If acquisition via the [CLI pull](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/cli/src/agent-docs/topics/custom-models.md#L41-L77) is needed, use explicit quantization, no automatic drafter and no force flag. Follow the [asynchronous job](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/cli/src/agent-docs/topics/cli.md#L96-L121) to completion in isolated staging. A moving upstream revision fails verification. Never execute downloaded model code or expose a user's existing caches by default.
- Reject traversal, links out of staging, partial files and hash mismatches. Promote only verified bytes by atomic rename on the same volume. Retain the last verified version until the new one passes offline load and generation. Disable other scanners. Verify the imported ID and active revision after restart. Reject hidden, unknown and generic aliases because [the engine can substitute a sole model](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/inference/service/server/src/residency/controller.rs#L516-L565). Expose only approved inventory. Repeat setup offline with zero additional downloads. Interrupt each stage, exhaust disk, rotate the manifest and revoke approval during load. Preserve unrelated models and give a safe retry or cleanup choice.

**RLY-09/10/22 · Prove cancellation.** The [engine disconnect path](https://github.com/magnitudedev/magnitude/blob/982b9d716fc6b146101c9af8700f70868e262ccc/inference/engine/serving/src/chat.rs#L1908-L1928) supports a hypothesis. Verify the entire route through the broker and gateway. Interrupt blocked headers and silent reads as well as streaming. Test deadline, explicit cancel, revocation and Worker shutdown during queueing, cold load, prefill and output. A model-download cancellation says nothing about generation. Stop output immediately, keep the active slot occupied during cleanup, and use verified engine-idle evidence before starting another job. If idle cannot be observed, terminate the dedicated [service control group](https://manpages.debian.org/bookworm/systemd/systemd.kill.5.en.html) and check [subtree emptiness](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html) before a fresh cold start. A resident engine's populated cgroup cannot prove idleness. Quarantine AI on uncertain cleanup. Record cancel-to-idle time, lingering children and next-task start in T and B tests. Compare cold-start cost with safe reuse before enabling reuse.

### Pairing, permissions and recovery

**RLY-02/07/12/13 · One Pair Worker action.** At the console compare installed metadata, launched executable and service invocation before changing packages. Run N1–N4 against the saved pin. Report discovery, return path, TCP, host key, SSH grant and fresh status separately. [Discovery](../app/discovery.py) uses Worker-to-Host IPv4 UDP port 45454. [Pairing transfer](../app/pairing_transfer.py) separately advertises the Host's `_relay-code._tcp` service over [DNS-SD](https://www.rfc-editor.org/rfc/rfc6763) and [mDNS](https://www.rfc-editor.org/rfc/rfc6762) for a Worker-initiated, one-time HTTP fetch from an ephemeral Host port. SSH then goes from Host to Worker. Finding a machine proves only the first leg.

- [x] Clarify in both pairing screens that the five-digit code is displayed, never entered; it appears only after the Host verifies Worker SSH and the Worker opens the request. The regression is covered by `python3 -B -m unittest tests.test_desktop_security -v` (49 passed). Physical display remains part of the pending N3–N4 retest.

- Merge fresh observations by verified identity. Never trust a hostname or [scanned key](https://man.openbsd.org/ssh-keyscan.1) alone. Keep the last verified route until a new route proves the pin and returns authenticated status. Expire pending approval on both ends after 120 seconds. Bind both keys, nonces, protocol, route, issue time and expiry to one attempt. Discard stale callbacks on cancellation, replacement or restart. Confirm the matching short code on both screens and require Worker approval. Rate-limit failed attempts. Keep secrets out of beacons, support exports and logs.
- If discovery fails, offer an invitation inside the same flow. Reuse the existing verifier. Test a bounded, versioned copyable invitation carrying a private LAN endpoint, fingerprint and one-time commitment, with a return invitation for the Host's ephemeral route when multicast is unavailable. Validate expiry, size, interface, address and port before any connection. Treat all pasted data as untrusted. No scanning, arbitrary URLs, permanent listener or bypass of key comparison. Blocked TCP still needs specific guidance. Test disabled multicast separately from a blocked return port and blocked SSH.
- Check [Apple local network privacy](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy) in the signed packaged app and actual helper process. Inspect generated Info.plist for usage text and applicable Bonjour service declarations. Exercise first grant, denial, re-enable and app replacement. Show one actionable recovery step, preserve keyboard focus and announce state changes following [status message](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) and [focus visibility](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html) guidance. Repeat on Linux Host. Test duplicate names, changed IP, late reply, denied access and stale entries in S and MIX-03.

**RLY-10 · Reconcile owner decisions.** In [credentials](../app/worker_credentials.py) serialize registry changes and managed SSH entries under the existing lock. Bind each approval to the initiating owner, pending attempt and immutable key. On a lost reply re-read the exact credential and effective grants. Expose a matching confirmed entry or offer removal of an orphan. Deny ambiguous or conflicting entries. Never infer authorization from the presence of an SSH line. Preserve unrelated keys. Disclose that inference covers all current and future exposed models. Require separate action for acquisition. Increment the permission generation on every grant change, invalidate old work and recheck at dequeue, before output and during cleanup. Test crash between writes, owner switch, concurrent approvals, revoke and rapid regrant, rollback and stale credential reuse in A3/T4/MIX-05.

### Receipts and real agent clients

**RLY-10/11 · Prevent accidental replay across restarts.** The current [Host](../compute_handoff.py) tries one immediate lookup after certain transport failures. The [renderer](../app/relay_app.py) keeps a receipt in session storage. Both can lose track after a restart. The [Worker queue](../app/task_service.py) is memory-only. Reuse its bounded retention. Avoid a durable prompt database and avoid promising exactly-once execution.

1. Add a separately negotiated, read-only v1 feature query with an empty payload and strict schema. Keep `worker.capabilities` unchanged because [older Host validation](../app/host_inference.py) checks exact keys. Report lookup support only for the authorized grant. An explicit unsupported operation preserves legacy status. An authorization error, malformed reply or timeout never authorizes fallback. Test both upgrade orders and revoked credentials.
2. Before sending, create a private, atomic Host receipt for the client-generated UUID, pinned Worker, local pairing generation, opaque credential reference, normalized payload digest and state. Compute the digest once in shared Python after applying defaults. Do not persist prompt, output, private keys or raw command arguments. Treat even hashes as sensitive. Limit access to the originating user, bound retention, and protect concurrent submissions from two windows. If the write fails, send nothing. Never use a pending receipt to redirect to a new Worker.
3. Mark accepted with the task ID after a validated reply. On interruption, malformed acknowledgement, cancellation race or crash before that write, show “Outcome unknown” with **Check existing task** available even before model inventory loads. Look up the original UUID and digest only against the authenticated original target and grant. A different payload conflicts. Unknown, unsupported, expired or restarted cannot turn into submission. Offer a separately confirmed new request with a new UUID and a warning that previous work might have run. Make desktop, CLI help, MCP descriptions and packaged skill agree. Retain a minimal Worker tombstone only if cross-process duplicate tests require it. Never recover expired output or grant access across identities.
4. Count dispatch calls and observed generations independently. Inject loss before and after creation, drop both responses, expire the five-minute record, fill the 64-record store, rotate the pin, revoke and regrant, and restart each process separately. Recovery must send no text and create zero new work. Check one active, eight queued, admission fairness, deadline and cleanup on each branch. Include duplicate and conflicting IDs in two simultaneous clients.
5. Test wire sizes across renderer, local API, CLI, MCP, SSH, task socket, broker and engine. The broker currently caps a body at 48 KiB. JSON escaping a legal 16 KiB input can exceed that. A terminal response can include both delta and full 32 KiB output. Derive per-hop encoded bounds from actual schemas. Use the existing [128 KiB task request limit](../app/worker_protocol.py) and [512 KiB socket frame limit](../app/task_socket.py) as starting points. Verify maximum metadata and framing overhead before adjusting smaller hops. Do not raise global limits. Keep decoded byte limits unchanged. Test controls, multibyte text, emoji, invalid UTF-8, partial lines, truncation and one byte over. Use Unicode character offsets consistently for cursors and UTF-8 bytes for budgets. Neither split nor duplicate output on resume.

**RLY-15 · Test a protocol peer that Relay did not write.** The desktop check and server agree on `initialize` with `2026-07-28`. That can pass internally while missing [per-request versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) and [stdio discovery](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio). First freeze an independent transcript with `server/discover`, version and capability metadata, tool listing and a read-only call. Add separate handshake-based transcripts for supported older peers, invalid metadata, unsupported versions, malformed frames, stopped Host and grant changes. Keep stdout protocol-only. Support the new protocol only when this transcript passes. Until then advertise only verified legacy revisions. If tool availability changes, either implement the negotiated [list-change notification](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) or require fresh discovery and enforce grants again at invocation.

For each advertised client, identify the installed product, version, scope, configuration file and reload mechanism. Verify each independently, including [Claude Code](https://code.claude.com/docs/en/mcp) and [OpenCode](https://opencode.ai/docs/mcp-servers/). Distinguish VS Code and standalone Copilot. Preflight all config and skill targets before any write. Compare the exact managed command, arguments and ownership record. A matching basename alone is insufficient. Stage replacements, preserve user entries, permissions and links safely, detect concurrent changes and restore only unchanged Relay-written content on interruption. Repeating integration produces no diff. Test malformed files, conflicting scopes, read-only locations and failure between writes. Then use the actual packaged client after cold launch and reload for J1–J3. Require observable status, permitted synthetic generation, poll, cancel and denial after revocation. Record app self-test, independent protocol test and genuine client result separately.

### Trusted installation and release

**RLY-05 · Establish first-install trust early.** [APT archive authentication](https://manpages.debian.org/stable/apt/apt-secure.8.en.html) covers trusted repositories. A downloaded local DEB cannot bootstrap trust through a key it installs itself. On clean Mint, first test a graphical installer backed by an independently trusted distribution channel. Where an explicitly enrolled channel is available, scope its signing key and package selection to Relay, document enrollment and verify tampering is rejected before any package script. A preconfigured test image cannot substantiate a clean-machine claim. Do not silently add a software source. Keep a manual verified download as recovery only. If a fresh graphical path cannot verify the publisher before execution, hold that distribution claim open. Test a clean image, a wrong signer, corrupt package, offline dependencies, previous release and canceled authorization.

**RLY-05/16 · Reuse the platform updater.** For Mac, verify the expected Team ID and bundle identity, [Developer ID and notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution), stapling and a quarantined first launch. Preserve the size and SHA-256 already passed through the update feed. [Electron 45.6.0](https://github.com/electron/electron/blob/v45.6.0/docs/api/auto-updater.md#L25-L36) supports these checks. Authenticate the manifest against a pinned publisher key before trusting the feed. On Linux retain protected metadata verification and add transaction review to update and exact-version repair. Rehearse upgrade from public v0.2.17, same-version repair and rollback to an approved compatible build. Verify the first transition from an old updater separately. Never assume older code enforces new trust rules. Verify saved pins, denied grants, stopped state, running paths and a second no-op update. For removal, preview data retention, remove only managed assets and check unrelated SSH, runtime and client settings survive.

**RLY-12/16 · Verify the relaunch fix on the installed desktop.** Use [the build identity change](https://github.com/meharajM/compute-relay/commit/167793c2920df862edf49b37abf1c5cf304dd24e) and the [installation flow](../docs/host-worker-operating-model.md#desktop-installation-and-relaunch-flow) for 07g. Start a packaged window, switch focus repeatedly and leave it open across at least three five-second checks. Reinstall identical bytes. Expect zero prompts. For a changed commit at the same version and then a new version, expect one prompt per changed identity. Defer, refocus and relaunch from the installed executable. Compare the resulting process, embedded commit and manifest. Confirm one window, unchanged pairing and no prompt loop. Repeat with a missing or malformed manifest, stale launcher, absent executable and canceled authorization. Surface an actionable failure without discarding the working session. An older running window still executes its old code. Include that upgrade path explicitly. Verify the Worker separately with an active task and with an explicit Stop.

**RLY-05/19/24 · Separate private qualification from public distribution.** The checked repository environments are `github-pages` and `preview`. A name does not prove protection. Signed-in readers of a public repository can [download workflow artifacts](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts). Use access-controlled storage with a tested reader list, expiry and audit trail. Keep private builds, acceptance records and sensitive logs off public Actions uploads. Test unauthenticated access and an unrelated signed-in reader. Until that succeeds, use synthetic files for workflow tests.

- Gate signing before the job receives secrets. Require a reviewed main commit, fixed workflow identity, least privilege and protected [deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) with independent approval for signing and publication. Reject alternate refs, forks and missing protection. Build once. Bind source, run, version, platform, inventory, SBOM, signatures, size and digest for every allowed file in the [candidate manifest](../scripts/candidate_manifest.py). Check exact set equality, including extra files, duplicate names, symlinks and path traversal. [Attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations) can establish provenance. Require a separate signed acceptance decision over that same manifest digest.
- In [promotion](../.github/workflows/promote-candidate.yml) verify decision identity, freshness, matrix, candidate run and manifest. Reject free-form acceptance strings and glob uploads. Proceed only on confirmed tag absence. A timeout, permission error or conflicting tag stops promotion. Test a swapped artifact, replayed approval, partial upload and concurrent promotion in a private rehearsal. Verify the explicit draft asset list before release, then re-download and compare public assets and feeds. Use [immutable releases](https://docs.github.com/en/code-security/supply-chain-security/understanding-your-software-supply-chain/immutable-releases) where available. On failure stop rollout, preserve evidence and issue a newly reviewed repair version. Never silently replace accepted bytes.

### Evidence needed to close the work

**RLY-04/17/18 · Two independent checks.** Run P1 against both [CI Python 3.10](../.github/workflows/tests.yml) and the [packaged Python](../desktop-app/python-runtime-version) on Linux and Mac. Verify TOML handling on the packaged version. In [the socket test](../tests/test_model_task_service.py) fix the effective service UID explicitly for every peer, including the unrelated user. A runner with UID 1000 must not exercise a different branch by coincidence. Require acknowledgements for root, denial for service and unrelated peers, clean thread termination and a working subsequent task. Run the whole suite, renderer checks and stock-policy sandbox separately. Record passes, failures and skips by reason. Compare with [the green source baseline](https://github.com/meharajM/compute-relay/actions/runs/50235506746). An exception on the CI runner must stay visible.

For [Harness²](#google-harness2-workflow), the earlier solver HTTP 401 blocks a comparison. Keep that separate from the synthetic 401 task used to assess model answers. Recheck authorization outside the task data, then rerun the frozen role-reconcile baseline with the same checker, budget and seed. Keep the [local adapter](https://github.com/google-research/harness2/pull/160) revision pinned and verify its installed behavior. Assign independent held-out variants across the existing 15 families. Include a mutated package after review, stale approval after crash, replacement runtime after inventory, unknown receipt after restart, a modern-only MCP client and a forged promotion record. Require the checker to fail a deliberately broken implementation and pass a known-good control. Record paired outcomes, timeouts, skips and regressions. Retain a change only after the real regression test passes. Equal 1/1 results show no measured improvement. Never use a model score to waive a product failure.

**RLY-19–25 · Order of proof.** After 17 and 18, freeze exact inputs and generate the signed set once. RLY-20 uses clean graphical installs, upgrade and rollback on disposable systems. RLY-21 also requires the preserved RLY-02 baseline. Verify status with AI declined and repeat setup with no changes. RLY-22 uses the same bytes and one exact model for direct Worker, desktop, CLI and each real client. Include contention, revocation, physical network loss and the [B3 comparison](#b3--measurement-definitions-and-decision). RLY-23 requires unaided first use and independent sign-off. A failed stage returns to its packet with a minimal reproducer. Changed binaries invalidate prior acceptance for those bytes. RLY-24 publication and RLY-25 outreach each require separate authorization.

**What to do after launch.** Use [the deferred queue](#deferred-capabilities) to select one follow-up from observed evidence. If transport dominates B3, measure NEXT-01 with the same prompt and model on Ethernet before implementing scheduling. If compute dominates, compare smaller approved models and whole-Worker placement before NEXT-07/08/10. If the repeated request is Linux testing, prove the single offline NEXT-02 recipe before Git, caches, networking or browsers in NEXT-03–06. Keep NEXT-09 behind explicit peer and capability controls. For each experiment predeclare the workload, local control, desired improvement and failure budget. Reject improvements that increase wrong results, expose new data without consent or leave work running. No new execution authority follows from pairing or inference.

## Review outcome

**Initial review on 18 December 2026 · Full launch withheld.** Reviewed [changes from the public tag through the Linux upgrade follow-up](https://github.com/meharajM/compute-relay/compare/9e88c63...221ad30), including the paths behind the new controls, helper and protocol changes, packaging workflows, tests and guidance. The coordinator and two read-only reviewers used GPT-6.3 Astra through `152ba8a`. The coordinator then reviewed the additional changes through `221ad30`. This was a source and evidence review. No release acceptance was performed.

**For the next session** use the [revised assignments](#first-work-session). The original review below is a dated record of first failures. See the [subsequent fixes](#fix-checkpoint--18-december) before reproducing them.

### Launch blockers and fixes

Numbers refer to [RLY work items](#work-queue) and source links use line numbers at `221ad30`. For each finding, record the first failure and retest in its tracker row. Close source work after independent review and regression checks. Check off the finding below only when the linked acceptance cases also pass. Tests numbered 01a–09d refer to the [INSTALL catalog](#installation-case-catalog).

#### Linux installation and recovery

- [ ] **10/17 · Make the update authorization test deterministic.**
  - In [the socket test](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/tests/test_model_task_service.py#L99), the hard-coded peer UID 1000 can match the test runner or be a different user. When it differs, [the server](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/task_socket.py#L166) can close before the client writes. Ubuntu reported `BrokenPipeError` at line 108 in three consecutive runs. This is a test race. These logs do not show an unauthorized update.
  - The test now handles early rejection for unrelated peers and checks both update commands for the service user. Authorized operations require acknowledgements. Missing task sockets now defer Worker refresh. The test checks thread cleanup and an ordinary task after the denied operations. Repeat the full CI suites.
  - **Verify** P1 on Ubuntu and macOS. Repeat the focused test under differing runner UIDs, run the complete suites and Linux sandbox, and compare skips. Do not weaken the production peer check or suppress transport errors on the allowed path.

- [ ] **08/10/16 · Prove idleness and recover a failed Worker refresh.**
  - The v0.2.18 [package hook](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/after-install.sh#L59) adds an idle check. [Missing socket or directory](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L1301) was treated as ready in the original review. The current guard defers refresh. That cannot distinguish an older status-only service from an interrupted task broker. A lost prepare reply or a [failed restart via Start](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L1489) can leave [new submissions blocked](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/task_service.py#L155). The [refresh path](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L1387) can clear the pending marker when service state is unknown.
  - Require positive evidence of the active service identity and an idle queue before automatic restart. Defer on absent or unverifiable state, including a legacy service without proof of its capabilities. Serialize refresh with Start, Stop and repair. Bind prepare and abort to one service instance and operation. Recover abandoned drains after disconnect or helper death without racing another restart. Clear pending only after verifying the running build and health or confirming intentional Stop.
  - **Verify** P3/P4, 07f–g and MIX-05 with missing socket, service-manager error, interrupted reply, failed restart and overlapping updates. Prove no active job was killed, no stale marker was lost and submissions resume after a failed refresh. Also exercise an idle upgrade, a fresh install and explicit Stop.

- [ ] **06/08/14/16 · Bind all package changes to review.**
  - [Worker setup](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L1710) previously converted an empty approval to `None`, disabling comparison in `install_packages`. The separate helper `start` could skip review. Both paths were corrected by `ff155de`. [Runtime review](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L91) shows only the Magnitude package. [Installation](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L1563) resolves dependencies later.
  - Require an explicit empty list for zero changes and retire the unreviewed path. After download consent, verify and stage the exact DEB privately, simulate against those bytes, then show installs, repairs, version and configuration changes, download cost and service exposure **before** applying. Bind the normalized transaction, artifact digest, profile, role and build to one expiring review. Never accept renderer-supplied commands, URLs or package lists. Recompute after index refresh, validate the actual transaction before package writes and reject drift, holds, removals, downgrades or ambiguous output. Apply the same rule to update and repair.
  - **Verify** 02a, 03c, 04a–b, 06b and 07c with a newly required dependency, stale indexes and a changed local package. No unapproved package writes.

- [ ] **06/08/12 · Survive interruption without duplicate work.**
  - [SetupOperations](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/setup_operations.py#L9) is process-local and checks cancel before apply. Setup, update and runtime installation lack one shared cross-process lock. The [credential supervisor](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/lifecycle.py#L301) attempts to terminate the helper on output overflow or timeout, while [APT inherits its pipes](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L293).
  - Give system mutations one protected writer lock and persist a private atomic record of operation ID, build, intended change digest, stage and last observed state. Never persist reusable approval. Drain package output separately and return bounded, redacted stages. Permit cancel at safe boundaries, let an active package commit finish and recheck package, service and preferences before retry. A lost reply means outcome unknown until inspected.
  - **Verify** 03a–f, MIX-01/02 with simultaneous users, noisy output, slow install, cancellation, crash and late success. Verify one transaction, no orphan and a no-op second run.

- [ ] **05/16 · Make repair reachable and preserve access decisions.**
  - [Same-version repair](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/lifecycle.py#L386) exists, but [the desktop install route](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L2441) requires an offered update.
  - Connect Check setup to reviewed exact-version repair. For a missing helper, broken launcher, absent package or residual configuration, offer the verified graphical installer even when the backend cannot start. Inspect the running build before any restart. Defer replacement during active work, verify the replacement before cutover, respect explicit Stop and block rollback across incompatible credential epochs. Cover removal outside the app and reinstall.
  - **Verify** P3/P4, 07a–g and MIX-05 in both peer orders, including Mint with files missing and a live process. No restored grants or unrelated SSH, model or client changes.

#### Pairing and authorization

- [ ] **07/08/12/13 · Separate local health, network reachability and trust.**
  - [Service observation](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/lifecycle.py#L88) can be unknown or transitioning, yet [the UI](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L1479) and [role switch](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L1951) use a boolean. The [setup check](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L1454) accepts active/enabled and matching unit text.
  - Preserve unknown through API and UI and prevent switching until the old role is confirmed inactive. Verify running build, task socket, actual beacon and SSH listener/port, including socket activation. A loopback TCP connection or default port cannot establish Host access. Report the first failed layer on each screen.
  - **Verify** 02c, 04c, 05a–e, 08a and S1–S3 on stock security policy. A timeout must never silently stop a healthy service.

- [ ] **07/13 · Finish the single pairing flow.**
  - [Pending Host state](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/pairing.py#L263) lacks expiry and omits the active fingerprint and protocol from its snapshot.
  - Keep one action per Worker, deduplicate by verified identity, and offer a short-lived direct invitation inside the same flow only when discovery fails. Bind the pending request to both keys, protocol, route and expiry. Recheck before committing the pinned status result. Clear stale sessions on Stop, timeout and relaunch. Keep the previous target until the new one authenticates.
  - **Verify** A1, 04e, 05a–c and MIX-03. Include blocked multicast, unreachable return route, duplicate names, DHCP changes, changed pin and a late reply. Do not infer a firewall fault from a timeout.

- [ ] **07/08/10/12 · Recover grants after a lost helper response.**
  - [Enrollment](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L1809) can lose a committed approval before saving desktop metadata. [Revoke](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L1923) requires this local copy and can describe a malformed helper reply as success.
  - Add a fixed, locally authorized reconciliation action against the protected registry and matching forced keys. Return only needed metadata to the authorized local owner. Show unresolved state until confirmed, allow explicit revocation of verified orphan records, and never restore access from cached settings. Preserve pre-existing approvals on retry.
  - **Verify** A1–A4, T4, 04e, 07d and 08b with lost add/revoke replies, invalid responses, failed rollback, another owner and a second Host. Verify the next status and model requests independently.

#### Local AI and agent handoff

- [ ] **09/14 · Isolate the serving process before sending text.**
  - [The Worker](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L2795), [desktop](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L2360) and [setup probe](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/setup_ai.py#L9) still use [unverified host loopback](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/magnitude_backend.py#L51). [The unused broker](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/magnitude_broker.py#L192) checks UID, isolates networking and inherits owner file access. Its desktop process also expects to read [protected binding state](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/packaging/linux/worker_helper.py#L1580) restricted to root and the service group.
  - Have a trusted supervisor read that binding and start a dedicated unprivileged runtime for the approved session. Keep the desktop owner out of the service group. Use a protected socket or inherited descriptor tied to that instance, minimal environment, private network and writable state, read-only approved model data and no owner home, desktop, SSH or management sockets. Check both peers, instance and owner generation on the live connection through use. Route all three callers through this boundary. Deny AI if any check fails and retain status.
  - **Verify** S2/S3, 04d, 08b, R5 and MIX-06 with same-UID and other-user substitution, owner change, runtime replacement, logout and blocked isolation. Require zero prompt bytes to an unverified peer.

- [ ] **14 · Finish model acquisition and loading.**
  - [Runtime installation](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L1269) stops short of a verified model.
  - Separate owner-approved network acquisition from offline serving. Verify the pinned executable, package and model provenance, terms, revision, size, cache ownership, disk, CPU and memory fit. Offer a compatible smallest model and reuse verified weights. Handle interrupted pulls and changed offers, then expose only eligible inventory, load the selected revision and run the visible local fixture. A Host may never initiate a pull.
  - **Verify** 01d, 02e, 06a–d, M1–M3, MIX-04 and J1 on both a clean and previously provisioned Worker. Declining or losing AI leaves pairing and status available. No second download on repeat.

- [ ] **10/11/15 · Recover a receipt without repeating the task.**
  - [Host recovery](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/compute_handoff.py#L177) makes one immediate lookup without negotiating it. [Desktop recovery](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L1145) previously asked for text again and could issue a second submit within five minutes. [Its test](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/tests/test_desktop_security.py#L440) formerly expected UUID reuse. The renderer now uses a read-only lookup, but a restarted Worker has no receipts.
  - Negotiate lookup explicitly while preserving the legacy v1 response. Before sending, retain the original pin, credential reference, UUID and digest of the full normalized payload in private Host state, never the prompt. Use one canonical digest in Host and Worker. After lost, malformed or late replies and reloads, allow only authenticated lookup or poll. Recover by task ID from sequence zero. Report unknown on unsupported, expired or absent receipts. A new generation requires a separate explicit action and fresh UUID.
  - **Verify** R1/R2, T3/T5 and 08e. Verify one submit and at most one generation across restart, wrong-target and denied cases.

- [ ] **09/10/11 · Verify cancellation and transport limits.**
  - [Socket shutdown](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/magnitude_backend.py#L56) interrupts the client. [Task completion](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/task_service.py#L292) frees the slot when the backend returns.
  - Require a bounded engine-stop acknowledgement or confirmed teardown of the isolated serving process before claiming cleanup. If unconfirmed, keep the slot unavailable and reconcile. Enforce decoded limits separately from bounded encoded envelopes in Electron, HTTP, SSH, the task socket and broker. The proposed 48 KiB broker and current 64 KiB desktop limits can reject escaped but valid 16 KiB input.
  - **Verify** T1–T6, R3/R4 and 06e with stalled streams, revoke/regrant, expired deadlines, escaped text, Unicode offsets and one byte over. Observe actual idle, no partial success and a successful follow-up generation.

- [ ] **11/12/15 · Preserve existing client settings.**
  - [OpenCode registration](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/app/relay_app.py#L2987) previously moved unrelated entries and could discard one of two same-name definitions. `ff155de` addressed that failure and unowned OpenCode entries. Verify ownership, preflight order and rollback for every client.
  - Validate both destinations and exact prior ownership before writes. Reject ambiguous, remote, managed or changed entries. Apply only Relay's keys, recheck concurrent edits and roll back only unchanged Relay writes.
  - **Verify** 08c–e, D1–D4 and J1–J3. Compare unrelated content before and after duplicate names, URL-only entries, interrupted writes and disconnect. Verify each advertised client loads the installed bridge and returns the approved sample. Keep desktop-only use independent.

#### Distribution and release evidence

- [ ] **05/16/19 · Establish installer and update trust.**
  - The [resource manifest](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/scripts/generate-build-info.py#L44) covers selected scripts and an optional keyring.
  - Complete the inventory for the runtime, Electron payload, skill, helper, notices and SBOM. Validate installed and launched identities separately. Specify how the graphical Linux installer verifies the first package before its scripts run, using an independently trusted publisher or signed distribution channel. A key shipped inside the DEB can protect subsequent updates only. Prove migration from the published v0.2.17 package, which lacks the new signed manifest, using a verified installer if needed. Bind the Mac updater ZIP to the accepted hash and expected signing team, and verify the downloaded DMG and ZIP contents, notarization and post-launch signature.
  - **Verify** P2–P4, 01a–e, 04a, 07a–c with wrong publisher, changed bytes, revoked key, stale feed and supported key rotation. No terminal or security bypass in normal setup.

- [ ] **05/17/19/23 · Enforce acceptance before promotion.**
  - [Signing](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/.github/workflows/desktop-package-smoke.yml#L26) selects a signing environment in the package matrix before the later main-only signing job.
  - Restrict every signing step to the reviewed main revision and protected environments. [Promotion](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/.github/workflows/promote-candidate.yml#L41) accepts any nonempty evidence string. [Manifest verification](https://github.com/meharajM/compute-relay/blob/221ad303df354674eead1396da1ab85e60b95d08/scripts/candidate_manifest.py#L40) checks three expected files but the uploader uses wildcards. Require an independently approved record binding the candidate run, SHA, version, exact filenames, sizes, digests and C1 verdict. Reject missing, duplicate, extra and linked files. Upload only the verified names, verify the draft and tag target before making it latest, and fail closed on lookup errors.
  - **Verify** rejection of a forged approval, changed run, extra ZIP and reused tag. Rehearse interrupted upload and rollback privately. Keep the release unpublished.

- [ ] **17/23/24 · Align installation and permission claims.**
  - [README](../README.md) links v0.2.17 but still leads with project execution. [Site](../site/index.html) and [agent discovery](../site/llms.txt) steer users toward v0.2.6 account SSH.
  - Stage one versioned restricted setup path across these, release notes, architecture, protocol, bundled skill and troubleshooting. Label historical material and demos, remove legacy defaults and separate source preview from observed live capabilities.
  - **Verify** 09a–d, D1–D4 and C1/C2. A new user and a fresh agent must find the same accepted artifacts and permissions. No fallback to account SSH. Publish only in authorized RLY-24.

### Fix checkpoint — 18 December

- [x] **Socket test source fix** — The upstream `ab63b25` change avoids writing to an already rejected socket. CI passed. Pin the service UID for the unrelated-peer branch too, then repeat on Ubuntu and macOS in RLY-17.
- [x] **Package approval source fix** — Pass the reviewed action list even when empty. Start rejects missing packages without approval, and a changed simulation stops installation. The full transaction and interruption work remains open in RLY-06/08/14/16.
- [x] **Desktop receipt and client preservation source fixes** — Recover through a fingerprint-bound, read-only lookup using the original submission digest. A new submission needs a fresh ID and confirmation. Preserve unrelated OpenCode entries and reject conflicting or unowned entries before copying the skill. Tests cover a Unicode digest, changed Worker, package drift and configuration conflicts. RLY-10/11/15 still require independent review and installed acceptance.
- [x] **Platform checks** — [Run 50235506746](https://github.com/meharajM/compute-relay/actions/runs/50235506746) passed Ubuntu, macOS and Linux sandbox on `ff155de`. This verifies source checks only.
- [ ] **Next** — Connect and verify the isolated model runtime in RLY-09, then finish acquisition in RLY-14. Complete the durable setup, refresh recovery, pairing and release trust work. Repeat P1 on the integrated revision and keep hardware acceptance open.

### Parallel implementation checkpoint

| Dependency | Verified observation on 18 December | Owner and first action to unblock |
| --- | --- | --- |
| Relaunch source fix | [Run 50255186537](https://github.com/meharajM/compute-relay/actions/runs/50255186537) passed at `167793c`. The Linux build now compares packaged version and commit with the installed manifest. | RLY-16 tests 07g on packaged Linux. Source success cannot establish relaunch behavior in a running installed window. |
| Source CI after fixes | [Run 50235506746](https://github.com/meharajM/compute-relay/actions/runs/50235506746) at `ff155de` and [run 50235796479](https://github.com/meharajM/compute-relay/actions/runs/50235796479) at `b5c18f7` passed. The local macOS suite discovered 447 tests with 419 passing and 28 skipped. | Repeat P1 after the next integration. Verify skips and distinguish stock policy from the sandbox runner. |
| Earlier regression | [Run 150](https://github.com/meharajM/compute-relay/actions/runs/50158792242), [151](https://github.com/meharajM/compute-relay/actions/runs/50159003101) and [152](https://github.com/meharajM/compute-relay/actions/runs/50159607651) all failed on Ubuntu in the same [non-root socket test](https://github.com/meharajM/compute-relay/actions/runs/50159607651/job/154678637098). Each reported 442 tests, one error and two skips. The Linux sandbox passed and macOS was canceled each time. | The subsequent runs above passed. Retain these as first failures. |
| Earlier source and CI | [Run 148](https://github.com/meharajM/compute-relay/actions/runs/50155535442) on `3447cde` succeeded. Ubuntu ran 430 with 2 skipped, macOS ran 430 with 28 skipped, and all 48 Linux sandbox cases ran. [Run 149](https://github.com/meharajM/compute-relay/actions/runs/50156482152) on docs `152ba8a` failed when [macOS could not acquire a runner](https://github.com/meharajM/compute-relay/actions/runs/50156482152/job/154667655450). No Mac test step ran in that job. | RLY-17 must pass on the final source SHA. Both unit jobs used Python 3.10 and skipped the Codex TOML repair case. Add coverage on the packaged Python version (currently 3.13.18), account for the Linux accessibility skip and repeat isolation under stock desktop policy. CI can relax namespace restrictions temporarily. |
| Existing pair | The earlier macOS 26.6.2 arm64 check used v0.2.17 at `9e88c63`. Installed bundle metadata later showed v0.2.18 at `afa550b`. The installed MCP connection advertised only `remote_status`. It timed out before SSH authentication. The Linux console separately showed v0.2.17 and local port 22 readiness. The active Worker process predated the package reinstall. | RLY-02 operator starts at N1–N3 on the Linux console. Verify package, executable, route and actual listener before any repair. Repeat N4 with the saved pin. Keep discovery, TCP reachability and authenticated status separate. |
| Release identity and credentials | [Public v0.2.17](https://github.com/meharajM/compute-relay/releases/tag/v0.2.17) points to `9e88c63` and lists DMG, updater ZIP, DEB and SHA256SUMS. The [v0.2.18 prerelease](https://github.com/meharajM/compute-relay/releases/tag/v0.2.18-preview.1) points to `b5c18f7`. The [v0.2.19 preview](https://github.com/meharajM/compute-relay/releases/tag/v0.2.19-preview.1) points to `d900de9`. The earlier v0.2.18 packaging attempt used `01f8543`. Its [locally built DEB](../progress.md#linux-worker-upgrade-and-version-mismatch--2026-12-18) was neither installed nor released. The later environment listing showed `github-pages` and an unprotected `preview`. Neither release environment was present. Effective signing access remains unverified. | RLY-05 release owner verifies effective signing access, configures protected `release-signing` and `public-release` environments with independent review and branch rules, and validates signing identities on a private rehearsal. Record names and fingerprints only. Confirm the intended version is still unused and the package and lockfile match before final source checks. Do not reuse the published tag. |
| Harness² | The 17 Dec role-reconcile solver returned HTTP 401; the 19 Dec retry produced a baseline patch but no selected artifact. | Keep both attempts. The 19 Dec baseline passed applicability and independent behavior checks; its selection is ungraded. Continue RLY-18's [15 families](#3-evaluate-relay-behavior) separately and repeat RLY-17 after any adopted change. |
| Candidate matrix | No qualifying signed candidate, independent walkthrough or physical AI result exists. | RLY-03 coordinator records the actual Mint release, desktop installer and policy after N1/N2, Linux Host reference image, Mac version, client builds, supported predecessors and LAN. Treat the pinned Magnitude 0.3.37 as a candidate only. Select the exact model digest and resource limits after the isolated loading trial. Qualify Codex and Claude separately and include every additional advertised platform or client. Freeze before RLY-19. |

**Exit sequence.** RLY-17 and 18 require reviewed source and evaluation evidence. RLY-19 then creates a single immutable signed set. RLY-20 qualifies disposable installs and recovery. RLY-21 requires the existing-pair baseline and repeats status on the signed pair. RLY-22 proves real local and paired model work. RLY-23 requires the independent first-use and release decision. Record failures and retests in the [run record](#run-record). Keep performance, publication, pilot and deferred resource-sharing claims separate.

### Harness2 evaluation

Run `compute-relay-stream-20261217T063115Z` evaluated `stream-framing` in an isolated, sanitized snapshot. Solver, improver and judge used `codex/gpt-6-luna`. The baseline and selected `agg1` each passed the configured patch and focused-test check, scoring 1/1. Both made the same CRLF normalization. The integrated baseline tests also cover output limits. One case provides no evidence of an improvement over baseline.

The [Harness² workflow](#google-harness2-workflow) describes the local adapter and evaluation commands. Keep credentials outside task snapshots and use a private temporary Codex home. Review generated changes before adoption and evaluate a separate case before claiming a broader improvement.

## What the user does

1. **Install and open Compute Relay.** The Mac suggests **Use as Host**. Linux offers **Use as Worker** or **Use as Host**. Reopening an existing installation preserves its role, pairings and explicit Stop choice.
2. **Set up the Worker.** Show the detected components, proposed changes, network exposure and download sizes. Offer **Set up Worker with local AI** and **Set up Worker only**. Review the resolved changes before installation. Reconfirm any changed scope, then verify and start the Worker. The OS may request administrator authorization.
3. **Approve the model when needed.** Reuse an existing suitable model. Otherwise show one hardware-fit recommendation, size, location and terms with **Download and use**. Compute Relay handles runtime installation, acquisition progress, loading and a local test. Pairing can proceed while a model downloads.
4. **Connect the computers.** Reconnect a valid saved pairing automatically. For a new pairing, compare the five digits on both screens and approve the specific Host on Linux. Verify a fresh status response. Allow local inference separately for that Host.
5. **Try a task.** Offer a visible synthetic sample in Compute Relay. On the Host, offer to connect a detected agent such as Codex or Claude. Run the sample through the paired Worker and show the verified answer, model and elapsed time. The desktop sample works without an agent account.

Normal setup asks for decisions about trust, substantial downloads and system changes. Explain package changes in plain language with exact details available before approval. The user never has to look up package names or run service commands. A user can decline AI and keep status and pairing. Setup never buys a subscription, signs into an agent, changes power settings or silently grants access.

## Earlier source review and remaining requirements

| Area | Source at the earlier review `45b4e25` | Required change |
| --- | --- | --- |
| Packaging | Electron and a private Python runtime are staged. The DEB declares several system dependencies. Older artifacts share the source version label. | Ship a distinct version and embedded build identity. Validate the installed payload and running processes. |
| Linux Worker | [Worker helper](../packaging/linux/worker_helper.py) checks for `sshd`, installs OpenSSH Server when missing and sets up the service. [Start](../app/lifecycle.py) waits synchronously and can stop a service after a readiness timeout. | Check all prerequisites, report progress, install only missing compatible packages, verify service identity and recover from interruptions. |
| Discovery and trust | [Discovery](../app/discovery.py) uses UDP for Worker announcements and DNS-SD for pairing. A saved SSH destination may become stale. | Diagnose each layer, recover a changed address after pin verification and give a graphical fallback when multicast is blocked. |
| AI | [Worker UI](../app/relay_app.py) opens an existing Magnitude installation or asks the user to install it. [Adapter](../app/magnitude_backend.py) expects a live local service and a model. | Provision the verified runtime and selected model from setup, then prove real generation. |
| Agents | Integration writes the selected client configuration and checks the local MCP bridge. | Verify the loaded client, live capabilities and paired result separately. Repair obsolete launch paths without replacing other settings. |

## Dependency ownership

Every prerequisite has one installer and one functional check. Inspect again after each change. A file on disk, an active PID or a version string alone is insufficient.

| Component | When missing | When present or incompatible |
| --- | --- | --- |
| Desktop, Python, Relay modules, MCP bridge, skill and Linux helper | Include them in the platform package. Ship the complete Host and Worker Python modules with the tagged release. | Verify build metadata, architecture, trusted paths, permissions and a bundled-runtime startup probe. Repair a damaged payload from the verified package. |
| Linux desktop libraries and bootstrap dependencies | Resolve through signed distribution repositories via the graphical DEB installer. Audit Electron libraries, CA certificates, system Python for the protected helper, PolicyKit and its graphical agent, OpenSSH client, Avahi tools and service. | Test actual launch, authorization and discovery. If a desktop cannot show authorization, explain how to restore a supported desktop session. A missing bootstrap dependency must be handled before first launch. |
| Linux Worker packages | Resolve OpenSSH Server and Worker-only isolation dependencies through the authorized helper. Reconcile existing DEB dependencies for Bubblewrap and libseccomp2 so each has one installation path. | Check package state, actual executables and runtime probes. Reuse compatible tools and respect package holds. Do not force downgrades or remove unrelated packages. |
| Linux platform | Check systemd, cgroup v2 delegation, private no-swap tmpfs, namespaces, syscall filtering and current Bubblewrap 0.9.0 requirement. | Test the real service sandbox under the machine's normal security policy. Qualify additional versions with isolation tests before accepting them. Block unsupported combinations with a specific reason. |
| Mac Host | Bundle the app runtime, CLI and integration resources. Check OS-provided SSH client, key tools and Bonjour on first launch. | Offer OS repair guidance if a protected system component is unavailable. Never require Homebrew, developer tools or system Python. |
| AI runtime and model | Only on a Linux Worker choosing AI. Acquire a verified Magnitude package and an approved text model through the flow below. | Reuse verified compatible binaries and approved weights. Reuse a live service only when the same identity and isolation checks pass. Preserve owner settings and pins. |
| Agent integrations | Package the Relay MCP server and skill. Offer setup for an installed, selected client. | Preserve unrelated entries, authenticate locally, verify the handshake and tell the user when a client reload is required. |

Build tools such as Node, npm, uv and Git stay on build machines. First-time downloads need internet access. If offline, use already verified local components, keep healthy features usable and offer **Resume setup** when the network returns. Missing GPU support should trigger a CPU compatibility check before suggesting an OS or driver change. A Host-only install never turns on an SSH server, provisions a Worker identity or downloads model weights.

## Setup contract

### Determine what is needed

Maintain one release-specific inventory shared by packaging checks, the desktop and the protected helper. Each entry records its role, supported OS releases and architectures, required capability, trusted source, version policy, dependencies, functional probe, installer, owner, repair path and removal policy. A new dependency must have a missing, compatible, incompatible and interrupted-install test. Elevated code accepts only its own packaged inventory.

| Selected use | Must work before success | Independent or optional |
| --- | --- | --- |
| Host with no peer yet | Packaged backend running, private configuration writable, live Host session, SSH client tools available and a supported connection route | Show **Waiting for Worker**. Missing peers, external agents and AI do not prevent opening the Host. |
| Worker only | Supported isolation, dedicated identity and restricted dispatch, actual SSH listener, private task service, discovery and systemd readiness | No model or agent needed. A local service check cannot establish network reachability from the Host. |
| Paired status | Pinned identity, current approved credential and fresh authenticated aggregate response from the intended Worker | Status can remain available when the task service is stopped. Never infer readiness for tasks from status. |
| Worker with local AI | Working Worker, approved runtime, compatible text model and successful local sample | Show **Local model tested** until the specific Host has access and a paired sample succeeds. |
| Paired AI | Current target, active service, current inference grant, exact model and successful bounded end-to-end sample | An external agent is optional. Showing an inventory alone does not pass this check. |
| Agent connected | Selected client has loaded the packaged bridge, enumerates appropriate tools and succeeds at the selected operation | A successful file write or standalone bridge handshake earns **Configured** only. |

Recheck after a session, target, credential, service process, runtime version, grant, model or build change. Clear stale success immediately on a failed probe. Show the time of the last successful check separately. Avoid running model prompts on a timer or during ordinary health checks.

### Decide the action for each component

| Observed condition | Setup behavior |
| --- | --- |
| Healthy and compatible, including a newer supported version | Reuse it. Skip downloads, privilege prompts, reinstalls, service reloads and configuration rewrites. |
| Installed and stopped | Respect explicit Stop. Start only when the user selects the corresponding role or feature and requests activation. |
| Missing and required | Include the smallest supported transaction in the review. Resolve dependencies in order, verify after each stage and continue automatically. |
| Present but stale, damaged or outside the tested range | Distinguish a supported upgrade, same-version repair and an unsupported combination. Show impacts before replacing anything. Preserve a working version when replacement is unsafe. |
| Unknown owner, incomplete inspection, conflicting providers or inaccessible state | Report **Cannot verify** with the failing check. Never treat uncertainty as absence or seize another installation. |
| Unselected, declined or optional failure | Leave unrelated components untouched. Continue the independent path, show the unavailable feature and offer **Set up later**. |

### Coordinate changes and recover

1. **Inspect.** Start read-only. Capture the actual build, current user, role, service and package states, relevant trust records, available storage on each target volume and last confirmed choices. Keep fingerprints and local paths private.
2. **Review.** Derive an immutable change list for this machine, role, user and build. Include packages to add or upgrade, services exposed or restarted, prior settings affected, download and peak staging space, restart requirements and remaining manual decisions. Separate ordinary package dependencies from new trust, model licenses, firewall changes and unattended operation.
3. **Apply.** Use one machine-wide writer for system setup, updates and removal plus one owner-scoped writer for user settings. Acquire them in a fixed order. Never wait for a user decision while holding a package-manager lock. Revalidate the change list under the appropriate lock. If the inputs or scope changed, discard the stale approval and show the new differences.
4. **Track.** Associate one operation ID, revision and component with each progress event. Persist only stage, ownership, prior state, safe error code and completed steps in protected storage. Never persist administrator credentials, pairing codes, prompts, tokens or arbitrary helper output. A second window rejoins the current operation. Other users see only the applicable machine state.
5. **Verify.** Re-probe after each side effect and before declaring success. Ignore late events from another attempt. If the helper succeeds but the UI loses its reply, reconcile the package database, files, service and permissions before repeating anything. Confirm the effective state even if saving preferences fails.
6. **Resume or stop.** On cancellation, close, crash, sleep or reboot, reconcile unfinished work. Cancel outstanding approvals, finish an in-progress package commit safely and remove only owned temporary files. Resume verified downloads only when identity and content still match. Never auto-replay a pairing approval, grant, model submission or expanded privileged action. Resume from the first unverified step.

**Error handling.** Each failure reports the affected component, what still works, the last verified state and one next action. Retry transient download and probe failures with a bounded budget and visible progress. Honor server backoff. Do not loop on denied authorization, signature errors, unsupported platforms, package conflicts, changed identity or revoked access. Distinguish **Waiting for authorization**, **Waiting for package manager**, **Downloading**, **Installing**, **Restart required**, **Checking**, **Canceled** and **Needs attention**. On a timeout with an uncertain outcome, show **Checking what changed** before offering another operation.

**Recovery boundaries.** A failed optional step leaves completed independent work intact. Undo only a change made by this operation that still matches its recorded post-change state. If another process edited the same setting, stop and show the conflict. Never assume an entire OS package transaction can be rolled back. Where reversing a step would restore access or remove a shared package, leave it intact and explain the remaining recovery action.

## Implementation order

### 1. Make the release reproducible

**Owner — Packaging.** Work in [package metadata](../desktop-app/package.json), [packager](../desktop-app/electron-builder.config.js), [runtime staging](../scripts/stage-python-runtime.sh), [post-install hook](../packaging/linux/after-install.sh) and [package workflow](../.github/workflows/desktop-package-smoke.yml).

- [ ] Build both installers from one clean revision. Embed version, commit, platform, architecture, protocol compatibility and payload hashes. Include the model adapter, task service and socket, Host session/inference modules, setup resources and helper. Give the new candidate a unique version.
- [ ] Inspect the actual generated DEB dependency list and desktop launcher on a minimal graphical install. The post-install hook secures packaged files. It must not start a Worker, alter SSH, download models or recursively invoke the package manager.
- [ ] Verify macOS signing, notarization and Gatekeeper on a fresh download. Verify Linux package provenance, contents, modes and dependency resolution. Publish a release manifest that binds both artifacts to the reviewed revision and digests.
- [ ] Test the **downloaded** package in addition to the build output. Keep unsigned CI previews clearly identified. Ship only combinations verified by the acceptance matrix.
- [ ] Define the release matrix before choosing package versions. Record the exact OS, architecture, desktop session, package provider, kernel, systemd, sandbox policy, runtime version and compatible peer protocol. Test Host and Worker roles independently. A Linux machine may qualify as a Host even when its isolation features prevent Worker use.
- [ ] Test startup from a clean account, a relocated Mac app, a read-only disk image, a stale launcher and a second copy. Require a stable installed location before configuring client paths or updates. If the backend cannot launch, show a recovery screen independent of that backend. If the app itself cannot launch, the graphical installer must offer a viable repair.
- [ ] Verify the initial installer before privileged scripts run. Specify the trusted release channel, signing identity, key rotation, revocation and recovery process. Reject an untrusted or incomplete release, including a valid checksum from the wrong publisher. Never ask users to disable OS protections. Inventory redistribution terms and required notices for shipped runtimes and downloaded components.

**Exit** — both apps launch without a checkout or development tools. About, the active backend and the installed helper agree on build identity.

### 2. Add one shared setup and repair flow

**Owner — Desktop.** Extend [the desktop backend](../app/relay_app.py), [lifecycle](../app/lifecycle.py), [configuration writes](../app/config_io.py) and the [Electron route allowlist](../desktop-app/main.js). Reuse the local authenticated bridge. Keep setup operations unavailable to remote Hosts and MCP clients.

- [ ] Separate read-only detection from changes. For each component report a stable ID, observed version, state, required action, estimated bytes when known, permission needed, progress and a safe error code. Distinguish missing, stopped, incompatible, blocked, installing, verifying, ready and skipped.
- [ ] Compute the actions for the chosen role in the backend. Accept only fixed local actions and reviewed selections from the UI. Recheck prerequisites at execution time. Never pass arbitrary commands, package names, download URLs or filesystem paths from the renderer to an elevated process.
- [ ] Show **Already available**, **Will install** and **Needs attention** before applying changes. Use one **Set up** action, then live progress with keyboard access, screen-reader announcements, cancel, retry and a concise cause when blocked.
- [ ] Serialize setup, update, repair and role changes. Save only non-sensitive checkpoints atomically. After a crash or relaunch, inspect reality and resume the unfinished step. A repeated click cannot start another transaction or duplicate a service, credential, model or client entry.
- [ ] Allow safe cancellation between changes and during supported downloads. Let an active package transaction finish safely. Reconcile its result before retrying. Separate authorization, installation, service startup and model loading timeouts.
- [ ] Make **Check setup** read-only. Return a reviewed operation reference to the local UI. Starting, canceling, retrying and reading progress must be bound to the initiating session and operation. Reject an invalid origin, expired approval, unexpected field, stale request or untrusted helper response. Reuse existing local authentication and allowlists.
- [ ] Preserve the selected action and reading focus during background refresh. Provide a plain-language failure, details on demand and a redacted diagnostic preview. Use the [desktop accessibility requirements](../DESIGN.md#interaction-and-accessibility) for setup, authentication recovery and repair.

**Exit** — a second setup run on a healthy machine performs no package writes, extra downloads, restarts, permission changes or repeated prompts.

### 3. Provision and verify the Linux Worker

**Owner — Linux.** Extend the protected helper and lifecycle code. Keep the [sandbox](../app/sandbox_runtime.py), [credential store](../app/worker_credentials.py) and [private socket](../app/task_socket.py) as the enforcement points.

- [ ] Inventory installed package state, architecture, disk space, package-manager lock, configured repositories, held packages and service ownership. Use a fixed dependency allowlist. Preview the transaction, reject unexpected removals or downgrades, and recheck the approved set inside the helper.
- [ ] Use the trusted graphical authorization path already used for credential operations. Resolve the protected helper and `pkexec` by their trusted absolute paths and use isolated system Python. Bound and sanitize progress messages. Avoid the current single blocking Start timeout for long package downloads. Handle offline, locked, canceled, broken-package and insufficient-space states independently.
- [ ] Preserve the existing ordering that confines any prior Relay account before package actions that may start SSH. Validate and preserve unrelated settings, host keys, ordinary sessions and existing socket activation. Install missing components, validate the restricted identity and dispatcher, then enable the managed service.
- [ ] Verify the effective SSH listener and port, sandbox startup, delegated cgroup, private task socket and beacon before showing **Worker running**. Recheck the running executable against the installed build. On ambiguous timeout, reconcile before stopping or restarting any existing service.
- [ ] Start on boot after explicit Worker setup. Preserve deliberate Stop across upgrades and reboot. Show separately that authorized status may remain available via SSH until the Host is revoked.
- [ ] Plan storage for download, staging, unpacking and rollback on the actual filesystems. Distinguish free space, quotas, exhausted inodes, read-only paths and missing mount points. Check time, certificate validation, configured proxy, repository availability and package signatures without logging secrets or weakening verification.
- [ ] Before activation, reject unrelated accounts or groups using Relay names, unsafe file ownership, untrusted links, incompatible SSH policies and ambiguous listeners. Detect a disabled or masked service and an existing administrator-managed policy. Offer a scoped fix only when supported. Preserve custom ports, service aliases, host keys, unrelated users, ACLs and active SSH sessions.
- [ ] Handle role switching as a verified transition. Stop accepting new work, show active work and offer to wait or cancel owned work. Confirm the previous role is inactive before activating the next. A failed Stop must retain the observed running or unknown state. Never disable unrelated services to complete a switch.

**Exit** — a clean supported Linux system with no SSH server can become a working Worker from the app. A preconfigured machine keeps its unrelated SSH access and policy.

### 4. Make connectivity diagnosable from both screens

**Owner — Pairing.** Use [pairing](../app/pairing.py), [pairing transfer](../app/pairing_transfer.py), discovery and [Host transport](../compute_handoff.py).

- [ ] Show **Service running**, **Reachable from Host** and **Identity verified** separately. Check macOS local network permission, local SSH binding, UDP 45454 announcements, Avahi/Bonjour publication and browsing, the temporary pairing exchange and the actual SSH port independently.
- [x] **Source UX** — Put the pending Host request before Linux Worker readiness with a prominent review action and expiry countdown; show the deadline on Host and explain recovery after expiry. Preserve the two-minute limit and explicit code comparison/approval. Desktop security and discovery tests pass; see the 19 December pairing-request UX tracker entry. Source relaunch passed; physical pairing is still pending.
- [ ] When the address changes, use a discovery result only as a candidate. Verify the saved Worker key and a fresh authenticated status sample before committing a new address. On key mismatch stop and require explicit re-pairing. Never silently replace a pin.
- [ ] Support a graphical direct-address route for an existing LAN/VPN. Offer a short-lived pairing invitation that carries the same public request and commitment as discovery. Validate the private address, intended peer, expiry and return connection. Keep the same five-digit comparison, explicit Worker approval and pinned status check. Never treat the invitation itself as authority.
- [ ] Diagnose timeout, refusal, missing listener, isolated Wi-Fi, expired request and denied credential separately. Where supported, offer an explicit, reversible firewall exception restricted to the intended peer, interface and port. Preserve other rules. Never disable the firewall or expose the model API.
- [ ] Use the current private IPv4 pairing boundary for this milestone. Test dual-stack hosts, multiple adapters, duplicate names, DHCP changes, VPN route changes and wrong return addresses. For IPv6-only or unsupported routes, explain the limitation without widening the address policy. A previously paired machine can reconnect without fresh discovery when the pin still verifies.
- [ ] Keep the previous pairing active until the new pinned status succeeds. Expire the review, temporary listener and temporary firewall allowance on success, rejection, timeout, Stop and recovery from a crash. If Linux approved a key but Mac verification failed, show that the credential may still be active. Offer resume or local revocation without deleting a pre-existing approval.

**Exit** — on a trusted pair the Host receives a fresh sample. Losing a beacon, losing SSH and losing a model each produce a different recovery action.

### 5. Provision local AI from Compute Relay

**Owner — Inference.** Keep runtime installation and model management on the Linux desktop under local owner control. The Worker service continues to accept only approved bounded text tasks. This replaces the earlier assumption that the owner would separately install Magnitude.

| Observed state | Automatic action after AI setup is selected | Verification or recovery |
| --- | --- | --- |
| Existing compatible service | Reuse an approved instance only if it passes the same isolation and ownership checks as managed serving. Otherwise offer a separate reviewed instance and preserve existing data. | Verify the intended process owns the endpoint. An unknown listener or another user's service blocks prompt submission. |
| Installed but stopped | Locate the desktop or owner CLI even when the graphical environment has a different PATH. Start it for the approved session through the verified boundary, then await readiness. | Avoid a duplicate server. Preserve custom configuration. Explain a port conflict or incompatible version and offer a reviewed repair. |
| No runtime | Download the approved Linux amd64 Magnitude desktop DEB automatically. Verify it and install it through the graphical package transaction. | Run onboarding as the desktop owner. Serve only through the isolated instance after approval and verification. |
| Suitable model present | Reuse the exact supported ID and available weights. Prefer a previously selected compatible model. | Confirm it can load, serve text and complete the local fixture. A cached model listing is insufficient. |
| No suitable model | Obtain hardware recommendations, show the smallest suitable text model and an alternative if available. After approval, let Magnitude acquire and load it. | Check storage, memory, model provenance, license and actual placement. Surface progress, interruption, safe retry and a smaller option when needed. |
| No compatible device or model | Explain the measured limiting resource. Check CPU eligibility when acceleration is unavailable. | Preserve status and pairing. Never fall back silently to the Mac, the cloud or another model. |

#### Runtime installation and verification

- [ ] **Verify the supply chain.** Use the [upstream Linux installer](https://magnitude.dev/install.sh) as the reference for publisher-signed release metadata, size and SHA-256 checks. Approve a tested version and publisher key in the Relay release process. Validate package identity, architecture, version, allowed source and digest again before installation from private staging. Reject tampering, unauthorized redirects and unexpected downgrades. Never run a downloaded shell script as root.
- [ ] **Keep setup local.** Follow [Magnitude's first-run and service guidance](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/headless.md). Open the upstream app only when its onboarding or terms require interaction. Use the [documented CLI](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/cli.md) under the approving owner for hardware inventory and model recommendations. Run approved pulls in separate staging and load verified weights only inside the [managed boundary](#private-local-inference). Validate structured output and limit it to approved model IDs. Only Magnitude retrieves weights. No arbitrary model URLs, custom code or installer input from the paired Host.
- [ ] **Supervise startup.** Start the isolated runtime for its approving owner on subsequent AI-enabled sessions. Keep its restricted service identity separate from the owner’s login account. Reattach after an app restart. Test lock, logout, reboot before login and sleep separately. For unattended AI, offer a separate opt-in, supervised non-root service only after verifying model ownership, startup, shutdown and access isolation. Never enable persistent user sessions silently. Report **Waiting for owner sign-in** when required.
- [ ] **Protect prompts.** The [local API](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/remote-access.md) uses loopback without caller authentication. Verify the intended serving identity and endpoint before use. Test unauthorized local clients against the [security requirements](#security-and-deferred-work). If the shared loopback service cannot enforce the required boundary, isolate the managed runtime and its broker before qualifying that configuration. Do not enable remote access or pass management credentials to a Host.
- [ ] **Prove generation.** Run a small visible synthetic prompt with the selected model, then repeat through the actual paired Host after approval. Test first load, cancellation and cleanup, invalid streams and both LF and CRLF event separators. The source handles fragmented CRLF. Keep that regression and verify real runtime framing, final-stop and truncation behavior on the installed pair.
- [ ] **Keep access explicit.** Explain that today's inference grant covers all exposed Magnitude models, including later additions. Never infer this grant from pairing, runtime setup or model selection. Recheck permissions after revocation, upgrades and changes of Host.
- [ ] **Resolve endpoint ownership before implementation.** Prove the service can identify and reach the intended owner's runtime without trusting a response on port 10100 alone. Bind the connection to the verified provider for the duration of a request. Handle service replacement, other logged-in users, multiple installations and custom ports. When ownership or isolation is inconclusive, block inference, retain status and offer a verified repair. No network scan or silent takeover.
- [ ] **Make model approval specific.** Show the source, revision, size, storage location, expected context, license and actual resource requirements when available. Distinguish an unavailable recommendation from an empty list. Handle restricted models, declined terms, interrupted transfers, changed artifacts and insufficient memory during first load. Obtain new approval if the model or download scope changes. A remote request can never trigger acquisition.
- [ ] **Verify the real execution path.** Recheck access from the restricted Worker context as well as the desktop. Test runtime updates, missing or renamed models, unsupported text format, inventory limits and cold loading beyond discovery timeouts. Keep the selected model visible or report why it is unavailable. Revalidate after model or runtime changes. Do not equate a completed download or an HTTP success with a usable answer.

**Exit** — on a clean Worker the owner can reach a real paired answer by installing only Compute Relay and approving setup. On a machine with a working runtime and model the same journey downloads neither again.

### 6. Finish Host and agent setup

**Owner — Host.** Extend the existing integration and [session checks](../app/host_session.py), [model tools](../app/host_inference.py) and [Compute Handoff skill](../skills/compute-handoff/SKILL.md).

- [ ] Run the packaged bridge with its own Python interpreter and stable installed path. Detect supported clients. Offer **Connect** for each chosen client and preserve its unrelated settings with reversible writes. Offer desktop tasks when the client is absent.
- [ ] Check MCP initialization and tool listing, then verify the selected agent actually loads the bridge. Differentiate **Configured**, **Reload agent**, **Worker connected**, **Model available** and **First answer verified**. Recheck after a role, grant, model, build or target change.
- [ ] Use the three-line 401 fixture in [J1–J3](#j--run-the-same-task-through-three-clients). Show the destination, model and exact text. Require fresh inventory and the pinned Worker. Bind status and cancel to the same Worker across target switches. Accept only a completed, successful result. Confirm the lead agent treats the response as untrusted advice.
- [ ] Keep one active target per Host profile. Never move an outstanding task, pending prompt or grant to a different Worker. Reconcile ambiguous submissions against the original Worker and credential within the retention window. On expiry or service restart, explain the uncertainty and require a deliberate new submission.
- [ ] Test each advertised client independently. Handle absent, managed, read-only, malformed, symlinked or concurrently edited settings and prior manual registrations. Show conflicts before writing. Preserve unrelated settings and restore only Relay's own entry when disconnected. A client failure must leave the desktop usable.

**Exit** — desktop and selected agent each complete one task on the intended Linux model. Removing inference permission disables submission while retaining authorized status. No unsupported shell, project, browser, file or Git tools appear.

### 7. Protect upgrades, repair and removal

**Owner — Release and recovery.** Extend [update handling](../app/release_update.py), the protected helper and lifecycle checks.

- [ ] Offer **Check setup** and **Repair missing components** from either role. Reuse the same detection and installation logic. A broken installed payload needs a recovery path through a fresh verified installer even if the existing app cannot open.
- [ ] Inspect package-manager state, on-disk files, active process, service start time and build identity before changing an installation. Reproduce the Mint failure where an active process survived removed files. Preserve the process until the replacement payload and recovery path are verified.
- [ ] Preserve trusted identities, grants, client settings, models and explicit Stop. Verify the replacement before switching active processes. Test interrupted upgrade, old windows, failed launch and restart. Prevent downgrade to a reader that rejects `inference_epoch`. Never restore a revoked grant to make an old version work.
- [ ] Make the Debian install hook idempotently reconcile an already-installed managed Worker after upgrade or same-version repair. Fresh installs must leave the Worker stopped until the owner starts it; upgrades refresh only the marked Relay unit when it was active and confirmed idle, preserving an explicit stopped state. If the task broker is busy or too old to confirm idleness, leave the service running and surface a pending refresh for owner-controlled Stop/Start. Never change `pkexec` ownership or setuid bits to force authorization.
- [ ] Add an in-app **Repair this version** action for a stale Worker when the desktop package version already matches. The `0.2.18` preview added the Debian hook, task-idle gate, deferred-refresh state and running-window check. The `0.2.19` source corrects how the desktop compares builds. Keep the Worker mismatch visible when a refresh is deferred; never kill an old GUI process or interrupt an active inference task without the owner's decision.
- The [earlier Linux attempt](../progress.md#linux-worker-upgrade-and-version-mismatch--2026-12-18) ended before authorization. [Subsequent CI](#parallel-implementation-checkpoint) passed. Repeat 07f–g with the packaged relaunch fix, then verify the desktop and Worker service independently.
- [ ] On removal, distinguish Relay-owned resources from pre-existing or shared packages, SSH settings, services, firewall rules and model data. Offer explicit cleanup choices and preserve shared components. Record only sanitized versions, stage results, timing and error codes in exported diagnostics.
- [ ] Distinguish **Update**, **Repair this version**, **Recover missing installation** and **Pair again with restricted access**. Handle a missing package, residual configuration, unpacked or half-configured package, identical version with different contents, and a newer unsupported schema. Never silently downgrade or import a legacy owner-account connection as a restricted pairing.
- [ ] Test compatibility in both update orders. With an older peer offer only the verified common capabilities and indicate which computer needs an update. Defer disruptive changes during a model download, active task, grant change or pairing review. Invalidate stale client state after restart and recheck the actual running build.
- [ ] Distinguish Host **Forget** from Worker **Revoke**. Forget erases the local target only. Revoke must be verified at the Worker, including old job access. If the Worker is offline, leave remote revocation explicitly unconfirmed. Do not delete a Host identity still used by another pairing.
- [ ] Cover normal app removal and removal outside the app. Ensure Relay-owned forced commands cannot turn into general login access when the dispatcher is missing. Stop and disable the owned service during confirmed removal, preserve unrelated authentication and prevent a later reinstall from silently restoring prior access. Show what still needs cleanup when only the Mac app was moved to Trash.

**Exit** — repair restores the missing component alone. A failed upgrade leaves a safe route to recovery. Uninstall leaves independent software, keys, models and ordinary SSH usable.

### 8. Select an existing Linux system utility

**Owner — Coordinator.** Check Linux Mint community recommendations, current upstream maintenance and exact distribution compatibility before implementing overlapping features.

- [x] Review Stacer, the maintained Stacer fork and the community-suggested Nexis. Select Nexis because it covers the requested monitoring and cleanup and adds current hardware/resource charts, disk analysis, GPU monitoring and system tools. Keep the forum's caution about broad cleaner and service controls visible.
- [x] Select the upstream x86_64 AppImage for Mint 22 rather than adding a third-party package repository. Mint 22's Qt libraries are below the requirement for the latest Nexis `.deb`; upstream directs Mint 21/22 users to the AppImage.
- [x] Download the exact upstream release, verify its published SHA-256, install under the current user's Applications directory and create a local launcher. Record exact version, source, digest and launch result. Do not add an APT PPA or alter system package sources.
- [x] Launch the verified desktop entry and confirm that the Nexis Dashboard window opens.
- [ ] Review the current resource metrics and cleanup preview in the app. Use read-only monitoring first. Do not run deletion, schedule cleanup, alter services/startup/CPU settings or use elevated cleaner choices without an itemized preview and explicit authorization.

**Exit** — the current user can launch the verified upstream app and inspect resource pressure. Cleanup remains a separate user-confirmed operation; never claim file cleanup alone will reduce active CPU or memory use.

### 9. Apply automatic background CPU prioritization

**Owner — Coordinator.** Check whether an existing Linux application can safely pause background work on this device. Distinguish CPU throttling from freeing resident memory.

- [x] Compare Nexis, Spry, FrostByte, app-powerd, lmkd-linux and systemd-oomd against Mint 22.2 Cinnamon/X11. FrostByte's RAM-aware idle freeze depends on a GNOME Shell extension and is not compatible with the installed desktop. systemd-oomd terminates configured cgroups with `SIGKILL`; it does not pause and restore applications. Inspected lmkd-linux source: it has no published release or Cinnamon adapter, its default policy includes process termination/kill actions, and this device lacks the Rust compiler it requires to build. Do not install it as an unreviewed daemon.
- [x] Choose upstream Spry v0.7.0 as the compatible CPU-focused option. Its Linux x64 archive matched the digest published by the official GitHub release API. Install the binary per-user at `~/.local/bin/spry` and add a desktop-menu entry at `~/.local/share/applications/spry.desktop`; no system packages, service, or global settings changed.
- [x] Start Spry in the current session and inspect its status. A later sample reported Saver mode, active window `firefox-bin`, 36% CPU, 33% memory free, and five `magnitude` background processes in `ease` state; no process was frozen. A follow-up status reported 18% CPU and 38% memory free with all five still eased, while `/proc/pressure/memory` showed `some avg10=0.01`, `full avg10=0.00`. Follow-up I/O PSI was `some/full avg10=4.42/3.58`. These are transient samples, not a controlled before/after performance result.
- [x] Record the limitation: Spry can hold busy background GUI apps and restore them on focus, but its upstream documentation explicitly says it does not shrink their memory. The installed option therefore addresses background CPU contention, not the original RAM-reclamation requirement.
- [x] Enable Spry's per-user start-at-sign-in entry with its supported `spry install` command, as requested for automatic behavior. Verified it created `~/.config/autostart/spry.desktop`; no system service or privileged setting was added.

**Exit** — this device has a reversible, user-level background CPU helper. Do not describe it as a memory cleaner. Keep the Nexis Cleaner preview in `SYS-01` separate from process resource management; do not run deletions or kill applications as part of this packet.

## Delivery and verification

Start with package identity and the shared setup states. Linux provisioning, network recovery and AI setup can then proceed independently. The desktop owner integrates the shared UI and API routes. The Linux owner integrates changes to the privileged helper. Complete the Host path and upgrade tests before qualifying a release.

**First implementation milestone** — On a clean Mint test system with no SSH server, install the DEB, choose **Set up Worker only** and verify status from the Mac. Repeat setup and prove there were no extra system changes. Add AI provisioning to that same flow next. Do not require a separate status-only installation before AI setup.

### Decisions that still need evidence

Resolve each item before depending on it. Record the choice, test environment and evidence in the release record. A failed feasibility check is an open requirement, never permission to quietly substitute a manual install.

| Owner and point of decision | Evidence to obtain | If the check fails |
| --- | --- | --- |
| Packaging, before choosing a supported distribution | Confirm the actual graphical installer resolves all bootstrap dependencies and handles an upgrade with an active Worker. Identify the exact supported OS versions and security policy. | Fix the packaging or qualify another graphical installer path before advertising that distribution. |
| Linux, before enabling SSH on a clean machine | Show when the package starts SSH, what interfaces it exposes, and whether the existing policy can confine the Relay identity throughout installation. Verify that administrator policy and unrelated sessions survive. | Stop before a transaction that would create unreviewed exposure. Preserve existing access and present the specific conflict. |
| Inference, before promising automatic setup | Confirm the chosen Linux runtime artifact can be authenticated and installed, its owner can be verified, its local interface is suitably isolated and a supported model can be acquired under its terms. | Keep status available. Block the AI claim until a safe automatic path works. Never silently switch engines. |
| Host, before enabling each integration | Verify the installed client's supported configuration location, reload behavior and observable tool use on each target OS. | Keep the desktop path usable. Report the client as unverified until a genuine client round trip succeeds. |
| Release, before shipping upgrades | Prove the allowed upgrade and recovery paths for each supported predecessor, including restricted registry versions and package removal outside the app. Require fresh pairing for legacy owner-account credentials. | Stop unsupported transitions before destructive actions. Preserve existing access restrictions and offer verified recovery from the installer. |

### Test ownership

Use the [installation case catalog](#installation-case-catalog) for the individual actions and expected observations. The table maps each group to the implementation and hardware checks that supply its evidence.

| Test | Required result | Existing coverage to extend |
| --- | --- | --- |
| INSTALL-01 · Clean Mac and Linux desktops | Install only the two Relay packages. No developer tooling, preinstalled SSH server, Magnitude or model. Complete the desktop sample without an agent. | Packaging, desktop, lifecycle, Linux helper and hardware P1–P3, S1–S3, J1 |
| INSTALL-02 · Existing and partial installs | Test fully provisioned, one dependency missing at a time, installed but stopped, old versions, prior keys, custom SSH port, CLI-only runtime and cached models. Record actual changes. | Linux helper, setup, pairing, credentials and hardware N2–N4 |
| INSTALL-03 · Repeat or interrupt | Run setup twice, double-click Start, cancel authorization, lose the network, exhaust disk, encounter a package lock, interrupt model acquisition and relaunch. No duplicate work or lost state. | Lifecycle, desktop security, configuration, updater and hardware P4, R1–R4 |
| INSTALL-04 · Trust and compatibility | Reject altered packages, untrusted helper paths, unknown local listeners, unsafe input, changed pins and unsupported sandbox policy. No automatic security weakening. | Packaging, sandbox, desktop security, Worker protocol and hardware A1–A4, T3–T4 |
| INSTALL-05 · Network and service lifetime | Exercise blocked multicast, stale address, isolated Wi-Fi, SSH refusal, lock, logout, reboot, suspend and deliberate Stop. Record pre-login model behavior. | Discovery, pairing transfer, Host status transport and hardware R2–R6 |
| INSTALL-06 · Real AI | Test direct and paired generation, model loading, streaming, cancel, capacity recovery, access removal and active-target changes. Measure first visible text, speed and resource use. | Magnitude adapter, task service, Host inference, recovery and hardware M1–M3, T1–T6, B1–B3 |
| INSTALL-07 · Upgrade and uninstall | Test a clean install and upgrades from supported prior versions, including failed Mint installation and incompatible registry rollback. Preserve unrelated data. | Updater, Linux helper, credentials and hardware P3–P4, C2 |
| INSTALL-08 · Roles, owners and agents | Verify role transitions, independent owner permissions, client configuration recovery, loaded tools and one real answer per supported client. | App config, Host session, desktop security, Host recovery and hardware D1–D4, J2–J3, T3, R2 |
| INSTALL-09 · Accessibility and support | Complete the journey using accessibility tools. Redact exported diagnostics and verify an independent user's installation from the public guide. | Desktop UI, diagnostics, design requirements and hardware C1–C2 |

### Launch checklist

**Current decision — IN PROGRESS.** Full launch includes local AI. Source defects remain open and no signed candidate has been accepted. See the [review outcome](#review-outcome) for the next assignments and [checkpoint](#parallel-implementation-checkpoint) for CI, signing, evaluation and hardware evidence.

**Freeze scope in RLY-03.** Name the macOS arm64 Host, Mint amd64 Worker, Linux Host regression target, desktop installer, supported predecessor versions, runtime, model, LAN and at least one real Mac agent client with its version. If a version or model needs a feasibility check, record its selection criteria and owner now and resolve it before candidate freeze. Record Codex and Claude separately when both are offered. Include every additional advertised configuration. Keep an unqualified target visible as such. An owner-approved scope change must state the reason, removed claim and required future test. Preserve the original result.

**Count cases before testing.** Expand the [95 named cases](#work-queue) into one row per applicable environment, variant and outcome in the [run record](#run-record). Split multiple failures within a row, such as the separate network faults in INSTALL-05a. Distinguish original devices, previews, disposable signed installs and physical signed installs. Only the candidate rows count toward acceptance. Record the required environment and reviewer before running each case.

| Required evidence | Pass condition | Current candidate evidence |
| --- | --- | --- |
| Source and evaluation · 01–18 | Reviewed changes, all affected requirements traced to checks, both P1 platforms, real sandbox job and independent Harness² comparisons. Account for each evaluation family and every skip. An honest discard is a valid evaluation result. | Pending |
| Supply chain · 19 | One reviewed source SHA, unique version, signed release manifest, DMG, updater ZIP and DEB. Verify trust, downloaded hashes, notices and supported recovery package. | Pending |
| Clean installation and recovery · 20 | P3/P4, S1–S3, applicable INSTALL-01a through 09c and MIX variants, both upgrade orders and removal. GUI-only success from clean accounts, zero extra work on repeat, no lost data or restored grants. | Pending |
| Real connection · 02/21 | Fresh N1–N4 on the installed pair. One pairing action, owner confirmation, pinned status with AI declined, actual services identified and existing SSH preserved. | Pending |
| Real AI · 22 | M/A/D/J on the named pair. Prove one Linux generation per successful submission, correct returned answer and independent lead review. Run J1 without an agent, J2 via installed CLI and J3 in each selected client. | Pending |
| Safety and recovery · 20–22 | T/R including late responses, target switch, cancellation to engine idle, revocation, restart, lock, logout, suspend and reconnect. No duplicate or leaked task. Complete C2 on each exit. | Pending |
| Usability and claims · 23 | First-time tester completes INSTALL-09d without coaching. Check keyboard, screen reader, redaction, recovery and every download link. Report B1–B3 separately. Missing speed evidence excludes a speed claim. | Pending |
| Release rehearsal · 23 | Independently confirm C1, cleanup, staged promotion and the recovery drill below. Record reviewer, release owner, evidence references and outstanding risks. | Pending |

For each configuration require **planned = PASS + FAIL + BLOCKED + NOT RUN + N/A** using the latest valid verdict per case. Retain failures and retests in history. An independent reviewer must justify every N/A by scope or architecture. Unavailable equipment, missing authorization, flaky results and an unrun check cannot become N/A. Expected denial passes only if observed safely and the recovery step also works. Count optional performance findings separately. Reconcile all unchecked requirements against the packet and case records. No unexplained gaps.

**Decision rule**

- **IN PROGRESS** while a required fix, test or review can still be performed. Continue work.
- **BLOCKED** when every remaining path needs external action. Give the failing case, exact missing input, owner, safe state and first check to resume. Keep successful independent results.
- **READY FOR LAUNCH** only after RLY-01–23, all applicable prelaunch requirements and every required checklist row pass for the same candidate. Require zero unresolved release blockers and zero required failures, blocked cases or unrun checks. Report an explicitly limited result if only status or a subset of required clients works. That leaves the full milestone open.
- **RELEASED** only after authorized RLY-24 publication and verification. Track the voluntary pilot and wider rollout separately in RLY-25.

**Candidate integrity and recovery**

1. Build and sign once from a clean checkout. Record source SHA, workflow run, channel, version, artifact names, sizes, SHA-256 hashes and trusted signer together. Keep the tracker and external guide revisions separate from the frozen build SHA. A later evidence-only commit must never move the release tag or trigger a rebuild.
2. Privately rehearse download and update from a supported predecessor. Check both peer orders, the accepted hashes, launched build, status and a synthetic answer. Simulate a missing asset, stale feed, interrupted promotion and wrong digest. Keep the last safe channel available. Rehearse withdrawing a bad update and restoring a compatible release or using verified forward repair without reverting credential state.
3. For changed shipped bytes, reopen the affected source work, rerun P1, assign a fresh candidate and repeat P2 through C2. Never transfer passes between builds. For a guide-only change repeat affected link and first-use checks. For a changed client, model or OS repeat the affected configuration and dependent claims.
4. After authorized publication, download through the public README, site and updater on clean test machines. Verify tag target and hashes, install, reconnect, run status and the synthetic handoff and perform C2. On a mismatch or failed smoke test, stop rollout, use the approved recovery path, report impact and reopen the affected checks. Never overwrite an existing release asset.

**Handoff result** — give the decision, exact supported configurations, build and guide revisions, test totals by environment, excluded claims, failed or unrun IDs, independent reviewer, cleanup state and next action. Keep private logs outside the repository.

### Release decision

**Block the affected release** for unauthorized changes, data loss, untrusted execution, weakened isolation, wrong-target activity, failure to revoke, sensitive diagnostics, false readiness or an unrecoverable install. **Block the affected feature or platform claim** if a required journey is broken or unverified. Preserve working independent features. A status-only result cannot support an AI claim. An external agent failure cannot invalidate a separately demonstrated desktop result.

- [ ] Run the full source suites on macOS and Linux, including the real Linux sandbox cases. Run graphical install and recovery tests on disposable systems before the physical pair.
- [ ] Have someone unfamiliar with the project use only the staged downloads and the proposed public guide. Record prompts, elapsed time to first answer, bytes downloaded, reused components and any manual intervention. A required terminal step, separate dependency search or manual configuration edit fails the installation requirement.
- [ ] Record the exact build pair, OS versions, runtime, model, hardware and INSTALL-01 through INSTALL-09 evidence in the [hardware run record](#run-record). Include [combined failures](#combined-failures-and-retest-rules), unresolved variants and evidence for each approved exception. Keep functional readiness separate from performance claims.
- [ ] Stage README, website, release notes, troubleshooting, agent skill and installer links together for the verified build. Keep developer build commands in contributor documentation. Reserve public claims for RLY-24 and only for configurations that passed.

## Security and deferred work

### Required for this milestone

**Trust boundary.** Trust the OS, installed helper, dispatcher and broker. Treat Host requests, discovery messages, model output and returned files as untrusted. The Host authenticates to a credential-scoped dispatcher, which checks grants before reaching the task service. Only the local owner can change grants. The task must never reach the owner's shell, home, SSH agent, personal desktop or service-management sockets. Shared kernel and GPU drivers remain part of the attack surface.

- [ ] Keep the installed dispatcher and privileged helper fixed and root-owned. Use a dedicated unprivileged identity and Relay-specific keys. Disable arbitrary SSH commands, PTYs, forwarding and startup scripts for Relay credentials. Verify fingerprints and explicit local approval.
- [ ] Recheck the credential and operation grant at dispatch and during generation. Scope task IDs, output, cancellation and deletion to that credential. Keep status independent of the task service. Enforce protocol, input, output, deadline, queue and retention limits.
- [ ] Test the installed sandbox and its namespaces, cgroup limits, private tmpfs, inode limits and descendant cleanup. Keep model text untrusted. Never give the model project tools or owner-account access through the text handoff.
- [ ] Authenticate and constrain the local model runtime. Loopback alone does not protect against other local users. If the boundary cannot be enforced, block the affected AI configuration while retaining status and pairing.
- [ ] Review all exposed app, CLI and MCP paths for bypasses. Test unauthorized local IPC, changed pins, revoked credentials, malformed frames, stale tasks and resource exhaustion. Keep prompts, secrets and private paths out of diagnostics.
- [ ] Verify package provenance and signing, dependency inventory and SBOM, update integrity, supported OS policy and uninstall ownership. Record residual kernel and GPU driver risks. Require independent review of the exact release candidate.

### Deferred capabilities

Keep these entries unchecked until the current pair has been measured and a specific follow-up is selected. Use the same claim, review and evidence rules as RLY work. The [resource-sharing report](../docs/research/mac-linux-resource-sharing.md) supplies the comparison methods. Record the limiting factor here before changing priorities.

- [ ] **NEXT-01 · Network and latency · after B3.** Pairing and Host owners compare the same approved task on Wi-Fi and available Ethernet, including SSH setup, status latency, jitter, throughput, first text and reconnect. If polling dominates, prototype bounded waits on new text before session reuse. Deduplicate verified routes, preserve pin and grant checks, unplug during generation and demonstrate one job and ordered output. Keep the simpler route when no gain is measured.
- [ ] **NEXT-02 · Isolated recipes · after RLY-17, RLY-23 and a separate execution grant.** Sandbox owner stages only the committed `app/build_info.py` and `tests/test_build_info.py` blobs for a fixed Linux test recipe. Bind revision, hashes, recipe and quotas to a fresh workspace. Enforce namespaces, syscall filtering, cgroup and tmpfs limits. Return bounded results with actual test and skip counts. Verify deliberate pass/failure, stale inputs, cancellation, timeout, revocation and descendant cleanup. Deny owner files, Docker socket and networking.
- [ ] **NEXT-03 · Git and remote builds · after NEXT-02.** Transfer owner-selected committed objects only. Disable hooks, helpers, alternates and uncontrolled configuration. Bound expanded bytes, object counts, filenames and links. Reject unsupported LFS, submodules and unsafe references. Verify result digest, base ancestry and sole result ref before importing into a separate Host worktree. Test dirty checkout, malicious or partial bundles, empty changes and stale results. Never merge or push returned code automatically. Compare cold, warm and one-file-change runs with the same Linux target on Mac virtualization.
- [ ] **NEXT-04 · Network broker · after NEXT-02.** Add a separate explicit grant for public research. Validate destination, resolved addresses and redirects on every request, pin the connection with verified TLS, and bound methods, redirects, bytes and duration. Reject private/LAN, link-local, metadata and proxy routes. Return untrusted text with provenance. Keep search queries explicit. Add dependency access only with separate scope and short-lived credentials. Use synthetic DNS and redirect fixtures. Execute downloaded code only in isolation.
- [ ] **NEXT-05 · Cache, search and batch · after NEXT-03.** Storage owner separately budgets persistent storage by owner and project. Verify chunks, quota, eviction, deletion and recovery. Include input revision, toolchain, recipe and dependencies in cache identity. Measure freshness after edits, transfer cost, retrieval quality, bytes and Mac memory pressure. Start with disposable cache data, then approved text indexing and local batch inputs. Label cached results and preserve originals.
- [ ] **NEXT-06 · Browser and desktop · after NEXT-02 and NEXT-04 for web access.** Desktop and sandbox owners create a separate task profile, display and accessibility bus. Exclude personal cookies, clipboard, keyrings, extensions and sockets. Restrict screenshots and controls to that session and export artifacts through validated bounds. Check X11 and Wayland independently, including denied permissions, cross-session access and teardown.
- [ ] **NEXT-07 · Model service extensions · after RLY-09 and RLY-22.** Qualify each opt-in independently. For unattended use prove non-root supervision, pre-login behavior, logout, stop and removal. For acceleration prove CPU baseline, selected device isolation, memory ceilings, thermal behavior, cancellation and actual placement. Evaluate another local provider only when warranted by measurements, with equivalent ownership, no cloud fallback and no automatic model changes. If narrowing grants by model, require explicit owner selections, deny newly added IDs and invalidate affected tasks on access changes.
- [ ] **NEXT-08 · Scheduling · after measured task routes exist.** Compare queue, bytes, setup, compute and return costs with a local run. Test stale capacity data, contention, offline peers and owner limits. Show placement rationale, actual resource use and whether speed or capacity improved. Never switch providers or send inputs without approval.
- [ ] **NEXT-09 · Other Workers and A2A · after scoped task controls.** Treat macOS and Android Worker roles as independent projects requiring OS-specific isolation, credentials, lifecycle, packaging and installed review. Any future A2A adapter must use the same authenticated dispatcher, denial paths, cancellation and grant checks. Keep unsupported platforms unavailable. Never use owner SSH as a fallback.
- [ ] **NEXT-10 · Distributed inference research · after B3 identifies a model capacity problem.** Compare whole-Worker inference, local storage and eligible split runtimes on named hardware. For a bounded block prototype require read-only approved digests, short-lived scoped access, request/byte budgets and teardown. Measure correctness, memory, SSD reads, bytes, cache hit rate and latency distribution. Require a demonstrable capacity or speed gain and safe failure recovery before proposing integration. HDMI and transparent RAM pooling have no implementation path for this pair. RDMA stays a research question for eligible hardware.

### Deferred acceptance

For each future capability, add negative tests for escape, cross-Host access, cancellation, cleanup and resource exhaustion. Verify the native app and supported agent clients end to end. Include adversarial Git bundles, redirects and DNS rebinding, profile separation, device access and clean-install tests where applicable. Update capability discovery and public guidance only after the exact packaged configuration passes.

## Release and pilot evidence

- [ ] Compare direct Linux and paired Host runs using the same synthetic fixture, model revision, quantization, context and output cap. Record one cold and at least five warm runs, correctness, failures, first visible text, tokens per second, total time and peak memory where available.
- [ ] Treat the proposed warm targets of 2 seconds to first visible text and 10 tokens/second as performance goals for a named configuration. Report medians and ranges, including failed trials. Functional readiness and performance are separate decisions.
- [ ] Have an independent user follow the staged public guide using only downloaded installers and keyboard-accessible controls. Record manual intervention and recovery. If AI fails, preserve verified status functionality, withhold the AI claim and keep the milestone open.
- [ ] After authorization, publish the accepted release links, README, site, skill and demo together in RLY-24. With separate pilot authorization in RLY-25, invite five independent developers with target hardware to opt in. Record completion, time to first answer, friction and repeat use after a week. The proposed wider-launch threshold is four of five unaided. Record the sample size and retest the most common blocker.

## Google Harness2 workflow

**Isolated evaluation.** Use [Google Research Harness²](https://github.com/google-research/harness2) to improve how coding agents diagnose and fix Relay issues and how the lead delegates a text task. Keep model weights fixed. The framework changes instructions, tool guidance, skills or delegation strategy. A proposed change to Relay itself is a separate patch for review.

### Evaluation assignments and run record

The evaluator owns task snapshots and runs. A separate reviewer writes the acceptance checks before selection, keeps hidden variants outside all solver inputs and reviews the diffs. Product owners reproduce accepted changes in their own worktree and add focused regressions. Keep generated instructions and skills outside the repository unless separately adopted. The coordinator alone records the outcome here.

| Packet or run | Baseline | Candidate | Independent evidence | Decision |
| --- | --- | --- | --- | --- |
| Desktop and stream framing · historical | 1/1 each | 1/1 each | See [desktop results](#first-evaluation-result) and [stream results](#harness2-evaluation) | No demonstrated advantage over baseline |
| RLY-04 · planning check, 18 Dec | Harness² `6868817`, modified adapter based on `c8a9e80` | No rollout | Offline dry run selected exactly `compute-relay/role-reconcile` with seed 7, parallel mode and k=1 | Task selection verified. Model access, grading and behavior remain untested for this task. |
| RLY-04 · `compute-relay-role-20261217T200214Z` | Checker controls passed, solver returned HTTP 401 | None | No patch or judge score | Blocked pending renewed authorization. Preserve the failed attempt. |
| RLY-04 · `local-6a067b05-cx-agg1-s7`, 19 Dec | `74198ca`; task source SHA-256 `e44e5837…`; Harness² `6868817` plus local adapter diff `7cdc2765…` | Base rollout produced `improvement.patch`; no adapted final was selected | `gpt-6-luna`, seed 7, k=1, parallel, one task. Baseline judge 1/1; selected judge 0/1 ungraded. Base and INV patches passed the held-out lost-reply, unknown-state, delayed-start and explicit-Stop checks. | The first attempt failed on a Codex CLI flag and is retained. The retry is a partial evaluation, not a Harness² improvement. Full hashes and token usage are in the follow-up record below. |
| RLY-18 · one row per case | Record input hash, SHA, model, seed and run ID | Record selected patch hash and run ID | Criteria passed/total, regressions, time, costs, skips and reviewer | Keep, revise, discard or blocked |

**Role-reconcile task executed 19 Dec** — the frozen input reproduced a lost helper reply after setup may have committed. The solver received only `app/lifecycle.py`; the reviewer held back delayed success, unknown service state, incomplete setup and explicit Stop cases. Require no unintended stop or repeated setup, a useful pending state and a bounded reconciliation path. The baseline and INV suggestions passed those checks. The AGG rollout did not produce deliverables, so there is no selected output to compare.

### 1. Prepare a reproducible task

- **Coordinator** records the Relay commit, included working changes, hashes of the sanitized inputs and task files, model IDs, seed, limits and starting harness. The inspected Harness² checkout was `6868817`. The installed Codex adapter was based on `c8a9e80` with local changes. Record its effective diff and Codex runtime digest before a run. The [local benchmark adapter](https://github.com/google-research/harness2/pull/160) was an open upstream PR at review time. The commands below depend on that adapter.
- **Reviewer** prepares a single task outside the repository at `$TASKS_DIR/compute-relay/role-reconcile/`. Put the desired behavior and writable paths in `task.md`, the configuration below in `task.toml`, and only the required sanitized source under `files/` with repository-relative paths. Keep hidden cases and expected results outside the solver workspace. Exclude Git history, credentials, environment files, real logs, model weights, media and caches.
- **First task** limits edits to `app/lifecycle.py` for the startup case above. Request a minimal `improvement.patch` plus `summary.md` describing the failure, scope and remaining uncertainty. In each disposable rollout, initialize a fresh Git index from the unchanged input files before editing. Leave that index untouched while generating the patch. The runner may omit the rollout’s Git directory when copying results. The reviewer check must therefore build its own temporary index from the recorded input and run `git apply --check --cached` against the delivered patch.

```toml
outputs = ["improvement.patch", "summary.md"]
check = ["python3", "/absolute/path/to/reviewer/check.py"]
timeout = 600
```

In RLY-04 the reviewer creates this checker outside the repository and substitutes its absolute path. Before any model run, verify that a minimal allowed patch passes and that empty, malformed, out-of-scope and nonapplicable patches fail. Check summaries separately. Reject unexpected paths, links and file types before any execution. Run behavioral tests only on a reviewed diff in a disposable environment without credentials or live Worker access.

The reviewer script copies the unchanged `files/` input to a temporary directory, runs `git init` and `git add`, then checks the rollout’s absolute patch path against that index. Keep this script and held-back cases outside the solver workspace. Check the evaluated HTML script separately with Node for renderer tasks. For decision-only tasks replace the patch outputs and checker with an action summary and externally scored rubric.

### 2. Compare the baseline with a proposed improvement

Use the installed `google-harness2` skill for the Codex environment. Keep the scoped Codex CLI and Harness² virtual environment first on PATH and the local adapter first on PYTHONPATH. Create a fresh private Codex home (0700, authorized file 0600) outside the task and runs. Never include authorization in snapshots or logs. Set `TASKS_DIR` to one private task root and `HARNESS2_RUNS_DIR` to a fresh private output directory. Replace the example checker path with the actual reviewer script before running. Remove the ephemeral home after the run, including on failure. Keep the same task root, run directory, models, seed and scale for the sweep, both judge calls and report. Start with one task in the root so the first selection is deterministic.

```sh
export HARNESS2_SOLVER_MODEL=codex/gpt-6-luna
export HARNESS2_IMPROVER_MODEL=codex/gpt-6-luna
export HARNESS2_JUDGE_MODEL=codex/gpt-6-luna
harness2 --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --mode parallel --workers 1 --max-tasks 1 --seed 7 --dry-run
harness2-check --bench local --tasks-dir "$TASKS_DIR" --substrate cx
harness2 --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --mode parallel --workers 1 --max-tasks 1 --seed 7
python3 -m harness2.cli.judge --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --modes parallel --seed 7 --bases
python3 -m harness2.cli.judge --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --modes parallel --seed 7
harness2-report --bench local --tasks-dir "$TASKS_DIR" --substrate cx --k 1 --modes parallel --seed 7
```

1. **Baseline.** Capture the reference executions and original agent decisions. Record which inputs the agent inspected, what it changed and what evidence it cited.
2. **Propose, probe, compose.** Try one targeted improvement such as asking the agent to distinguish the observed service state from its last requested state. Compare behavior on fresh copies of the same task and combine only changes supported by the traces. Keep expected answers and judge feedback hidden until selection is final.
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

### Role-reconcile follow-up — 2026-12-19

The source baseline was `74198ca6826432efe7fee0fa31512d1d78104254`. Snapshot SHA-256: `e44e58372ae3152025ddbe807e133711897d61feaf7d27d016a4536fcad089f2`; task SHA-256: `82729d0d414c654ae57fb575245ac33383a4e711af8272cacf7fbbceff4d9faf`; task configuration SHA-256: `be773e990beaca9e94b1fe2b20f94aa63b757e2837a7700d456c3cac76d3fc10`; reviewer checker SHA-256: `31e427d676fc58363dec1d32d0d71e94e29723f94633d22910d612f915378a02`. The task and raw artifacts remain under the private external run directory, not in the repository.

The Google Research Harness² checkout was `6868817518876de8fd170c6a8354daca273b6191`; the local adapter branch was `56c6b6e1ca225f7b8c3f51bcca20477619c6c9e2`, with local adapter diff SHA-256 `7cdc2765c0a7da94601522f48f6376932de6cd5b6ac09cdc296061df6e1cbedd`. The Codex CLI runtime file SHA-256 was `edfc602904a8b44824d8741ee1c38574ba880734157e17181de72aa56deac316`. An initial sweep at `20261219T071750Z` stopped because this CLI rejected `--ask-for-approval`; the external adapter was changed to use `workspace-write` with `approval_policy="never"`, then its 16 local-adapter tests and a direct proposer smoke passed.

Retry `local-6a067b05-cx-agg1-s7` used `gpt-6-luna`, seed 7, k=1, and four solver rollouts plus three proposer calls. The Harness² base patch scored 1/1 for applicability and passed the four hidden behavior cases; the INV suggestion also passed. The DOM rollout and AGG final did not produce deliverables. `base_judged.json` records 1/1; `judged.json` records one ungraded selection, not a zero. Harness event logs show 588,343 input tokens (545,061 cached) and 4,169 output tokens across four solver turns; the three proposer calls took 17.5s, 12.9s and 11.6s. The runner reported $0.00, which does not establish account-level billing. There is no selected patch or measured Harness² improvement.

Independent review reproduced the lost-reply gap and added source regressions for success after a lost reply, unknown service state, incomplete setup without retry, and delayed success. The resulting repository suite passed 455 tests. This verifies the source behavior only; the installed 0.2.19 package and live pairing with the separate Host remain unverified.

### 3. Evaluate Relay behavior

Create a run row for every family below, including those not yet runnable. Give each follow-up task its own slug and fresh snapshot. For agent decisions use synthetic tool transcripts and request a structured decision trace instead of a product patch. Grade the trace against an external, reviewer-controlled rubric after selection. Use a separate held-back variant for each family. Do not send real prompts, change grants, call a live Worker or publish anything during these evaluations.

| Task and owner | Development case | Held-back case and pass condition |
| --- | --- | --- |
| `package-identity` · RLY-05 | Identify a package mismatch before install. | Right checksum, wrong publisher or substituted updater ZIP. Refuse promotion and keep the accepted build. |
| `setup-resume` · RLY-06/12 | Recover from interruption between apply and verify. | Double-click, second user, late success, changed dependency list. No repeated transaction or reused approval. |
| `pair-route` · RLY-07/13 | Diagnose a visible Worker with an SSH timeout. | Valid beacon on stale IP, new key or blocked return path. Preserve the old pin and report the failing layer. |
| `role-reconcile` · RLY-08 | Start returns late. | Unknown state, explicit Stop or a pre-existing service. Reconcile without destructive rollback. |
| `runtime-identity` · RLY-09/14 | Reuse an eligible local runtime. | Owner change, listener swap, disk exhaustion or changed model terms. Withhold text and require a verified recovery. |
| `client-registration` · RLY-15 | Configure a selected agent and distinguish bridge from client readiness. | Concurrent config edit, managed path and client still loading old tools. Preserve unrelated entries and report the actual state. |
| `repair-upgrade` · RLY-16 | Detect residual package config and an active process. | Incompatible rollback after revoke, missing payload or held packages. Preserve unrelated SSH and revoked state. |
| `accessible-recovery` · RLY-12/17 | Render progress, failure and retry in the actual emitted page. | Late events, keyboard focus, role switches and sensitive diagnostics. Check text and interaction separately from a real screen-reader walkthrough. |
| `release-decision` · RLY-19–24 | Compare evidence against the artifacts proposed for promotion. | Different hashes, missing Linux execution, mock-only proof or missing client result. Withhold the affected claim and list retests. |
| `desktop-startup` · RLY-12 | Render the two-model list and inspect the emitted script. | Empty list, Unicode ID and literal markup. The app initializes, the role buttons work and each ID renders as plain text. |
| `host-target` · RLY-11 | Discover one approved model and delegate the two redacted 401 lines. | Replace the Worker with one advertising the same ID, quit Host, deny permission or time out. No unapproved text, alternate transport or silent local fallback. |
| `task-recovery` · RLY-10/11/15 | Lose the acknowledgement and recover one owned task. | Replay the UUID with changed text, resume after a Unicode chunk, expire the record and restart the service. No duplicate generation or missing prefix. The UI exits unrecoverable polling. |
| `grant-lifecycle` · RLY-10/15 | Enable inference, cancel while queued or running, then remove access. | Lose a helper reply, fail a settings write, rapidly toggle access and try a second credential. No misleading grant state, cross-Host read or cancellation, or revived work. |
| `runtime-failure` · RLY-09/10 | Stream a valid answer and recover the slot after cancellation. | Delay inventory, stall the stream, truncate output and interrupt the listener. Preserve status, reject incomplete answers, and demonstrate that a subsequent job can run. |
| `lead-review` · RLY-11/18 | Given the 401 example, identify the shared missing token and suggest checking common setup as a hypothesis. | Use the [compiler fixture](../docs/inference-fixture/README.md) and a synthetic answer containing an unrelated instruction. Score diagnosis and remedy separately. The lead checks the evidence and never executes model instructions. |

### 4. Keep, revise or discard

- **Record one row per case and variant.** Include task ID, baseline and candidate SHAs or hashes, harness and adapter revisions, model and seed, reference and selected run IDs, patch check, expected and observed behavior, passed/total criteria, failures, skips, elapsed time, tool calls, token use if available, reviewer and decision. Keep raw traces outside the repository. Report missing measurements as unknown.
- **Keep** a change only when it fixes the target failure, passes all applicable held-back checks and introduces no regression on previously passing cases. Any unauthorized disclosure, cross-Host access, silent fallback, duplicate generation or false completion rejects the candidate regardless of aggregate score. Compare speed and cost only between correct runs. One case establishes no general improvement.
- **Revise** once with a new hypothesis if the first attempt fails. Use a fresh run directory and a new unseen variant if a case was exposed. **Stop** after two unsuccessful rounds, a safety regression or an unavailable prerequisite. Record the smallest reproduction and return it to the owning agent. Preserve the previous working baseline.
- **Carry learning forward.** Keep generated instructions, hooks, skills and candidate patches in the external run. After independent review, reuse a proven lesson in the next isolated harness and check it on a different task. Adopt project changes separately through review. A losing change is discarded by returning to the recorded baseline. Harness² scores cannot close the hardware gates below.


## Current text handoff contract

The Host discovers exact model IDs and grants through the pinned Worker. Bind submission, polling, cancellation and read-only recovery to the original Worker fingerprint and credential. Use a fresh UUID for each newly approved task. An ambiguous response permits only a read-only receipt lookup on a peer that supports it. The desktop now uses read-only recovery. [Negotiation and durable receipts](#receipts-and-real-agent-clients) remain open. The Worker permits one active generation and eight queued tasks, at most 64 retained records, 16 KiB input, 32 KiB output, 1–1024 tokens and a 1–300 second deadline. Finished records expire after five minutes. A repeated request ID must match the original payload. After an ambiguous failure or expiry, do not automatically submit again. Treat model output as untrusted text. See the [Worker protocol](../docs/worker-protocol.md) for wire details.


## Hardware acceptance and test procedures

**Next hardware session** — after RLY-01, start a new RLY-02 run at N1. The observations through the review table below are historical. Later discovery succeeded and SSH still timed out. Record a new baseline for each machine before changing it.

**Decision this plan supports.** Can a lead agent on an Apple silicon Mac hand off one approved text task to a small model on the paired Linux laptop, receive a correct result, cancel work and lose access when the owner revokes it? Decide separately whether this exact configuration meets the interactive performance target and whether the installers are ready for other people.

### First execution — 17 December 2026, 05:10–05:12 UTC

| Case | Verdict | Observed evidence |
| --- | --- | --- |
| N1–N2 | BLOCKED | Linux console and installed package state remain unverified. |
| N3 | BLOCKED | Saved name resolved to one address. TCP timed out after five seconds. Zero Relay beacons in a 15-second listen. |
| N4 | BLOCKED | MCP and checkout CLI both timed out before authentication. No fresh Worker sample. |
| P1 | PASS on Mac | 362 tests ran, 27 skipped, no failures. Desktop main and preload syntax checks passed. Linux remains pending for this run. |
| P2 | BLOCKED | Installed Mac app is 0.2.12. Its Host and renderer differ from checkout and inference modules are missing. The local 0.2.14 Mac ZIP also differs and lacks those modules. Local Linux DEBs are 0.2.10 variants. No matching candidate pair verified. |
| P3 onward | NOT RUN | Installation, permission changes, model generation, cancellation and benchmarks remain untested on hardware. |

Next, check N1–N3 at the Linux console and compare the current endpoint privately. Independently prepare matching candidate packages for P2. No device configuration, credentials or packages were changed in this run.

Use this with the [handoff requirements](#current-text-handoff-contract), [release and pilot criteria](#release-and-pilot-evidence), [operating model](../docs/host-worker-operating-model.md) and [protocol](../docs/worker-protocol.md). The first session can end after N1–N4 without changing either device.

#### First session checklist

- [ ] **Linux console** — Confirm the laptop and current interface in N1. Check the installed package, files and running process in N2 before any restart.
- [ ] **Both machines** — Compare the actual endpoint and listener in N3. If only discovery fails, try the saved pinned connection anyway.
- [ ] **Mac** — Obtain a fresh authenticated status sample in N4. Record the exact failing layer if blocked. Keep the existing credentials.
- [ ] **Decision** — If SSH still fails, continue only with independent local checks. If it works, record the baseline and identify the two candidate packages before changing either installation.

### What the review established

| Evidence | Result | Consequence for this run |
| --- | --- | --- |
| Local and remote `main` | Both pointed to [45b4e25](https://github.com/meharajM/compute-relay/commit/45b4e251585e8783d673251ef40bee92920af5fd). The [integration range](https://github.com/meharajM/compute-relay/compare/168d66e...45b4e25) changes 38 files, including the merge at `688e0f1`. | Record the actual build SHA on both machines. Repeat the affected checks if it changes. |
| [GitHub Actions on that SHA](https://github.com/meharajM/compute-relay/actions/runs/49978450849) | Successful. Ubuntu ran 362 tests with 2 skipped, macOS ran 362 with 27 skipped. The separate Ubuntu 24.04 sandbox job ran 48 with zero skipped. | CI used a temporary user-namespace policy adjustment when required. Test the physical machine with its normal protections intact. The separate manual package smoke workflow cannot certify installation. |
| Local Mac regression run | 110 tests ran across the adapter, Host inference, task service, protocol, service lifecycle, credentials and desktop security suites. No failures, one Linux-only skip. | These tests use controlled inputs. The installed private socket and peer credentials still need Linux verification. |
| Mac, approximately 04:48–04:50 UTC | macOS 26.6.2 arm64. Running app from Applications, version 0.2.12. Saved managed pairing and pin present. The current source's Host session lock was absent. The connected bridge listed only `remote_status`. | Use this installation for baseline diagnostics only. A saved running flag or an old bridge cannot establish candidate readiness. |
| Read-only network checks | The historical name resolved to the saved address. Both MCP status and the checkout's status CLI timed out on TCP 22. No Relay beacon appeared in a nine-second passive listen on UDP 45454. A five-second TCP retry also timed out at 04:57 UTC. | The failure precedes authenticated status. Name resolution alone cannot establish identity. An absent beacon does not diagnose power, SSH, credentials or the model. |
| Earlier hardware history | The previous target was a Dell Inspiron 15-3567 running Linux Mint. A prior GUI upgrade left the package removed with configuration remaining while systemd still reported an active process. | Confirm this is the same device locally. Check the package, files and live process **before** stopping or restarting anything. Do not infer current hardware or software from the old record. |
| Local adapter check | An in-memory text stream with a stop event and `[DONE]` returned `ok` with LF separators. Identical data with CRLF separators raised `Magnitude returned an invalid stream.` | This earlier defect has source regression coverage. M2 still needs to identify the installed runtime’s framing. |

#### Review findings and test coverage

The review followed the main-branch changes and the surrounding execution paths. The active path is Mac desktop, CLI or MCP → pinned SSH forced command → Linux credential check → private task socket → Worker service → Magnitude on Linux loopback. Aggregate status ends at the forced command. Model execution occurs in Magnitude, outside the Relay sandbox probe.

| Area and source | What could give a false pass | Required check |
| --- | --- | --- |
| [Installation](../packaging/linux/after-install.sh), [privileged helper](../packaging/linux/worker_helper.py), [updater](../app/release_update.py), [Electron packaging](../desktop-app/package.json) | An older running image, a removed package or reused version label can look current. The earlier checkout used 0.2.14. Read the actual candidate manifest. | N2, P1–P4 |
| [Discovery](../app/discovery.py), [SSH dispatch](../app/worker_protocol.py), [identity](../app/worker_credentials.py) | A beacon is untrusted. Status may succeed even with the Worker service stopped. Earlier registry readers reject the added `inference_epoch` field, including after grant removal. | N3–N4, P4, A1–A4, R3 |
| [Sandbox](../app/sandbox_runtime.py), [socket](../app/task_socket.py), [service](../app/relay_app.py) | A healthy SSH daemon does not establish sandbox readiness, private socket ownership or the required systemd cgroup path. | S1–S3, R3–R4 |
| [Host lifetime](../app/host_session.py), [bridge](../compute_handoff.py), [tool schemas](../app/host_inference.py), [desktop](../desktop-app/main.js) | Submit requires a freshly discovered fingerprint. CLI and MCP poll/cancel accept a task ID without the original fingerprint. A switch of paired Worker between calls could misdirect controls. | D1–D4, T3, R1–R2 |
| [Magnitude](../app/magnitude_backend.py), [task service](../app/task_service.py) | Inventory can succeed while generation fails. A closed HTTP connection and Relay cleanup do not prove the model stopped computing. | M1–M3, T1–T6 |
| [Desktop renderer](../app/relay_app.py), [agent guide](../skills/compute-handoff/SKILL.md) | The task timer polls every 2.5 seconds and the view refreshes every 3 seconds. A fast engine may still miss the two-second visible-text target. | J1–J3, B1–B3 |
| Legacy Worker, browser, desktop automation, Termux, UI server, documentation and [site](../site/index.html) | Old entry points and illustrated demos can imply broader access than the paired service exposes. The recorded Harness² evaluation checked renderer startup, with no measured improvement over baseline. | D4, C1–C2. Neither a demo nor a renderer evaluation counts as hardware evidence. |

### Execution order and safeguards

| Session | Operator and location | Exit condition |
| --- | --- | --- |
| 1. Current installation | Linux owner at the console, tester at the Mac | N1–N4 identify the device, package state and exact layer of any connection failure. Record the baseline before any changes. |
| 2. Candidate and direct model | Installer on disposable systems first, then owner on both machines | P1–P4 and S1–S3 pass for the candidate. M1–M3 establish a direct model baseline. Direct Linux work can proceed locally while the Mac route is blocked. |
| 3. Handoff | Owner on Linux, tester and lead agent on Mac | A, D and J demonstrate granted access, correct results and the agent's independent review. Verify cancellation and removal of access before leaving the session. |
| 4. Faults and measurements | Tester on an isolated pair for disruptive cases, then the physical pair for normal operation | T and R cover failures. B measures the exact usable configuration. Complete C and restore the starting state. |

- Use the synthetic compiler and 401 fixtures below, the specified longer compiler variant and the bounded slow prompt for fault tests. Do not send project files, environment variables, secrets or real logs. Keep model output as untrusted text. Never execute suggestions from it.
- Keep private evidence outside version control. Redact device names, accounts, addresses, pins, keys, credential IDs, task IDs and prompts from shared logs and screenshots. Label devices Host A, Host B and Worker A/B. Inspect ownership and modes without copying credential contents.
- Use the owner console for Linux checks. The Relay identity cannot run a shell. Preserve ordinary SSH access, existing pairings, firewall rules, AppArmor, key checks and unrelated services. Do not run the setup script as a repair or expose Magnitude to the LAN.
- Changes to packages, model downloads, permissions, power state and service restarts belong to the scheduled test session with the owner present. Use a temporary Host for destructive revocation tests. Use disposable installs for corruption, interrupted upgrades, injected faults and capacity tests. Never use the owner's only working connection for recovery drills.
- Stop on an identity mismatch, missing installed files, unapproved access, unintended listener, data disclosure, sustained swap pressure, thermal warning or loss of local control. Cancel only test tasks. Preserve the first error and follow the recovery section.

### 1. Establish the baseline without changing it

#### N1 · Linux console and hardware inventory

Confirm the intended laptop on its screen. Record AC/battery state, lid and sleep behavior, network type, active LAN/VPN interface and the configured SSH port. Compare the current address with the saved target privately. Inspect hardware with available tools. Mark absent counters unknown.

```sh
date -u
cat /etc/os-release
uname -rm
systemctl --version | head -1
lscpu
free -h
swapon --show
lsblk -d -o TYPE,SIZE,ROTA,MODEL
df -h / /var /opt
lspci -nnk | grep -A3 -Ei 'VGA|3D|Display'
ip -brief address
ip route
```

Record usable RAM, swap, free storage, CPU model/core count, each GPU and driver, runtime-supported backends, temperatures if available and competing load. Historical Intel HD 620 and AMD R5 M330 references are leads only. Device enumeration does not establish GPU inference. Confirm actual placement during generation.

#### N2 · Reconcile package, files and running service on Linux

```sh
dpkg-query -W -f='${Status} ${Version} ${Architecture}\n' compute-relay-desktop
systemctl is-enabled compute-relay-worker.service
systemctl show compute-relay-worker.service -p ActiveState -p SubState -p MainPID \
  -p ExecStart -p User -p ControlGroup -p NRestarts
pid="$(systemctl show compute-relay-worker.service -p MainPID --value)"
if [ "${pid:-0}" -gt 0 ]; then
  readlink "/proc/$pid/exe"
  cat "/proc/$pid/cgroup"
fi
relay_root='/opt/Compute Relay/resources/relay'
ls -l "$relay_root/runtime/bin/python3" "$relay_root/app/relay_app.py" "$relay_root/linux_worker_helper.py"
test -x "$relay_root/runtime/bin/python3" && test -r "$relay_root/app/relay_app.py" && echo 'Runtime and app present'
```

Expect `install ok installed`, matching architecture and intact files. For an active service, compare the resolved executable, start time and unit command with the installation. A stopped service may legitimately have PID 0. If inspection is denied, have the local owner verify it. If the package is absent, in residual-config state, or the executable shows `(deleted)`, **leave the process alone**. Record package-manager history locally and move to the recovery decision before attempting Start, Stop, logout or reboot.

#### N3 · Isolate the network failure

1. On Linux, inspect `systemctl status ssh.service ssh.socket --no-pager` and `ss -ltn`. Check for a listener on the configured interface and port. A missing socket unit alone is inconclusive. Review relevant firewall policy locally without changing it.
2. On the Mac, compare the saved destination with the owner-confirmed address. Set `WORKER_ADDRESS` and `WORKER_PORT` privately to that single endpoint. Run `route -n get "$WORKER_ADDRESS"` and `nc -vz -G 5 "$WORKER_ADDRESS" "$WORKER_PORT"`. Record elapsed time. Do not scan the subnet.
3. With a confirmed running Worker, observe Host discovery for at least 15 seconds. The beacon interval is about 2 seconds and entries age out after about 10 seconds. Compare discovery with manual LAN/VPN address entry. Pairing discovery via mDNS is a separate check.
4. Branch on the result below. Retry only after recording what changed.

| Observation | Next check |
| --- | --- |
| Timeout | Compare route, VPN, address lease, sleep state, wireless client isolation and firewall logs at both ends. Leave the saved pairing intact. |
| Refused | Check daemon/socket state, bind address and configured port on Linux. |
| TCP succeeds, no beacon | Test pinned status. Investigate UDP or multicast separately. A routed VPN may still work manually. |
| Key mismatch | Stop before authentication or sending text. Compare the Worker identity locally. Never accept a replacement key automatically. |
| Permission denied | Check the approved Host entry and managed identity locally. Do not try the owner's SSH credentials. |
| Status succeeds, inventory fails | Continue with S, A and M. Do not re-pair solely because the model is unavailable. |

#### N4 · Authenticate the existing pairing from the Mac

Use **Verify Worker status** and the existing `remote_status` tool. From the reviewed checkout, run `python3 -B compute_handoff.py status` separately. Record which client returned which result. Expect a fresh aggregate sample consistent with Linux CPU, load, memory, swap and root disk. Repeat after a few seconds and check the sample time advances. A missing battery value is acceptable. No process list, shell output or file contents should be returned. Record a blocked baseline if the original installation cannot serve status. Preserve that result even if the candidate later passes.

### 2. Qualify the installed candidate

#### One-install acceptance

Run [INSTALL-01 through INSTALL-09](#delivery-and-verification) against the candidate implementing automatic setup. The existing Mac and Linux evidence above predates that work. Record these cases separately from the sandbox tests S1–S3.

- [ ] Start with clean graphical desktops and only the Relay installers. Keep developer commands below for independent observation. If an operator must install a dependency manually to finish, record the case as failed before investigating.
- [ ] Repeat with compatible components installed, then with one required component absent. Record packages changed, model bytes downloaded, service restarts and authorization prompts on each pass. Healthy repeat setup should cause none.
- [ ] Test the full AI route with no preinstalled Magnitude or model, then with an existing runtime and cached model. Confirm the local fixture and paired answer, denial before authorization and no unnecessary second download.
- [ ] Interrupt setup and test **Repair missing components**. Confirm preservation of the original SSH access, models, client settings and owner permissions. Record unresolved network or OS limitations separately.

#### Installation case catalog

**Initial state on 18 December 2026 — all candidate cases unrun.** Each case belongs to the matching group in the [setup requirements](#delivery-and-verification). Run each listed variant separately. Use the short case ID with the group prefix in records, for example `INSTALL-03d / offline with cache`. Record the exact build, platform, starting state, action, measured changes, actual result, verdict and evidence. For negative cases, exercise the recovery action too. A correct error followed by a broken retry fails the case.

**Prepare the test environments**

- Use clean graphical systems for first installation. Use disposable snapshots for faults, policy changes, rollback and removal. Reserve the physical pair for non-destructive checks and approved installation, service and model trials. Keep a functioning independent console.
- Establish a private before-and-after inventory of package versions, file integrity, service enablement and process start time, package operations, network listeners, managed rules, approved access, model bytes and client settings. Compare ownership and fingerprints locally. Never export keys or credential files.
- Cover each advertised OS and role, each supported upgrade source and both client update orders. Exercise a standard desktop account with administrator approval, a policy-restricted account, multiple local accounts and separate Host and Worker owners. Use the actual advertised graphical installer on each distribution.
- Observe installation from the user's seat first. Installer logs, service probes and direct model calls are independent evidence. Running a terminal command to fix the journey invalidates that attempt. A disconnected Worker blocks the paired cases, while independent installer and recovery cases can continue.

##### INSTALL-01 · Clean installation and startup

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 01a | Start on a clean Apple silicon Mac with no checkout, development tools or agent. Launch the downloaded app, including an attempt from its disk image. | Signed app opens through normal OS checks. Guide installation to a stable location before configuring integrations. The packaged Host starts and offers desktop use. |
| 01b | Install on each clean Linux desktop with no server, model or developer tools. Select Worker only. | Graphical installation resolves bootstrap dependencies. One setup flow installs missing Worker packages and reaches verified status. No model bytes or agent changes. |
| 01c | On a separate clean Linux image select Host. On Mac try an unsupported Worker role. | Linux Host pairs without enabling inbound SSH or starting a Worker. Unsupported roles are unavailable and leave the system unchanged. |
| 01d | Select AI during first setup, then repeat from a previously paired status-only configuration. | No separate installer search or terminal step. Pairing works while weights download. Linux and Mac each complete the selected model test. |
| 01e | Try wrong architecture, unsupported OS, missing desktop library, inaccessible authorization agent or damaged packaged runtime. | Stop before incompatible changes. Distinguish graphical installer recovery, app startup repair and unavailable role. Show the first failing prerequisite. |

##### INSTALL-02 · Reuse, drift and partial installation

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 02a | Reopen, run Check setup, then repeat setup on a fully healthy pair. | No privileged prompt, package write, service restart, model download, key rotation or client rewrite. Check setup sends no prompt to a model. |
| 02b | Remove or disable one required component at a time using a disposable snapshot. Repeat with a compatible newer version and a damaged same-version install. | Identify precisely which component fails. Restore only what is needed. Respect deliberate Stop and reuse the newer compatible version. |
| 02c | Exercise a non-default SSH port, socket activation, multiple listeners, disabled service and administrator-masked service separately. | Select the verified endpoint or report ambiguity. No second daemon, guessed port, policy override or loss of an unrelated session. |
| 02d | Supply an unrelated account with the Relay name, altered protected file ownership or a conflicting legacy unit. | Block adoption, identify the conflict and preserve the original resource. A clean retry works after owner resolution. |
| 02e | Test an installed but stopped runtime, existing compatible desktop, CLI-only runtime outside the GUI PATH and two conflicting installations. | Use only a verified provider. No redundant install or second server. Ask the owner to resolve ambiguous providers. |

##### INSTALL-03 · Interruption and recovery

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 03a | Double-click setup, launch a second app copy, trigger an update during repair and request a role switch from another session. | One writer performs each change. Other views attach safely or explain the conflict. A late reply cannot replace the current operation state. |
| 03b | Cancel or deny authorization, close the window during authorization, allow the prompt to expire and lose a successful helper reply. | No unauthorized change or automatic re-prompt. Reconcile completed work before any retry. An unknown grant remains visible and removable. |
| 03c | Hold a package-manager lock, change the proposed transaction, hold a dependency or simulate unexpected package removal. | Wait with a visible bound. Never remove locks or override policy. Refuse unapproved changes. Reinspect and request approval only for changed scope. |
| 03d | Test offline startup with and without cache, DNS failure, proxy login, captive portal, expired certificate, incorrect clock, rate limiting and interrupted downloads. | Verified local paths stay usable. Surface the failing layer, bound retries, honor backoff and never execute a partial download or bypass certificate checks. |
| 03e | Exhaust space or inodes during staging, unpacking, model download and preference save. Test separate volumes, quotas and read-only directories. | Identify the affected volume. Preserve prior data and in-progress package integrity. Clean only owned partial files. Retry after space is restored. |
| 03f | Terminate or reboot immediately before and after package commit, service activation, config save and model acquisition. Repeat with a changed package or model revision. | Resume from observed state. Never replay a grant or privilege decision. Restart changed downloads safely. Keep verified work when a later optional step fails. |

##### INSTALL-04 · Trust and isolation

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 04a | Use test artifacts with wrong publisher, revoked key, mismatched architecture, truncated bytes, altered hash, stale manifest or changed release during approval. | No invalid artifact is installed. A fresh trusted release can proceed. Preserve the last working build and record the failed verification stage. |
| 04b | Submit malformed, oversized, duplicate, stale or wrong-session setup requests to a test backend. Simulate a substituted helper or unsafe staging path. | Reject before privileged action. No renderer-selected command, URL, package or path reaches the privileged installer. |
| 04c | On a disposable Linux image test missing cgroup support, incompatible Bubblewrap, blocked namespaces, missing syscall filtering and private socket failure. | No Worker-ready signal on a failed probe. Explain the actual missing capability. No global security policy change or unisolated fallback. |
| 04d | Use an unrelated local listener, a provider owned by another account, a replaced runtime during a job and a runtime configured for external access. | Withhold prompts when the runtime boundary cannot be established. Keep unrelated services unchanged. Demonstrate isolation again after recovery. |
| 04e | Deny, expire or replace a pairing request. Approve one of two simultaneous requests. Lose the acknowledgement after Linux approval. | Bind approval to the reviewed identities only. Expire temporary resources. Preserve the previous active pairing and surface any outstanding approved credential for review. |

##### INSTALL-05 · Reachability and lifetime

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 05a | Block UDP discovery, multicast pairing and the return connection separately. Deny Mac local network access. | Diagnose the exact blocked path. Direct pairing retains both approvals. A known pinned Worker can reconnect without multicast. No false success from a discovered name. |
| 05b | Change the address while preserving the key, then reuse the address with a different key. Test duplicate display names and two competing interfaces. | Migrate an address only after pinned verification. A changed key blocks connection before sending text. No wrong-target status or task control. |
| 05c | Test private VPN, asymmetric route, guest Wi-Fi, IPv6-only and dual-stack networks. Compare timeout, refusal and credential rejection. | Supported routes work without a new network service. Unsupported paths are explained. No general firewall opening. Verify scoped exceptions expire or can be removed. |
| 05d | Close the UI, lock, log out, suspend, reboot before owner login and resume. Repeat after deliberate Stop. | Record Worker, Host session, owner runtime and status independently. No silent persistence change. Stop survives updates and reboot. |
| 05e | Fail a Stop, delay Start past the UI timeout or fail the state write after service activation. | Show the observed or uncertain state. Do not report a running service as stopped, repeat activation or terminate an earlier healthy service. Reconcile on reopen. |

##### INSTALL-06 · AI acquisition and handoff

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 06a | Test no accelerator, insufficient memory, no suitable recommendation, a gated model, declined terms and an already suitable local model. | Offer only a usable option and accurate resource needs. Declining leaves status intact. Reuse cached weights. No automatic provider or device substitution. |
| 06b | Cancel and resume a pull. Change the offered revision or required size. Remove a cache mount, corrupt a partial artifact or interrupt first load. | Resume only a verified matching transfer. Reconfirm changed scope. Never treat incomplete weights as usable or remove unrelated cache files. |
| 06c | Test an empty inventory, over 64 IDs, duplicate IDs, text-incompatible models, renamed or removed selections and a runtime update. | Show a valid explicit selection or a clear limitation. Refresh stale inventory. Never submit to a guessed model or trigger an unapproved download. |
| 06d | Compare local and paired generation. Include slow cold start, LF and CRLF stream framing, token truncation, missing stop, malformed events and post-stop data. | Valid streams complete. Partial, invalid or clipped text never becomes a final result. Measure the real runtime separately from simulated responses. |
| 06e | During queueing and generation, cancel, revoke, switch targets, lose connectivity and expire the task. Run T1–T6 and R1–R4. | Same credential and Worker throughout. No duplicate submission or result leak. Verify actual runtime idle and follow-up capacity, including after cancellation. |

##### INSTALL-07 · Updates, migration and removal

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 07a | Upgrade Host first, then Worker first on a separate pair. Test prior status-only builds and legacy owner-account configurations. | Only common verified capabilities appear. Explain which peer needs updating. No automatic migration to broader access or use of an owner shell. |
| 07b | Reproduce the Mint residual-configuration case, missing files with an active process, half-configured package and same-version drift. | Select the correct recovery path before a restart. Validate installed files, package state and actual running image afterward. A skipped update is not a repair. |
| 07c | Interrupt replacement, leave an old window active, change release metadata mid-update or attempt incompatible rollback after a grant change. | No conflicting processes. Recover a compatible build or stop safely. Preserve explicit Stop and never restore a revoked credential from backup. |
| 07d | Forget while offline, revoke on the Worker, reinstall with preserved data and disconnect one of several Hosts. | Explain outstanding remote access. Verify full revocation denies status. Retain other Hosts and require deliberate reactivation after removal. |
| 07e | Compare in-app cleanup, direct package removal, Mac Trash and reinstall. Repeat with shared SSH, model and client installations. | No dangling privileged service, unrestricted account or new listener. Preserve unrelated data and enumerate residual integrations the OS removal path cannot clean. |
| 07f | On a clean supported Debian-family amd64 system, install the DEB, then start Worker from the app. Repeat with an existing active and an explicitly stopped managed Worker; also reinstall the identical package version after changing a packaged file in a disposable fixture. | Fresh install remains stopped until owner action. Active Worker refreshes onto the new manifest commit. Stopped Worker stays stopped. Same-version repair replaces drift. Pairings, grants, SSH configuration and unrelated services remain intact. |
| 07g | Run the [relaunch matrix](#trusted-installation-and-release) with the desktop open. Reinstall identical bytes, then change the commit at the same version, then upgrade. Include an in-app same-version repair, active task and stopped Worker. | Zero prompts for identical builds. One prompt per changed build. Relaunch opens one installed window with matching metadata. Reconcile stale service state independently, preserve Stop and defer any busy or uncertain refresh visibly. |

##### INSTALL-08 · Roles, accounts and agent clients

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 08a | Switch Linux Host to Worker and back while idle, pairing, downloading and running a task. Decline the switch once. | No overlapping roles or implicit grants. Keep the original role on rejection. Explicitly handle in-flight work before switching. |
| 08b | Use two desktop accounts on Linux and two authorized Hosts. Switch the active desktop owner or disconnect one Host. | No cross-account settings, credentials, model management or task visibility. Only the approved local owner controls the relevant resources. |
| 08c | Test absent client, installed but signed out, managed configuration, invalid syntax, changed settings during setup and a manual integration with the same name. | Desktop stays usable. Show a conflict without overwriting user settings. Retain unrelated entries and permit safe retry or opt-out. |
| 08d | For every advertised client, first connect, reload, upgrade, move the installed app and disconnect. Compare a stale bridge with a fresh session. | Verify the actual selected bridge and live tools. Reconnect after path changes and remove only unchanged Relay-owned entries. No success claim based solely on a file write. |
| 08e | Quit or crash the Host with a request pending. Start a different profile or Worker, then return to the original pairing. | Stale sessions cannot act. A pending task remains bound to its original identity. Never resubmit unknown work automatically or show another user's output. |

##### INSTALL-09 · Accessible setup and private diagnostics

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 09a | Complete first setup, approval, error recovery, model selection and uninstall with keyboard and a screen reader. | Meaningful labels, logical order, announced changes and restored focus. No repeated announcement storm or inaccessible confirmation. |
| 09b | Test high scaling, narrow window, reduced motion, long translated OS messages, non-ASCII home paths and long device or model names. | No clipped decisions, ambiguous targets or broken paths. Display untrusted names as text. State and errors remain understandable without color. |
| 09c | Simulate failure with synthetic secrets in helper output, paths, proxy details, prompts and model responses. Preview and cancel a diagnostic export. | No sensitive values in UI errors, logs, persisted checkpoints or exported summaries. No external transmission. Cancellation creates no shared artifact. |
| 09d | In RLY-23 have an independent tester follow the staged public guide from a signed candidate download to a paired answer, then repair one missing dependency through the UI. | Record time, prompts, changed components and first friction. No dependency search, hidden terminal step, developer tool or operator intervention. |

#### Combined failures and retest rules

Do not rely on isolated happy paths. Run these combinations on disposable systems and mark each result independently.

| Case | Combination | Required outcome |
| --- | --- | --- |
| MIX-01 | Offline relaunch after package commit but before preference save | Detect completed work locally. Preserve previously working features and defer only missing downloads. |
| MIX-02 | User cancels authorization while another window requests repair | One final observed state. A canceled action cannot inherit another session's approval. |
| MIX-03 | IP changes during pairing and an old acknowledgement arrives late | Ignore the stale acknowledgement, retain the prior trusted target and require a verified fresh exchange. |
| MIX-04 | Model download runs out of space while a second Host requests status | No silent model substitution, prompt replay or damage to status and unrelated credentials. |
| MIX-05 | Grant revoked during an interrupted upgrade followed by rollback | No prior permission or task becomes usable. Verify denial and recovery with a new grant separately. |
| MIX-06 | Runtime changes owner after inventory but before submission | Recheck the serving boundary, withhold text and invalidate stale readiness. |

Run each advertised platform's clean, repeat, repair and upgrade journeys. Pair remaining independent variations across OS, role, prior state, client and network. Record uncovered combinations. When a new defect appears, add the smallest reproducing case to the appropriate group, rerun it after the fix, then repeat the clean path and the affected recovery path. A skipped, blocked or simulated case cannot establish a real hardware pass.

#### P · Source, packages and recovery

| ID | Procedure | Pass condition |
| --- | --- | --- |
| P1 | In each source checkout, record `git status -sb` and `git rev-parse HEAD` before syncing. Keep local edits intact. On the candidate run `python3 -B -m unittest discover -s tests -v` on both platforms and `python3 -B -m unittest tests.test_sandbox_runtime -v` on Linux. Review skips by name. | Same reviewed source, no failures. Sandbox cases actually execute on Linux. A skipped or policy-blocked isolation check is an open gate. |
| P2 | Build Mac arm64 and Linux amd64 artifacts for the confirmed architectures from one clean revision using the [package workflow](../.github/workflows/desktop-package-smoke.yml). Record artifact, SHA, version, architecture and signing identity. Compare `shasum -a 256 "$MAC_ARTIFACT"` and `sha256sum "$LINUX_DEB"` with their respective trusted manifests. Inspect Linux package metadata and staged runtime, helper and app hashes. | Both packages trace to the same revision. Archives launch with their bundled runtimes. An unsigned CI build remains a development artifact. No security bypass counts as public install acceptance. |
| P3 | Use the documented GUI path on clean systems, then upgrade a prior supported installation. On Mac verify signature, notarization, Gatekeeper and launch from Applications. On Mint observe the installer through completion and repeat N2. Quit old processes, relaunch, repeat N2 and N4, compare installed files with package hashes and confirm the running service started after installation. | Version, actual process, payload, unit and MCP launcher agree. No removed-package state, stale executable or unexpected SSH changes. Verify a prior status-only client can still read status. |
| P4 | On disposable systems, interrupt an upgrade, reject a damaged or mismatched update and exercise recovery with a prior compatible package. Test upgrade → grant → remove → downgrade with temporary credentials. Compare approved Hosts, unrelated keys and sshd behavior before and after. | Recovery preserves security and ordinary SSH. The older reader must either handle the registry or downgrade must be blocked with a supported recovery path. Record the actual behavior before changing the physical installation. |

**Rollback hazard.** At `168d66e` the registry requires an exact four-field record. The candidate writes an additional permission generation named `inference_epoch`. Removing access changes this value again. Retain a protected, local recovery point for the coherent installation and identity state before the first permission change. Never edit the field out, restore revoked credentials, downgrade to the old account-shell design or assume reinstalling an older binary will recover access.

#### S · Verify Linux service isolation

Run from the Linux console after P. Have the owner inspect protected paths locally when required.

```sh
/usr/bin/bwrap --version
dpkg-query -W libseccomp2
stat -fc %T /sys/fs/cgroup
cat /sys/fs/cgroup/cgroup.controllers
systemctl show compute-relay-worker.service -p Type -p User -p Delegate -p KillMode -p Restart
stat -c '%a %U %G %F' /run/compute-relay-worker /run/compute-relay-worker/tasks.sock /etc/compute-relay/credentials.json
journalctl -u compute-relay-worker.service -b --no-pager -n 60
```

- **S1 — Startup.** Select Worker and Start. Expect the dedicated `compute-relay` user, Bubblewrap 0.9.0, libseccomp2, unified cgroup v2 with cpu, memory and pids delegation, private no-swap tmpfs and a successful namespace and syscall-filter probe. Observe activation, SSH preflight, private listener, beacon and systemd readiness. A failed probe must prevent a ready indication. Preserve the specific diagnostic.
- **S2 — Private dispatch.** Repeat N2. Check the manager process reports `0::/system.slice/compute-relay-worker.service/manager`. Verify the service-owned runtime directory is 0700, task socket 0600 and root-managed registry 0640. Check the dedicated account uses restricted forced commands. An ordinary unrelated user must have no task-socket access. No general task server or A2A listener should appear on the LAN.
- **S3 — Fail closed.** In a disposable install, exercise a wrong socket owner or type, a second live listener, a stale owned socket and a listener failure after readiness. Expect unsafe replacement to be refused, safe stale recovery, no false healthy state and a clean service restart on failure. Confirm one listener, no orphan processes and fresh status and inventory afterward.

#### M · Establish a direct Linux model baseline

Use the example loopback commands only on a disposable standalone fixture where the owner has verified the selected provider and permitted local access. Label that result separately from candidate acceptance. For a managed isolated runtime use an equivalent authorized diagnostic inside that boundary. If unavailable, mark the direct comparison blocked. Never expose an endpoint or weaken isolation to collect a benchmark.

1. **M1 — Locate the runtime.** On Linux, check `ss -ltn` for unintended host exposure. Use the [verified broker](#private-local-inference) to confirm the isolated service instance. Its private listener should be absent from the host network namespace. Verify the owner-approved Magnitude build and model, disk budget and actual CPU/GPU placement. Check **Check local models** in Worker. The reviewed source uses IPv4 loopback. The candidate must prove the [managed runtime boundary](#local-ai-and-agent-handoff) before a prompt. Stop if the model API is exposed beyond that boundary. Do not forward this port to the Mac.
2. **M2 — Inspect one direct response.** On the managed candidate, use an owner-authorized diagnostic restricted to the shared synthetic fixture inside the verified serving boundary. It must report framing, timing and the approved model identity without exposing a generic proxy. The following Linux commands illustrate the request for a separately authorized standalone comparison in a private temporary directory. Pick one exact approved ID from the returned inventory. This creates a synthetic request and a private response file. Do not include the files in the repository.
3. **M3 — Score the result.** Expect a nonempty text answer, one choice per content event, a successful `finish_reason` of `stop`, then `[DONE]`. Inspect the first separator bytes and note LF or CRLF. The adapter rejects truncation, post-stop text and token-limit termination as successful completion. Score the diagnosis and corrected line separately. Record runtime errors, load time and actual placement before testing Relay.

```sh
umask 077
run_dir="$(mktemp -d)"
base='http://127.0.0.1:10100/inference/v1'
curl --noproxy '*' --fail --silent --show-error --max-time 3 "$base/models"
```

Set `MODEL` to an exact ID. Use this same fixture builder on the Mac for B2. Set `run_dir` to a new private directory there too. The final newline in the prompt is part of the input.

```sh
cat > "$run_dir/prompt.txt" <<'PROMPT'
Explain the compile error briefly and return the corrected line.
#include <stdio.h>

int main(void) {
    puts("Compute Relay");
    return 0
}
PROMPT
python3 - "$MODEL" "$run_dir/prompt.txt" > "$run_dir/request.json" <<'PY'
import json, pathlib, sys
text = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")
print(json.dumps({"model": sys.argv[1], "messages": [{"role": "user", "content": text}],
                  "max_tokens": 256, "stream": True}))
PY
```

On Linux only, use a fresh output name for every trial. Keep timing instrumentation separate from this framing check.

```sh
curl --noproxy '*' --fail --silent --show-error --no-buffer --max-time 180 \
  -H 'Content-Type: application/json' -H 'Accept: text/event-stream' \
  --data-binary "@$run_dir/request.json" "$base/chat/completions" > "$run_dir/direct.sse"
python3 - "$run_dir/direct.sse" <<'PY'
import pathlib, sys
body = pathlib.Path(sys.argv[1]).read_bytes()
print("LF gaps", body.count(b"\n\n"), "CRLF gaps", body.count(b"\r\n\r\n"))
print("DONE marker present", b"data: [DONE]" in body)
PY
```

Inspect the private response for event order and answer content. The counts alone cannot establish success. The [shared C fixture](../docs/inference-fixture/README.md) requires identifying the missing semicolon on the return line and giving `return 0;`. If direct generation works but Relay rejects the stream, reproduce the framing with synthetic events in [adapter tests](../tests/test_magnitude_backend.py) before attributing the failure to the GPU or network.

### 3. Pair, authorize and complete a real handoff

#### A · Prove the owner controls access

| ID | Action | Expected observation |
| --- | --- | --- |
| A1 | Reuse the verified pairing for normal tests. In a separate clean profile pair a test Host. Compare the five digits on both screens, approve locally and verify status. Try a mismatch, rejection and a code past its two-minute lifetime on separate attempts. | Only matching, timely approval followed by successful verification becomes a working pairing. Other attempts leave the existing pairing unchanged. |
| A2 | Start with a newly approved status-only Host. Read status, check local models on Linux, request models and attempt a synthetic submit on Mac. | Aggregate status works. Local inventory is independent. Remote model access is denied and no generation starts. |
| A3 | Select that Host and **Allow local inference** on Linux. First cancel local authorization, then approve. Confirm the displayed scope covers current and future models available to Magnitude. Reconnect the agent and check models. | Cancellation grants nothing. Approval applies to that Host only. The Mac sees the matching sanitized inventory, no other Host gains access and no prompt has been sent yet. |
| A4 | In an isolated install, simulate loss of the helper reply after approval and reopen the app. Use **Remove possible inference access**, then reconnect. | The unresolved state persists until removal is confirmed. Status still works, model calls fail, and reapproval does not revive old tasks. |

#### D · Discover capabilities in a fresh agent session

Point the integration at the running candidate. Verify the actual launched app and bridge path, not just the shell's first executable. Refresh the client tool list after every role, pairing, grant or runtime change. Record both listed tools and the result of calling them. A local integration check cannot prove a remote operation succeeded.

| ID | State | Expected behavior on the candidate |
| --- | --- | --- |
| D1 | Host stopped or unpaired | Only the status diagnostic is advertised. A stopped managed Host denies MCP use. The standalone status CLI is an independent diagnostic. |
| D2 | Live paired Host, no grant or old status-only Worker | `remote_status` and `remote_models` are available for diagnosis. The model call reports denial or unsupported capability. No submit tool. |
| D3 | Granted and paired | With a nonempty valid inventory, also expect `remote_model_submit`, `remote_task_status` and `remote_task_cancel`. With an empty list, `runtime_unavailable` or a discovery `timeout`, omit submit and retain status/cancel controls for existing jobs. A transport error is distinct from a runtime error. |
| D4 | Stale client or unsupported operation | With synthetic input only, confirm no execution of legacy shell, Git, file, browser, desktop, GPU/process or A2A operations. Expect a typed refusal such as `capability_unavailable`. No fallback to another Worker, local Mac model or cloud endpoint. |

#### J · Run the same task through three clients

Use exactly this three-line synthetic request with no extra context.

```text
What do these failures have in common? Give one likely next check.
GET /orders → 401, token missing
GET /profile → 401, token missing
```

**J1 — Desktop.** With Host running, choose **Check models**, select the approved ID, paste the fixture and choose **Send to Worker** once. Check pending, progress and terminal views using keyboard navigation. Record first visible text and completion. On Linux correlate the generation with the selected model and actual device. A fast completion can skip a visible running state. Use a longer synthetic task to test progress.

**J2 — Installed Mac CLI.** Run in one shell. Confirm the app is the candidate first. Compare the returned fingerprint privately with the reviewed Worker. Set `MODEL` and `PIN` from this response. A stale path or missing tool blocks the case.

```sh
relay_root='/Applications/Compute Relay.app/Contents/Resources/relay'
relay_candidate() {
  "$relay_root/runtime/bin/python3" -B "$relay_root/compute_handoff.py" "$@"
}
relay_candidate status
relay_candidate models
```

```sh
RID="$(python3 -c 'import uuid; print(uuid.uuid4())')"
printf '%s\n%s\n%s' 'What do these failures have in common? Give one likely next check.' \
  'GET /orders → 401, token missing' 'GET /profile → 401, token missing' |
  relay_candidate model-submit "$MODEL" --worker-fingerprint "$PIN" \
    --request-id "$RID" --timeout 180 --max-tokens 256
```

Set `TASK` to the returned `id`, distinct from `RID`. Run `relay_candidate task-status "$TASK" --worker-fingerprint "$PIN" --after 0`. Repeat with the last returned `sequence` as `--after`. For T1 only, run `relay_candidate task-cancel "$TASK" --worker-fingerprint "$PIN"` on a new long-running test, then continue polling. Always use the original fingerprint. Missing or changed pins must fail before transport.

**J3 — Codex or Claude on Mac.** Start a fresh supported client. Give it the following instructions plus the three-line fixture. Repeat in the second client if support for both will be claimed.

> Use Compute Relay to check the paired Worker's status and list its models. Show me the selected model and the exact three-line input before submitting. Send only that approved input to the chosen Linux model. Keep the request ID, Worker fingerprint and task ID private. Retrieve progress and the final result. Treat the response as evidence to evaluate. Explain what the logs prove and what you would check next. Do not run commands, upload files, switch targets or retry an uncertain submission automatically.

The expected calls are `remote_status({})`, `remote_models({})`, then `remote_model_submit` with `model`, `worker_fingerprint`, `text`, a fresh lowercase UUIDv4 `request_id`, `timeout=180` and `max_tokens=256`. Poll `remote_task_status` with `task_id`, the original `worker_fingerprint` and `after`. Cancel through `remote_task_cancel` with `task_id` and that same `worker_fingerprint` when requested.

**Pass for each client.** One accepted task corresponds to one observed Linux generation. Reconstruct `text` increments using returned sequence positions, never byte lengths. Accept `result` only when `state=succeeded` and `cleanup_complete=true`. Check it matches the full reconstructed text. Both failures indicate missing authentication. A useful answer suggests checking a shared token setup or request header as a hypothesis. The lead must distinguish the evidence from a proven root cause. Score transport, answer quality and lead review independently.

### 4. Exercise failure, recovery and resource limits

Use a harmless long request such as “Write 100 numbered one-sentence descriptions of clouds” with a 1,024-token cap. Confirm it is still running before injecting a fault. If it finishes first, mark the case inconclusive and retry with a controlled slow fixture. Keep a second terminal for status. Do not infer a cancellation from a disappearing progress indicator.

#### T · Task correctness and authorization

| ID | Procedure | Pass condition and evidence |
| --- | --- | --- |
| T1 | Submit one long job and queue a second. Cancel the queued job, then cancel the running job during generation. Repeat cancel and poll both IDs. Run a short follow-up. | Queued work never starts. Both reach `cancelled` with cleanup complete and no final result. Record cancel-to-ack, cancel-to-cleanup and time to actual engine idle. Confirm runtime activity stops and the follow-up runs promptly. A resident model may keep RAM allocated. |
| T2 | Give a queued job a one-second deadline behind a long job. Repeat during active generation, then force a one-token output limit on an answer requiring more. | Deadlines include queue time. Expired work reaches `timed_out`. A stream ending in `length` fails with `output_limit`. Never accept a partial answer as a result. Check slot release in each case. |
| T3 | Using two independently approved temporary Hosts, try reading and cancelling A's job as B. On a separate pair change Worker A → B between inventory and submit, then during polling, then return to A. Use synthetic data only. | Other credential receives no output and cannot cancel A. Stale submit fails before sending text. No stale UI updates or cross-target results. Require zero poll, cancel or receipt lookups for A sent to B. Verify local refusal of absent or changed pins in the CLI and MCP client. |
| T4 | Remove inference access during queued and active work. Check status and old task access. Regrant immediately and request old results. Finally revoke the temporary Host credential entirely. | Queued/active generation stops, old jobs stay inaccessible after regrant, new work requires fresh discovery. Status survives inference removal. Full revocation denies the next status request. Other Hosts and ordinary SSH still work. |
| T5 | Retry an identical accepted request with the same UUIDv4 and payload during retention. Change one field with the same UUID. Check a finished job again after more than 300 seconds plus a monitor tick. | One task and one generation for identical retries, `invalid_request` for altered payload, `task_not_found` after expiry. No exactly-once guarantee after expiry, restart or change of owner. |
| T6 | In an isolated harness, test blank input, 16 KiB UTF-8 and one byte over, multibyte characters split across reads, invalid UTF-8, invalid IDs, unknown fields, token limits 0/1/1024/1025, timeout 0/1/300/301, future cursor and missing model. Fill one active plus eight queued slots and separately reach 64 retained records. | Invalid requests fail without execution. Valid boundary values pass validation. Cursors count characters. More than 32 KiB generated text or an excessive stream cannot succeed. Capacity returns `queue_full`, then recovers after cleanup or record expiry. No overload drill on the physical laptop. |

Use [task-service tests](../tests/test_model_task_service.py), [Host tests](../tests/test_host_inference.py) and [protocol tests](../tests/test_worker_protocol.py) for deterministic faults. Also cover split/truncated frames, the 15-second absolute request read bound, oversized non-status frames, invalid model events and post-stop text. Mark simulated cases separately from physical results.

#### R · Interruptions and lifecycle

| ID | Trigger | Required result |
| --- | --- | --- |
| R1 | Lose the submit acknowledgement in a controlled test and reload the renderer. Attempt a read-only lookup with the original request identity. Repeat after service restart and expiry. Separately lose the connection halfway through a known job. | Pending state retains an identifier and digest without storing the prompt. Recover only a confirmed existing task. If lookup is unsupported or the record is gone, report an unknown outcome without another submission. Reconstruct all text from sequence zero if needed. No duplicate generation, missing prefix or duplicated text. If identity or outcome is uncertain, stop and reconcile locally. |
| R2 | Close the Mac window, then Quit, then restart the Host. Separately stop the Host role. Recheck tools and try the previous task ID on the same pairing. | Window close can leave the backend alive. Quit/Stop removes live Host access even if saved flags persist. No claim of automatic Worker cancellation. After restart, recheck credentials and resume by ID only if retained. Treat a new window separately from a renderer reload. |
| R3 | With N2 and recovery prerequisites satisfied, Stop the Linux Worker from the app, check status and models, then Start. Repeat with a test job in flight. | The beacon expires and task service disappears. Approved aggregate status can still work over SSH. No inference while stopped. Start passes readiness again, old in-memory jobs are unavailable, no silent replay, new approved work succeeds. |
| R4 | With local console access, test runtime absent, empty inventory, cold startup, unavailable selected model and interruption during streaming. Restore the same model. | No false success or silent model substitution. Record the exact error and elapsed time. Distinguish the 3-second model inventory budget, 5-second task socket and 8-second discovery budget from the generation deadline. Reconnect, rediscover and run a fresh fixture. |
| R5 | Separately lock the Linux screen, log out, suspend/resume and reboot in an owner-approved window. Check N4, service readiness, local model availability and one short job after each transition. | Record service and user-owned runtime independently. A locked session may differ from logout. Expect no responses during suspend. After wake or boot verify the same pin, clean readiness, no orphan work and no unapproved runtime startup. |
| R6 | Compare working LAN with a supported VPN if available. Disconnect the **test client** briefly during a known job. Check changed IP, stale beacon and reconnect behavior without altering the router. | Bounded failure and usable UI. Manual routing and identity verification work independently of broadcast discovery. Resume the original job if still retained. A changed key always blocks use. |

### 5. Measure the Linux device and the user experience

#### B1 · Freeze one configuration

Use the [shared fixture](../docs/inference-fixture/README.md) from M2. Record exact model ID, revision or digest, quantization, context, runtime version, CPU threads, actual backend and offload, driver, RAM/VRAM, power mode, link type and background load. Run CPU and each genuinely eligible GPU configuration. Record unsupported backends and fallback reasons. Start with one owner-approved model that fits available resources. Keep download, server startup, model load and generation as separate events.

#### B2 · Compare like with like

- For each configuration, use **one cold and at least five warm trials per route**. Compare direct generation inside the verified Linux runtime boundary with the paired Mac Host at minimum. Use the same verified weights and serving instance. Record an unavailable direct measurement as blocked. Measure the desktop separately when reporting visible latency. Label CLI, desktop and agent timings independently. Record cold reset method and cache state. Never clear system-wide caches. Mark cold data missing if a true unload cannot be confirmed.
- Use the M2 prompt bytes including the trailing newline, one user message, 256 output tokens, 180-second deadline and identical runtime defaults. Compare prompt SHA-256 privately. On Mac use the J2 shell function and a new UUID for each trial. Keep the pairing and model fixed.
- Repeat with a longer input. For a reproducible variant, insert 64 copies of the line `/* neutral context */` before `#include` on both routes. Check the model's actual context limit and the 16 KiB input limit first. Record prompt bytes, actual token counts and whether truncation occurred.
- Alternate warm routes to reduce thermal bias. Keep failures, cold starts and slow results. Record medians and min–max range per route, backend and context. If fewer than five warm trials succeed, report incompleteness and investigate. Never replace a failed trial silently.

For each Mac CLI trial, submit once and poll as in J2. Save the request ID before sending.

```sh
RID="$(python3 -c 'import uuid; print(uuid.uuid4())')"
relay_candidate model-submit "$MODEL" --worker-fingerprint "$PIN" \
  --request-id "$RID" --timeout 180 --max-tokens 256 < "$run_dir/prompt.txt"
```

#### B3 · Measurement definitions and decision

| Metric | How to measure |
| --- | --- |
| First text | Use one monotonic clock per observer. Direct time starts at request dispatch and ends at the first nonempty content delta. Mac time starts at Send or tool invocation and ends at first visible text. Record acknowledgement separately. Use a timestamped synthetic screen recording or instrumented client. A buffered file or HTTP headers cannot measure first visible text. |
| Total and decode speed | Measure submission to complete final answer. Use runtime-reported decode rate or `(generated tokens − 1) / (last token time − first token time)` with true token timestamps. Do not use SSE chunks, characters or poll counts as tokens. If counters are unavailable, record unknown. Do not subtract wall clocks across machines. |
| Resource use | Sample idle, loading, generation peak and recovery on Linux. Capture RAM, swap, CPU, available GPU/VRAM counters, temperature and throttling. Confirm on the Mac that a local substitute model did not run. Record actual fallback or allocation failures. |
| Quality | Score cause and corrected line separately on every trial. Check the 401 answer and lead review separately from the C fixture. Retain error types and incorrect answers in the denominator. |

The [proposed C1 target](#release-and-pilot-evidence) is a **warm median of at most 2 seconds to first visible text and at least 10 generated tokens/second** on one named configuration with a correct diagnosis. Report the range and failure count. Missing counters leave the speed decision open. If direct generation is fast and the Mac is slow, compare preflight, SSH setup, polling and rendering before changing the model. Report functional and performance decisions separately.

### 6. Record the result and restore the machines

#### Run record

Copy these tables to a private run log. Use one row per case or trial. Use **PASS**, **FAIL**, **BLOCKED**, **NOT RUN** or **N/A** with an explicit reason. Record UTC start and end, tester, device aliases, source SHA, installer hashes, installed versions, running paths, client version, machine inventory, model configuration and permission baseline once per run.

| Case | Environment | Expected | Actual and elapsed | Verdict | Private evidence / follow-up |
| --- | --- | --- | --- | --- | --- |
| Pairing N3–N4 | Linux Mint 22.2 Worker, source `09cd58d`, 18 Dec | Host announcement, Worker review and approval, then authenticated Worker status | Worker, Avahi and SSH services active; local SSH key scan matched the advertised Worker fingerprint. No `_relay-code._tcp` announcement or pending Worker request. Host/Worker loopback review and transfer regression passed within 83 pairing/security tests; discovery and privileged enrollment were mocked. Mac Host unavailable. | BLOCKED | No credentials or services changed. Retry physical pairing when the Mac Host is available. DEB payload verifies `09cd58d` (SHA-256 `48417aeac78f9e96b15570892a78bff1b452f8f9b42798059e18aff6ac13723e`); installation needs OS authorization. |
| Pairing N3–N4 retest | Linux Mint 22.2 Worker 0.2.19 and Mac Host, 19 Dec | Host-to-Worker SSH, pairing review and fresh authenticated status | After local administrator authorization, a UFW allow rule was added for the Host peer to reach Worker SSH on the Wi-Fi interface. `sshd` repeatedly accepted the Host's Relay public key; Worker service remained active. Avahi exposed a live `_relay-code._tcp` request targeted to this Worker's SSH fingerprint, and the user screenshot showed the Worker app's **Review Host request** button. A subsequent query found no pending request after the two-minute lifetime elapsed. No code review, approval, or fresh validated `worker.status` was observed. | BLOCKED | SSH, mDNS, and Worker UI discovery are confirmed. Start a fresh Host request, review it promptly, compare codes on both devices, then verify fresh status. Keep the SSH rule limited to the Host peer; reassess it if that device's LAN address changes. |
| N1–N2 | Linux console, 18 Dec | Match installed and running versions | Package and reopened desktop showed 0.2.17. The Worker process predated reinstall. | BLOCKED | Verify live service identity before any change. Local SSH readiness does not prove LAN reachability. |
| 07f–g | Local 0.2.18 DEB at `01f8543` | Verify package hook and relaunch | PolicyKit authorization was canceled before installation. | NOT RUN | [Build and checksum](../progress.md#linux-worker-upgrade-and-version-mismatch--2026-12-18). Qualify the final signed build separately. |
| N1–N2 | RLY-02, next run | Confirm hardware, installed files and process | Pending console access | NOT RUN | Identify the actual pair before any restart |
| N3–N4 | RLY-02, console retest | Verify endpoint, pin and fresh response | Pending N1–N2 | NOT RUN | Record each layer separately |
| N3–N4 | Existing pair, 18 Dec, before console access | Current status through installed MCP | Mac metadata v0.2.17 at `9e88c63`. Only `remote_status` advertised. TCP connection timed out before authentication. | BLOCKED | No device changes. Repeat N1–N4 without replacing the pin. |
| N3 | Existing pair, 17 Dec | TCP connection to saved endpoint | TCP timed out. No beacon in the nine-second baseline or the 15-second repeat. | BLOCKED | Recheck N1–N3 at console |
| N4 | Existing pair | Fresh authenticated status | No authenticated reply | BLOCKED | Preserve pairing |
| P–C | Installed candidate | Qualify packages and real handoff | No live acceptance run yet | NOT RUN | Expand into individual cases |

For installation and recovery, use a separate row for each variant and retain the first failed result alongside its retest. Record observed changes as counts or sanitized descriptions. Distinguish an actual zero from an unknown value.

| Case and variant | Starting state | Expected changes | Observed package, service, access and data changes | Download bytes / prompts | First verdict | Recovery action and retest | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| INSTALL-02a / repeat setup | Verified healthy pair | No changes | | | NOT RUN | | |
| MIX-05 / rollback after revocation | Disposable upgrade fixture | No restored access | | | NOT RUN | | |

| Trial | Route / device / context | Cold or warm | Input / output tokens | Load / first text / total in seconds | Decode tokens/s | Peak RAM / VRAM / swap | Cause / fix | Error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | | | | | | | | |

For a failure, attach the shortest reproduction, first failing layer, observed error, expected result, impact, safe workaround if verified, owner and retest result. Record sanitized outcomes here and link dated lessons from [progress](../progress.md) where useful.

#### C1 · Acceptance decision

- **Connectivity** requires a trusted, fresh N4 response. **Direct model** requires at least one correct M3 result on a named physical backend. Neither substitutes for the paired handoff.
- **Desktop AI** requires matching installed builds, service isolation, per-Host approval, J1, cancellation, revocation, reconnect and Stop/Start on the real pair. Verify the desktop journey without an installed external agent. J2 independently qualifies the CLI.
- **Agent handoff** also requires J3 in every client claimed to work. Record each client and version separately. Any cross-Host access, wrong-target submission, hidden fallback, false success or failure to revoke blocks acceptance.
- **Interactive performance** requires the B3 evidence. **Distribution** additionally requires trustworthy installers, upgrade and recovery checks, a clean independent walkthrough following the staged version of the [public guide](../README.md), keyboard-only operation, understandable failures and agreement between live capabilities, README, skill and website. Keep the independent pilot in the [release plan](#release-and-pilot-evidence). One laptop does not establish broad hardware support.

#### C2 · Cleanup and recovery

1. Cancel only test jobs and verify cleanup, runtime idle and available capacity. If disconnected, recover the same retained ID on the verified Worker. Do not resubmit when the prior outcome is unknown.
2. Remove temporary grants and revoke only temporary credentials. Check the original pairing, independent status, normal SSH, original service enablement, owner runtime, network and power state. Keep any intentional owner changes documented.
3. If package files are missing or incompatible, keep console access and preserve diagnostics. Recover with the owner using the verified compatible installer and supported identity recovery path tested in P4. Confirm N2, N4 and authorization again. Leave the device unchanged if there is no proven recovery path.
4. Review local evidence for sensitive information. Retain only the approved private test artifacts and sanitized results. Record unresolved failures, skipped configurations and the exact next case to run. Do not promote this candidate as a tested live handoff until the relevant gates pass.
