# Install Compute Relay once on each computer

**Implementation plan · 17 December 2026 · Source work underway, installed testing pending**

**Success means** someone with a supported Mac and Linux laptop downloads only Compute Relay on each computer. The desktop app detects existing components, installs anything missing for the selected role, starts the services and verifies the connection. A user who chooses local AI can get a first answer without finding another installer, cloning a repository, opening a terminal, editing configuration or knowing which model fits.

The first target is an Apple silicon Mac Host and a Linux amd64 Worker on the same trusted LAN. Keep Linux Host support. Qualify exact Ubuntu, Mint and Debian releases individually. Use the [hardware test plan](linux-hardware-test-plan.md) to record results. The installed versions seen on 17 December do not contain the complete handoff. This document describes the next build.

## Review outcome

**The initial plan covered the normal journey but left important recovery and trust decisions to implementers.** This revision defines the [setup contract](#setup-contract), [implementation order](#implementation-order), [release decisions](#delivery-and-verification) and [case-by-case acceptance tests](linux-hardware-test-plan.md#installation-case-catalog). All are proposed work. This review used the source and existing installation records.

| Review finding | Decision for this release | Proof required |
| --- | --- | --- |
| Setup cannot repair its own missing launcher, Python or authorization mechanism before it starts. | Separate OS installation from role setup. Make the signed installer the recovery entry point when the app cannot open. | INSTALL-01, INSTALL-02, INSTALL-07 |
| A saved running flag can disagree with a service. In [role handling](../app/relay_app.py), a failed Stop can still persist a stopped state. | Treat requested state and observed state separately. Verify every transition, including failed, canceled and late actions. | INSTALL-03, INSTALL-05, INSTALL-08 |
| [Key transfer](../app/pairing_transfer.py) restricts the return connection to private IPv4. Entering an SSH address alone cannot finish first pairing. | Check both directions, retain the existing comparison protocol and distinguish first pairing from reconnect. | INSTALL-04, INSTALL-05 |
| [The adapter](../app/magnitude_backend.py) assumes one local port and filters inventory to 64 IDs. A responding process or an advertised model might be unsuitable. | Establish runtime ownership and isolation before prompt delivery. Verify a specific usable model and actual result. | INSTALL-04, INSTALL-06 |
| [The Linux updater](../app/release_update.py) skips a configured same-version install and uses an upgrade-only transaction. | Add distinct verified reinstall and recovery paths for damaged, missing and partially installed packages. | INSTALL-07 |
| The original walkthrough offered desktop-only use but lacked a separate test for it and for different owners. | Qualify desktop-only use independently. Test agent discovery, multiple users, independent credentials and role changes explicitly. | INSTALL-08, INSTALL-09 |

**Scope precedence.** Use this plan for installation and the [operating model](../docs/host-worker-operating-model.md) for current role and access semantics. Older desktop proposals for owner-password bootstrap, general remote commands, browser control, A2A and Mac Workers are not dependencies of this release. Keep those capabilities disabled. The Host and Worker may have different owners. Only the local owner can approve changes on their computer.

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

The [Harness² workflow](compact-model-handoff.md#google-harness2-workflow) describes the local adapter and evaluation commands. Keep credentials outside task snapshots and use a private temporary Codex home. Review generated changes before adoption and evaluate a separate case before claiming a broader improvement.

## What the user does

1. **Install and open Compute Relay.** The Mac suggests **Use as Host**. Linux offers **Use as Worker** or **Use as Host**. Reopening an existing installation preserves its role, pairings and explicit Stop choice.
2. **Set up the Worker.** Show the detected components, proposed changes, network exposure and download sizes. Offer **Set up Worker with local AI** and **Set up Worker only**. One selection starts dependency installation, verification and the Worker. The OS may request administrator authorization.
3. **Approve the model when needed.** Reuse an existing suitable model. Otherwise show one hardware-fit recommendation, size, location and terms with **Download and use**. Compute Relay handles runtime installation, acquisition progress, loading and a local test. Pairing can proceed while a model downloads.
4. **Connect the computers.** Reconnect a valid saved pairing automatically. For a new pairing, compare the five digits on both screens and approve the specific Host on Linux. Verify a fresh status response. Allow local inference separately for that Host.
5. **Try a task.** Offer a visible synthetic sample in Compute Relay. On the Host, offer to connect a detected agent such as Codex or Claude. Run the sample through the paired Worker and show the verified answer, model and elapsed time. The desktop sample works without an agent account.

Normal setup asks for decisions about trust, substantial downloads and system changes. No package names, service commands or separate runtime installation appear in the happy path. A user can decline AI and keep status and pairing. Setup never buys a subscription, signs into an agent, changes power settings or silently grants access.

## What changes from today's source

| Area | Source at `45b4e25` | Required change |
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
- [ ] **Protect prompts.** The [local API](https://github.com/magnitudedev/magnitude/blob/main/cli/src/agent-docs/topics/remote-access.md) uses loopback without caller authentication. Verify the intended serving identity and endpoint before use. Test unauthorized local clients against the [security requirements](../security-plan.md). If the shared loopback service cannot enforce the required boundary, isolate the managed runtime and its broker before qualifying that configuration. Do not enable remote access or pass management credentials to a Host.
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
- [ ] Use the existing 401 fixture from the [handoff plan](compact-model-handoff.md). Show the destination, model and exact text. Require fresh inventory and the pinned Worker. Bind status and cancel to the same Worker across target switches. Accept only a completed, successful result. Confirm the lead agent treats the response as untrusted advice.
- [ ] Keep one active target per Host profile. Never move an outstanding task, pending prompt or grant to a different Worker. Reconcile ambiguous submissions against the original Worker and credential within the retention window. On expiry or service restart, explain the uncertainty and require a deliberate new submission.
- [ ] Test each advertised client independently. Handle absent, managed, read-only, malformed, symlinked or concurrently edited settings and prior manual registrations. Show conflicts before writing. Preserve unrelated settings and restore only Relay's own entry when disconnected. A client failure must leave the desktop usable.

**Exit** — desktop and selected agent each complete one task on the intended Linux model. Removing inference permission disables submission while retaining authorized status. No unsupported shell, project, browser, file or Git tools appear.

### 7. Protect upgrades, repair and removal

**Owner — Release and recovery.** Extend [update handling](../app/release_update.py), the protected helper and lifecycle checks.

- [ ] Offer **Check setup** and **Repair missing components** from either role. Reuse the same detection and installation logic. A broken installed payload needs a recovery path through a fresh verified installer even if the existing app cannot open.
- [ ] Inspect package-manager state, on-disk files, active process, service start time and build identity before changing an installation. Reproduce the Mint failure where an active process survived removed files. Preserve the process until the replacement payload and recovery path are verified.
- [ ] Preserve trusted identities, grants, client settings, models and explicit Stop. Verify the replacement before switching active processes. Test interrupted upgrade, old windows, failed launch and restart. Prevent downgrade to a reader that rejects `inference_epoch`. Never restore a revoked grant to make an old version work.
- [ ] On removal, distinguish Relay-owned resources from pre-existing or shared packages, SSH settings, services, firewall rules and model data. Offer explicit cleanup choices and preserve shared components. Record only sanitized versions, stage results, timing and error codes in exported diagnostics.
- [ ] Distinguish **Update**, **Repair this version**, **Recover missing installation** and **Migrate legacy pairing**. Handle a missing package, residual configuration, unpacked or half-configured package, identical version with different contents, and a newer unsupported schema. Never silently downgrade or import a legacy owner-account connection as a restricted pairing.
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
| Release, before shipping migration | Prove the allowed upgrade and recovery paths for each supported predecessor, including legacy SSH credentials, registry versions and package removal outside the app. | Stop unsupported transitions before destructive actions. Preserve existing access restrictions and offer verified recovery from the installer. |

### Test ownership

Use the [installation case catalog](linux-hardware-test-plan.md#installation-case-catalog) for the individual actions and expected observations. The table maps each group to the implementation and hardware checks that supply its evidence.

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
- [ ] Record the exact build pair, OS versions, runtime, model, hardware and INSTALL-01 through INSTALL-09 evidence in the [hardware run record](linux-hardware-test-plan.md#run-record). Include [combined failures](linux-hardware-test-plan.md#combined-failures-and-retest-rules), unresolved variants and evidence for each approved exception. Keep functional readiness separate from performance claims.
- [ ] Update README, website, release notes, troubleshooting, agent skill and installer links together for the verified build. Keep developer build commands in contributor documentation. Publish the one-install claim only for configurations that passed.
