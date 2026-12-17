# Compute Relay host and worker operating model

**Purpose:** keep product behavior and project-workflow decisions consistent across the app, host MCP server, worker, and Compute Handoff skill.

## Installed status baseline and source inference preview

Installed package evidence below applies to the `0.2.10`–`0.2.13` status-only baseline. The current source workspace adds a credential-scoped text-only path through a Worker-local Magnitude service, with Host MCP/CLI discovery, submit, status and cancel operations plus desktop controls. It has automated source coverage, but no updated package or live two-machine model run has passed acceptance. Do not treat source support as installed availability.

The Host app checks `managed_pairing` before starting the status CLI. An unpaired app returns an explicit unpaired state and does not parse stale owner-account SSH targets or start SSH. A regression test covers that no-transport path.

The signed Mac `0.2.13` test app and installed Linux `0.2.13` desktop completed direct pairing. The Mac app and MCP both received live `worker.status`. The Mac copy in `/Applications` remains `0.2.12`. The Worker service passed sandbox readiness after the earlier `0.2.12` upgrade and continued running through the `0.2.13` desktop upgrade.

The desktop **Pair Worker** flow in source prepares a Relay-only Ed25519 identity and pins the Worker SSH fingerprint. The Host announces a two-minute request through LAN service discovery. When the Worker opens it, both apps derive the same one-time five-digit comparison code from the pinned Host and Worker fingerprints and fresh nonces. The Worker app keeps the announced Host key server-side, displays only the code, and approves only that request after explicit local confirmation. The Host must also verify the returned status before saving active pairing. This staged flow supports macOS or Linux Hosts with Linux Workers only. Mac and Termux Worker roles are unavailable until their credential and sandbox brokers exist. Installed status-only packages do not expose tasks; the current source adds bounded text inference only. Project execution, browser/desktop access, Git branch fetch, process/GPU reads, and A2A task routes remain unavailable. Host preparation changes no machine state. Worker-local credential approval invokes the fixed root helper to enforce the account's sshd policy, then create or validate the dedicated service account and credential registry. The source helper checks the managed systemd command and empty `SSHD_OPTS`, verifies a running listener's executable, arguments, and cgroup, and reloads active managed sshd on every policy ensure to recover from interrupted updates. Atomic config replacement preserves ACLs and extended attributes and clears an inherited access ACL when the original has none. The installed `0.2.10` verification package passed its sandbox startup probe, Stop, and Start with an ordinary SSH session connected. A temporary Mac Host key then received aggregate status over LAN, and revocation blocked its next connection. The test key was removed, leaving no Host pairing saved. The fixed service is enabled and active, and the idle legacy per-user unit is disabled. The Worker uses the separate `compute-relay` account.

## User-approved product decisions

- Host mode supports macOS and Linux. The current staged Worker mode supports Linux only; Mac and Termux Worker roles remain unavailable.
- The app owns normal setup: package prerequisites, SSH integration, pairing, and role Start/Stop. Users should not need terminal commands for normal setup.
- Linux system changes use the desktop's graphical authorization prompt. Worker runs as a background service after setup.
- Use system OpenSSH. Preserve existing SSH settings and keys; manage only Relay-owned keys. LAN or existing VPN is in scope.
- Guide the first run, then show a compact dashboard. Support keyboard and screen-reader access, WCAG AA contrast, and reduced motion.
- A terminal install command is only a user-selected recovery path for a blocked installer. It does not change the no-terminal product requirement.

## Role and request flow

The former local-model coding path prepared a Worker-local branch in a dedicated worktree and fetched it over SSH; branch fetch and project-task execution remain disabled. The current source model path accepts only bounded text and returns a text answer for the Host lead agent to review.

For installed status-only packages, use only validated aggregate `worker.status`. In the source preview, model readiness is a separate check: inventory, permission, task service and live generation are distinct states. A successful status response still does not establish task readiness. A2A task/card requests and Host worktree creation remain unavailable.

