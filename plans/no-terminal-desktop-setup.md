# Plan: install, pair, and work without terminal commands

Status: implementation in progress; the no-terminal completion standard is not met yet. Role controls, safe configuration updates, local API authentication, Linux/macOS Worker service setup, bounded discovery, fingerprint-checked OpenSSH pairing, managed per-Worker keys, strict known-host pinning, a fail-closed Worker stop gate, tracked job-group cancellation, and MCP initialize/tool-list checks are implemented. Updated Stop and pairing paths need Linux package and live-session verification. Linux desktop authorization, real cross-OS pairing, managed tunnel readiness, signed release packaging, and clean-machine acceptance remain unverified or incomplete.

Date: 2026-12-03.

Source: the setup audit and the product decisions confirmed in this chat.

## Confirmed requirements

- First release: macOS and Debian/Ubuntu-based Linux, including Mint. Either machine can run the Host or Worker role. Android and Windows are outside this release.
- Users install the apps, finish graphical setup, pair their machines, and start work without cloning this repository, editing configuration, or running commands.
- Linux dependency installation uses normal graphical OS authorization. Package progress, failures, and retry actions appear in the app.
- Starting the Worker enables its background service. Closing its window does not make it unavailable. Stop remains stopped across reboot until the user starts it again.
- The app exposes Start and Stop for the selected Host or Worker role. A device runs one selected role at a time; switching roles is explicit.
- Connections use an existing LAN or VPN. Internet relay infrastructure, VPN installation, router configuration, and NAT traversal are outside this release.
- Preserve existing projects, recipes, limits, SSH access, and unrelated agent settings during migration, repair, upgrade, and removal.

## Completion standard

On a clean supported Mac and Linux machine, a person can complete this entire sequence using graphical actions:

1. Install and open the apps on a Mac and a Linux machine.
2. Choose Host or Worker on either machine and approve any required setup in the OS dialog.
3. Discover the peer on LAN, or enter its reachable address on an existing VPN.
4. Verify and approve pairing through the apps.
5. See a real successful SSH check and a ready agent integration.
6. Start a remote task using the selected agent.
7. Close both app windows, reopen them, and reconnect without setup commands.
8. Reboot either worker machine and reconnect after its network and workspace are available.
9. Start, stop, switch roles, repair, unpair, upgrade, and remove Relay through graphical controls.

“Ready” requires completed checks. Saving an address, seeing a beacon, or writing an MCP entry is not sufficient.

## Current gaps and module scope

| Area | Current behavior | Required reach |
| --- | --- | --- |
| Desktop launcher and packaging | Electron launches a bundled Python runtime, requests an ephemeral port, authenticates its local API through a main-process token, and preserves the backend after window close | macOS arm64 unsigned smoke test passed; Linux DEB built and extracted at code SHA `80ebca5` with runtime checks; macOS x64, signing/notarization, upgrades, and clean-install acceptance remain |
| Main app and setup routes | Role Start/Stop, discovery, manual legacy SSH access, and a Pair Worker flow exist. Pairing compares the scanned ED25519 host key with the fingerprint shown on the Worker, installs a restricted Relay key, checks Worker status, then commits config | Repair/unpair UX and real Mac/Linux pair acceptance remain incomplete; account password authentication depends on the Worker SSH policy |
| LAN discovery | Validates bounded records, trusts packet source IP, limits result count, and renders values through DOM text; discovery never changes trust | Pairing requires an explicit fingerprint comparison and a strict host-key match; no pairing secret is carried in discovery |
| Controller, CLI, and MCP transport | Managed connections use a per-Worker ED25519 identity, private known-hosts file, strict host checking, and the Worker app's pinned Python runtime path; legacy SSH remains available | Real cross-OS key-only transport, Mac Worker runtime relocation, tunnel parity, and cancellation/shutdown acceptance remain incomplete |
| One-shot command worker | Executes jobs over SSH with resource gates and cancellation; Relay records process identities and can cancel only recorded job groups | Linux cancellation test and identity checks are implemented; verify real SSH-child ownership, bounded shutdown, and reconnect on supported desktops |
| Background lifecycle and A2A | Linux systemd and macOS LaunchAgent run the Worker; Start waits for a verified service process; Stop writes a fail-closed gate, cancels recorded Relay jobs, stops the service, and removes only Relay-labeled keys | Unit and Linux-helper coverage exists; verify graphical authorization, actual service restart/reboot behavior, and unrelated SSH session preservation on clean machines |
| Browser and accessibility bridges | Depend on additional packages and an accessible X11 session | App-driven optional installation, capability checks, shared SSH trust, session-aware availability |
| Local model capability | Assumes Ollama and a model were installed and started elsewhere | Optional in-app runtime/model setup and service checks; downloads explicitly selected by user |
| Configuration and agent registration | Safe atomic JSON/TOML edits preserve unrelated fields; integration verifies local MCP initialize and tool-list responses before writing the agent entry; managed MCP calls follow saved Host Start/Stop state | Verify agent reload, a live paired-Worker operation, and stable runtime paths after app relocation |
| Legacy monitor UI | Separate unauthenticated configuration writer | Forward users into the canonical app; eliminate duplicate unsafe setup/configuration writes |
| Doctor, shell installer, examples, skills, README | Describe manual setup and system SSH assumptions | Reuse setup checks, support managed and legacy connections, document graphical release behavior accurately |
| Tests and CI | Pairing fingerprint checks, rollback, worker lifecycle gates, recorded-job cancellation, MCP readiness, and app API authorization have focused tests; local suite passes 90 tests with 7 platform/runtime skips; Linux suite passes 90 tests with one macOS-only skip at code SHA `80ebca5` | Exercise graphical polkit/systemd and real cross-OS pairing; complete signing/notarization and clean-machine acceptance |

