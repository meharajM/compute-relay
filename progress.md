# Compute Relay no-terminal setup

**Goal** — Deliver a macOS and Linux desktop app that lets an individual developer choose Host or Worker on either machine, install required packages through graphical authorization, pair over LAN/existing VPN, set up the background Worker and SSH trust, and start/stop work without terminal commands.

**Product decisions** — macOS + Linux first; either role on either OS; automatic background Worker; system OpenSSH with existing keys/settings preserved; LAN/existing VPN; restrained warm-light UI; guided setup then device dashboard; WCAG AA, keyboard/screen-reader access, reduced motion.

**Branch** `codex/no-terminal-desktop` · **Latest source SHA** `f3e2445097095b6e6b0a68cb458b0726922227e6` · **Last Linux DEB build SHA** `f3e2445097095b6e6b0a68cb458b0726922227e6` · **Plan** [Implementation and acceptance plan](plans/no-terminal-desktop-setup.md) · **Last updated** 2026-12-03

## Completed

- **Base pushed** `f27bb3b501959529930f3a2f85cfc40640a9bc66`. Added desktop role controls, authenticated local management, Worker service setup, LAN discovery and fingerprint-checked OpenSSH pairing.
- **Base Linux package built and checked** on Linux Mint 22.2 x86_64 through Compute Relay: `npm run build:linux` succeeded, 82 tests passed with one macOS-only skip, extracted runtime/import checks passed. DEB SHA-256: `6146c39e6e4dd55211269812405f61b544b33baf3a0ba08703ced10e48f817c9`. This is the base SHA only, not the current revision.
- **Intermediate Linux package** built from `127245babedc6e0382578922ac24cae733181b3c`; package extraction/runtime checks passed. Linux suite reported one failure because a test fixture created writable parent directories; the fixture was fixed in the current code SHA. Intermediate DEB SHA-256: `cd3019f37120b39f9609ead06676138c193ab9d329e2041af9528a6d7490c698`.
- **Current local revision** — Fixes bodyless Start/Stop requests; secures password pairing through a private one-shot Unix socket; preserves unrelated SSH key lines and rolls back only keys inserted by the current pairing attempt; gates Worker requests on the active service identity; blocks new work and cancels recorded Relay jobs during Stop; gates Host MCP work on saved Host state and verifies MCP initialization/tool listing before integration; reloads existing Linux Worker service on Start; updates app colors to the warm-light design tokens.
- **Current source pushed** as `9a0ca0b13d3c74f401c9766400eec9543ed47bcb`. Adds a shared SVG application icon and Linux `desktopName` matching the Electron app ID, after correcting the pairing help text and Linux test fixture permissions in earlier commits.
- **Local verification** — `python3 -m unittest discover -s tests -v`: 90 tests passed, 7 skipped for platform/runtime requirements. Python compileall, `git diff --check`, Electron main/preload syntax, and embedded UI JavaScript syntax passed.
- **Latest Linux source tests** — on Linux Mint 22.2 x86_64, exact branch commit `9a0ca0b13d3c74f401c9766400eec9543ed47bcb`: 90 tests run, 89 passed, 1 macOS-only skipped.
- **Latest Linux DEB build** — still at `80ebca58a614a0b1553990a1e9e9589c741f432c`; `npm run build:linux`, CPython relocation, DEB extraction, package metadata, and runtime imports passed. Artifact: `/home/meharaj/compute-handoff-work/.compute-relay-worktrees/linux-deb-validation-127245/desktop-app/dist/compute-relay-desktop_0.1.0_amd64.deb`; SHA-256 `1320007021721a870b563f35a766a12e32f29a4bc3156d9adf3295f6f375560b`.
- **Latest macOS arm64 smoke build** — at source SHA `9a0ca0b13d3c74f401c9766400eec9543ed47bcb`, after `npm ci` restored locked Electron 45.6.0 and Electron Builder 26.18.1. `CSC_IDENTITY_AUTO_DISCOVERY=false npm run build:mac` produced a DMG and ZIP; the packaged SVG produced `icon.icns` without a default-icon warning. The installed app launched and Start Host reached the running state. This was unsigned smoke packaging, not a release build.
- **Latest Mac app install and role test** — rebuilt from `f3e2445097095b6e6b0a68cb458b0726922227e6` and replaced `/Applications/Compute Relay.app` through Finder. The installed app launched; Host Start and Stop changed the dashboard state. During the run, the cached dashboard and saved Host gate briefly disagreed; the gate currently passes, but persistence across restart still needs a clean check. The app bundle’s prior version reported `0.2.0`, while this source still packages as `0.1.0`.
- **Latest Linux test and DEB** — fresh Linux checkout `/home/meharaj/compute-handoff-work/compute-relay-latest` is clean on `codex/no-terminal-desktop` at `f3e2445097095b6e6b0a68cb458b0726922227e6`. Linux Mint 22.2 x86_64: 91 tests run, 90 passed, 1 macOS-only skip. `npm ci` ran under Node 18 with engine warnings; `npm run build:linux` succeeded after switching that build process to the already-installed Node 22.12.0. Artifact: `/home/meharaj/compute-handoff-work/compute-relay-latest/desktop-app/dist/compute-relay-desktop_0.1.0_amd64.deb`; SHA-256 `f482fff6a8368e6c1d8ed5439ce966840a522b2dd5e851b143503f94e3b4f4fe`.
- **Linux package removal review** — package metadata is `compute-relay-desktop 0.1.0 amd64`, depends on Git, OpenSSH client, PolicyKit, and Python. The DEB has no config or SSH-key payload. Its `postrm` removes the launcher alternative and its AppArmor profile only; it does not delete home-directory config, pairing keys, or workspaces.
- **Installed Linux app identification** — the visible old dark UI is an AppImage launched from `/home/meharaj/compute-handoff-work/compute-relay/desktop-app/dist/Compute Relay-0.1.0.AppImage`, not a registered DEB; it has no Host/Worker Start/Stop control. The latest DEB has not yet been installed.

