# Graph Report - compute-relay  (2026-12-21)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 2109 nodes · 5069 edges · 128 communities (99 shown, 29 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 251 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `86a07ee8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- CredentialStore
- lifecycle.py
- CredentialStore
- shutil
- task_socket.py
- json
- Sandbox
- Compute Relay no-terminal setup
- env
- env
- read_json_object
- magnitude_release.py
- MagnitudeBackend
- compute_handoff.py
- LinuxWorkerHelperTests
- relay_app.py
- re
- worker_service_main
- release_update.py
- inspect_build
- relay_app.py
- LinuxWorkerHelperTests
- DesktopBackendSecurityTests
- steps
- os
- relay_browser.py
- main.js
- WorkerAgentFailureTests
- discovery.py
- .handle
- WorkerAgentFailureTests
- main.js
- .handle
- ProtocolError
- default_config
- parse_request_frame
- Compute Relay
- mcp_server
- SetupOperations
- Hardware acceptance and test procedures
- pairing_transfer.py
- package.json
- build
- pairing_transfer.py
- Compute Relay host and worker operating model
- Compute Relay host and worker operating model
- a2a_record_outcome
- hashlib
- FakeTaskCgroup
- magnitude_broker.py
- CgroupV2Tests
- SetupOperationsTests
- request_worker
- request_worker
- server.py
- TaskCgroup
- A2AHostTests
- _exchange_worker_frame
- BuildInfoTests
- BuildInfoPackagingTests
- _exchange_worker_frame
- sign-candidate
- electron-builder.config.js
- electron-builder.config.js
- pairing.py
- .test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts
- HostStatusTransportTests
- _Forward
- sandbox_policy.py
- with
- Launch blockers and fixes
- Product
- with
- Implementation decisions for the remaining work
- setup.sh
- Implementation decisions for the remaining work
- setup.sh
- Repository guidance
- Compute Relay Worker protocol v1
- Compute Relay Worker protocol v1
- package
- include
- Task 3 fix report: Linux Worker identity and credentials
- Google Harness2 workflow
- ._state
- SearchResults
- PairingAnnouncement
- scripts
- code-review-2026-12-03.md
- start_role
- SetupOperations
- Getting started with the v0.2.14 source preview
- Compute Relay discovery and publishing
- steps
- 2. Qualify the installed candidate
- Compute Relay model handoff
- Compute Relay project review, 13 December 2026
- ._package_commands
- FakeModel
- Work queue
- Delivery and verification
- test_desktop_backend_lifecycle.py
- ._package_commands
- Setup contract
- SetupTests
- stage-python-runtime.sh
- Antigravity sessions (compute-relay)
- Compute Relay short
- _read_sshd_config_xattrs
- worker.sh
- AccessibilityIntegrationTests
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- Compute Relay short
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- Compute Relay short
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- worker.sh

## God Nodes (most connected - your core abstractions)
1. `LinuxWorkerHelperTests` - 52 edges
2. `DesktopBackendSecurityTests` - 51 edges
3. `Compute Relay no-terminal setup` - 49 edges
4. `ComputeRelayTests` - 41 edges
5. `request_worker()` - 41 edges
6. `Sandbox` - 34 edges
7. `CredentialStore` - 33 edges
8. `validate_ed25519_public_key()` - 33 edges
9. `WorkerLifecycleTests` - 32 edges
10. `ProtocolError` - 32 edges

## Surprising Connections (you probably didn't know these)
- `Linux installation and recovery` --references--> `install_packages()`  [INFERRED]
  plans/single-install-setup.md → packaging/linux/worker_helper.py
- `Build the status path and text handoff` --references--> `integrate_agent()`  [INFERRED]
  plans/single-install-setup.md → app/relay_app.py
- `Previous checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Physical Mint UX follow-up — 2026-12-18` --references--> `startBackend()`  [INFERRED]
  progress.md → desktop-app/main.js
