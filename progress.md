# Compute Relay no-terminal setup

**Goal** — Deliver a macOS and Linux desktop app that lets an individual developer choose Host or Worker on either machine, install required packages through graphical authorization, pair over LAN/existing VPN, set up the background Worker and SSH trust, and start/stop work without terminal commands.

**Product decisions** — macOS + Linux first; either role on either OS; automatic background Worker; system OpenSSH with existing keys/settings preserved; LAN/existing VPN; restrained warm-light UI; guided setup then device dashboard; WCAG AA, keyboard/screen-reader access, reduced motion.

**Branch** `codex/no-terminal-desktop` · **Plan** [Implementation and acceptance plan](plans/no-terminal-desktop-setup.md) · **Last updated** 2026-12-03

## Completed

- **Base pushed** `f27bb3b501959529930f3a2f85cfc40640a9bc66`. Added desktop role controls, authenticated local management, Worker service setup, LAN discovery and fingerprint-checked OpenSSH pairing.
- **Base Linux package built and checked** on Linux Mint 22.2 x86_64 through Compute Relay: `npm run build:linux` succeeded, 82 tests passed with one macOS-only skip, extracted runtime/import checks passed. DEB SHA-256: `6146c39e6e4dd55211269812405f61b544b33baf3a0ba08703ced10e48f817c9`. This is the base SHA only, not the current revision.
- **Current local revision** — Fixes bodyless Start/Stop requests; secures password pairing through a private one-shot Unix socket; preserves unrelated SSH key lines and rolls back only keys inserted by the current pairing attempt; gates Worker requests on the active service identity; blocks new work and cancels recorded Relay jobs during Stop; gates Host MCP work on saved Host state and verifies MCP initialization/tool listing before integration; reloads existing Linux Worker service on Start; updates app colors to the warm-light design tokens.
- **Local verification** — `python3 -m unittest discover -s tests -v`: 90 tests passed, 7 skipped for platform/runtime requirements. Python compileall, `git diff --check`, Electron main/preload syntax, and embedded UI JavaScript syntax passed.

## In progress

- Commit and push the tested working tree on `codex/no-terminal-desktop`; then build and run the Linux-specific suite on Compute Relay at that exact SHA.

## Acceptance work remaining

| Area | Status |
|---|---|
| Linux DEB build at current SHA and Linux-only process cancellation test | Pending push/build |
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
- First pairing still needs account authentication accepted by the Worker’s existing SSH configuration. The app does not change unrelated SSH policy or keys.
- Current platform-dependent test skips must be covered on Linux/macOS before release.