## In progress

- Install the latest DEB through the Linux desktop and retire the old AppImage. The Linux session locked while the Package Installer was waiting, so install and real-user Linux UI checks are blocked pending unlock. Before it locked, the installer stayed on the DEB details screen; its visible Install Package button and AT-SPI click action did not start the install. `dpkg-query` confirms the package is absent, and the default launcher still resolves to the old AppImage. No standard PolicyKit authentication-agent process was present, and the authorization attempt produced no prompt. The user has been asked to unlock the session, click Install Package, and complete any OS authorization prompt.
- Add and validate a managed SSH local tunnel only if an external A2A HTTP client is part of the first-release workflow. Normal MCP/remote work uses SSH stdio and does not require port forwarding.

## Acceptance work remaining

| Area | Status |
|---|---|
| Linux DEB build at latest code SHA and Linux-only process cancellation test | Built at `f3e2445`; 91 tests run, 90 passed, 1 macOS-only skip; graphical install pending |
| Packaged app Start/Stop, role switching, and status display | Mac Host Start/Stop verified on the installed arm64 app; Linux latest DEB UI test pending |
| Fresh-account password pairing, retries, rollback, and existing-key preservation | Unit checked; cross-machine check pending |
| Host MCP startup/list and live operation against paired Worker | Protocol checked locally; paired live operation pending |
| Linux graphical authorization, systemd startup/restart, stop, and reboot behavior | Not exercised on physical desktop |
| macOS LaunchAgent, SSH setup, pairing, both roles | Not exercised on physical Mac |
| Keyboard/screen-reader/reduced-motion visual acceptance | Design tokens and UI paths updated; manual acceptance pending |
| Clean-machine install, upgrade, repair, and uninstall | Mac app bundle replaced and launched; Linux AppImage removal and latest DEB install pending |
| macOS signing/notarization and release packaging | Unsigned arm64 smoke DMG/ZIP built; signing/notarization pending |

## Risks and constraints

- A DEB build and unit suite do not verify a real graphical authorization prompt, systemd behavior after reboot, or cross-machine pairing.
- If macOS Remote Login is off, Relay opens System Settings for the user to enable it; the setup does not ask for terminal commands.
- First pairing still needs account authentication accepted by the Worker’s existing SSH configuration. The app does not change unrelated SSH policy or keys.
- Linux graphical authorization has not completed in this session; the missing PolicyKit agent may be a session setup issue and must be checked in a normal logged-in desktop. The Linux session is currently locked and its launcher still points to the old AppImage, so the new Start/Stop UI has not yet been tested there. The Mac bundle is unsigned; its package version is lower (`0.1.0`) than the replaced bundle’s reported version (`0.2.0`), which should be corrected before producing upgrade-ready release artifacts. Full visual/accessibility acceptance remains open.
- Current platform-dependent test skips must be covered on Linux/macOS before release.