- `Main-branch Worker Start recovery — 2026-12-19` --references--> `setup_worker()`  [INFERRED]
  progress.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (128 total, 29 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.07
Nodes (13): parse_pairing_record(), canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value() (+5 more)

### Community 1 - "CredentialStore"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 2 - "lifecycle.py"
Cohesion: 0.09
Nodes (54): a2a_all_tasks(), a2a_list(), a2a_run(), agent_execute(), agent_path(), battery_info(), cancel_all_jobs(), cancel_job() (+46 more)

### Community 3 - "CredentialStore"
Cohesion: 0.06
Nodes (25): _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup(), _pkexec(), _run(), _runtime() (+17 more)

### Community 4 - "shutil"
Cohesion: 0.04
Nodes (48): 0.2.14 end-to-end release acceptance — 2026-12-09, 0.2.19 preview release — 2026-12-18, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop archive consistency — 2026-12-18 (+40 more)

### Community 6 - "json"
Cohesion: 0.09
Nodes (6): Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests, run()

### Community 7 - "Sandbox"
Cohesion: 0.09
Nodes (10): inspect_build(), _inspect_build_windows(), _open_file(), _unique_object(), _validate(), generate(), git(), main() (+2 more)

### Community 8 - "Compute Relay no-terminal setup"
Cohesion: 0.05
Nodes (42): 1. Establish the baseline without changing it, 2. Qualify the installed candidate, 3. Pair, authorize and complete a real handoff, 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, 6. Record the result and restore the machines, A · Prove the owner controls access, B1 · Freeze one configuration (+34 more)

### Community 9 - "env"
Cohesion: 0.10
Nodes (16): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing(), _private_file() (+8 more)

### Community 10 - "env"
Cohesion: 0.09
Nodes (7): _cleanup_task_cgroup(), _launch_in_cgroup(), TaskCgroup, CgroupV2Tests, launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 11 - "read_json_object"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 12 - "magnitude_release.py"
Cohesion: 0.17
Nodes (28): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_a2a_stats(), cmd_exec(), cmd_local_agent(), cmd_project() (+20 more)

### Community 13 - "MagnitudeBackend"
Cohesion: 0.10
Nodes (8): MagnitudeBackend, _stream_lines(), check_ai_readiness(), FragmentedResponse, MagnitudeBackendTests, backend(), Response, AIReadinessTests

### Community 14 - "compute_handoff.py"
Cohesion: 0.14
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 15 - "LinuxWorkerHelperTests"
Cohesion: 0.08
Nodes (6): cmd_browser_mcp(), cmd_inference(), cmd_init(), main(), ComputeRelayTests, write()

### Community 16 - "relay_app.py"
Cohesion: 0.13
Nodes (20): get_local_ip(), list_pairing_requests(), PairingAnnouncement, worker_is_running(), apply_mode(), apply_setup(), Handler, _normalize_host_public_key() (+12 more)

### Community 17 - "re"
Cohesion: 0.14
Nodes (22): _linux_credential_helper(), a2a_limits(), a2a_workspace(), approve_worker_pairing(), change_inference_access(), _config(), enroll_worker_credential(), _enroll_worker_credential() (+14 more)

### Community 19 - "release_update.py"
Cohesion: 0.15
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 20 - "inspect_build"
Cohesion: 0.13
Nodes (3): validate_ed25519_public_key(), worker_status(), host_public_key()

### Community 21 - "relay_app.py"
Cohesion: 0.16
Nodes (11): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), a2a_directory() (+3 more)

### Community 22 - "LinuxWorkerHelperTests"
Cohesion: 0.09
Nodes (26): jobs, sandbox-linux, unittest, windows-host-smoke, os, name, on, pull_request (+18 more)

### Community 23 - "DesktopBackendSecurityTests"
Cohesion: 0.12
Nodes (14): ai_runtime_offer(), bind_runtime_owner(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), _linux_helper(), _remove_managed_ssh_keys(), runtime_binding() (+6 more)