Before each implementation change, search callers, tests, configuration writers, packaging resources, and CLI/MCP entry points. Existing uncommitted work is the starting point; do not overwrite or reset it.

## Architectural decisions

### Distribution and runtimes

- Keep Electron, the existing Python backend, and the existing SSH worker protocol. Do not replace the app framework or rewrite job execution.
- Ship separate macOS arm64 and x64 DMGs, plus a Linux amd64 DEB for the first supported installer. Additional architectures require their own acceptance run before being advertised.
- A portable AppImage is not the supported automatic setup path for this release. A DEB gives package dependency resolution, stable installation locations, and owned service/remove hooks.
- Include a versioned private Python runtime and standard library in the desktop artifacts. The app and MCP bridge use absolute installed paths, not shell PATH or a developer checkout.
- Keep Linux distribution Python for AT-SPI/GI bindings where required; those bindings must not be assumed compatible with the private interpreter.
- macOS uses its system OpenSSH client and key generator. Basic remote work must not require local Git, Homebrew, npm, pip, Xcode tools, or system Python. Legacy CLI features that inspect a local Git checkout can retain their separate prerequisite.
- Pin build/runtime dependencies and verify downloaded build assets. Check license redistribution and native-library compatibility. Select a maintained Electron release during execution rather than shipping the current version unchecked.
- Sign and notarize the macOS bundle, including embedded executables. Validate the Linux package and publish checksums with release artifacts.

### UI and background worker ownership

- Both OSes offer Host and Worker modes. A device runs one selected role at a time. Start/Stop controls that role and switching role requires a clear confirmation when it disconnects an active peer.
- A Linux Worker uses a root-owned systemd unit that runs Relay code, project commands, and model tasks as the selected non-root local user. A macOS Worker uses a LaunchAgent or narrowly scoped signed helper appropriate to Remote Login; reopening the UI attaches to the existing worker. Both roles are available on both operating systems.
- Starting a Worker enables boot/login startup after successful graphical setup. Stopping it persists the stopped choice. Closing the window leaves the selected Worker available.
- Install privileged helpers and units from the signed/root-owned app package. Never elevate a script supplied from a user-writable directory, renderer request, downloaded project, or arbitrary command string.
- The graphical authorization boundary allows only fixed setup/service/firewall and OS Remote Login operations for this Relay installation. Derive the target user from the authenticated OS identity and validate all inputs. Do not run Electron, the general Python backend, or project commands as root.
- Closing the UI leaves availability unchanged. “Stop worker” disables Relay availability until explicitly started again and persists across reboot. An accidental crash may restart with bounded backoff; an intentional stop must not auto-restart.
- Stopping first writes a fail-closed Worker gate, cancels process groups recorded by Relay, stops the Worker service, and removes only managed Relay SSH keys. Process-group cancellation verifies the recorded PID identity and does not target unrelated account sessions. Linux and macOS live-session acceptance remains required.
- Verify actual SSH/PAM child-process ownership in the Linux spike. A systemd unit's process-group cleanup alone is not proof that every SSH-created job remains in that unit. Track Relay-owned job identities and test real session cleanup.
- Core command availability can survive logout. Browser and desktop features require an active supported graphical session; locked/encrypted homes or unavailable workspaces produce a waiting state, not false readiness.

