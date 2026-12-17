# Linux hardware test plan for Compute Relay

**Run status — 17 December 2026 · Blocked before authenticated status.** Start at **N1** on the Linux console. The Mac could resolve the previously paired device name, but the saved SSH endpoint timed out. The installed Mac app is an older build. No current Linux package, running binary, hardware specification or model has been verified remotely.

**Decision this plan supports.** Can a lead agent on an Apple silicon Mac hand off one approved text task to a small model on the paired Linux laptop, receive a correct result, cancel work and lose access when the owner revokes it? Decide separately whether this exact configuration meets the interactive performance target and whether the installers are ready for other people.

## First execution — 17 December 2026, 05:10–05:12 UTC

| Case | Verdict | Observed evidence |
| --- | --- | --- |
| N1–N2 | BLOCKED | Linux console and installed package state remain unverified. |
| N3 | BLOCKED | Saved name resolved to one address. TCP timed out after five seconds. Zero Relay beacons in a 15-second listen. |
| N4 | BLOCKED | MCP and checkout CLI both timed out before authentication. No fresh Worker sample. |
| P1 | PASS on Mac | 362 tests ran, 27 skipped, no failures. Desktop main and preload syntax checks passed. Linux remains pending for this run. |
| P2 | BLOCKED | Installed Mac app is 0.2.12. Its Host and renderer differ from checkout and inference modules are missing. The local 0.2.14 Mac ZIP also differs and lacks those modules. Local Linux DEBs are 0.2.10 variants. No matching candidate pair verified. |
| P3 onward | NOT RUN | Installation, permission changes, model generation, cancellation and benchmarks remain untested on hardware. |

Next, check N1–N3 at the Linux console and compare the current endpoint privately. Independently prepare matching candidate packages for P2. No device configuration, credentials or packages were changed in this run.

Use this with the [handoff requirements](compact-model-handoff.md), [release gates A2–C2](release-and-local-inference.md), [operating model](../docs/host-worker-operating-model.md) and [protocol](../docs/worker-protocol.md). The first session can end after N1–N4 without changing either device.

### First session checklist

- [ ] **Linux console** — Confirm the laptop and current interface in N1. Check the installed package, files and running process in N2 before any restart.
- [ ] **Both machines** — Compare the actual endpoint and listener in N3. If only discovery fails, try the saved pinned connection anyway.
- [ ] **Mac** — Obtain a fresh authenticated status sample in N4. Record the exact failing layer if blocked. Keep the existing credentials.
- [ ] **Decision** — If SSH still fails, continue only with independent local checks. If it works, record the baseline and identify the two candidate packages before changing either installation.

## What the review established