### Community 24 - "steps"
Cohesion: 0.17
Nodes (6): _credential_id_from_argv(), main(), parse_request_frame(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 25 - "os"
Cohesion: 0.12
Nodes (19): API_ROUTES, { app, autoUpdater, BrowserWindow, dialog, ipcMain }, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), crypto, fs, getPythonBin() (+11 more)

### Community 27 - "main.js"
Cohesion: 0.13
Nodes (5): notify_systemd_ready(), _run_bounded_credential_helper(), setup_worker(), Main-branch Worker Start recovery — 2026-12-19, WorkerLifecycleTests

### Community 29 - "discovery.py"
Cohesion: 0.18
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 30 - ".handle"
Cohesion: 0.12
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 32 - "main.js"
Cohesion: 0.17
Nodes (14): _check_raw_depth(), _check_structure(), dispatch_request(), _error_response(), _load_credential(), _load_trusted_module(), _load_worker_credentials(), _object_no_duplicates() (+6 more)

### Community 33 - ".handle"
Cohesion: 0.13
Nodes (6): default_config(), delegations_path(), fetch_local_agent_branch(), mcp_tool_call(), A2AHostTests, HostHandoffRecoveryTests

### Community 34 - "ProtocolError"
Cohesion: 0.20
Nodes (11): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _check_owned_entry(), _update_codex_toml(), _update_json() (+3 more)

### Community 35 - "default_config"
Cohesion: 0.20
Nodes (3): SetupOperations, SetupOperationsTests, inspect()

### Community 36 - "parse_request_frame"
Cohesion: 0.17
Nodes (5): _Task, TaskService, emit(), _finite_float(), ProtocolError

### Community 37 - "Compute Relay"
Cohesion: 0.12
Nodes (14): a2a_card(), a2a_cpu_info(), a2a_models(), build_gpu_status(), bytes_to_mib(), collect_gpu_devices(), emit_event(), gpu_name() (+6 more)

### Community 38 - "mcp_server"
Cohesion: 0.18
Nodes (9): acquire_exclusive_file_lock(), exclusive_file_lock(), release_exclusive_file_lock(), acquire(), _open(), release(), running(), ExclusiveFileLockTests (+1 more)

### Community 39 - "SetupOperations"
Cohesion: 0.15
Nodes (8): _allowed_url(), download_deb(), fetch_deb_offer(), _open(), _SafeRedirect, _unique(), verify_deb_offer(), MagnitudeReleaseTests

### Community 40 - "Hardware acceptance and test procedures"
Cohesion: 0.15
Nodes (9): available_tools(), host_role_ready(), host_target_ready(), load_config(), mcp_server(), dispatch_tool(), finish_tool(), monitor_host_role() (+1 more)

### Community 41 - "pairing_transfer.py"
Cohesion: 0.18
Nodes (6): get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), WorkerBeacon, AndroidWorkerTests, WorkerBeaconLifecycleTests

### Community 42 - "package.json"
Cohesion: 0.22
Nodes (7): connect_verified(), _inside(), _loopback_up(), owner_uid(), _peer_uid(), _receive_fd(), serve()

### Community 43 - "build"
Cohesion: 0.26
Nodes (4): HostKeyShare, PairingReview, host_public_key(), PairingTransferTests

### Community 44 - "pairing_transfer.py"
Cohesion: 0.17
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 45 - "Compute Relay host and worker operating model"
Cohesion: 0.20
Nodes (7): fetch_host_key(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request(), _ShareHandler

### Community 46 - "Compute Relay host and worker operating model"
Cohesion: 0.25
Nodes (11): _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents(), validate_bubblewrap_version() (+3 more)

### Community 47 - "a2a_record_outcome"
Cohesion: 0.18
Nodes (17): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_finish(), mutate(), a2a_get(), a2a_message() (+9 more)

### Community 48 - "hashlib"
Cohesion: 0.15
Nodes (10): reusableBackendPort(), buildIdentity(), crypto, installedBuildIdentity(), path, assert, crypto, os (+2 more)

### Community 49 - "FakeTaskCgroup"
Cohesion: 0.13
Nodes (15): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+7 more)