### SSH connection and pairing

- Use each OS's existing OpenSSH server and normal Remote Login/SSH service. Install the server package only if needed. Do not replace SSH configuration or host keys, stop the existing SSH service, or change unrelated authorized keys.
- Preserve the user's existing SSH keys and configuration. Add/remove only the exact approved Relay public-key lines in the selected account's `authorized_keys`; keep Relay host private keys in app-owned private storage. Include key restrictions for PTY, agent forwarding, and X11; permit only an explicit loopback forward if the user enables A2A.
- Enable Remote Login/SSH only when the user starts Worker and it is not already available. Show the OS authorization prompt and explain its machine-wide effect. On Stop, revoke only Relay key lines and stop Relay-owned jobs/beacon/A2A; leave the general SSH service and unrelated sessions running. Preserve an already-running SSH service on Stop.
- Use the actual SSH port found from the active OS service (normally 22) and display a port conflict with a repair choice. Do not change the user's SSH port automatically.
- Create a separate host key pair for each paired worker on the Host device, whether macOS or Linux. Private keys stay in private app storage on that host; only public keys reach the Worker. Host-side key storage must support unattended reconnect with a documented local-account security boundary.
- Keep worker host-key pins in a private Relay known-hosts store. All managed command, browser, diagnostic, cancellation, and tunnel paths enforce the same strict checking and identity options.
- A worker advertises only availability and connection hints. A discovery packet never authorizes a key or changes saved trust.
- Pair through the existing SSH service after the Host user explicitly compares the Worker fingerprint shown in its app. The Host scans the direct LAN/VPN address, computes the ED25519 fingerprint, and refuses authentication unless it matches. Discovery alone never authorizes a connection.
- Bootstrap with an already-authorized OpenSSH identity first; when needed, the Host UI accepts the Worker account password and passes it to OpenSSH through a one-shot private Unix socket used by SSH_ASKPASS. The password is not placed in an argument, environment variable, file, URL, log, crash report, or agent configuration.
- Generate a per-Worker ED25519 key on the Host, add only its `restrict`-labeled public-key line to the selected account's `authorized_keys`, pin the confirmed host key in a Relay-owned known-hosts file, then verify key-only SSH and Worker status before saving config.
- Failed pairing removes the provisional Relay key and preserves the prior target. The Worker Stop action removes only Relay-labeled key lines. Account password auth can be disabled by local SSH policy; such machines require a pre-authorized key or a future app-approved bootstrap method.
- Do not expose a separate pairing listener or create a custom cryptographic protocol. The current fingerprint comparison is a Host-side approval; explicit confirmation on the Worker itself remains a possible future improvement if product security review requires it.
- Persist a stable worker identity tied to its verified key. On address change, discovery can suggest a new address, but the host must verify the saved SSH identity before using it. A changed key requires explicit re-pairing.

### Network and firewall

- Retain UDP 45454 for LAN discovery. It is optional for connection: VPNs and networks that block broadcasts use an in-app address field.
- Bind management UI/API to loopback. Authenticate local calls with a private session credential, validate origin/host and request bodies, and reject cross-site mutation. Do not place an administrator API on the LAN.
- Pairing uses the existing SSH port, so it adds no listener or firewall rule. Check UFW and other firewall managers before claiming a Worker is reachable; do not disable a firewall or add broad rules automatically.
- Scope Relay firewall rules to the trusted connected interface/subnet or VPN network selected during setup. Never disable the firewall or create unrestricted public SSH access.
- Support UFW explicitly in the first release; inspect other active firewall management before making changes. Do not overwrite unmanaged rules. An unsupported policy must produce an actionable in-app blocked state, never a false success or an instruction to disable the firewall.
- A2A listens on worker loopback. If an external A2A client needs access, the host app manages an authenticated SSH local tunnel with a private control socket, readiness check, reconnect, and explicit close. Ordinary file/command work remains SSH stdio and needs no separate persistent tunnel.
- Internet relays and new VPN services are not required. Network isolation, sleep, or an unavailable existing VPN appears as a connection state the app can diagnose.