| Role | What the app reports | What it does |
|---|---|---|
| Host | Running/Scanning, or Stopped | Discovers Linux Workers on the LAN, supports a manually entered LAN/VPN address, pins a reviewed host fingerprint, and sends only bounded `worker.status` over the fixed Relay identity. |
| Linux Worker | Available only after the managed service is ready; otherwise Stopped | Installed baseline serves status. The current source service additionally exposes the private credential-scoped text task broker when inference is explicitly granted and Magnitude is ready. |

Role selection is configuration; availability is observed runtime state. A verified pairing means the Relay identity authenticated over the fixed forced-command transport and a validated aggregate status response arrived. Status fields are limited to platform, CPU count/load, memory totals/available memory, swap free, root filesystem free space, and sample time; battery, process command lines, owner paths, and task results are excluded. SSH transport or protocol errors mean the Host could not verify the Worker. A failed A2A request must not be reported as an empty task list.

Start/Stop belong in the app. Linux Start ensures the dedicated `compute-relay` identity before enabling `compute-relay-worker.service`. The unit stays in `activating` while the service runs a fixed sandbox probe, verifies SSH, and starts its LAN beacon. It then reports `READY=1`. The probe exercises the actual task cgroup, storage mount, private namespaces, synthetic identity, and syscall filter before deleting its workspace. The service allows netlink for Bubblewrap to configure its private network namespace. The sandbox payload filter denies access to netlink. The service uses separate state and runtime directories, a private temporary directory and task tmpfs, and a read-only view of the remaining filesystem with owner homes hidden.

Linux Stop disables and stops only the fixed Relay service. macOS keeps its existing home-based activity markers. Approved Hosts can still read `worker.status` until their credentials are revoked in the Worker screen. Revocation uses the root-managed registry in `/var/lib/compute-relay`. Existing cleanup can remove Relay-marked legacy key lines from the owner account.

The Host MCP bridge is available only while the Compute Relay app is running in Host mode. Stopping the Host app prevents MCP status requests; stopping the Worker service does not revoke approved credentials, so an already-running Host can still read aggregate status until explicit credential revocation.

### Screen lock, logout, and suspend

- Linux installs `compute-relay-worker.service` as a systemd service running with `User=compute-relay` and enabled for `multi-user.target`. Once active, screen lock or desktop logout does not stop the Worker while the laptop remains awake. Check systemd service state and `remote_status` instead of treating GUI visibility as Worker health.
- First install and Worker Start/Stop use interactive `pkexec` authorization, so those setup actions need an unlocked desktop. An already-running Worker does not.
- Suspend is different from screen lock: CPU and network pause, so in-flight work pauses too. Do not disable suspend or add a sleep inhibitor unless the user explicitly asks to keep the laptop awake; that changes power use.

## Pairing, security, and tunnels

- Discovering a Worker never grants trust. The short code is a comparison for the specific pinned Host and Worker identities; it does not approve pairing by itself. Worker approval remains explicit, and the Host must complete status verification.
- Worker discovery advertises a credential-enrollment protocol version. Older Linux Workers remain selectable. Both computers need an updated desktop app for the five-digit flow. The LAN announcement is untrusted and contains public material. The Worker validates the request against its local SSH fingerprint and stores the reviewed public key in the backend until approval; the renderer approves by the verified request commitment and cannot substitute a key.
- Pairing progress and errors use dedicated live-status regions rather than the polled role-status message, so background refresh cannot erase the user's current step.
- The Linux Worker-local credential screen provisions dedicated Relay credentials through the authenticated local app API and the fixed `pkexec` helper. The observed approval used two PolicyKit prompts, first to verify the dedicated Worker identity and then to add the Host credential. Existing credentials begin with `worker.status`; the current source adds a separate owner-controlled inference grant and required task-operation grants. The Host transport uses the dedicated Relay identity.
- Use existing system OpenSSH. Preserve the machine's existing keys and SSH configuration; write/remove only Relay's managed key material.
- All `remote_a2a_*` task operations remain unavailable. The Worker service starts no A2A HTTP listener; port 8767 has no Relay endpoint.
- Current source starts a private task socket from the Linux Worker service, attaches a Magnitude client restricted to Worker loopback, and exposes Host MCP model/task operations when capability and grant checks pass. No real Magnitude model run or installed package has been verified. Do not describe inference as released or hardware-verified until acceptance passes.
- No A2A tunnel is required for current MCP work. If an external HTTP client becomes a first-release requirement, add an app-managed localhost tunnel with a restricted key and lifecycle/status checks. Do not expose the token-authenticated endpoint directly to the LAN.