### Community 50 - "magnitude_broker.py"
Cohesion: 0.12
Nodes (17): build, appId, deb, extraResources, files, linux, mac, productName (+9 more)

### Community 51 - "CgroupV2Tests"
Cohesion: 0.23
Nodes (6): _directory(), _encode(), _peer(), _receive(), request_task_service(), TaskSocketServer

### Community 52 - "SetupOperationsTests"
Cohesion: 0.12
Nodes (16): Acceptance checklist, Compute Relay host and worker operating model, Desktop installation and relaunch flow, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview (+8 more)

### Community 53 - "request_worker"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 54 - "request_worker"
Cohesion: 0.23
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 55 - "server.py"
Cohesion: 0.22
Nodes (9): _ensure_worker_state_dir(), process_start_ticks(), set_worker_service_active(), _set_worker_stopping(), _trusted_linux_helper_file(), _worker_paths(), worker_service_active(), worker_service_state() (+1 more)

### Community 56 - "TaskCgroup"
Cohesion: 0.23
Nodes (4): cmd_gpu(), request_worker(), HostInferenceTests, exchange()

### Community 57 - "A2AHostTests"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 58 - "_exchange_worker_frame"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 60 - "BuildInfoPackagingTests"
Cohesion: 0.15
Nodes (13): Compute Relay, Connect a coding agent, Contributing, Install v0.2.17, License, Local AI text handoff — source preview, Preview transport, Public release v0.2.6 (+5 more)

### Community 61 - "_exchange_worker_frame"
Cohesion: 0.27
Nodes (5): inference_request(), validate_result(), _model_id(), _submit_payload(), _is_uuid4()

### Community 62 - "sign-candidate"
Cohesion: 0.17
Nodes (8): archive, assert, crypto, { extractFile }, fs, manifest, packaged, path

### Community 63 - "electron-builder.config.js"
Cohesion: 0.24
Nodes (4): a2a_run_task(), a2a_token(), A2AHandler, run_worker_op()

### Community 64 - "electron-builder.config.js"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 65 - "pairing.py"
Cohesion: 0.18
Nodes (11): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, 8. Select an existing Linux system utility (+3 more)

### Community 66 - ".test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts"
Cohesion: 0.22
Nodes (5): worker_ssh_port(), _mac_remote_login_setup(), _mac_worker_command(), ssh_server_ready(), _write_launch_agent()

### Community 68 - "_Forward"
Cohesion: 0.20
Nodes (6): { execFileSync }, fs, linuxExtraResources, path, protectRelayResources(), releaseKeyring

### Community 70 - "with"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 71 - "Launch blockers and fixes"
Cohesion: 0.31
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 72 - "Product"
Cohesion: 0.22
Nodes (9): Distribution and release evidence, Fix checkpoint — 18 December, Harness2 evaluation, Launch blockers and fixes, Linux installation and recovery, Local AI and agent handoff, Pairing and authorization, Parallel implementation checkpoint (+1 more)

### Community 73 - "with"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 74 - "Implementation decisions for the remaining work"
Cohesion: 0.32
Nodes (3): _Forward, _handle_fd(), handle()

### Community 75 - "setup.sh"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 76 - "Implementation decisions for the remaining work"
Cohesion: 0.25
Nodes (8): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Evaluation assignments and run record, First evaluation result, Google Harness2 workflow, Role-reconcile follow-up — 2026-12-19

### Community 77 - "setup.sh"
Cohesion: 0.25
Nodes (8): Completion order and scope decisions, Compute Relay master plan and implementation tracker, Current text handoff contract, Dependency ownership, Earlier source review and remaining requirements, Planning and tracking rules, Release and pilot evidence, What the user does

### Community 78 - "Repository guidance"
Cohesion: 0.25
Nodes (8): Current evidence, Decisions for implementation, Execution sequence, How to resume and track work, How to test each change, Implementation tracker, Luna handoff, Parallel work rules