### State, configuration, and integrations

- Use the filesystem and existing configuration format; no new database or general service framework.
- Distinguish installation, availability, connection, and optional capability states. Core remote commands can be ready while an unselected browser/model capability is absent.
- Serialize setup/pairing operations and writes. A retry resumes or repeats completed steps safely; a second click must not start a second installer or create duplicate keys/services.
- Extend configuration with a schema version, selected role, managed/legacy transport marker, stable peer identity, pinned-key reference, selected port, installed runtime location, and capability results only where those values are consumed.
- Preserve unknown fields, recipes, limits, and valid existing agent entries. Refuse malformed/unreadable or symlinked managed configuration rather than overwriting it with defaults. Use private permissions, atomic replacement, and a recoverable backup for migration.
- Configure a stable installed MCP launch command that includes the required `mcp` subcommand. Every offered integration must pass an actual stdio initialization/tool-list check before the app says it is configured.
- Start with Codex as the acceptance client. Fix the missing subcommand and safe configuration handling for all other integration buttons already offered; retain them only if their actual client format is validated. Do not claim a successful integration based only on file creation.
- Browser MCP registration is conditional on browser readiness and must use the same trust settings. Account for clients needing a reload/restart through clear GUI instructions.
- Consolidate setup/configuration behavior behind the main app. Retain CLI commands as compatibility entry points for developers; users should not need them.

## Execution phases

Each phase ends with working, reviewable behavior and its stated checks. Commit the completed phase or split it into smaller working commits; do not combine unrelated fixes merely to reduce commit count.

### Phase 1: establish a safe baseline and recoverable configuration

**User story:** An existing installation can be inspected and repaired without losing settings.

**What to build:** Record the current behavior and preserve existing work, add the shared validation/atomic-write behavior actually needed by configuration callers, and stop silent resets. Repair the required MCP subcommand across the currently offered integrations. Route the legacy UI toward the canonical setup path rather than maintaining a second unsafe config editor.

**Acceptance criteria:**

- [ ] Existing valid recipes, limits, unrelated MCP entries, and unknown config fields survive updates.
- [ ] Malformed, inaccessible, conflicting, and symlinked configurations are reported without destructive writes.
- [ ] Existing integrations launch a real MCP handshake with the required command mode.
- [ ] Existing CLI command-worker, cancellation, and resource-limit behavior still works.

### Phase 2: self-contained application startup

**User story:** Installing and opening the app works without developer prerequisites.

**What to build:** Package the private runtime and existing resources for each target. Add single-instance behavior, bounded logs, backend authentication/readiness, startup timeouts, and a visible retry/error screen. A port already in use must never cause Electron to trust or display an unrelated local server.

**Acceptance criteria:**

- [ ] A clean Mac with no developer Python/Git/npm opens the host app from its installed location.
- [ ] The Linux package resolves Electron/native prerequisites through the graphical package installer.
- [ ] Missing/damaged runtime, backend exit, permission failure, port collision, spaces in installation paths, and repeated launches have clear outcomes.
- [ ] Moving from a build folder to the installed app does not break packaged resource or future MCP paths.

### Phase 3: graphical worker setup and owned background lifecycle

**User story:** The app prepares a Worker on macOS or Linux once and keeps it available after its window closes or its machine reboots.

**What to build:** Run service feasibility checks on both macOS and Linux, then install only missing base packages, manage the existing SSH service, the worker service, and scoped firewall rules with graphical authorization and in-app progress. Preserve existing OpenSSH configuration and host keys. Reuse the current doctor checks after adapting them to app-managed lifecycle. Add Start, Stop, status, logs, and Repair actions.

Base dependencies include OpenSSH server, Python, Bash, Git, certificate tooling, the platform service integration (systemd or launchd), and graphical authorization components needed on supported desktops. Let the DEB resolve known package dependencies; use the narrow authorized helper for remaining service/network configuration. macOS uses OS Remote Login controls and a LaunchAgent where appropriate. Do not invoke terminal `sudo` prompts.