| Evidence | Result | Consequence for this run |
| --- | --- | --- |
| Local and remote `main` | Both pointed to [45b4e25](https://github.com/meharajM/compute-relay/commit/45b4e251585e8783d673251ef40bee92920af5fd). The [integration range](https://github.com/meharajM/compute-relay/compare/168d66e...45b4e25) changes 38 files, including the merge at `688e0f1`. | Record the actual build SHA on both machines. Repeat the affected checks if it changes. |
| [GitHub Actions on that SHA](https://github.com/meharajM/compute-relay/actions/runs/49978450849) | Successful. Ubuntu ran 362 tests with 2 skipped, macOS ran 362 with 27 skipped. The separate Ubuntu 24.04 sandbox job ran 48 with zero skipped. | CI used a temporary user-namespace policy adjustment when required. Test the physical machine with its normal protections intact. The separate manual package smoke workflow cannot certify installation. |
| Local Mac regression run | 110 tests ran across the adapter, Host inference, task service, protocol, service lifecycle, credentials and desktop security suites. No failures, one Linux-only skip. | These tests use controlled inputs. The installed private socket and peer credentials still need Linux verification. |
| Mac, approximately 04:48–04:50 UTC | macOS 26.6.2 arm64. Running app from Applications, version 0.2.12. Saved managed pairing and pin present. The current source's Host session lock was absent. The connected bridge listed only `remote_status`. | Use this installation for baseline diagnostics only. A saved running flag or an old bridge cannot establish candidate readiness. |
| Read-only network checks | The historical name resolved to the saved address. Both MCP status and the checkout's status CLI timed out on TCP 22. No Relay beacon appeared in a nine-second passive listen on UDP 45454. A five-second TCP retry also timed out at 04:57 UTC. | The failure precedes authenticated status. Name resolution alone cannot establish identity. An absent beacon does not diagnose power, SSH, credentials or the model. |
| Earlier hardware history | The previous target was a Dell Inspiron 15-3567 running Linux Mint. A prior GUI upgrade left the package removed with configuration remaining while systemd still reported an active process. | Confirm this is the same device locally. Check the package, files and live process **before** stopping or restarting anything. Do not infer current hardware or software from the old record. |
| Local adapter check | An in-memory text stream with a stop event and `[DONE]` returned `ok` with LF separators. Identical data with CRLF separators raised `Magnitude returned an invalid stream.` | M2 must identify the real runtime's framing. This is a reproduced parser limitation. Its impact on the installed runtime is unknown. |

### Review findings and test coverage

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

## Execution order and safeguards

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

## 1. Establish the baseline without changing it

### N1 · Linux console and hardware inventory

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

### N2 · Reconcile package, files and running service on Linux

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

### N3 · Isolate the network failure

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

### N4 · Authenticate the existing pairing from the Mac

Use **Verify Worker status** and the existing `remote_status` tool. From the reviewed checkout, run `python3 -B compute_handoff.py status` separately. Record which client returned which result. Expect a fresh aggregate sample consistent with Linux CPU, load, memory, swap and root disk. Repeat after a few seconds and check the sample time advances. A missing battery value is acceptable. No process list, shell output or file contents should be returned. Record a blocked baseline if the original installation cannot serve status. Preserve that result even if the candidate later passes.

## 2. Qualify the installed candidate

### One-install acceptance

Run [INSTALL-01 through INSTALL-09](single-install-setup.md#delivery-and-verification) against the candidate implementing automatic setup. The existing Mac and Linux evidence above predates that work. Record these cases separately from the sandbox tests S1–S3.

- [ ] Start with clean graphical desktops and only the Relay installers. Keep developer commands below for independent observation. If an operator must install a dependency manually to finish, record the case as failed before investigating.
- [ ] Repeat with compatible components installed, then with one required component absent. Record packages changed, model bytes downloaded, service restarts and authorization prompts on each pass. Healthy repeat setup should cause none.
- [ ] Test the full AI route with no preinstalled Magnitude or model, then with an existing runtime and cached model. Confirm the local fixture and paired answer, denial before authorization and no unnecessary second download.
- [ ] Interrupt setup and test **Repair missing components**. Confirm preservation of the original SSH access, models, client settings and owner permissions. Record unresolved network or OS limitations separately.

### Installation case catalog

**All cases below are planned and unrun.** Each case belongs to the matching group in the [setup plan](single-install-setup.md#delivery-and-verification). Run each listed variant separately. Use the short case ID with the group prefix in records, for example `INSTALL-03d / offline with cache`. Record the exact build, platform, starting state, action, measured changes, actual result, verdict and evidence. For negative cases, exercise the recovery action too. A correct error followed by a broken retry fails the case.

**Prepare the test environments**

- Use clean graphical systems for first installation. Use disposable snapshots for faults, policy changes, rollback and removal. Reserve the physical pair for non-destructive checks and approved installation, service and model trials. Keep a functioning independent console.
- Establish a private before-and-after inventory of package versions, file integrity, service enablement and process start time, package operations, network listeners, managed rules, approved access, model bytes and client settings. Compare ownership and fingerprints locally. Never export keys or credential files.
- Cover each advertised OS and role, each supported upgrade source and both client update orders. Exercise a standard desktop account with administrator approval, a policy-restricted account, multiple local accounts and separate Host and Worker owners. Use the actual advertised graphical installer on each distribution.
- Observe installation from the user's seat first. Installer logs, service probes and direct model calls are independent evidence. Running a terminal command to fix the journey invalidates that attempt. A disconnected Worker blocks the paired cases, while independent installer and recovery cases can continue.

#### INSTALL-01 · Clean installation and startup

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 01a | Start on a clean Apple silicon Mac with no checkout, development tools or agent. Launch the downloaded app, including an attempt from its disk image. | Signed app opens through normal OS checks. Guide installation to a stable location before configuring integrations. The packaged Host starts and offers desktop use. |
| 01b | Install on each clean Linux desktop with no server, model or developer tools. Select Worker only. | Graphical installation resolves bootstrap dependencies. One setup flow installs missing Worker packages and reaches verified status. No model bytes or agent changes. |
| 01c | On a separate clean Linux image select Host. On Mac try an unsupported Worker role. | Linux Host pairs without enabling inbound SSH or starting a Worker. Unsupported roles are unavailable and leave the system unchanged. |
| 01d | Select AI during first setup, then repeat from a previously paired status-only configuration. | No separate installer search or terminal step. Pairing works while weights download. Linux and Mac each complete the selected model test. |
| 01e | Try wrong architecture, unsupported OS, missing desktop library, inaccessible authorization agent or damaged packaged runtime. | Stop before incompatible changes. Distinguish graphical installer recovery, app startup repair and unavailable role. Show the first failing prerequisite. |

#### INSTALL-02 · Reuse, drift and partial installation

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 02a | Reopen, run Check setup, then repeat setup on a fully healthy pair. | No privileged prompt, package write, service restart, model download, key rotation or client rewrite. Check setup sends no prompt to a model. |
| 02b | Remove or disable one required component at a time using a disposable snapshot. Repeat with a compatible newer version and a damaged same-version install. | Identify precisely which component fails. Restore only what is needed. Respect deliberate Stop and reuse the newer compatible version. |
| 02c | Exercise a non-default SSH port, socket activation, multiple listeners, disabled service and administrator-masked service separately. | Select the verified endpoint or report ambiguity. No second daemon, guessed port, policy override or loss of an unrelated session. |
| 02d | Supply an unrelated account with the Relay name, altered protected file ownership or a conflicting legacy unit. | Block adoption, identify the conflict and preserve the original resource. A clean retry works after owner resolution. |
| 02e | Test an installed but stopped runtime, existing compatible desktop, CLI-only runtime outside the GUI PATH and two conflicting installations. | Use only a verified provider. No redundant install or second server. Ask the owner to resolve ambiguous providers. |

#### INSTALL-03 · Interruption and recovery

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 03a | Double-click setup, launch a second app copy, trigger an update during repair and request a role switch from another session. | One writer performs each change. Other views attach safely or explain the conflict. A late reply cannot replace the current operation state. |
| 03b | Cancel or deny authorization, close the window during authorization, allow the prompt to expire and lose a successful helper reply. | No unauthorized change or automatic re-prompt. Reconcile completed work before any retry. An unknown grant remains visible and removable. |
| 03c | Hold a package-manager lock, change the proposed transaction, hold a dependency or simulate unexpected package removal. | Wait with a visible bound. Never remove locks or override policy. Refuse unapproved changes. Reinspect and request approval only for changed scope. |
| 03d | Test offline startup with and without cache, DNS failure, proxy login, captive portal, expired certificate, incorrect clock, rate limiting and interrupted downloads. | Verified local paths stay usable. Surface the failing layer, bound retries, honor backoff and never execute a partial download or bypass certificate checks. |
| 03e | Exhaust space or inodes during staging, unpacking, model download and preference save. Test separate volumes, quotas and read-only directories. | Identify the affected volume. Preserve prior data and in-progress package integrity. Clean only owned partial files. Retry after space is restored. |
| 03f | Terminate or reboot immediately before and after package commit, service activation, config save and model acquisition. Repeat with a changed package or model revision. | Resume from observed state. Never replay a grant or privilege decision. Restart changed downloads safely. Keep verified work when a later optional step fails. |

#### INSTALL-04 · Trust and isolation

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 04a | Use test artifacts with wrong publisher, revoked key, mismatched architecture, truncated bytes, altered hash, stale manifest or changed release during approval. | No invalid artifact is installed. A fresh trusted release can proceed. Preserve the last working build and record the failed verification stage. |
| 04b | Submit malformed, oversized, duplicate, stale or wrong-session setup requests to a test backend. Simulate a substituted helper or unsafe staging path. | Reject before privileged action. No renderer-selected command, URL, package or path reaches the privileged installer. |
| 04c | On a disposable Linux image test missing cgroup support, incompatible Bubblewrap, blocked namespaces, missing syscall filtering and private socket failure. | No Worker-ready signal on a failed probe. Explain the actual missing capability. No global security policy change or unisolated fallback. |
| 04d | Use an unrelated local listener, a provider owned by another account, a replaced runtime during a job and a runtime configured for external access. | Withhold prompts when the runtime boundary cannot be established. Keep unrelated services unchanged. Demonstrate isolation again after recovery. |
| 04e | Deny, expire or replace a pairing request. Approve one of two simultaneous requests. Lose the acknowledgement after Linux approval. | Bind approval to the reviewed identities only. Expire temporary resources. Preserve the previous active pairing and surface any outstanding approved credential for review. |

#### INSTALL-05 · Reachability and lifetime

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 05a | Block UDP discovery, multicast pairing and the return connection separately. Deny Mac local network access. | Diagnose the exact blocked path. Direct pairing retains both approvals. A known pinned Worker can reconnect without multicast. No false success from a discovered name. |
| 05b | Change the address while preserving the key, then reuse the address with a different key. Test duplicate display names and two competing interfaces. | Migrate an address only after pinned verification. A changed key blocks connection before sending text. No wrong-target status or task control. |
| 05c | Test private VPN, asymmetric route, guest Wi-Fi, IPv6-only and dual-stack networks. Compare timeout, refusal and credential rejection. | Supported routes work without a new network service. Unsupported paths are explained. No general firewall opening. Verify scoped exceptions expire or can be removed. |
| 05d | Close the UI, lock, log out, suspend, reboot before owner login and resume. Repeat after deliberate Stop. | Record Worker, Host session, owner runtime and status independently. No silent persistence change. Stop survives updates and reboot. |
| 05e | Fail a Stop, delay Start past the UI timeout or fail the state write after service activation. | Show the observed or uncertain state. Do not report a running service as stopped, repeat activation or terminate an earlier healthy service. Reconcile on reopen. |

#### INSTALL-06 · AI acquisition and handoff

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 06a | Test no accelerator, insufficient memory, no suitable recommendation, a gated model, declined terms and an already suitable local model. | Offer only a usable option and accurate resource needs. Declining leaves status intact. Reuse cached weights. No automatic provider or device substitution. |
| 06b | Cancel and resume a pull. Change the offered revision or required size. Remove a cache mount, corrupt a partial artifact or interrupt first load. | Resume only a verified matching transfer. Reconfirm changed scope. Never treat incomplete weights as usable or remove unrelated cache files. |
| 06c | Test an empty inventory, over 64 IDs, duplicate IDs, text-incompatible models, renamed or removed selections and a runtime update. | Show a valid explicit selection or a clear limitation. Refresh stale inventory. Never submit to a guessed model or trigger an unapproved download. |
| 06d | Compare local and paired generation. Include slow cold start, LF and CRLF stream framing, token truncation, missing stop, malformed events and post-stop data. | Valid streams complete. Partial, invalid or clipped text never becomes a final result. Measure the real runtime separately from simulated responses. |
| 06e | During queueing and generation, cancel, revoke, switch targets, lose connectivity and expire the task. Run T1–T6 and R1–R4. | Same credential and Worker throughout. No duplicate submission or result leak. Verify actual runtime idle and follow-up capacity, including after cancellation. |

#### INSTALL-07 · Updates, migration and removal

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 07a | Upgrade Host first, then Worker first on a separate pair. Test prior status-only builds and legacy owner-account configurations. | Only common verified capabilities appear. Explain which peer needs updating. No automatic migration to broader access or use of an owner shell. |
| 07b | Reproduce the Mint residual-configuration case, missing files with an active process, half-configured package and same-version drift. | Select the correct recovery path before a restart. Validate installed files, package state and actual running image afterward. A skipped update is not a repair. |
| 07c | Interrupt replacement, leave an old window active, change release metadata mid-update or attempt incompatible rollback after a grant change. | No conflicting processes. Recover a compatible build or stop safely. Preserve explicit Stop and never restore a revoked credential from backup. |
| 07d | Forget while offline, revoke on the Worker, reinstall with preserved data and disconnect one of several Hosts. | Explain outstanding remote access. Verify full revocation denies status. Retain other Hosts and require deliberate reactivation after removal. |
| 07e | Compare in-app cleanup, direct package removal, Mac Trash and reinstall. Repeat with shared SSH, model and client installations. | No dangling privileged service, unrestricted account or new listener. Preserve unrelated data and enumerate residual integrations the OS removal path cannot clean. |

#### INSTALL-08 · Roles, accounts and agent clients

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 08a | Switch Linux Host to Worker and back while idle, pairing, downloading and running a task. Decline the switch once. | No overlapping roles or implicit grants. Keep the original role on rejection. Explicitly handle in-flight work before switching. |
| 08b | Use two desktop accounts on Linux and two authorized Hosts. Switch the active desktop owner or disconnect one Host. | No cross-account settings, credentials, model management or task visibility. Only the approved local owner controls the relevant resources. |
| 08c | Test absent client, installed but signed out, managed configuration, invalid syntax, changed settings during setup and a manual integration with the same name. | Desktop stays usable. Show a conflict without overwriting user settings. Retain unrelated entries and permit safe retry or opt-out. |
| 08d | For every advertised client, first connect, reload, upgrade, move the installed app and disconnect. Compare a stale bridge with a fresh session. | Verify the actual selected bridge and live tools. Reconnect after path changes and remove only unchanged Relay-owned entries. No success claim based solely on a file write. |
| 08e | Quit or crash the Host with a request pending. Start a different profile or Worker, then return to the original pairing. | Stale sessions cannot act. A pending task remains bound to its original identity. Never resubmit unknown work automatically or show another user's output. |

#### INSTALL-09 · Accessible setup and private diagnostics

| Case | Setup and action | Required observation |
| --- | --- | --- |
| 09a | Complete first setup, approval, error recovery, model selection and uninstall with keyboard and a screen reader. | Meaningful labels, logical order, announced changes and restored focus. No repeated announcement storm or inaccessible confirmation. |
| 09b | Test high scaling, narrow window, reduced motion, long translated OS messages, non-ASCII home paths and long device or model names. | No clipped decisions, ambiguous targets or broken paths. Display untrusted names as text. State and errors remain understandable without color. |
| 09c | Simulate failure with synthetic secrets in helper output, paths, proxy details, prompts and model responses. Preview and cancel a diagnostic export. | No sensitive values in UI errors, logs, persisted checkpoints or exported summaries. No external transmission. Cancellation creates no shared artifact. |
| 09d | Have an independent tester follow the public guide from the release download to a paired answer, then repair one missing dependency through the UI. | Record time, prompts, changed components and first friction. No dependency search, hidden terminal step, developer tool or operator intervention. |

### Combined failures and retest rules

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

### P · Source, packages and recovery

| ID | Procedure | Pass condition |
| --- | --- | --- |
| P1 | In each source checkout, record `git status -sb` and `git rev-parse HEAD` before syncing. Keep local edits intact. On the candidate run `python3 -B -m unittest discover -s tests -v` on both platforms and `python3 -B -m unittest tests.test_sandbox_runtime -v` on Linux. Review skips by name. | Same reviewed source, no failures. Sandbox cases actually execute on Linux. A skipped or policy-blocked isolation check is an open gate. |
| P2 | Build Mac arm64 and Linux amd64 artifacts for the confirmed architectures from one clean revision using the [package workflow](../.github/workflows/desktop-package-smoke.yml). Record artifact, SHA, version, architecture and signing identity. Compare `shasum -a 256 "$MAC_ARTIFACT"` and `sha256sum "$LINUX_DEB"` with their respective trusted manifests. Inspect Linux package metadata and staged runtime, helper and app hashes. | Both packages trace to the same revision. Archives launch with their bundled runtimes. An unsigned CI build remains a development artifact. No security bypass counts as public install acceptance. |
| P3 | Use the documented GUI path on clean systems, then upgrade a prior supported installation. On Mac verify signature, notarization, Gatekeeper and launch from Applications. On Mint observe the installer through completion and repeat N2. Quit old processes, relaunch, repeat N2 and N4, compare installed files with package hashes and confirm the running service started after installation. | Version, actual process, payload, unit and MCP launcher agree. No removed-package state, stale executable or unexpected SSH changes. Verify a prior status-only client can still read status. |
| P4 | On disposable systems, interrupt an upgrade, reject a damaged or mismatched update and exercise recovery with a prior compatible package. Test upgrade → grant → remove → downgrade with temporary credentials. Compare approved Hosts, unrelated keys and sshd behavior before and after. | Recovery preserves security and ordinary SSH. The older reader must either handle the registry or downgrade must be blocked with a supported recovery path. Record the actual behavior before changing the physical installation. |

**Rollback hazard.** At `168d66e` the registry requires an exact four-field record. The candidate writes an additional permission generation named `inference_epoch`. Removing access changes this value again. Retain a protected, local recovery point for the coherent installation and identity state before the first permission change. Never edit the field out, restore revoked credentials, downgrade to the old account-shell design or assume reinstalling an older binary will recover access.

### S · Verify Linux service isolation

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

### M · Establish a direct Linux model baseline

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

## 3. Pair, authorize and complete a real handoff

### A · Prove the owner controls access

| ID | Action | Expected observation |
| --- | --- | --- |
| A1 | Reuse the verified pairing for normal tests. In a separate clean profile pair a test Host. Compare the five digits on both screens, approve locally and verify status. Try a mismatch, rejection and a code past its two-minute lifetime on separate attempts. | Only matching, timely approval followed by successful verification becomes a working pairing. Other attempts leave the existing pairing unchanged. |
| A2 | Start with a newly approved status-only Host. Read status, check local models on Linux, request models and attempt a synthetic submit on Mac. | Aggregate status works. Local inventory is independent. Remote model access is denied and no generation starts. |
| A3 | Select that Host and **Allow local inference** on Linux. First cancel local authorization, then approve. Confirm the displayed scope covers current and future models available to Magnitude. Reconnect the agent and check models. | Cancellation grants nothing. Approval applies to that Host only. The Mac sees the matching sanitized inventory, no other Host gains access and no prompt has been sent yet. |
| A4 | In an isolated install, simulate loss of the helper reply after approval and reopen the app. Use **Remove possible inference access**, then reconnect. | The unresolved state persists until removal is confirmed. Status still works, model calls fail, and reapproval does not revive old tasks. |

### D · Discover capabilities in a fresh agent session

Point the integration at the running candidate. Verify the actual launched app and bridge path, not just the shell's first executable. Refresh the client tool list after every role, pairing, grant or runtime change. Record both listed tools and the result of calling them. A local integration check cannot prove a remote operation succeeded.

| ID | State | Expected behavior on the candidate |
| --- | --- | --- |
| D1 | Host stopped or unpaired | Only the status diagnostic is advertised. A stopped managed Host denies MCP use. The standalone status CLI is an independent diagnostic. |
| D2 | Live paired Host, no grant or old status-only Worker | `remote_status` and `remote_models` are available for diagnosis. The model call reports denial or unsupported capability. No submit tool. |
| D3 | Granted and paired | With a nonempty valid inventory, also expect `remote_model_submit`, `remote_task_status` and `remote_task_cancel`. With an empty list, `runtime_unavailable` or a discovery `timeout`, omit submit and retain status/cancel controls for existing jobs. A transport error is distinct from a runtime error. |
| D4 | Stale client or unsupported operation | With synthetic input only, confirm no execution of legacy shell, Git, file, browser, desktop, GPU/process or A2A operations. Expect a typed refusal such as `capability_unavailable`. No fallback to another Worker, local Mac model or cloud endpoint. |

### J · Run the same task through three clients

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

## 4. Exercise failure, recovery and resource limits

Use a harmless long request such as “Write 100 numbered one-sentence descriptions of clouds” with a 1,024-token cap. Confirm it is still running before injecting a fault. If it finishes first, mark the case inconclusive and retry with a controlled slow fixture. Keep a second terminal for status. Do not infer a cancellation from a disappearing progress indicator.

### T · Task correctness and authorization

| ID | Procedure | Pass condition and evidence |
| --- | --- | --- |
| T1 | Submit one long job and queue a second. Cancel the queued job, then cancel the running job during generation. Repeat cancel and poll both IDs. Run a short follow-up. | Queued work never starts. Both reach `cancelled` with cleanup complete and no final result. Record cancel-to-ack, cancel-to-cleanup and time to actual engine idle. Confirm runtime activity stops and the follow-up runs promptly. A resident model may keep RAM allocated. |
| T2 | Give a queued job a one-second deadline behind a long job. Repeat during active generation, then force a one-token output limit on an answer requiring more. | Deadlines include queue time. Expired work reaches `timed_out`. A stream ending in `length` fails with `output_limit`. Never accept a partial answer as a result. Check slot release in each case. |
| T3 | Using two independently approved temporary Hosts, try reading and cancelling A's job as B. On a separate pair change Worker A → B between inventory and submit, then during polling, then return to A. Use synthetic data only. | Other credential receives no output and cannot cancel A. Stale submit fails before sending text. No stale UI updates or cross-target results. Record whether CLI/MCP send the old ID to B. Until controls carry a pin, verify the original pairing before every manual poll/cancel and stop on change. |
| T4 | Remove inference access during queued and active work. Check status and old task access. Regrant immediately and request old results. Finally revoke the temporary Host credential entirely. | Queued/active generation stops, old jobs stay inaccessible after regrant, new work requires fresh discovery. Status survives inference removal. Full revocation denies the next status request. Other Hosts and ordinary SSH still work. |
| T5 | Retry an identical accepted request with the same UUIDv4 and payload during retention. Change one field with the same UUID. Check a finished job again after more than 300 seconds plus a monitor tick. | One task and one generation for identical retries, `invalid_request` for altered payload, `task_not_found` after expiry. No exactly-once guarantee after expiry, restart or change of owner. |
| T6 | In an isolated harness, test blank input, 16 KiB UTF-8 and one byte over, multibyte characters split across reads, invalid UTF-8, invalid IDs, unknown fields, token limits 0/1/1024/1025, timeout 0/1/300/301, future cursor and missing model. Fill one active plus eight queued slots and separately reach 64 retained records. | Invalid requests fail without execution. Valid boundary values pass validation. Cursors count characters. More than 32 KiB generated text or an excessive stream cannot succeed. Capacity returns `queue_full`, then recovers after cleanup or record expiry. No overload drill on the physical laptop. |

Use [task-service tests](../tests/test_model_task_service.py), [Host tests](../tests/test_host_inference.py) and [protocol tests](../tests/test_worker_protocol.py) for deterministic faults. Also cover split/truncated frames, the 15-second absolute request read bound, oversized non-status frames, invalid model events and post-stop text. Mark simulated cases separately from physical results.

### R · Interruptions and lifecycle

| ID | Trigger | Required result |
| --- | --- | --- |
| R1 | Lose the submit acknowledgement in a controlled test, reload the renderer, repeat the identical text within the recovery window. Separately lose the connection halfway through a known job. | Pending state retains an identifier and digest without storing the prompt. Recover the same retained task, use **Check again**, and reconstruct all text from sequence zero if needed. No duplicate generation, missing prefix or duplicated text. If identity or outcome is uncertain, stop and reconcile locally. |
| R2 | Close the Mac window, then Quit, then restart the Host. Separately stop the Host role. Recheck tools and try the previous task ID on the same pairing. | Window close can leave the backend alive. Quit/Stop removes live Host access even if saved flags persist. No claim of automatic Worker cancellation. After restart, recheck credentials and resume by ID only if retained. Treat a new window separately from a renderer reload. |
| R3 | With N2 and recovery prerequisites satisfied, Stop the Linux Worker from the app, check status and models, then Start. Repeat with a test job in flight. | The beacon expires and task service disappears. Approved aggregate status can still work over SSH. No inference while stopped. Start passes readiness again, old in-memory jobs are unavailable, no silent replay, new approved work succeeds. |
| R4 | With local console access, test runtime absent, empty inventory, cold startup, unavailable selected model and interruption during streaming. Restore the same model. | No false success or silent model substitution. Record the exact error and elapsed time. Distinguish the 3-second model inventory budget, 5-second task socket and 8-second discovery budget from the generation deadline. Reconnect, rediscover and run a fresh fixture. |
| R5 | Separately lock the Linux screen, log out, suspend/resume and reboot in an owner-approved window. Check N4, service readiness, local model availability and one short job after each transition. | Record service and user-owned runtime independently. A locked session may differ from logout. Expect no responses during suspend. After wake or boot verify the same pin, clean readiness, no orphan work and no unapproved runtime startup. |
| R6 | Compare working LAN with a supported VPN if available. Disconnect the **test client** briefly during a known job. Check changed IP, stale beacon and reconnect behavior without altering the router. | Bounded failure and usable UI. Manual routing and identity verification work independently of broadcast discovery. Resume the original job if still retained. A changed key always blocks use. |

## 5. Measure the Linux device and the user experience

### B1 · Freeze one configuration

Use the [shared fixture](../docs/inference-fixture/README.md) from M2. Record exact model ID, revision or digest, quantization, context, runtime version, CPU threads, actual backend and offload, driver, RAM/VRAM, power mode, link type and background load. Run CPU and each genuinely eligible GPU configuration. Record unsupported backends and fallback reasons. Start with one owner-approved model that fits available resources. Keep download, server startup, model load and generation as separate events.

### B2 · Compare like with like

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

### B3 · Measurement definitions and decision

| Metric | How to measure |
| --- | --- |
| First text | Use one monotonic clock per observer. Direct time starts at request dispatch and ends at the first nonempty content delta. Mac time starts at Send or tool invocation and ends at first visible text. Record acknowledgement separately. Use a timestamped synthetic screen recording or instrumented client. A buffered file or HTTP headers cannot measure first visible text. |
| Total and decode speed | Measure submission to complete final answer. Use runtime-reported decode rate or `(generated tokens − 1) / (last token time − first token time)` with true token timestamps. Do not use SSE chunks, characters or poll counts as tokens. If counters are unavailable, record unknown. Do not subtract wall clocks across machines. |
| Resource use | Sample idle, loading, generation peak and recovery on Linux. Capture RAM, swap, CPU, available GPU/VRAM counters, temperature and throttling. Confirm on the Mac that a local substitute model did not run. Record actual fallback or allocation failures. |
| Quality | Score cause and corrected line separately on every trial. Check the 401 answer and lead review separately from the C fixture. Retain error types and incorrect answers in the denominator. |

The [proposed C1 target](release-and-local-inference.md#c1-measure-the-complete-interaction) is a **warm median of at most 2 seconds to first visible text and at least 10 generated tokens/second** on one named configuration with a correct diagnosis. Report the range and failure count. Missing counters leave the speed decision open. If direct generation is fast and the Mac is slow, compare preflight, SSH setup, polling and rendering before changing the model. Report functional and performance decisions separately.

## 6. Record the result and restore the machines

### Run record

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

### C1 · Acceptance decision

- **Connectivity** requires a trusted, fresh N4 response. **Direct model** requires at least one correct M3 result on a named physical backend. Neither substitutes for the paired handoff.
- **Desktop AI** requires matching installed builds, service isolation, per-Host approval, J1, cancellation, revocation, reconnect and Stop/Start on the real pair. Verify the desktop journey without an installed external agent. J2 independently qualifies the CLI.
- **Agent handoff** also requires J3 in every client claimed to work. Record each client and version separately. Any cross-Host access, wrong-target submission, hidden fallback, false success or failure to revoke blocks acceptance.
- **Interactive performance** requires the B3 evidence. **Distribution** additionally requires trustworthy installers, upgrade and recovery checks, a clean independent walkthrough following the [public guide](../README.md), keyboard-only operation, understandable failures and agreement between live capabilities, README, skill and website. Keep the independent pilot in the [release plan](release-and-local-inference.md#c2-verify-the-release-from-the-users-seat). One laptop does not establish broad hardware support.

### C2 · Cleanup and recovery

1. Cancel only test jobs and verify cleanup, runtime idle and available capacity. If disconnected, recover the same retained ID on the verified Worker. Do not resubmit when the prior outcome is unknown.
2. Remove temporary grants and revoke only temporary credentials. Check the original pairing, independent status, normal SSH, original service enablement, owner runtime, network and power state. Keep any intentional owner changes documented.
3. If package files are missing or incompatible, keep console access and preserve diagnostics. Recover with the owner using the verified compatible installer and supported identity recovery path tested in P4. Confirm N2, N4 and authorization again. Leave the device unchanged if there is no proven recovery path.
4. Review local evidence for sensitive information. Retain only the approved private test artifacts and sanitized results. Record unresolved failures, skipped configurations and the exact next case to run. Do not promote this candidate as a tested live handoff until the relevant gates pass.
