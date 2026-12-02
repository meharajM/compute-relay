# Compute Relay no-terminal setup

**Goal** — Deliver a macOS and Linux desktop app that lets an individual developer choose Host or Worker on either machine, install required packages through graphical authorization, pair over LAN/existing VPN, set up the background Worker and SSH trust, and start/stop work without terminal commands.

**Product decisions** — macOS + Linux first; either role on either OS; automatic background Worker; system OpenSSH with existing keys/settings preserved; LAN/existing VPN; restrained warm-light UI; guided setup then device dashboard; WCAG AA, keyboard/screen-reader access, reduced motion.

**Branch** `codex/no-terminal-desktop` · **Last Linux-validated code SHA** `80ebca58a614a0b1553990a1e9e9589c741f432c` · **Plan** [Implementation and acceptance plan](plans/no-terminal-desktop-setup.md) · **Last updated** 2026-12-03

## Completed

- **Base pushed** `f27bb3b501959529930f3a2f85cfc40640a9bc66`. Added desktop role controls, authenticated local management, Worker service setup, LAN discovery and fingerprint-checked OpenSSH pairing.
- **Base Linux package built and checked** on Linux Mint 22.2 x86_64 through Compute Relay: `npm run build:linux` succeeded, 82 tests passed with one macOS-only skip, extracted runtime/import checks passed. DEB SHA-256: `6146c39e6e4dd55211269812405f61b544b33baf3a0ba08703ced10e48f817c9`. This is the base SHA only, not the current revision.
- **Intermediate Linux package** built from `127245babedc6e0382578922ac24cae733181b3c`; package extraction/runtime checks passed. Linux suite reported one failure because a test fixture created writable parent directories; the fixture was fixed in the current code SHA. Intermediate DEB SHA-256: `cd3019f37120b39f9609ead06676138c193ab9d329e2041af9528a6d7490c698`.
- **Current local revision** — Fixes bodyless Start/Stop requests; secures password pairing through a private one-shot Unix socket; preserves unrelated SSH key lines and rolls back only keys inserted by the current pairing attempt; gates Worker requests on the active service identity; blocks new work and cancels recorded Relay jobs during Stop; gates Host MCP work on saved Host state and verifies MCP initialization/tool listing before integration; reloads existing Linux Worker service on Start; updates app colors to the warm-light design tokens.
- **Current source pushed** as `80ebca58a614a0b1553990a1e9e9589c741f432c`; also corrects the pairing help text and Linux test fixture permissions.
- **Local verification** — `python3 -m unittest discover -s tests -v`: 90 tests passed, 7 skipped for platform/runtime requirements. Python compileall, `git diff --check`, Electron main/preload syntax, and embedded UI JavaScript syntax passed.
- **Linux validation at current code SHA** — on Linux Mint 22.2 x86_64, exact branch commit `80ebca58a614a0b1553990a1e9e9589c741f432c`: 90 tests run, 89 passed, 1 macOS-only skipped; `npm run build:linux`, CPython relocation, DEB extraction, package metadata and runtime imports passed. Artifact: `/home/meharaj/compute-handoff-work/.compute-relay-worktrees/linux-deb-validation-127245/desktop-app/dist/compute-relay-desktop_0.1.0_amd64.deb`; SHA-256 `1320007021721a870b563f35a766a12e32f29a4bc3156d9adf3295f6f375560b`.
- **Packaging polish in working tree** — added a shared macOS/Linux SVG icon and Linux `desktopName` to match the app ID. Config and SVG parsing passed locally; the new package settings still need a Linux build.

## In progress

- Commit and push the icon/desktop metadata, then rebuild and recheck the Linux package at that code SHA.

## Acceptance work remaining

| Area | Status |
|---|---|
| Linux DEB build at current code SHA and Linux-only process cancellation test | Passed on Compute Relay |
| Packaged app Start/Stop, role switching, and status display | Implemented; desktop interaction check pending |
| Fresh-account password pairing, retries, rollback, and existing-key preservation | Unit checked; cross-machine check pending |
| Host MCP startup/list and live operation against paired Worker | Protocol checked locally; paired live operation pending |
| Linux graphical authorization, systemd startup/restart, stop, and reboot behavior | Not exercised on physical desktop |
| macOS LaunchAgent, SSH setup, pairing, both roles | Not exercised on physical Mac |
| Keyboard/screen-reader/reduced-motion visual acceptance | Design tokens and UI paths updated; manual acceptance pending |
| Clean-machine install, upgrade, repair, and uninstall | Pending |
| macOS signing/notarization and release packaging | Pending |

## Risks and constraints

- A DEB build and unit suite do not verify a real graphical authorization prompt, systemd behavior after reboot, or cross-machine pairing.
- If macOS Remote Login is off, Relay opens System Settings for the user to enable it; the setup does not ask for terminal commands.
- First pairing still needs account authentication accepted by the Worker’s existing SSH configuration. The app does not change unrelated SSH policy or keys.
- The DEB has not been installed and no GUI/service-manager interaction has been exercised; Mac install, signing and full visual/accessibility acceptance also remain open.
- Current platform-dependent test skips must be covered on Linux/macOS before release.