**Acceptance criteria:**

- [ ] Clean Linux setup and retry complete without commands, including missing packages and authorization cancellation.
- [ ] Work executes as the selected normal user, not root.
- [ ] Closing/reopening the window and rebooting leave the enabled worker available once its prerequisites are available.
- [ ] Intentional Stop persists across reboot; Start restores availability.
- [ ] Relay key install/revocation and its shutdown work on each supported OS; existing SSH settings, keys, sessions, and unrelated jobs are unchanged.
- [ ] Package locks, no internet, full disk, occupied ports, failed authorization, and service failures leave truthful, recoverable states.

**Gate:** Do not proceed to a production pairing flow until real SSH session cleanup, account authentication, service ownership, and privileged-helper boundaries are demonstrated on both operating systems. Use real macOS and Linux hosts or VMs; mocked service commands are insufficient.

### Phase 4: trustworthy discovery and public-key pairing

**User story:** A user selects the correct machine and approves access without a password command or manual SSH editing.

**What to build:** Validate discovery records, bound their count/size/lifetime, use the packet source appropriately, and render them without interpolated executable handlers. Add manual VPN address entry. Pair with the existing SSH service using explicit Worker fingerprint comparison, a managed host key, safe authorized-key updates, strict known-host pinning, and rollback.

**Acceptance criteria:**

- [ ] A clean host and worker pair using only app controls and identity confirmation.
- [ ] Pairing works by LAN discovery and by reachable VPN address without a broadcast.
- [ ] A forged beacon, mismatched host fingerprint, malformed key, failed authentication, or rejected key-only verification cannot authorize a host.
- [ ] Pairing failure preserves the active connection and removes temporary access and temporary firewall rules.
- [ ] Private keys and secrets stay out of exported diagnostics and logs.

### Phase 5: real connection readiness, agent activation, and remote work

**User story:** “Connected” means the selected agent can execute a task on the verified worker.

**What to build:** Stage the candidate connection, verify key-only SSH and the worker's runtime/workspace/capabilities, commit the active connection, then register and initialize the selected agent integration. Expose separate statuses for paired, SSH reachable, resource busy, integration ready, and overall ready. Use app-owned known-hosts and identity settings everywhere.

**Acceptance criteria:**

- [ ] A real remote status, file operation, and bounded command succeed from the installed app.
- [ ] Codex discovers the registered tools and completes a remote worktree task after any required client reload.
- [ ] Registration paths remain valid after UI close and app upgrade.
- [ ] A missing resource reserve shows a busy/declined worker rather than incorrectly treating it as a pairing failure.
- [ ] Changing workers or failing an integration does not discard the previous working configuration or report full readiness prematurely.

### Phase 6: managed tunnels, reconnect, cancellation, and shutdown

**User story:** Connections recover from normal network changes, and stopping Relay actually ends its owned work.

**What to build:** Put A2A behind loopback and the managed SSH tunnel when used. Tie its server, queue, workers, sockets, and threads to explicit lifecycle events. Make reconnect use the saved identity and bounded backoff. Integrate existing job cancellation with worker stop, host unpairing, SSH disconnect, and app/process crashes.

**Acceptance criteria:**

- [ ] File/command SSH, browser SSH, diagnostics, cancellation, and tunnels reject changed host keys consistently.
- [ ] Wi-Fi changes, a renewed worker IP, VPN loss, sleep/wake, and worker restart recover without silently trusting another machine.
- [ ] Stop prevents new work and cleans up Relay-owned SSH sessions, tunnels, browser sessions, queued execution, and job process groups within a bounded time.
- [ ] A2A is not directly exposed as a plaintext authenticated LAN endpoint.
- [ ] Unrelated system SSH sessions/processes remain running; unexpected exits do not create duplicate services or queue runners.

### Phase 7: optional browser and desktop capabilities through setup

**User story:** Selecting browser/desktop control installs its dependencies and reports whether the current session supports it.

**What to build:** Add an in-app capability setup action for Firefox, its private bridge/runtime, and AT-SPI/GI dependencies. Preserve the private browser profile. Detect the active X11/session/DBus environment instead of assuming a display. Surface Wayland or a logged-out desktop as unavailable for these capabilities while core command work remains usable.