### Community 79 - "Compute Relay Worker protocol v1"
Cohesion: 0.25
Nodes (8): Evidence needed to close the work, First work session, Implementation decisions for the remaining work, Linux setup and upgrades, Pairing, permissions and recovery, Private local inference, Receipts and real agent clients, Trusted installation and release

### Community 80 - "Compute Relay Worker protocol v1"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 81 - "package"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 82 - "include"
Cohesion: 0.29
Nodes (3): watch_desktop_parent(), load_saved_role(), main()

### Community 83 - "Task 3 fix report: Linux Worker identity and credentials"
Cohesion: 0.29
Nodes (4): _prepare_ssh_runtime(), setup_worker_plan(), start_worker(), _wait_worker_active()

### Community 84 - "Google Harness2 workflow"
Cohesion: 0.29
Nodes (3): _host_name(), _exchange_worker_frame(), _validated_worker_status()

### Community 85 - "._state"
Cohesion: 0.29
Nodes (3): _worker_update_pending_message(), SetupUITests, request()

### Community 86 - "SearchResults"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 87 - "PairingAnnouncement"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 88 - "scripts"
Cohesion: 0.29
Nodes (7): run, package, defaults, environment, runs-on, timeout-minutes, working-directory

### Community 89 - "code-review-2026-12-03.md"
Cohesion: 0.29
Nodes (7): arch, runner, target, include, strategy, fail-fast, matrix

### Community 90 - "start_role"
Cohesion: 0.29
Nodes (7): signed_candidate, on, workflow_dispatch, default, description, type, inputs

### Community 91 - "SetupOperations"
Cohesion: 0.29
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 97 - "Compute Relay model handoff"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 98 - "Compute Relay project review, 13 December 2026"
Cohesion: 0.33
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 99 - "._package_commands"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 100 - "FakeModel"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 101 - "Work queue"
Cohesion: 0.47
Nodes (6): steps, steps, if, name, run, uses

### Community 102 - "Delivery and verification"
Cohesion: 0.33
Nodes (6): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Set up Codex on a Mac, Try a Linux test run

### Community 103 - "test_desktop_backend_lifecycle.py"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 104 - "._package_commands"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 106 - "SetupTests"
Cohesion: 0.40
Nodes (5): Build the status path and text handoff, Contracts to freeze in RLY-03, Establish the baseline, Validate and deliver, Work queue

### Community 107 - "stage-python-runtime.sh"
Cohesion: 0.40
Nodes (5): Decisions that still need evidence, Delivery and verification, Launch checklist, Release decision, Test ownership

### Community 112 - "_read_sshd_config_xattrs"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 113 - "worker.sh"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 114 - "AccessibilityIntegrationTests"
Cohesion: 0.50
Nodes (4): Coordinate changes and recover, Decide the action for each component, Determine what is needed, Setup contract

### Community 115 - ".test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions"
Cohesion: 0.50
Nodes (4): Deferred acceptance, Deferred capabilities, Required for this milestone, Security and deferred work

### Community 118 - "_read_sshd_config_xattrs"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

## Knowledge Gaps
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay master plan and implementation tracker` connect `setup.sh` to `Compute Relay no-terminal setup`, `BuildInfoTests`, `pairing.py`, `Product`, `Implementation decisions for the remaining work`, `Repository guidance`, `Compute Relay Worker protocol v1`, `stage-python-runtime.sh`, `AccessibilityIntegrationTests`, `.test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06867088607594937 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `worker_service_main` to `task_socket.py`, `with`, `scripts`, `Worker isolation requirement`, `_read_sshd_config_xattrs`, `.test_effective_sshd_policy_is_checked_including_accepted_environment`, `.test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions`, `.test_stop_disables_and_stops_fixed_unit_across_systemd_states`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `DesktopBackendSecurityTests` connect `relay_browser.py` to `task_socket.py`, `inspect_build`, `build`, `steps`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08612836438923395 - nodes in this community are weakly interconnected._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.06093189964157706 - nodes in this community are weakly interconnected._