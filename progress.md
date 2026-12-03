# Compute Relay no-terminal setup

**Goal** — Deliver a macOS and Linux desktop app for individual developers to choose Host or Worker on either machine, set up packages and SSH through graphical authorization, pair over LAN/existing VPN, and start or stop work without terminal commands.

**Product decisions** — macOS + Linux first; either role on either OS; automatic background Worker; system OpenSSH with existing keys/settings preserved; LAN/existing VPN; restrained warm-light UI; guided setup then dashboard; WCAG AA, keyboard/screen-reader access, reduced motion.

## Current checkpoint — 2026-12-03

- Source commit `dc3ea3fcbfce` is pushed to `main`; the Linux checkout fast-forwarded to the same commit. Linux `unittest` passed 99 tests (1 macOS-only skip), and `build:linux` produced `0.2.4` DEB SHA-256 `cf78b0f755448ffa9e95d61defae03a7dd79c32148c4300b3bd4aa82931b8dfb`.
- Linux still has package `0.2.2`; Worker readiness says its protected helper is unavailable. The `0.2.4` DEB is built but not installed. The user disabled auto-lock while plugged in; open a visible terminal for the authorized install and let the user enter sudo.
- Mac `0.2.4` DMG/ZIP built from `dc3ea3f`; Finder replaced `/Applications/Compute Relay.app`. Plist version is `0.2.4` and deep-strict code-sign verification passes before launch. The active app process still came from the mounted `0.2.3` image, so the installed `0.2.4` UI test is not complete.
- Inspecting the `0.2.4` bundle found Python `__pycache__` files included at build time. `0.2.5` now adds explicit `extraResources` exclusions and a packaging-config test; verify built resources contain no caches and that code signing still passes after launch.
- `0.2.4` also sets `PYTHONDONTWRITEBYTECODE=1` for Electron's Python backend, the macOS LaunchAgent, and Linux systemd Worker. Mac `0.2.3` Worker recovery correctly explains the Remote Login requirement; Remote Login remains off and unchanged.
- Remaining: build and install the cache-clean `0.2.5` DMG and DEB from one commit, verify Mac Host and post-launch signature, verify Linux helper trust and Worker Start/Stop, and clean up only obsolete app artifacts after confirming the replacements.

**Plan** — [Implementation and acceptance plan](plans/no-terminal-desktop-setup.md) · **Updated** 2026-12-03

## Current source, sync, and build

- Merged `codex/no-terminal-desktop` into `main`; pushed merge commit `54c8834`. The package metadata and lockfile now report version `0.2.0`.
- Mac workspace and Linux checkout `/home/meharaj/compute-handoff-work/compute-relay-latest` are both on clean `main` checkouts. Linux had no source commits to push; Linux project operations in this session used the Compute Relay worker.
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
| Linux DEB build and unit suite | `0.2.3` built from `c766454`; 98 tests, 97 passed, 1 macOS-only skip. `0.2.4` service environment change awaits Worker restore and rebuild. |
| Linux install and Start/Stop UI | `0.2.2` remains installed; `0.2.3` terminal install awaits unlocked desktop. Verify post-install modes, helper trust, Start/Stop, service state, and launcher. |
| Old Linux AppImage cleanup | Pending latest-app verification; preserve config, SSH keys, and workspaces |
| Fresh-account pairing, retries, rollback, existing-key preservation | Unit checked; cross-machine check pending |
| Host MCP startup/list and live paired Worker operation | Protocol checked locally; paired live operation pending |
| Linux service setup, restart, stop, and reboot behavior | Not exercised on the physical desktop |
| macOS Host Start/Stop | Passed in installed `0.2.3` app; Host restored running |
| macOS Worker Start/Stop, SSH setup, pairing | Installed `0.2.3` shows correct recovery copy for disabled Remote Login; security toggle remains off, so Worker availability and pairing are blocked until user enables it. |
| Keyboard/screen-reader/reduced-motion acceptance | UI updated; manual acceptance pending |
| Clean-machine install, upgrade, repair, uninstall | Linux install pending; macOS bundle smoke test only |
| Signing and notarization | `0.2.3` passed before launch but failed after Python bytecode writes; `0.2.4` fix awaits packaged post-launch check. Notarization skipped. |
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

- Linux graphical install is blocked by Mint installer/session behavior and recurring desktop auto-lock; a DEB build does not verify PolicyKit authorization or systemd lifecycle.
- Linux Mint’s graphical package installer is unresponsive for this DEB; the user opted to install through `apt` in a terminal. The new app still needs Start/Stop verification after installation.
- macOS build is signed with an Apple Development identity but not notarized; Gatekeeper may still warn on another machine.
- If macOS Remote Login is off, Relay opens System Settings for the user to enable it. Pairing still depends on the Worker’s existing SSH account authentication; unrelated SSH policy and keys remain unchanged.
- Generated `graphify-out/` was preserved outside the repo at `/private/tmp/compute-relay-graphify-out-backup-20261203` so the Mac workspace could safely switch to `main`; it is not part of project source.