**Acceptance criteria:**

- [ ] Enabling the feature installs and verifies all its required packages without terminal instructions.
- [ ] The bridge works through the paired SSH identity and its MCP integration initializes.
- [ ] Missing graphical session, profile conflict, failed download, resource limits, and unsupported session type have accurate in-app states and retry guidance.
- [ ] Existing browser profiles and unrelated windows/processes are preserved.

### Phase 8: optional local model setup through the app

**User story:** Selecting the local model feature does not send the user to a terminal to install or start Ollama.

**What to build:** Offer a deliberate install/configure action, verified runtime download or trusted package installation, background availability checks, and an explicitly selected model download with size/resource information. Reuse an existing compatible local Ollama instance rather than replacing it. Keep inference endpoints local and show actual model readiness.

**Acceptance criteria:**

- [ ] From a clean supported worker, the user can enable the runtime, select/download a suitable model, and run one bounded worktree task through the app.
- [ ] Download failure, insufficient resources, cancellation, and an incompatible existing install preserve previous working data and offer retry.
- [ ] No model is downloaded silently, and optional model failure does not make SSH setup look broken.

### Phase 9: migration, revocation, repair, upgrade, and removal

**User story:** An installation remains manageable over time without commands or lost project data.

**What to build:** Migrate existing valid configurations explicitly, keep legacy system-SSH connections usable until the user chooses managed pairing, provide recovery for damaged managed runtime/configuration, and remove only Relay-owned keys, services, firewall entries, tunnels, and agent entries. Upgrades preserve stable keys, paths, settings, browser data, and workspaces. “Forget” on the host and “Revoke host” on the worker have distinct truthful effects.

**Acceptance criteria:**

- [ ] An existing CLI installation can move to the graphical path without losing recipes, limits, files, or unrelated integrations.
- [ ] Host-only Forget does not falsely claim the unreachable worker's authorization was removed; worker-side Revoke blocks the paired key and handles its owned sessions.
- [ ] Upgrade and failed-upgrade recovery preserve identity and working configuration, without duplicate listeners or registrations.
- [ ] Removal stops Relay and removes its owned system integration; project data remains unless the user explicitly selects deletion.
- [ ] The Linux worker's graphical removal and the Mac's in-app “Remove integration” action clean up their owned entries. Dragging the Mac app to Trash alone must not be presented as full remote revocation.

### Phase 10: supported-machine acceptance and release packaging

**User story:** Downloaded installers behave the same way as the implementation demonstrations.

**What to build:** Add the relevant focused tests to existing Python coverage, narrow desktop startup checks, real Linux SSH/systemd integration checks, and package smoke checks in CI. Validate the complete graphical journey on clean machines. Update quick start, troubleshooting, examples, and agent skill instructions to match the installed paths and capability boundaries.

**Acceptance criteria:**

- [ ] All eight original audit findings have direct regression coverage or a clean-machine acceptance record.
- [ ] The full completion sequence above passes on the supported release matrix, using built artifacts rather than a source checkout.
- [ ] macOS nested binaries are signed, notarization succeeds, and a downloaded installed app opens through normal OS security checks.
- [ ] Linux graphical install/remove, boot service startup, package dependency resolution, and desktop-session behavior pass on each advertised distribution/version.
- [ ] Documentation's default setup has no required terminal step, repository clone, PATH edit, package command, SSH command, or JSON/TOML edit.

## Validation matrix for execution

| Layer | Minimum meaningful checks |
| --- | --- |
| Configuration | Preserve valid/unknown fields; reject malformed roots/types; concurrent writer serialization; private permissions; symlink refusal; interrupted write/migration recovery |
| Privilege boundary | Reject arbitrary commands, usernames, paths, unit names, package names, and firewall inputs outside the helper's fixed contract; refuse user-writable elevated executables; authorization denial is recoverable |
| Pairing and discovery | Spoofed/replayed packets, script-bearing fields, discovery floods, malformed JSON/keys, TLS pin mismatch before secret transmission, changed SSH key, approval rejection, expiry/replay/rate limits, interrupted finalization |
| Desktop startup | Missing runtime, wrong architecture, child crash, unrelated process on expected port, second instance, paths with spaces, UI close/reopen, background service already running |
| Real SSH and services | Relay-owned keys, strict trust on every transport, real command + browser paths, restart/reboot, stop/revoke during a job, launchd/systemd ownership, unrelated session preservation |
| Optional capabilities | Dependency install failure, no X11 session, profile privacy, model download interruption, resource rejection, no false readiness |
| Agent registration | Each offered client parses its config and starts MCP; tool listing succeeds; reload instructions accurate; unrelated entries preserved; stable paths after upgrade |
| Installed artifacts | No developer tools/source checkout, graphical authorization/install/remove, signed Mac download, Debian/Ubuntu/Mint package differences, recovery after network loss and interrupted setup |

