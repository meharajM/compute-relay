# Compute Relay no-terminal setup

**Goal** — Deliver a macOS and Linux desktop app for individual developers to choose Host or Worker on either machine, set up packages and SSH through graphical authorization, pair over LAN/existing VPN, and start or stop work without terminal commands.

**Product decisions** — macOS + Linux first; either role on either OS; automatic background Worker; system OpenSSH with existing keys/settings preserved; LAN/existing VPN; restrained warm-light UI; guided setup then dashboard; WCAG AA, keyboard/screen-reader access, reduced motion.

## Current checkpoint — 2026-12-03

- Latest release: commit `2c1741c8faac1651a2efdcb8c45a85a8607e3515` is on `main` and tagged `v0.2.6`. Mac arm64 and Linux amd64 packages were built from that commit and uploaded to the [GitHub release](https://github.com/meharajM/compute-relay/releases/tag/v0.2.6). Mac app `0.2.6` is installed and launched. Linux package build and archive checks passed, but install is still waiting for the user to enter their password in the visible sudo prompt; installed Linux version remains `0.2.5` until then.
- Full suites passed on both machines: 102 tests, 7 skipped on macOS; 102 tests, 1 macOS-only skip on Linux. Mac DMG verification and app signature checks passed; notarization was unavailable.

- Added `skills/project-learning/SKILL.md` and repository guidance to apply it on every task. It directs future work to check evidence, preserve both machines' changes, turn demonstrated lessons into product fixes, and record verification and open work.

- In progress: Host scanner now binds its LAN socket before reporting startup; bind errors reach the app instead of showing a false scanning state. Focused discovery and app config checks passed (13 tests, 1 skip) on macOS. This source change is not yet packaged or verified on Linux. Existing uncommitted app and test changes were preserved.

- Mac and Linux `0.2.5` artifacts and test suites correspond to source commit `f3368547b4f14df71da95e784515262d972a3002`; follow-up docs and skill updates are pushed to `main` and synced to Linux. Mac and Linux suites each ran 100 tests (7 Mac platform skips; 1 Mac-only Linux skip). The Linux `0.2.5` DEB SHA-256 is `998f669ed7933eb99f15fbb24e1c29a2db51c5e84dba949d90175426994f3104`; its package metadata is `0.2.5`, and the archive contains no Python bytecode.
- Mac arm64 `0.2.5` DMG and ZIP were built from `f336854`: DMG SHA-256 `00703b71306eb7712294671c97cf3017de33344255b3b3e38452784e0dbbec3f`; ZIP SHA-256 `142703e127ef1f980f3b794e9a363895587a434f408dfd356fcc143651ba0672`.
- Finder replaced `/Applications/Compute Relay.app` with the `0.2.5` app. The installed bundle plist and visible UI both report `0.2.5`; the running process path is `/Applications/Compute Relay.app`. Deep-strict signature verification passed before and after launch, and the installed bundle still contains zero `__pycache__`, `.pyc`, or `.pyo` files. Host Start changed to Stop Host. Old mounted Compute Relay images were ejected to prevent launching stale copies.
- Linux `0.2.5` DEB install completed through the user-visible terminal. `dpkg-query` reports `install ok installed 0.2.5`; `/opt/Compute Relay`, `resources`, and `relay` are `0755 root:root`, and `linux_worker_helper.py` is `0644 root:root`. The installed runtime's `app.lifecycle._trusted_linux_helper()` returns trusted. The terminal's “rejected” result was a false negative: that check ran from the user-owned project checkout, whose helper correctly fails the root-ownership check. OpenSSH is active and port 22 is reachable.
- After the user approved the graphical PolicyKit prompt and started Worker, a fresh `0.2.5` app window visibly shows green Available and Stop Worker. `compute-relay-worker@meharaj.service` is active and enabled, running the installed `/opt/Compute Relay` runtime. Linux Start is verified; Stop is not tested yet so the Worker remains available for project work.
- The installed Mac `0.2.5` Host discovers the Linux Worker on the LAN. Its displayed SSH fingerprint matches the Linux Worker screen. Choosing **Use existing SSH access** passed the app's SSH and Worker-status check and saved `meharaj@192.168.29.126`; it reused current OpenSSH trust and added no SSH key. The app configured Codex by installing `compute-handoff` and registering `compute_relay`; the server validated with 14 tools. Restart Codex to load the configuration; an app-initiated work handoff has not been tested.
- Cinnamon's idle lock used a global 15-minute session delay with no AC-specific idle-lock setting. At the user's request, `org.cinnamon.desktop.session idle-delay` is now `0`; manual lock and lock-on-suspend remain enabled. This also disables automatic idle locking on battery. AC display blanking and suspend settings remain unchanged.
- A lock-resilience audit found no Worker code defect: Linux runs `compute-relay-worker@USER.service` as a systemd system service, independent of desktop lock/logout while the laptop is awake. First install and Start/Stop use interactive `pkexec`; suspend pauses CPU/network and is a separate power-policy decision.
- Remaining: verify Worker Stop and restart, actual service survival across desktop lock while awake, managed-key pairing if needed, development-agent restart, and a work handoff through the installed Host. Current Linux Worker stays available. Mac Host has discovered Linux and verified existing SSH access.

**Plan** — [Implementation and acceptance plan](plans/no-terminal-desktop-setup.md) · **Updated** 2026-12-03

## Current source, sync, and build

- Merged `codex/no-terminal-desktop` into `main`; pushed merge commit `54c8834`. The package metadata and lockfile now report version `0.2.0`.
- At the latest verification, Mac and Linux source checkouts are both on `main` at `217e699202b6a8baeef6464866a7e7f3ef0b4c7f`; Linux is clean. The Mac workspace has only generated `graphify-out/` analysis files uncommitted; they were excluded from the push. Linux project operations and sync used the Compute Relay Worker.
- Excluded `codex/worker-connection` wholesale: it predates the current no-terminal app and removes the current sandbox/IPC controls, Linux helper, and runtime packaging. Its terminal-only SSH setup also conflicts with the product requirement. Its old icon/version edits are superseded by the current SVG and `0.2.0` metadata.
- Linux Mint 22.2 x86_64 test suite at `main`: 91 tests, 90 passed, 1 macOS-only skip.
- Linux DEB rebuilt from `main` using Node 22.12.0, Electron 45.6.0, and electron-builder 26.18.1. CPython 3.13.18 relocation check passed. Artifact: `/home/meharaj/compute-handoff-work/compute-relay-latest/desktop-app/dist/compute-relay-desktop_0.2.0_amd64.deb`; SHA-256 `c4985999c9bc49b6d4554c7355fc1e3194dd97df41247613f9ee7076c03e9c6f`.
- macOS arm64 DMG and ZIP built from `main` with Electron 45.6.0 and electron-builder 26.18.1. `hdiutil verify` passed. DMG copied to `/Users/meharaj/Developer/compute-relay/desktop-app/dist/Compute Relay-0.2.0-arm64.dmg`; SHA-256 `29858bd78ca25b305e2efd7d3727b7f8a51776bba2b8433ec79b0f2c573b126b`. This smoke installer is unsigned.
- `npm ci` reports 7 dependency vulnerabilities (6 moderate, 1 high); no automatic audit fix was applied.

### Updated build from operating-model fixes

- Mac and Linux checkouts were synced to `main` at `52d7ec31f53d6d4ca69fb4faf3766f9b9acd3d86` before building release `0.2.1`.
- Linux suite: 95 tests ran, 94 passed and 1 macOS-only test skipped. Linux DEB CPython relocation check passed. Artifact: `/home/meharaj/compute-handoff-work/compute-relay-latest/desktop-app/dist/compute-relay-desktop_0.2.1_amd64.deb`; SHA-256 `7ee9b39342b7cf6f11ee101596364a5200abf568886d26737229ce0e7fbbff33`. `apt-get -s install` shows one new package and zero removals.
- Mac arm64 DMG and ZIP were built from the same app-source commit; `hdiutil verify` passed. DMG: `/Users/meharaj/Developer/compute-relay/desktop-app/dist/Compute Relay-0.2.1-arm64.dmg`; SHA-256 `1133b3f53feee99c695a290c557028983e2d8ddbc40a384f1d6b84ac2f18219a`. The DMG is unsigned.

## Real-app checks

- Mac `/Applications/Compute Relay.app` now visibly reports `0.2.1`. Host Stop and Start changed the dashboard state as expected. Worker Start in the packaged app showed `TypeError: fetch failed`; direct source reproduction before the fix raised `NameError: worker_ssh_port is not defined` in `_write_launch_agent`. The source now imports that helper and has a regression test for the configured SSH port; a fixed packaged Worker-start check is pending.
- Linux `remote_status` and read-only remote commands work. After the user approved sudo, `dpkg-query` reports `install ok installed 0.2.0`; the old `0.1.0` AppImage remains. I launched the Linux app: Start Worker is visible and SSH:22 is reachable, but it says the protected helper is missing. The helper exists root:root mode `0664`; the app root, `resources`, and `relay` directories are `0775`, so the trust check correctly rejects the group-writable paths.
- Linux `apt-get -s install` validates the `0.2.1` DEB (`check=True`, one new package, zero removals). Mint’s Package Installer opens the package, but its Install Package button remains gray/unresponsive while the installer process consumes CPU. Starting the installed MATE PolicyKit agent did not produce an authorization prompt.
- An earlier graphical PolicyKit `dpkg` install was opened as a fallback, but the Linux desktop locked before showing the prompt. The user later approved the `0.2.0` APT install; package state now reports installed. The Worker service is inactive, and the old AppImage still needs cleanup after the replacement is launched and verified.

### Worker-start fix and next build

- Added `from app.discovery import worker_ssh_port` to `app/lifecycle.py`. The focused `test_lifecycle.py` suite passes on macOS (2 tests); the new regression test checks that a configured port reaches the macOS SSH readiness check.
- Added an electron-builder `afterPack` hook that secures the Linux helper (0644) and its parent directories inside the app bundle (0755), with a permission assertion. Updated the Linux helper error copy to distinguish an unsafe/missing helper from an absent package.
- Bumped the desktop package to `0.2.2`. Mac DMG/ZIP and Linux DEB builds from the fixed commit are pending; Linux tests/build must run on the Compute Relay Worker. Verify extracted DEB modes and real Worker Start before treating the Linux fix as complete.
- The Mac app is restored to Host mode and running. The previous app bundle is preserved at `/tmp/Compute Relay-0.1.0.app-backup` until `0.2.3` launches successfully.

## Remaining acceptance work

| Area | Status |
|---|---|
| Linux DEB build and unit suite | `0.2.5` built from `f336854`; 100 tests, 99 passed, 1 macOS-only skip; archive modes and no-bytecode contents validated. |
| Linux install and Start/Stop UI | `0.2.5` installed; helper permissions/trust and OpenSSH:22 verified. Fresh UI reports `v0.2.5`, Available, and Stop Worker; system service is active + enabled. Stop remains untested to keep the Worker available. |
| Old Linux AppImage cleanup | Removed unused `0.1.0` AppImage after confirming no process used it; user config and SSH keys were untouched. |
| Fresh-account pairing, retries, rollback, existing-key preservation | Unit checked; managed-key pairing and rollback pending. Existing authorized SSH path verified on LAN; no key was added. |
| Host MCP startup/list and live paired Worker operation | Mac app verified SSH + Worker status; Codex integration registered and MCP verified with 14 tools. Client restart and an app-mediated work handoff remain pending. |
| Linux service setup, restart, stop, and reboot behavior | Graphical Start, active + enabled service, and installed runtime verified; Stop, restart/reboot, and lock persistence remain pending. |
| macOS Host Start/Stop | `0.2.5` installed app visibly changed Start Host to Stop Host and is running; current-build Stop remains unverified. Older `0.2.1`/`0.2.3` Host Start/Stop passed. |
| macOS Worker Start/Stop, SSH setup, pairing | Current-build Worker Start/Stop unverified. Remote Login remains off; `0.2.3` opened Sharing settings and left the security toggle to the user. |
| Keyboard/screen-reader/reduced-motion acceptance | UI updated; manual acceptance pending |
| Clean-machine install, upgrade, repair, uninstall | Linux `0.2.5` upgrade and Mac `0.2.5` install passed; fresh-machine install, repair, and uninstall pending |
| Signing and notarization | Mac `0.2.5` passed deep-strict checks before and after launch with zero Python bytecode; notarization skipped. |
| Optional A2A local SSH tunnel | Not required for current SSH-stdio MCP workflow; add only if external A2A HTTP clients enter first-release scope |

## Host/Worker learning and follow-through

- Canonical workflow record: [Host/Worker operating model](docs/host-worker-operating-model.md). It separates user-approved product requirements from observed install/build evidence and open acceptance work.
- App/MCP/skill improvements are committed and pushed as `be84686` and `fb4093a` (progress checkpoint `989e3b2`): show the running desktop app version; replace an unavailable “Repair” instruction with a real reinstall recovery path; distinguish a stopped Worker service from SSH transport failures; make blank MCP errors actionable; report the A2A card's loopback URL accurately; explain that failed A2A reads are not an empty task list; document SSH-stdio A2A; and require exact commit/dirty-state checks for source sync.
- App package version advanced to `0.2.1` for these code changes. Linux build/install and Mac DMG must use the same committed source; Linux build remains on the Worker.
- A2A history check returned no tasks; A2A card returned `Remote operation failed`. Treat card failure as unavailable history, not an empty ledger.
- Mac and Linux workspaces are both clean on `main` at `6647d503d5cae2891d2fcfdaa7c94c70821c0b61`. The `0.2.1` app artifacts were built from code commit `52d7ec31f53d6d4ca69fb4faf3766f9b9acd3d86`; the later commit only updated the learning/progress record.
- Follow-up gaps recorded in the operating model: in-app package progress, Host scanner bind health, post-update Worker restart, build commit stamping, and binary artifact transfer.
- Compute Handoff skill now treats a locked Linux desktop as a pause point for GUI work; don't leave `remote_exec` waiting for user authorization.

## Risks and constraints

- Mint's graphical package installer remained unresponsive during earlier attempts; the `0.2.5` DEB was installed through the user-visible terminal. Linux Worker Start and active systemd service are now verified; Stop, restart/reboot, and actual lock persistence remain pending.
- Linux system Worker service is designed to survive screen lock/logout while awake; actual locked-session persistence remains untested. Suspend pauses CPU/network work. Cinnamon had no AC-specific idle-lock key, so idle auto-lock is now disabled globally; manual lock and lock-on-suspend remain enabled, but automatic lock is also off on battery.
- macOS build is signed with an Apple Development identity but not notarized; Gatekeeper may still warn on another machine.
- If macOS Remote Login is off, Relay opens System Settings for the user to enable it. Pairing still depends on the Worker’s existing SSH account authentication; unrelated SSH policy and keys remain unchanged.
- Generated `graphify-out/` was preserved outside the repo at `/private/tmp/compute-relay-graphify-out-backup-20261203` so the Mac workspace could safely switch to `main`; it is not part of project source.