### Direct Ethernet between the Mac and Linux

See the [direct cable setup and pairing constraints](research/mac-linux-resource-sharing.md#direct-cable-setup-for-a-later-comparison) after testing the current builds.

## Source, build, and machine sync

Compute Relay currently does not set up projects, run tasks, or synchronize Git branches on the Worker. Use local tooling for source changes and explicit, separately authorized repository workflows until the scoped Worker brokers are integrated. Status-only pairing grants no project or task capability.

In this work, a stale `codex/worker-connection` branch was not merged wholesale because it removed the current desktop IPC/sandbox controls and Linux helper, and reintroduced terminal-only setup. Review branch diffs against current security and product requirements before merging, even when branch names sound relevant.

## Install, repair, and app identity

- Package metadata/dependency validation, successful OS installation, and successful app launch are three separate checks.
- Verify the installed package version and actual launched path before diagnosing missing controls. A built DEB does not prove it was installed, and an old AppImage can remain the active launcher.
- After a Linux package upgrade, fully close old Electron windows before testing Worker controls. An old app process keeps its previously loaded Python backend after files on disk change. On 2026-12-04, two pre-upgrade app/backend pairs remained open. One could not display PolicyKit authentication without a controlling terminal. The other started the fixed service, then its stale readiness check reported failure and stopped it. After the user reopened the installed app, its fresh backend started Worker successfully. The UI reported Worker running and the service remained active for 25 seconds.
- Keep the previous app until the replacement launches and shows its version. Preserve pairing config, SSH keys, and workspaces during upgrade or cleanup.
- For graphical setup, surface authorization cancellation/failure and package progress in the app. Do not claim service setup or repair completed without checking service state.
- Desktop 0.2.13 introduces in-app updates for Apple silicon Hosts and Debian-family amd64 Hosts and Workers. Stable GitHub releases need the matching platform assets and their GitHub SHA-256 digests. Keep the macOS signing identity compatible across versions. The app checks automatically and starts installation after the user selects Update. On Linux, the protected helper resolves the approved version again and verifies the DEB in root-private storage. Debian's root-run `afterInstall` hook reapplies trusted file modes, then refreshes only an active, marked Relay Worker after its task broker confirms the queue is idle. A busy or older task broker that cannot confirm idleness leaves the service running and exposes a pending-refresh notice; the owner can finish work, then Stop and Start Worker. Fresh installs and explicitly stopped services remain stopped. The app relaunches after the package transaction. A currently open app compares its startup build identity with the installed manifest and offers a controlled relaunch after an external update. Pairing data and credentials live outside the app package.
- The visible version in the app is for identifying the running build; it does not prove the app's source commit unless the build also records that commit.
- A generic local `fetch failed` from Worker Start is not evidence of an SSH/network failure. Reproduce the local lifecycle call and inspect its exception before classifying the problem.

## Observed evidence from this work

The records below describe earlier builds and test runs. They are historical evidence and do not mean the current status-only cutover still exposes those routes.

- On 2026-12-18, the desktop reported `0.2.16` while the installed package was `0.2.17`; the older UI also reported that `pkexec` was not setuid root. Reinstalling `0.2.17` repaired the package, but the active Worker service retained its earlier process. The host's `/usr/bin/pkexec` was root-owned mode `4755`. This separated the stale-window issue from the service-refresh gap and led to the `0.2.18` candidate's package hook, idle gate, pending-refresh state and build-mismatch relaunch prompt. Candidate build and installation evidence is recorded in `progress.md`; it is not a public release.
- The merged `0.2.18` candidate built with manifest commit `01f8543a1b19678387a8c8b83897a00994fe2855` and its Debian hook was inspected. The attempted system install was canceled before PolicyKit authorization completed; the installed package is still `0.2.17`, so no physical upgrade behavior is claimed. See the current run record in `progress.md`.

- Mac and Linux source checkouts were clean on `main` at `883a9a54b38213cdb9261de314e9b113e2f13c4a` when this review began. The Linux checkout has no additional source commits.
- Linux DEB `compute-relay-desktop_0.2.0_amd64.deb` was built from that source commit. Its SHA-256 is `c4985999c9bc49b6d4554c7355fc1e3194dd97df41247613f9ee7076c03e9c6f`; APT metadata checks passed.
- The updated app/MCP/skill source was fast-forwarded on both machines to `52d7ec31f53d6d4ca69fb4faf3766f9b9acd3d86`. Linux suite: 95 tests ran, 94 passed and 1 macOS-only test skipped. The `0.2.1` DEB passed CPython relocation, package metadata, and APT simulation; SHA-256 is `7ee9b39342b7cf6f11ee101596364a5200abf568886d26737229ce0e7fbbff33`. APT simulation predicts one new package, zero removals.
- Mac arm64 `0.2.1` DMG and ZIP were built from the same app-source commit; `hdiutil verify` passed. DMG SHA-256 is `1133b3f53feee99c695a290c557028983e2d8ddbc40a384f1d6b84ac2f18219a`. The DMG is unsigned.
- Mint's Package Installer remained unresponsive. A later user-approved APT install completed; `dpkg-query` reports `install ok installed 0.2.0`. The visible terminal output has not been inspected, and the old AppImage remains.
- The Linux Worker ran the Linux build and test suite; native Codex subagents handled the broader read-only product/workflow synthesis and code audit. No A2A model task was executed: the task list was empty, and the card request failed.
- A visible GNOME Terminal install for `0.2.0` was started at the user's request; after the user approved sudo, `dpkg-query` reported it installed. The old `0.1.0` AppImage remains and should be removed only after the newer package launches correctly.
- A2A task history returned “No tasks.” The A2A card request returned “Remote operation failed”; this does not prove there was no task history. Resource status and the clean Linux checkout were independently readable over SSH.
- The previous Linux launcher still pointed at the `0.1.0` AppImage. This supports verifying installed version and launcher path before judging the new UI.
- On macOS, the installed `0.2.1` app visibly reported its version; Host Stop and Start both changed the UI state as expected. Worker Start showed `TypeError: fetch failed`. A direct source reproduction raised `NameError: worker_ssh_port is not defined` in `_write_launch_agent`; source now imports the helper and a regression test verifies the configured SSH port reaches the readiness check. The fixed packaged Worker path still needs a new-build GUI check.
- Linux `remote_status` and read-only remote commands worked while the desktop was locked. After the user approved sudo, `dpkg-query` reported `install ok installed 0.2.0`; the old `0.1.0` AppImage remains.
- The installed Linux `0.2.0` app was launched on the physical desktop. Start Worker is visible and SSH is reachable on port 22, but readiness says the protected helper is missing. The helper exists at `/opt/Compute Relay/resources/relay/linux_worker_helper.py` as root:root mode `0664`; its app root, `resources`, and `relay` parents are root:root mode `0775`. `_trusted_linux_helper` correctly rejects these group-writable paths. A `0.2.2` `afterPack` hook now forces helper mode `0644` and its parent chain inside the app bundle to `0755`, with an assertion; packaged DEB modes and actual Worker Start are still pending verification.
- Linux `0.2.2` DEB built on the Worker from `1f93e87762cebb5de183a444a44480de13c22dc7`, SHA-256 `c7e3221a8d89e94ed0ef7adf9553ca577c68c3577241145441526070173198e0`. Extracted package modes and helper ownership passed: app root, `resources`, and `relay` are `0755`; `linux_worker_helper.py` is `0644`. The visible install is in progress; the installed package remains `0.2.0` until the terminal completes.
- The visible Linux `0.2.2` install completed, but upgrading preserved the older root-owned `0775` directory modes under `/opt/Compute Relay`; the helper is `0644`. The installed app then reported its protected helper as missing because `_trusted_linux_helper` correctly rejects group-writable parents. `afterPack` controls archive contents, not an existing installation's directory modes. The next DEB adds a root-run `afterInstall` repair for those specific app directories and helper, with symlink/type checks; package reinstall and Worker Start must verify it.
- macOS arm64 `0.2.2` DMG and ZIP built successfully. `hdiutil verify` passed; DMG SHA-256 `89bb47100c48ba21d5ea828f450d48908fe81f96790d4b6d3effa0bcf13df67b`. The app was replaced through Finder, reports `0.2.2`, and passes `codesign --verify --deep --strict`; notarization was skipped because notarize options were unavailable. Host Stop/Start worked. Worker Start opened Sharing settings with Remote Login off; the security toggle was left unchanged.
- The packaged Mac Worker error said “choose Retry” while the visible role button remained “Start Worker.” The copy now names “Start Worker again”; a focused regression test covers the recovery text and settings launch. Desktop version advanced to `0.2.3`; four lifecycle tests pass. Mac build is in progress; Linux must sync and rebuild before the next install.
- `remote_exec` shells have no `DISPLAY` by default even when an active X11 desktop exists. Set the active user's `DISPLAY` and `XAUTHORITY` when launching a visible terminal. Launch it detached so a waiting terminal does not reserve the serialized Linux worker job; verify the window with `remote_desktop` before requesting sudo.
- A `Host is stopped` error from Linux project tools is a Mac Host transport state, separate from the Linux desktop app's Worker-service status. Starting Mac Host restored Linux `remote_status`/`remote_exec`; leave the Mac Host active before project builds.
- Commit `c766454f540d3a1b79ef25114f14a9a2bca066f8` passed 98 Linux tests (97 passed, 1 macOS-only skip) and built `0.2.3` DEB SHA-256 `3047d84b7cd667daeb4c8224435fc61cf990c5cb6287586aae9003cceb6e4e70`. The DEB contains the new `afterInstall` script, but its archive directories remain `0775`; installed permissions and Worker Start still need proof after the user-visible upgrade.
- Mac `0.2.3` DMG and ZIP built from the same commit. DMG SHA-256 `4757a05a6429273946561b1aa0ca57464d773d835c9aa23bcf44ecf1fd87777f`; `hdiutil verify` and deep strict code-sign checks passed. Finder installed it and the app showed `v0.2.3`; Host Start and the corrected Remote Login recovery copy passed. Notarization was skipped.
- After the installed Mac `0.2.3` app launched, Python wrote `__pycache__` files under signed `Contents/Resources/relay`; `codesign --verify --deep --strict` then failed. `0.2.4` sets `PYTHONDONTWRITEBYTECODE=1` in the Electron backend environment and both OS Worker services. The `0.2.4` build also showed that Python caches can already enter `extraResources` from the build tree, so `0.2.5` explicitly filters `__pycache__`, `.pyc`, and `.pyo` from all Python resource directories. Check package contents and deep-strict signing after launching the installed app.
- Linux `0.2.4` was built from `dc3ea3fcbfce`; 99 standard-library `unittest` tests passed with one macOS-only skip. Its DEB hash is `cf78b0f755448ffa9e95d61defae03a7dd79c32148c4300b3bd4aa82931b8dfb`. The installed machine remains on `0.2.2`; verify the visible `0.2.5` install repairs protected-helper modes and `_trusted_linux_helper()` before expecting Worker Start to succeed.
- Clean persistence after restart and Linux Stop behavior remain unverified; Linux Start and current service health are now verified.
- Mint's installer failure may belong to the desktop package-manager/authorization flow rather than the DEB. APT validation alone cannot establish which; the visible terminal install will provide the next evidence.
- A visible terminal does not make installation unattended-safe if the desktop locks before the user enters authorization. Keep the prompt user-controlled, but pause/notify on lock and retry only after the desktop is available.
- For the Mac `0.2.5` install, Finder replaced `/Applications/Compute Relay.app` from the mounted DMG. The installed bundle and running process path were verified separately; UI showed `v0.2.5`, deep-strict signature verification passed after launch, and no Python bytecode appeared. Host Start changed to Stop Host. The older mounted Compute Relay DMGs were ejected before launch to prevent LaunchServices selecting a stale copy.
- A real Host → Worker coding handoff first exposed `git worktree add --branch`, which Git rejects; changing the Worker to `-b` fixed branch creation. The next real run created and committed the Worker branch but the host worktree add failed because `--track` cannot track the ephemeral SSH-fetched ref without a configured remote. Removing `--track` fixed local worktree creation. Regression test `test_local_agent_fetch_creates_host_worktree_from_worker_branch` and full suites pass on macOS and Linux (104 tests each; 7 macOS skips, 1 Linux macOS-only skip). The successful handoff used disposable base `5585c6af2aa09d0f6e66ea7cea1eb7a7f3ab171d` and matching worker/host result commit `ac127b70d30619b70e417d72f27cf7217f3f19b6`; the source checkout on each side stayed clean.
- Mac `0.2.9` is installed and launched from `/Applications/Compute Relay.app`, visibly reports `v0.2.9`, and passes deep-strict signature verification. Notarization was skipped. Linux `0.2.9` DEB built on the Worker and archive metadata/modes were checked; hash is `233bddfc78e8f4ceba8c6420227a4c5132cc072ea54ab44c38238b8dc7112e82`. Linux reports `0.2.9` installed, the installed helper trust check passes, and the desktop shows Worker Available after service restart. The Worker systemd unit runs from the installed 0.2.9 runtime and SSH-backed `remote_status` succeeds. Its loopback `/.well-known/agent-card.json` endpoint returns its models and A2A skills; a direct `qwen2.5-coder:1.5b` inference returned the requested output on the Worker GPU. The `remote_a2a_card` MCP wrapper returned a generic transport error while these direct checks succeeded; investigate the wrapper separately.
- Linux `0.2.5` install completed from the DEB built at synced source commit `f3368547b4f14df71da95e784515262d972a3002` (SHA-256 `998f669ed7933eb99f15fbb24e1c29a2db51c5e84dba949d90175426994f3104`). `dpkg-query` reports `0.2.5`; app directories are `0755 root:root`, the helper is `0644 root:root`, the installed runtime trust check passes, and OpenSSH is active on port 22. A “rejected” follow-up result came from running the check in the user-owned checkout; running that same check against the installed runtime reports trusted.
- The desktop window initially remained on a process started before the package upgrade. A fresh Cinnamon-launched app visibly reported `v0.2.5`. The user authorized Start Worker in the graphical PolicyKit dialog; the app now shows Available and Stop Worker, and the enabled systemd Worker service runs from the installed runtime. This validates that authorization must originate in the logged-in desktop session; a detached launch without a controlling desktop session previously failed to open the prompt.
- The installed Mac `0.2.5` Host discovered this Linux Worker on the LAN. The fingerprint shown in both apps matched. **Use existing SSH access** completed the app's status check and saved the target using the Mac's existing OpenSSH trust; it did not add an SSH key. The Mac app's Codex integration then installed `compute-handoff` at `/Users/meharaj/.codex/skills/compute-handoff/SKILL.md` and registered the `compute_relay` server in `/Users/meharaj/.codex/config.toml`; the app verified the MCP server and listed 14 tools. Codex must restart to load this updated configuration; a task handoff through the installed Host remains unverified.
- Linux screen lock recurred during GUI QA. The system Worker unit is independent of desktop lock/logout while the laptop stays awake; suspend still pauses CPU and network work. Cinnamon exposes a global session idle delay, not an AC-only idle-lock option: it was 900 seconds and is now 0 at the user's request. Manual lock and lock-on-suspend remain enabled; automatic idle locking is also disabled on battery, while battery display blanking and suspend settings are unchanged.

## Host lifecycle fixes verified in source

- Pairing verification now commits only verified pairing fields under the configuration lock. A local app API regression test completed Host Stop while the mocked Worker status request was in flight, then confirmed that pairing succeeded and preserved the saved stopped preference.
- Host Stop waits for the scanner to exit and close its UDP socket. Stop can wait for the existing one-second receive timeout. The immediate-restart regression test received a fresh beacon, and a local app API smoke check confirmed that Start → Stop → Start resumed discovery.

## Follow-up findings not fixed here

- Native subagent visibility is client-harness behavior. The MCP server can guide a native subagent to act as a thin dispatcher, but it cannot create or display native subagents on behalf of Codex, Claude, VS Code Copilot, OpenCode, or Antigravity. Verify each client's configured native-agent workflow.
- The non-workspace research path uses public search result snippets and URLs only; it does not fetch full source pages. Validate its usefulness for market research and add source-page retrieval only if snippets are insufficient.
- Host local-worktree creation requires the client to supply its local checkout path. Verify clean and dirty local checkout behavior and SSH fetch authentication against a live Worker; partial-fetch retry and Git ref preservation have local regression coverage.

- Linux in-app package setup buffers helper output until completion, so the UI does not yet show apt progress or granular authorization/package stages.
- Verify the in-app upgrade across two published versions on the installed Host and Worker. Before enabling task execution, account for active jobs before restarting a Worker for an update.
- App-visible release version identifies the package but not its source commit. Add a build revision stamp if users need the UI to prove that Mac, Linux, and an installer contain identical source.
- The remote MCP file tools handle text only; a Linux-built binary cannot currently be downloaded to the Mac through this bridge. Build/install Linux artifacts on the Worker unless cross-machine delivery becomes a requirement.

## Acceptance checklist

- [ ] Fresh install and upgrade on macOS and Linux; installed version and launched path are visible.
- [ ] Start/Stop Host and Worker on each OS; macOS Host Start visibly succeeded on `0.2.5` (older `0.2.1` Start/Stop also passed), while current-build Host Stop, macOS Worker Start, and Linux Worker Stop remain unverified. Linux Worker Start and active service are verified on `0.2.5`. Check service health after app close, desktop lock/logout while awake, reopen, and reboot; test suspend only under an explicit keep-awake policy.
- [ ] Existing SSH access over LAN is verified with matching displayed fingerprint and no key changes. Managed-key pairing, VPN, retry, rollback, and preservation of unrelated SSH keys/settings remain to be tested.
- [ ] Confirm Worker service restart after an app update and verify Stop leaves approved status credentials active until explicit revoke.
- [ ] Verify repair/uninstall preserves user data and removes only Relay-owned service/key material.
- [ ] Complete keyboard, screen-reader, contrast, and reduced-motion acceptance.
- [ ] Keep both source checkouts on the intended commit and build Linux artifacts on the Linux Worker when available.

## Source areas

- App lifecycle and pairing: `app/lifecycle.py`, `app/pairing.py`, `app/relay_app.py`
- Linux service helper: `packaging/linux/worker_helper.py`
- Host MCP and SSH bridge: `compute_handoff.py`
- Legacy Linux task worker module: `compute_relay_worker.py`; task and A2A execution are disconnected during the status-only cutover.
- Remote operations and delegation rules: `skills/compute-handoff/SKILL.md`

## Remote memory and RDMA

See the [consolidated research on distributed inference and RDMA](research/mac-linux-resource-sharing.md#distributed-inference-and-rdma) for hardware requirements and experimental designs.

## Source-preview model handoff

The Host must be running in the desktop app. Its process holds a local session lock, so a saved running preference alone cannot authorize model tools after a crash. Discover the Worker with `remote_models` and submit its returned `worker_fingerprint` with the selected model and approved text. The Host rechecks the pairing while every SSH exchange is active, including the internal read-only receipt lookup after a lost submit acknowledgement. It never resends the prompt during recovery. If the Worker changes, rediscover and obtain approval for that Worker.

A Worker owner can revoke inference independently of status. Changing permission invalidates older task generations, including when access is quickly re-enabled. When the desktop cannot confirm a helper result, it displays an unknown permission state and offers removal. Installed Linux behavior and real model streaming still require acceptance on the paired hardware.
