# Compute Relay master plan

**Updated 18 December 2026 · Single implementation and hardware acceptance plan · Installed testing pending**

**Success means** someone with a supported Mac and Linux laptop downloads only Compute Relay on each computer. The desktop app detects existing components, installs anything missing for the selected role, starts the services and verifies the connection. A user who chooses local AI can get a first answer without finding another installer, cloning a repository, opening a terminal, editing configuration or knowing which model fits.

The first target is an Apple silicon Mac Host and a Linux amd64 Worker on the same trusted LAN. Keep Linux Host support. Qualify exact Ubuntu, Mint and Debian releases individually. Use the [hardware test plan](#hardware-acceptance-and-test-procedures) to record results. The installed versions observed on 17 December did not contain the complete handoff. Recheck the actual installed builds before drawing conclusions.

## Completion order and scope decisions

This is the only active implementation plan. The [progress record](../progress.md) holds evidence and the [operating model](../docs/host-worker-operating-model.md) describes current behavior. Research remains in [the resource-sharing report](../docs/research/mac-linux-resource-sharing.md).

### Planning and tracking rules

Follow [agent.json](../agent.json) for new features, improvements, implementation work and tests. Tell the user when new work is added or priorities change. Compare it with the existing plan, resolve contradictions and identify prerequisites before assigning its place in the completion order.

Use checkboxes for implementation and acceptance. Mark an item complete only with evidence, keeping source work and installed verification distinct. Remove obsolete items after recording the decision. Keep blockers and deferred work here. Update affected documentation and links in the same change, then review, commit and push authorized changes.

| Order | Work | Exit and parallel work |
| --- | --- | --- |
| 1 | Establish the current Mac and Linux baseline using N1–N4. | Record package and running identities and the failing layer. Read-only source checks and candidate packaging can proceed independently. |
| 2 | Finish reproducible packages and the shared setup contract, including the restricted identity and lifecycle. | Run packaging and security checks on disposable systems. Linux provisioning, discovery and AI setup can be developed independently against the same contract. |
| 3 | Complete Worker setup, pairing and verified local AI provisioning, then Host and agent handoff. | Prove status without AI first. Verify real generation and cancellation with an approved model. Agent configuration and desktop recovery can be tested with fixtures in parallel. |
| 4 | Run installed hardware acceptance and failure tests. | Follow the catalog below, including INSTALL-01–09, isolation, revocation, recovery and benchmarks. Record platform skips and exact artifact identities. |
| 5 | Review and release the verified pair. | Require independent review, matching signed artifacts and a public-guide walkthrough. Measure pilot adoption before wider promotion. |

**Trust decision.** Require fresh restricted pairing for legacy owner-account connections. Preserve unrelated SSH settings and keys. Support verified upgrades between compatible restricted builds, with explicit recovery for unsupported versions. No silent legacy conversion or unrestricted fallback. This resolves the earlier conflict between clean-only security work and general upgrade proposals.

**Scope decision.** The current milestone is a Mac Host and Linux Worker for bounded text generation. Linux Host support remains. A saved pairing, a running process or a passing source test alone cannot establish installed readiness. Broader task execution stays in the deferred section below.

## Review outcome

**The initial plan covered the normal journey but left important recovery and trust decisions to implementers.** This revision defines the [setup contract](#setup-contract), [implementation order](#implementation-order), [release decisions](#delivery-and-verification) and [case-by-case acceptance tests](#installation-case-catalog). All are proposed work. This review used the source and existing installation records.

| Review finding | Decision for this release | Proof required |
| --- | --- | --- |
| Setup cannot repair its own missing launcher, Python or authorization mechanism before it starts. | Separate OS installation from role setup. Make the signed installer the recovery entry point when the app cannot open. | INSTALL-01, INSTALL-02, INSTALL-07 |
| A saved running flag can disagree with a service. In [role handling](../app/relay_app.py), a failed Stop can still persist a stopped state. | Treat requested state and observed state separately. Verify every transition, including failed, canceled and late actions. | INSTALL-03, INSTALL-05, INSTALL-08 |
| [Key transfer](../app/pairing_transfer.py) restricts the return connection to private IPv4. Entering an SSH address alone cannot finish first pairing. | Check both directions, retain the existing comparison protocol and distinguish first pairing from reconnect. | INSTALL-04, INSTALL-05 |
| [The adapter](../app/magnitude_backend.py) assumes one local port and filters inventory to 64 IDs. A responding process or an advertised model might be unsuitable. | Establish runtime ownership and isolation before prompt delivery. Verify a specific usable model and actual result. | INSTALL-04, INSTALL-06 |
| [The Linux updater](../app/release_update.py) skips a configured same-version install and uses an upgrade-only transaction. | Add distinct verified reinstall and recovery paths for damaged, missing and partially installed packages. | INSTALL-07 |
| The original walkthrough offered desktop-only use but lacked a separate test for it and for different owners. | Qualify desktop-only use independently. Test agent discovery, multiple users, independent credentials and role changes explicitly. | INSTALL-08, INSTALL-09 |

**Scope precedence.** The operating model describes current role and access semantics. Owner-password bootstrap, general remote commands, browser control, A2A and Mac Workers are outside this milestone. Keep those capabilities disabled. The Host and Worker may have different owners. Only the local owner can approve changes on their computer.

### Parallel implementation checkpoint

| Work | Source result | Remaining verification |
| --- | --- | --- |
| Packaging | Generate a commit-bound resource manifest during native packaging; inspect listed bytes locally. | Run clean native CI builds and verify installed process identity. Local hashes alone do not establish provenance. |
| Desktop | Add a local read-only Check setup view for role prerequisites, resource consistency and optional AI inventory. | Add reviewed setup actions, progress, cancellation and recovery. Validate accessibility on installed apps. |
| Linux Worker | Check fixed SSH and discovery packages, simulate package transactions and reject removals, downgrades and held-package changes. Use the trusted graphical helper path. | Qualify package versions, sandbox, service ownership, connectivity and interrupted installation on supported Linux systems. |
| Lifecycle | Preserve saved state after a failed Worker stop and report a failed start rollback. | Add explicit unknown service state and reconcile long-running operations. |
| Local AI | Report advertised model count without sending a prompt. Fix fragmented CRLF stream handling. | Implement verified runtime and approved model provisioning, ownership checks and real generation. |
| Evaluation | Run an isolated Harness² case for stream framing, then review baseline and selected patches. | Evaluate more independent cases and native hardware before release. |

The source changes do not yet provide the complete one-install journey. Keep the remaining acceptance items open until installed tests pass.

### Harness² evaluation

Run `compute-relay-stream-20261217T063115Z` evaluated `stream-framing` in an isolated, sanitized snapshot. Solver, improver and judge used `codex/gpt-6-luna`. The baseline and selected `agg1` each passed the configured patch and focused-test check, scoring 1/1. Both made the same CRLF normalization. The integrated baseline tests also cover output limits. One case provides no evidence of an improvement over baseline.

The [Harness² workflow](#google-harness2-workflow) describes the local adapter and evaluation commands. Keep credentials outside task snapshots and use a private temporary Codex home. Review generated changes before adoption and evaluate a separate case before claiming a broader improvement.

## What the user does

1. **Install and open Compute Relay.** The Mac suggests **Use as Host**. Linux offers **Use as Worker** or **Use as Host**. Reopening an existing installation preserves its role, pairings and explicit Stop choice.
2. **Set up the Worker.** Show the detected components, proposed changes, network exposure and download sizes. Offer **Set up Worker with local AI** and **Set up Worker only**. One selection starts dependency installation, verification and the Worker. The OS may request administrator authorization.
3. **Approve the model when needed.** Reuse an existing suitable model. Otherwise show one hardware-fit recommendation, size, location and terms with **Download and use**. Compute Relay handles runtime installation, acquisition progress, loading and a local test. Pairing can proceed while a model downloads.
4. **Connect the computers.** Reconnect a valid saved pairing automatically. For a new pairing, compare the five digits on both screens and approve the specific Host on Linux. Verify a fresh status response. Allow local inference separately for that Host.
5. **Try a task.** Offer a visible synthetic sample in Compute Relay. On the Host, offer to connect a detected agent such as Codex or Claude. Run the sample through the paired Worker and show the verified answer, model and elapsed time. The desktop sample works without an agent account.

Normal setup asks for decisions about trust, substantial downloads and system changes. No package names, service commands or separate runtime installation appear in the happy path. A user can decline AI and keep status and pairing. Setup never buys a subscription, signs into an agent, changes power settings or silently grants access.

## What changes from today's source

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
| AI runtime and model | Only on a Linux Worker choosing AI. Acquire a verified Magnitude package and an approved text model through the flow below. | Reuse compatible desktop or CLI installations, existing downloads and running services. Preserve owner settings and pins. |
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
| Existing compatible service | Reuse the approved local instance. Inspect version, owner, binding and inventory. | Verify the intended process owns the endpoint. An unknown listener or another user's service blocks prompt submission. |
| Installed but stopped | Locate the desktop or owner CLI even when the graphical environment has a different PATH. Start it in the owner session, then await readiness. | Avoid a duplicate server. Preserve custom configuration. Explain a port conflict or incompatible version and offer a reviewed repair. |
| No runtime | Download the approved Linux amd64 Magnitude desktop DEB automatically. Verify it and install it through the graphical package transaction. | Launch the installed application as the desktop owner. Return automatically to setup after any required upstream first-run choices. |
| Suitable model present | Reuse the exact supported ID and available weights. Prefer a previously selected compatible model. | Confirm it can load, serve text and complete the local fixture. A cached model listing is insufficient. |
| No suitable model | Obtain hardware recommendations, show the smallest suitable text model and an alternative if available. After approval, let Magnitude acquire and load it. | Check storage, memory, model provenance, license and actual placement. Surface progress, interruption, safe retry and a smaller option when needed. |
| No compatible device or model | Explain the measured limiting resource. Check CPU eligibility when acceleration is unavailable. | Preserve status and pairing. Never fall back silently to the Mac, the cloud or another model. |

#### Runtime installation and verification

- [ ] **Verify the supply chain.** Use the [upstream Linux installer](https://magnitude.dev/install.sh) as the reference for publisher-signed release metadata, size and SHA-256 checks. Approve a tested version and publisher key in the Relay release process. Validate package identity, architecture, version, allowed source and digest again before installation from private staging. Reject tampering, unauthorized redirects and unexpected downgrades. Never run a downloaded shell script as root.
- [ ] **Keep setup local.** Follow [Magnitude's first-run and service guidance](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/headless.md). Open the upstream app only when its onboarding or terms require interaction. Use the [documented CLI](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/cli.md) as the owner for hardware inventory, model recommendations, pull and load. Validate structured output and limit it to approved model IDs. Only Magnitude retrieves weights. No arbitrary model URLs, custom code or installer input from the paired Host.
- [ ] **Supervise startup.** Start the owner runtime automatically on subsequent AI-enabled sessions. Reattach after an app restart. Test lock, logout, reboot before login and sleep separately. For unattended AI, offer a separate opt-in, supervised non-root service only after verifying model ownership, startup, shutdown and access isolation. Never enable persistent user sessions silently. Report **Waiting for owner sign-in** when required.
- [ ] **Protect prompts.** The [local API](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/remote-access.md) uses loopback without caller authentication. Verify the intended serving identity and endpoint before use. Test unauthorized local clients against the [security requirements](#security-and-deferred-work). If the shared loopback service cannot enforce the required boundary, isolate the managed runtime and its broker before qualifying that configuration. Do not enable remote access or pass management credentials to a Host.
- [ ] **Prove generation.** Run a small visible synthetic prompt with the selected model, then repeat through the actual paired Host after approval. Test first load, cancellation and cleanup, invalid streams and both LF and CRLF event separators. The current adapter rejects a synthetic CRLF stream. Fix that parser limitation with a regression test while preserving final-stop and truncation checks.
- [ ] **Keep access explicit.** Explain that today's inference grant covers all exposed Magnitude models, including later additions. Never infer this grant from pairing, runtime setup or model selection. Recheck permissions after revocation, upgrades and changes of Host.
- [ ] **Resolve endpoint ownership before implementation.** Prove the service can identify and reach the intended owner's runtime without trusting a response on port 10100 alone. Bind the connection to the verified provider for the duration of a request. Handle service replacement, other logged-in users, multiple installations and custom ports. When ownership or isolation is inconclusive, block inference, retain status and offer a verified repair. No network scan or silent takeover.
- [ ] **Make model approval specific.** Show the source, revision, size, storage location, expected context, license and actual resource requirements when available. Distinguish an unavailable recommendation from an empty list. Handle restricted models, declined terms, interrupted transfers, changed artifacts and insufficient memory during first load. Obtain new approval if the model or download scope changes. A remote request can never trigger acquisition.
- [ ] **Verify the real execution path.** Recheck access from the restricted Worker context as well as the desktop. Test runtime updates, missing or renamed models, unsupported text format, inventory limits and cold loading beyond discovery timeouts. Keep the selected model visible or report why it is unavailable. Revalidate after model or runtime changes. Do not equate a completed download or an HTTP success with a usable answer.

**Exit** — on a clean Worker the owner can reach a real paired answer by installing only Compute Relay and approving setup. On a machine with a working runtime and model the same journey downloads neither again.

### 6. Finish Host and agent setup

**Owner — Host.** Extend the existing integration and [session checks](../app/host_session.py), [model tools](../app/host_inference.py) and [Compute Handoff skill](../skills/compute-handoff/SKILL.md).

- [ ] Run the packaged bridge with its own Python interpreter and stable installed path. Detect supported clients. Offer **Connect** for each chosen client and preserve its unrelated settings with reversible writes. Offer desktop tasks when the client is absent.
- [ ] Check MCP initialization and tool listing, then verify the selected agent actually loads the bridge. Differentiate **Configured**, **Reload agent**, **Worker connected**, **Model available** and **First answer verified**. Recheck after a role, grant, model, build or target change.
- [ ] Use the existing 401 fixture from the [handoff plan](#current-text-handoff-contract). Show the destination, model and exact text. Require fresh inventory and the pinned Worker. Bind status and cancel to the same Worker across target switches. Accept only a completed, successful result. Confirm the lead agent treats the response as untrusted advice.
- [ ] Keep one active target per Host profile. Never move an outstanding task, pending prompt or grant to a different Worker. Reconcile ambiguous submissions against the original Worker and credential within the retention window. On expiry or service restart, explain the uncertainty and require a deliberate new submission.
- [ ] Test each advertised client independently. Handle absent, managed, read-only, malformed, symlinked or concurrently edited settings and prior manual registrations. Show conflicts before writing. Preserve unrelated settings and restore only Relay's own entry when disconnected. A client failure must leave the desktop usable.

**Exit** — desktop and selected agent each complete one task on the intended Linux model. Removing inference permission disables submission while retaining authorized status. No unsupported shell, project, browser, file or Git tools appear.

### 7. Protect upgrades, repair and removal

**Owner — Release and recovery.** Extend [update handling](../app/release_update.py), the protected helper and lifecycle checks.

- [ ] Offer **Check setup** and **Repair missing components** from either role. Reuse the same detection and installation logic. A broken installed payload needs a recovery path through a fresh verified installer even if the existing app cannot open.
- [ ] Inspect package-manager state, on-disk files, active process, service start time and build identity before changing an installation. Reproduce the Mint failure where an active process survived removed files. Preserve the process until the replacement payload and recovery path are verified.
- [ ] Preserve trusted identities, grants, client settings, models and explicit Stop. Verify the replacement before switching active processes. Test interrupted upgrade, old windows, failed launch and restart. Prevent downgrade to a reader that rejects `inference_epoch`. Never restore a revoked grant to make an old version work.
- [ ] On removal, distinguish Relay-owned resources from pre-existing or shared packages, SSH settings, services, firewall rules and model data. Offer explicit cleanup choices and preserve shared components. Record only sanitized versions, stage results, timing and error codes in exported diagnostics.
- [ ] Distinguish **Update**, **Repair this version**, **Recover missing installation** and **Pair again with restricted access**. Handle a missing package, residual configuration, unpacked or half-configured package, identical version with different contents, and a newer unsupported schema. Never silently downgrade or import a legacy owner-account connection as a restricted pairing.
- [ ] Test compatibility in both update orders. With an older peer offer only the verified common capabilities and indicate which computer needs an update. Defer disruptive changes during a model download, active task, grant change or pairing review. Invalidate stale client state after restart and recheck the actual running build.
- [ ] Distinguish Host **Forget** from Worker **Revoke**. Forget erases the local target only. Revoke must be verified at the Worker, including old job access. If the Worker is offline, leave remote revocation explicitly unconfirmed. Do not delete a Host identity still used by another pairing.
- [ ] Cover normal app removal and removal outside the app. Ensure Relay-owned forced commands cannot turn into general login access when the dispatcher is missing. Stop and disable the owned service during confirmed removal, preserve unrelated authentication and prevent a later reinstall from silently restoring prior access. Show what still needs cleanup when only the Mac app was moved to Trash.

**Exit** — repair restores the missing component alone. A failed upgrade leaves a safe route to recovery. Uninstall leaves independent software, keys, models and ordinary SSH usable.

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

### Release decision

**Block the affected release** for unauthorized changes, data loss, untrusted execution, weakened isolation, wrong-target activity, failure to revoke, sensitive diagnostics, false readiness or an unrecoverable install. **Block the affected feature or platform claim** if a required journey is broken or unverified. Preserve working independent features. A status-only result cannot support an AI claim. An external agent failure cannot invalidate a separately demonstrated desktop result.

- [ ] Run the full source suites on macOS and Linux, including the real Linux sandbox cases. Run graphical install and recovery tests on disposable systems before the physical pair.
- [ ] Have someone unfamiliar with the project use only the downloaded apps and the public guide. Record prompts, elapsed time to first answer, bytes downloaded, reused components and any manual intervention. A required terminal step, separate dependency search or manual configuration edit fails the installation requirement.
- [ ] Record the exact build pair, OS versions, runtime, model, hardware and INSTALL-01 through INSTALL-09 evidence in the [hardware run record](#run-record). Include [combined failures](#combined-failures-and-retest-rules), unresolved variants and evidence for each approved exception. Keep functional readiness separate from performance claims.
- [ ] Update README, website, release notes, troubleshooting, agent skill and installer links together for the verified build. Keep developer build commands in contributor documentation. Publish the one-install claim only for configurations that passed.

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

These are separate future milestones. They must remain unavailable until their own boundaries and installed tests pass.

1. **Sandboxed project tasks and Git.** Export only an explicitly selected committed revision into a private sandbox. Never bind the owner checkout or copy dirty files by default. Use controlled Git configuration, no hooks, credential helpers or external commands. Reject unsupported submodules/LFS, unsafe links and special files. Bound transfer and expansion. Validate result refs, ancestry, paths and hashes before importing into a separate Host worktree. Never merge or push automatically.
2. **Scoped public research and dependencies.** Deny network by default. Broker public HTTPS with DNS and redirect revalidation, pinned connections, size and time limits and no proxy or private-address access. Keep queries explicit and results marked untrusted. Use separate approved grants and short-lived scoped credentials for dependency access. Run downloaded code only inside isolation.
3. **Isolated browser and desktop.** Use a separate profile, display and accessibility session. Exclude personal cookies, clipboard, keyrings and desktop sockets. Scope screenshots, actions and file transfer to the task. Qualify supported display systems and reject unsupported sessions.
4. **Expanded inference and GPU access.** Use an authenticated isolated model broker with explicit approved model files, context and resource budgets. Test CPU first and each eligible GPU separately, including device escape attempts and fallback. Never expose the personal display or arbitrary devices. Model-generated tool calls require the same policy checks.
5. **Other platforms and orchestration.** Mac and Android Worker roles, A2A and broader remote control require separate isolation and protocol reviews. Keep Mac Host support. Reuse the fixed credential-scoped task boundary where applicable. Hardware resource sharing and RDMA remain research until a measured, supported design is selected.

### Deferred acceptance

For each future capability, add negative tests for escape, cross-Host access, cancellation, cleanup and resource exhaustion. Verify the native app and supported agent clients end to end. Include adversarial Git bundles, redirects and DNS rebinding, profile separation, device access and clean-install tests where applicable. Update capability discovery and public guidance only after the exact packaged configuration passes.

## Release and pilot evidence

- [ ] Compare direct Linux and paired Host runs using the same synthetic fixture, model revision, quantization, context and output cap. Record one cold and at least five warm runs, correctness, failures, first visible text, tokens per second, total time and peak memory where available.
- [ ] Treat the proposed warm targets of 2 seconds to first visible text and 10 tokens/second as performance goals for a named configuration. Report medians and ranges, including failed trials. Functional readiness and performance are separate decisions.
- [ ] Have an independent user follow the public guide using only downloaded installers and keyboard-accessible controls. Record manual intervention and recovery. If AI fails, retain the verified status-only release and disable the affected capability claim.
- [ ] After acceptance, update release links, README, site, skill and demo together. Invite five independent developers with target hardware to opt into a pilot. Record completion, time to first answer, friction and repeat use after a week. The proposed wider-launch threshold is four of five unaided. Record the sample size and retest the most common blocker.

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


## Current text handoff contract

The Host discovers exact model IDs and grants through the pinned Worker. Submit one bounded text task with a stable request ID, then poll or cancel the owned task. The Worker permits one active generation and eight queued tasks, at most 64 retained records, 16 KiB input, 32 KiB output, 1–1024 tokens and a 1–300 second deadline. Finished records expire after five minutes. A repeated request ID must match the original payload. After an ambiguous failure or expiry, do not automatically submit again. Treat model output as untrusted text. See the [Worker protocol](../docs/worker-protocol.md) for wire details.


## Hardware acceptance and test procedures

**Run status — 17 December 2026 · Blocked before authenticated status.** Start at **N1** on the Linux console. The Mac could resolve the previously paired device name, but the saved SSH endpoint timed out. The installed Mac app is an older build. No current Linux package, running binary, hardware specification or model has been verified remotely.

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

Use this with the [handoff requirements](#current-text-handoff-contract), [release gates A2–C2](#release-and-pilot-evidence), [operating model](../docs/host-worker-operating-model.md) and [protocol](../docs/worker-protocol.md). The first session can end after N1–N4 without changing either device.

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
| Local adapter check | An in-memory text stream with a stop event and `[DONE]` returned `ok` with LF separators. Identical data with CRLF separators raised `Magnitude returned an invalid stream.` | M2 must identify the real runtime's framing. This is a reproduced parser limitation. Its impact on the installed runtime is unknown. |

#### Review findings and test coverage

The review followed the main-branch changes and the surrounding execution paths. The active path is Mac desktop, CLI or MCP → pinned SSH forced command → Linux credential check → private task socket → Worker service → Magnitude on Linux loopback. Aggregate status ends at the forced command. Model execution occurs in Magnitude, outside the Relay sandbox probe.

| Area and source | What could give a false pass | Required check |
| --- | --- | --- |
| [Installation](../packaging/linux/after-install.sh), [privileged helper](../packaging/linux/worker_helper.py), [updater](../app/release_update.py), [Electron packaging](../desktop-app/package.json) | An older running image, a removed package or reused version label can look current. The source package still says 0.2.14. | N2, P1–P4 |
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

- Use only the two synthetic fixtures below. Do not send project files, environment variables, secrets or real logs. Keep model output as untrusted text. Never execute suggestions from it.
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

Run [INSTALL-01 through INSTALL-09](single-install-setup.md#delivery-and-verification) against the candidate implementing automatic setup. The existing Mac and Linux evidence above predates that work. Record these cases separately from the sandbox tests S1–S3.

- [ ] Start with clean graphical desktops and only the Relay installers. Keep developer commands below for independent observation. If an operator must install a dependency manually to finish, record the case as failed before investigating.
- [ ] Repeat with compatible components installed, then with one required component absent. Record packages changed, model bytes downloaded, service restarts and authorization prompts on each pass. Healthy repeat setup should cause none.
- [ ] Test the full AI route with no preinstalled Magnitude or model, then with an existing runtime and cached model. Confirm the local fixture and paired answer, denial before authorization and no unnecessary second download.
- [ ] Interrupt setup and test **Repair missing components**. Confirm preservation of the original SSH access, models, client settings and owner permissions. Record unresolved network or OS limitations separately.

#### Installation case catalog

**All cases below are planned and unrun.** Each case belongs to the matching group in the [setup plan](single-install-setup.md#delivery-and-verification). Run each listed variant separately. Use the short case ID with the group prefix in records, for example `INSTALL-03d / offline with cache`. Record the exact build, platform, starting state, action, measured changes, actual result, verdict and evidence. For negative cases, exercise the recovery action too. A correct error followed by a broken retry fails the case.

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
| 09d | Have an independent tester follow the public guide from the release download to a paired answer, then repair one missing dependency through the UI. | Record time, prompts, changed components and first friction. No dependency search, hidden terminal step, developer tool or operator intervention. |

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

1. **M1 — Locate the runtime.** On Linux, check `ss -ltn` for the inference listener. Verify the owner-approved Magnitude build and model, disk budget and actual CPU/GPU placement. Check **Check local models** in Worker. The adapter uses only IPv4 loopback. Stop if the model API is exposed beyond the intended local boundary. Do not forward this port to the Mac.
2. **M2 — Inspect one direct response.** Run the following on Linux using a private temporary directory. Pick one exact approved ID from the returned inventory. This creates a synthetic request and a private response file. Do not include the files in the repository.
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

Set `TASK` to the returned `id`, distinct from `RID`. Run `relay_candidate task-status "$TASK" --after 0`. Repeat with the last returned `sequence` as `--after`. Keep the task bound to the same Host and verified Worker. For T1 only, run `relay_candidate task-cancel "$TASK"` on a new long-running test, then continue polling.

**J3 — Codex or Claude on Mac.** Start a fresh supported client. Give it the following instructions plus the three-line fixture. Repeat in the second client if support for both will be claimed.

> Use Compute Relay to check the paired Worker's status and list its models. Show me the selected model and the exact three-line input before submitting. Send only that approved input to the chosen Linux model. Keep the request ID, Worker fingerprint and task ID private. Retrieve progress and the final result. Treat the response as evidence to evaluate. Explain what the logs prove and what you would check next. Do not run commands, upload files, switch targets or retry an uncertain submission automatically.

The expected calls are `remote_status({})`, `remote_models({})`, then `remote_model_submit` with `model`, `worker_fingerprint`, `text`, a fresh lowercase UUIDv4 `request_id`, `timeout=180` and `max_tokens=256`. Poll `remote_task_status` with `task_id` and `after`. Cancel through `remote_task_cancel` with `task_id` when requested.

**Pass for each client.** One accepted task corresponds to one observed Linux generation. Reconstruct `text` increments using returned sequence positions, never byte lengths. Accept `result` only when `state=succeeded` and `cleanup_complete=true`. Check it matches the full reconstructed text. Both failures indicate missing authentication. A useful answer suggests checking a shared token setup or request header as a hypothesis. The lead must distinguish the evidence from a proven root cause. Score transport, answer quality and lead review independently.

### 4. Exercise failure, recovery and resource limits

Use a harmless long request such as “Write 100 numbered one-sentence descriptions of clouds” with a 1,024-token cap. Confirm it is still running before injecting a fault. If it finishes first, mark the case inconclusive and retry with a controlled slow fixture. Keep a second terminal for status. Do not infer a cancellation from a disappearing progress indicator.

#### T · Task correctness and authorization

| ID | Procedure | Pass condition and evidence |
| --- | --- | --- |
| T1 | Submit one long job and queue a second. Cancel the queued job, then cancel the running job during generation. Repeat cancel and poll both IDs. Run a short follow-up. | Queued work never starts. Both reach `cancelled` with cleanup complete and no final result. Record cancel-to-ack, cancel-to-cleanup and time to actual engine idle. Confirm runtime activity stops and the follow-up runs promptly. A resident model may keep RAM allocated. |
| T2 | Give a queued job a one-second deadline behind a long job. Repeat during active generation, then force a one-token output limit on an answer requiring more. | Deadlines include queue time. Expired work reaches `timed_out`. A stream ending in `length` fails with `output_limit`. Never accept a partial answer as a result. Check slot release in each case. |
| T3 | Using two independently approved temporary Hosts, try reading and cancelling A's job as B. On a separate pair change Worker A → B between inventory and submit, then during polling, then return to A. Use synthetic data only. | Other credential receives no output and cannot cancel A. Stale submit fails before sending text. No stale UI updates or cross-target results. Record whether CLI/MCP send the old ID to B. Until controls carry a pin, verify the original pairing before every manual poll/cancel and stop on change. |
| T4 | Remove inference access during queued and active work. Check status and old task access. Regrant immediately and request old results. Finally revoke the temporary Host credential entirely. | Queued/active generation stops, old jobs stay inaccessible after regrant, new work requires fresh discovery. Status survives inference removal. Full revocation denies the next status request. Other Hosts and ordinary SSH still work. |
| T5 | Retry an identical accepted request with the same UUIDv4 and payload during retention. Change one field with the same UUID. Check a finished job again after more than 300 seconds plus a monitor tick. | One task and one generation for identical retries, `invalid_request` for altered payload, `task_not_found` after expiry. No exactly-once guarantee after expiry, restart or change of owner. |
| T6 | In an isolated harness, test blank input, 16 KiB UTF-8 and one byte over, multibyte characters split across reads, invalid UTF-8, invalid IDs, unknown fields, token limits 0/1/1024/1025, timeout 0/1/300/301, future cursor and missing model. Fill one active plus eight queued slots and separately reach 64 retained records. | Invalid requests fail without execution. Valid boundary values pass validation. Cursors count characters. More than 32 KiB generated text or an excessive stream cannot succeed. Capacity returns `queue_full`, then recovers after cleanup or record expiry. No overload drill on the physical laptop. |

Use [task-service tests](../tests/test_model_task_service.py), [Host tests](../tests/test_host_inference.py) and [protocol tests](../tests/test_worker_protocol.py) for deterministic faults. Also cover split/truncated frames, the 15-second absolute request read bound, oversized non-status frames, invalid model events and post-stop text. Mark simulated cases separately from physical results.

#### R · Interruptions and lifecycle

| ID | Trigger | Required result |
| --- | --- | --- |
| R1 | Lose the submit acknowledgement in a controlled test, reload the renderer, repeat the identical text within the recovery window. Separately lose the connection halfway through a known job. | Pending state retains an identifier and digest without storing the prompt. Recover the same retained task, use **Check again**, and reconstruct all text from sequence zero if needed. No duplicate generation, missing prefix or duplicated text. If identity or outcome is uncertain, stop and reconcile locally. |
| R2 | Close the Mac window, then Quit, then restart the Host. Separately stop the Host role. Recheck tools and try the previous task ID on the same pairing. | Window close can leave the backend alive. Quit/Stop removes live Host access even if saved flags persist. No claim of automatic Worker cancellation. After restart, recheck credentials and resume by ID only if retained. Treat a new window separately from a renderer reload. |
| R3 | With N2 and recovery prerequisites satisfied, Stop the Linux Worker from the app, check status and models, then Start. Repeat with a test job in flight. | The beacon expires and task service disappears. Approved aggregate status can still work over SSH. No inference while stopped. Start passes readiness again, old in-memory jobs are unavailable, no silent replay, new approved work succeeds. |
| R4 | With local console access, test runtime absent, empty inventory, cold startup, unavailable selected model and interruption during streaming. Restore the same model. | No false success or silent model substitution. Record the exact error and elapsed time. Distinguish the 3-second model inventory budget, 5-second task socket and 8-second discovery budget from the generation deadline. Reconnect, rediscover and run a fresh fixture. |
| R5 | Separately lock the Linux screen, log out, suspend/resume and reboot in an owner-approved window. Check N4, service readiness, local model availability and one short job after each transition. | Record service and user-owned runtime independently. A locked session may differ from logout. Expect no responses during suspend. After wake or boot verify the same pin, clean readiness, no orphan work and no unapproved runtime startup. |
| R6 | Compare working LAN with a supported VPN if available. Disconnect the **test client** briefly during a known job. Check changed IP, stale beacon and reconnect behavior without altering the router. | Bounded failure and usable UI. Manual routing and identity verification work independently of broadcast discovery. Resume the original job if still retained. A changed key always blocks use. |

### 5. Measure the Linux device and the user experience

#### B1 · Freeze one configuration

Use the [shared fixture](../docs/inference-fixture/README.md) from M2. Record exact model ID, revision or digest, quantization, context, runtime version, CPU threads, actual backend and offload, driver, RAM/VRAM, power mode, link type and background load. Run CPU and each genuinely eligible GPU configuration. Record unsupported backends and fallback reasons. Start with one owner-approved model that fits available resources. Keep download, server startup, model load and generation as separate events.

#### B2 · Compare like with like

- For each configuration, use **one cold and at least five warm trials per route**. Run direct Linux loopback and the paired Mac Host at minimum. Measure the desktop separately when reporting visible latency. Label CLI, desktop and agent timings independently. Record cold reset method and cache state. Never clear system-wide caches. Mark cold data missing if a true unload cannot be confirmed.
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

For a failure, attach the shortest reproduction, first failing layer, observed error, expected result, impact, safe workaround if verified, owner and retest result. Link only sanitized summaries from [progress](../progress.md).

#### C1 · Acceptance decision

- **Connectivity** requires a trusted, fresh N4 response. **Direct model** requires at least one correct M3 result on a named physical backend. Neither substitutes for the paired handoff.
- **Desktop AI** requires matching installed builds, service isolation, per-Host approval, J1, cancellation, revocation, reconnect and Stop/Start on the real pair. Verify the desktop journey without an installed external agent. J2 independently qualifies the CLI.
- **Agent handoff** also requires J3 in every client claimed to work. Record each client and version separately. Any cross-Host access, wrong-target submission, hidden fallback, false success or failure to revoke blocks acceptance.
- **Interactive performance** requires the B3 evidence. **Distribution** additionally requires trustworthy installers, upgrade and recovery checks, a clean independent walkthrough following the [public guide](../README.md), keyboard-only operation, understandable failures and agreement between live capabilities, README, skill and website. Keep the independent pilot in the [release plan](#release-and-pilot-evidence). One laptop does not establish broad hardware support.

#### C2 · Cleanup and recovery

1. Cancel only test jobs and verify cleanup, runtime idle and available capacity. If disconnected, recover the same retained ID on the verified Worker. Do not resubmit when the prior outcome is unknown.
2. Remove temporary grants and revoke only temporary credentials. Check the original pairing, independent status, normal SSH, original service enablement, owner runtime, network and power state. Keep any intentional owner changes documented.
3. If package files are missing or incompatible, keep console access and preserve diagnostics. Recover with the owner using the verified compatible installer and supported identity recovery path tested in P4. Confirm N2, N4 and authorization again. Leave the device unchanged if there is no proven recovery path.
4. Review local evidence for sensitive information. Retain only the approved private test artifacts and sanitized results. Record unresolved failures, skipped configurations and the exact next case to run. Do not promote this candidate as a tested live handoff until the relevant gates pass.