Start the release matrix with macOS arm64/x64 and Linux amd64. Verify at least one supported Ubuntu, Debian, and Mint installation; name exact supported OS versions in release metadata only after their installer/service checks pass. Verify both roles on each OS. Include an X11 session for browser/desktop acceptance and a Wayland session to verify the stated limitation.

## Phase dependencies and execution order

1. Phases 1 and 2 establish safe state and an installable app.
2. Phase 3 establishes service ownership and is the architectural feasibility gate.
3. Phases 4 and 5 deliver the complete first paired remote task.
4. Phase 6 completes reliable transport and lifecycle behavior.
5. Phases 7 and 8 make every selected optional capability installable from the app.
6. Phase 9 completes ownership over the installation's lifetime.
7. Phase 10 is the release gate; run focused checks during each phase, not only at the end.

Do not publish a no-terminal release after only the first successful connection. Background behavior, revocation, repair, upgrade, removal, and clean-machine checks are part of this request.

## Inputs needed during execution

- Access to clean Linux machines/VMs and a real supported desktop session for systemd, graphical authorization, firewall, reboot, and X11 acceptance. Mocked commands on the development Mac are insufficient evidence.
- Apple Developer signing/notarization credentials in release secrets. Prepare and validate unsigned development artifacts first; production distribution stays gated until the real signing checks pass.
- Final pinned runtime versions, verified artifact sources/checksums, redistribution notices, and exact supported OS matrix, recorded when packaging is implemented.

These are execution/release prerequisites, not additional product decisions needed to finish this plan.

## Documentation consulted

Current documentation was fetched through Context7 for the planning decisions below. Recheck version-specific options against the versions pinned during execution.

- [Electron application lifecycle](https://github.com/electron/electron/blob/main/docs/api/app.md): single-instance ownership and application events.
- [Electron context isolation](https://github.com/electron/electron/blob/main/docs/tutorial/context-isolation.md) and [security guidance](https://github.com/electron/electron/blob/main/docs/tutorial/security.md): narrow IPC and renderer restrictions.
- [Electron Builder Linux packaging](https://github.com/electron-userland/electron-builder/blob/master/website/docs/linux.md) and [Linux packaging options](https://github.com/electron-userland/electron-builder/blob/master/packages/app-builder-lib/src/options/linuxOptions.ts): DEB dependencies and owned lifecycle hooks.
- [Electron Builder macOS packaging](https://github.com/electron-userland/electron-builder/blob/master/website/docs/mac.md): signing additional embedded executables.
- [OpenSSH server configuration](https://github.com/openssh/openssh-portable/blob/master/sshd_config.5): separate key stores, allowed accounts, and PAM privilege constraints.
- [systemd execution](https://github.com/systemd/systemd/blob/main/man/systemd.exec.xml) and [shutdown behavior](https://github.com/systemd/systemd/blob/main/man/systemd.kill.xml): non-root execution and service-owned process cleanup.

## Resume instructions

Continue implementation from the current working tree; do not reset pre-existing changes. Reuse the existing implementation where it satisfies these decisions. Keep the plan's checkboxes and changed architectural decisions current as phases finish. The user selected system OpenSSH safely (preserve configuration, host keys, unrelated keys and sessions) and confirmed either OS can run either role.

User-selected direction: macOS and Linux both support Host and Worker; Worker runs as an automatic background service; Linux privileged operations use graphical OS authorization; LAN or an existing VPN is the network boundary; system OpenSSH is used without replacing settings or keys. This implementation pass has changed app code and tests; it has not installed packages, changed machine SSH/firewall/service settings, signed or notarized installers, or published artifacts.
