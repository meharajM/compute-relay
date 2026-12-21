# Graph Report - compute-relay  (2026-12-21)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 2191 nodes · 5286 edges · 140 communities (103 shown, 37 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 256 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c94168c4`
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
- scripts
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
- ._package_commands
- Setup contract
- SetupTests
- stage-python-runtime.sh
- Worker isolation requirement
- Antigravity sessions (compute-relay)
- Compute Relay short
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- worker.sh
- AccessibilityIntegrationTests
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- Compute Relay short
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- .test_effective_sshd_policy_is_checked_including_accepted_environment
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- .test_stop_disables_and_stops_fixed_unit_across_systemd_states
- .test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts
- .test_worker_refresh_gate_uses_the_private_task_socket
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- .test_stop_disables_and_stops_fixed_unit_across_systemd_states
- .test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts
- .test_worker_refresh_gate_uses_the_private_task_socket
- .test_worker_refresh_gate_uses_the_private_task_socket
- .test_effective_sshd_policy_is_checked_including_accepted_environment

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
- `Physical Mint UX follow-up — 2026-12-18` --references--> `startBackend()`  [INFERRED]
  progress.md → desktop-app/main.js
- `Build the status path and text handoff` --references--> `integrate_agent()`  [INFERRED]
  plans/single-install-setup.md → app/relay_app.py
- `Main-branch Worker Start recovery — 2026-12-19` --references--> `setup_worker()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (140 total, 37 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.07
Nodes (11): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+3 more)

### Community 1 - "CredentialStore"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 2 - "lifecycle.py"
Cohesion: 0.04
Nodes (49): 0.2.14 end-to-end release acceptance — 2026-12-09, 0.2.19 preview release — 2026-12-18, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop archive consistency — 2026-12-18 (+41 more)

### Community 3 - "CredentialStore"
Cohesion: 0.06
Nodes (11): cmd_inference(), cmd_init(), default_config(), main(), mcp_server(), dispatch_tool(), finish_tool(), send() (+3 more)

### Community 4 - "shutil"
Cohesion: 0.09
Nodes (6): Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests, run()

### Community 5 - "task_socket.py"
Cohesion: 0.11
Nodes (22): _open_file(), acquire_exclusive_file_lock(), exclusive_file_lock(), release_exclusive_file_lock(), acquire(), _open(), release(), running() (+14 more)

### Community 6 - "json"
Cohesion: 0.05
Nodes (42): 1. Establish the baseline without changing it, 2. Qualify the installed candidate, 3. Pair, authorize and complete a real handoff, 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, 6. Record the result and restore the machines, A · Prove the owner controls access, B1 · Freeze one configuration (+34 more)

### Community 8 - "Compute Relay no-terminal setup"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 9 - "env"
Cohesion: 0.08
Nodes (11): BoundedProcessResult, run_bounded_process(), _host_name(), _openssh_tool(), _pairing_snapshot(), prepare_worker_pairing(), _scan_host_key(), verify_worker_pairing() (+3 more)

### Community 10 - "env"
Cohesion: 0.11
Nodes (5): inspect_build(), _inspect_build_windows(), _unique_object(), BuildInfoTests, BuildInfoPackagingTests

### Community 11 - "read_json_object"
Cohesion: 0.10
Nodes (8): MagnitudeBackend, _stream_lines(), check_ai_readiness(), FragmentedResponse, MagnitudeBackendTests, backend(), Response, AIReadinessTests

### Community 12 - "magnitude_release.py"
Cohesion: 0.12
Nodes (25): a2a_all_tasks(), a2a_card(), a2a_directory(), a2a_list(), a2a_lock(), a2a_models(), a2a_now(), a2a_submit() (+17 more)

### Community 13 - "MagnitudeBackend"
Cohesion: 0.11
Nodes (4): worker_platform(), agent_path(), execute_agent_action(), main()

### Community 14 - "compute_handoff.py"
Cohesion: 0.14
Nodes (16): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), _check_owned_entry(), _update_codex_toml(), _update_json(), _update_opencode() (+8 more)

### Community 15 - "LinuxWorkerHelperTests"
Cohesion: 0.17
Nodes (26): a2a_record_decision(), a2a_response(), cmd_a2a_dispatch(), cmd_browser_mcp(), cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_project() (+18 more)

### Community 16 - "relay_app.py"
Cohesion: 0.13
Nodes (23): _linux_credential_helper(), a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), change_inference_access(), _config(), _enroll_worker_credential() (+15 more)

### Community 18 - "worker_service_main"
Cohesion: 0.15
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 19 - "release_update.py"
Cohesion: 0.12
Nodes (11): available_tools(), _exchange_worker_frame(), should_abort(), host_role_ready(), host_target_ready(), load_config(), monitor_host_role(), request_worker() (+3 more)

### Community 20 - "inspect_build"
Cohesion: 0.11
Nodes (11): ai_runtime_offer(), _remove_managed_ssh_keys(), _allowed_url(), download_deb(), fetch_deb_offer(), _open(), _SafeRedirect, _unique() (+3 more)

### Community 21 - "relay_app.py"
Cohesion: 0.15
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 22 - "LinuxWorkerHelperTests"
Cohesion: 0.13
Nodes (3): validate_ed25519_public_key(), worker_status(), host_public_key()

### Community 23 - "DesktopBackendSecurityTests"
Cohesion: 0.09
Nodes (26): jobs, sandbox-linux, unittest, windows-host-smoke, os, name, on, pull_request (+18 more)

### Community 24 - "steps"
Cohesion: 0.16
Nodes (7): _credential_id_from_argv(), main(), parse_request_frame(), run_worker_protocol(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 25 - "os"
Cohesion: 0.12
Nodes (19): reusableBackendPort(), API_ROUTES, { app, autoUpdater, BrowserWindow, dialog, ipcMain }, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), crypto, fs (+11 more)

### Community 26 - "relay_browser.py"
Cohesion: 0.16
Nodes (10): _validate(), create(), digest(), names(), verify(), generate(), git(), main() (+2 more)

### Community 27 - "main.js"
Cohesion: 0.12
Nodes (14): get_local_ip(), approve_worker_pairing(), enroll_worker_credential(), Handler, installed_clients(), review_runtime(), review_setup(), _role_is_running() (+6 more)

### Community 28 - "WorkerAgentFailureTests"
Cohesion: 0.19
Nodes (22): battery_info(), checked_branch(), checked_repo_url(), clear_job(), clone_project(), create_worktree(), create_worktree_locked(), is_termux() (+14 more)

### Community 29 - "discovery.py"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 30 - ".handle"
Cohesion: 0.17
Nodes (12): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _pin_host_key(), _private_file(), _scan_host_key_posix(), ssh_directory() (+4 more)

### Community 31 - "WorkerAgentFailureTests"
Cohesion: 0.15
Nodes (7): CgroupRoot, _directory(), _encode(), _peer(), _receive(), request_task_service(), TaskSocketServer

### Community 34 - "ProtocolError"
Cohesion: 0.14
Nodes (5): notify_systemd_ready(), _run_bounded_credential_helper(), setup_worker(), Main-branch Worker Start recovery — 2026-12-19, WorkerLifecycleTests

### Community 35 - "default_config"
Cohesion: 0.12
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 37 - "Compute Relay"
Cohesion: 0.16
Nodes (6): _Task, TaskService, emit(), _check_structure(), ProtocolError, _text_size()

### Community 38 - "mcp_server"
Cohesion: 0.17
Nodes (14): _check_raw_depth(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential(), _load_trusted_module(), _load_worker_credentials() (+6 more)

### Community 39 - "SetupOperations"
Cohesion: 0.18
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 40 - "Hardware acceptance and test procedures"
Cohesion: 0.14
Nodes (12): cancel_all_jobs(), cancel_job(), group_exists(), job_directory(), priority_command(), process_start_ticks(), record_job(), run_process() (+4 more)

### Community 41 - "pairing_transfer.py"
Cohesion: 0.20
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 42 - "package.json"
Cohesion: 0.10
Nodes (20): build, appId, deb, extraResources, files, linux, mac, productName (+12 more)

### Community 43 - "build"
Cohesion: 0.26
Nodes (4): HostKeyShare, PairingReview, host_public_key(), PairingTransferTests

### Community 44 - "pairing_transfer.py"
Cohesion: 0.17
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 45 - "Compute Relay host and worker operating model"
Cohesion: 0.24
Nodes (3): SetupOperations, SetupOperationsTests, inspect()

### Community 46 - "Compute Relay host and worker operating model"
Cohesion: 0.16
Nodes (12): watch_desktop_parent(), _wait_worker_active(), worker_is_running(), apply_mode(), apply_setup(), load_saved_role(), main(), persist_role_state() (+4 more)

### Community 47 - "a2a_record_outcome"
Cohesion: 0.21
Nodes (7): fetch_host_key(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request(), _ShareHandler

### Community 48 - "hashlib"
Cohesion: 0.13
Nodes (15): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+7 more)

### Community 50 - "magnitude_broker.py"
Cohesion: 0.27
Nodes (11): _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup(), _pkexec(), _run(), _runtime() (+3 more)

### Community 51 - "CgroupV2Tests"
Cohesion: 0.15
Nodes (9): buildIdentity(), crypto, installedBuildIdentity(), path, assert, crypto, os, path (+1 more)

### Community 52 - "SetupOperationsTests"
Cohesion: 0.12
Nodes (16): Acceptance checklist, Compute Relay host and worker operating model, Desktop installation and relaunch flow, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview (+8 more)

### Community 53 - "request_worker"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 54 - "request_worker"
Cohesion: 0.21
Nodes (5): get_ssh_fingerprint(), ssh_host_key_path(), worker_ssh_port(), WorkerBeacon, WorkerBeaconLifecycleTests

### Community 55 - "server.py"
Cohesion: 0.15
Nodes (10): bind_runtime_owner(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), runtime_binding(), _runtime_binding_action(), _trusted_linux_helper(), _trusted_linux_helper_file() (+2 more)

### Community 56 - "TaskCgroup"
Cohesion: 0.15
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 58 - "_exchange_worker_frame"
Cohesion: 0.23
Nodes (13): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_finish(), mutate(), a2a_get(), a2a_message() (+5 more)

### Community 59 - "BuildInfoTests"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 60 - "BuildInfoPackagingTests"
Cohesion: 0.24
Nodes (8): _ensure_worker_state_dir(), process_start_ticks(), set_worker_service_active(), _set_worker_stopping(), _worker_paths(), worker_service_active(), worker_service_state(), _worker_stopping()

### Community 62 - "sign-candidate"
Cohesion: 0.26
Nodes (7): a2a_record_outcome(), cmd_a2a_stats(), delegations_path(), ledger_append(), read_delegations(), A2AHostTests, make_task()

### Community 63 - "electron-builder.config.js"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 65 - "pairing.py"
Cohesion: 0.15
Nodes (13): Compute Relay, Connect a coding agent, Contributing, Install v0.2.17, License, Local AI text handoff — source preview, Preview transport, Public release v0.2.6 (+5 more)

### Community 66 - ".test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts"
Cohesion: 0.24
Nodes (4): list_pairing_requests(), PairingAnnouncement, parse_pairing_record(), WindowsPairingAnnouncementTests

### Community 67 - "HostStatusTransportTests"
Cohesion: 0.33
Nodes (7): connect_verified(), _inside(), _loopback_up(), owner_uid(), _peer_uid(), _receive_fd(), serve()

### Community 68 - "_Forward"
Cohesion: 0.20
Nodes (11): agent_execute(), checkout_state(), git_output(), local_research(), ollama_chat(), pulse(), ollama_models(), parse_agent_action() (+3 more)

### Community 69 - "sandbox_policy.py"
Cohesion: 0.17
Nodes (8): archive, assert, crypto, { extractFile }, fs, manifest, packaged, path

### Community 70 - "with"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 71 - "Launch blockers and fixes"
Cohesion: 0.18
Nodes (11): arch, runner, target, package, include, environment, runs-on, strategy (+3 more)

### Community 72 - "Product"
Cohesion: 0.18
Nodes (11): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, 8. Select an existing Linux system utility (+3 more)

### Community 74 - "Implementation decisions for the remaining work"
Cohesion: 0.20
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 75 - "setup.sh"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 76 - "Implementation decisions for the remaining work"
Cohesion: 0.39
Nodes (4): inference_request(), validate_result(), _model_id(), _submit_payload()

### Community 77 - "setup.sh"
Cohesion: 0.25
Nodes (5): _mac_remote_login_setup(), _mac_worker_command(), ssh_server_ready(), _write_launch_agent(), Observed evidence from this work

### Community 78 - "Repository guidance"
Cohesion: 0.36
Nodes (5): config_directory(), config_path(), _is_windows(), ssh_directory(), PlatformPathsTests

### Community 79 - "Compute Relay Worker protocol v1"
Cohesion: 0.31
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 80 - "Compute Relay Worker protocol v1"
Cohesion: 0.22
Nodes (6): { execFileSync }, fs, linuxExtraResources, path, protectRelayResources(), releaseKeyring

### Community 81 - "package"
Cohesion: 0.22
Nodes (9): Distribution and release evidence, Fix checkpoint — 18 December, Harness2 evaluation, Launch blockers and fixes, Linux installation and recovery, Local AI and agent handoff, Pairing and authorization, Parallel implementation checkpoint (+1 more)

### Community 82 - "include"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 83 - "Task 3 fix report: Linux Worker identity and credentials"
Cohesion: 0.32
Nodes (3): _Forward, _handle_fd(), handle()

### Community 85 - "._state"
Cohesion: 0.25
Nodes (8): scripts, build:linux, build:mac, build:win, stage:runtime:linux, stage:runtime:mac, stage:runtime:win, start

### Community 86 - "SearchResults"
Cohesion: 0.25
Nodes (8): run, windows-package, defaults, working-directory, defaults, environment, runs-on, timeout-minutes

### Community 87 - "PairingAnnouncement"
Cohesion: 0.39
Nodes (8): steps, steps, if, name, run, shell, uses, steps

### Community 88 - "scripts"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 89 - "code-review-2026-12-03.md"
Cohesion: 0.25
Nodes (8): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Evaluation assignments and run record, First evaluation result, Google Harness2 workflow, Role-reconcile follow-up — 2026-12-19

### Community 90 - "start_role"
Cohesion: 0.25
Nodes (8): Completion order and scope decisions, Compute Relay master plan and implementation tracker, Current text handoff contract, Dependency ownership, Earlier source review and remaining requirements, Planning and tracking rules, Release and pilot evidence, What the user does

### Community 91 - "SetupOperations"
Cohesion: 0.25
Nodes (8): Current evidence, Decisions for implementation, Execution sequence, How to resume and track work, How to test each change, Implementation tracker, Luna handoff, Parallel work rules

### Community 92 - "scripts"
Cohesion: 0.25
Nodes (8): Evidence needed to close the work, First work session, Implementation decisions for the remaining work, Linux setup and upgrades, Pairing, permissions and recovery, Private local inference, Receipts and real agent clients, Trusted installation and release

### Community 93 - "Getting started with the v0.2.14 source preview"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 95 - "steps"
Cohesion: 0.43
Nodes (4): Handler, parse_process_lines(), process_snapshot(), run_cmd()

### Community 96 - "2. Qualify the installed candidate"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 99 - "._package_commands"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 100 - "FakeModel"
Cohesion: 0.29
Nodes (7): nsis, allowToChangeInstallationDirectory, createDesktopShortcut, createStartMenuShortcut, oneClick, perMachine, runAfterFinish

### Community 101 - "Work queue"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 102 - "Delivery and verification"
Cohesion: 0.29
Nodes (7): signed_candidate, on, workflow_dispatch, default, description, type, inputs

### Community 104 - "._package_commands"
Cohesion: 0.33
Nodes (3): _prepare_ssh_runtime(), setup_worker_plan(), start_worker()

### Community 108 - "Worker isolation requirement"
Cohesion: 0.33
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 109 - "Antigravity sessions (compute-relay)"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 110 - "Compute Relay short"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 111 - "Compute Relay Short, version 2"
Cohesion: 0.33
Nodes (6): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Set up Codex on a Mac, Try a Linux test run

### Community 112 - "_read_sshd_config_xattrs"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 115 - ".test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 117 - "Compute Relay Short, version 2"
Cohesion: 0.40
Nodes (5): Build the status path and text handoff, Contracts to freeze in RLY-03, Establish the baseline, Validate and deliver, Work queue

### Community 118 - "_read_sshd_config_xattrs"
Cohesion: 0.40
Nodes (5): Decisions that still need evidence, Delivery and verification, Launch checklist, Release decision, Test ownership

### Community 123 - ".test_effective_sshd_policy_is_checked_including_accepted_environment"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 124 - ".test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 125 - ".test_stop_disables_and_stops_fixed_unit_across_systemd_states"
Cohesion: 0.50
Nodes (4): Coordinate changes and recover, Decide the action for each component, Determine what is needed, Setup contract

### Community 126 - ".test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts"
Cohesion: 0.50
Nodes (4): Deferred acceptance, Deferred capabilities, Required for this milestone, Security and deferred work

### Community 129 - ".test_stop_disables_and_stops_fixed_unit_across_systemd_states"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

## Knowledge Gaps
- **37 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay master plan and implementation tracker` connect `start_role` to `json`, `electron-builder.config.js`, `Product`, `package`, `code-review-2026-12-03.md`, `SetupOperations`, `scripts`, `_read_sshd_config_xattrs`, `.test_stop_disables_and_stops_fixed_unit_across_systemd_states`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`?**
  _High betweenness centrality (0.075) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0727927927927928 - nodes in this community are weakly interconnected._
- **Why does `Compute Relay no-terminal setup` connect `lifecycle.py` to `shutil`, `ProtocolError`, `electron-builder.config.js`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `re` to `Sandbox`, `setup.sh`, `test_desktop_backend_lifecycle.py`, `Compute Relay short`, `.test_worker_refresh_gate_uses_the_private_task_socket`, `.test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions`, `.test_stop_disables_and_stops_fixed_unit_across_systemd_states`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`, `stage-python-runtime-windows.ps1`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Should `lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04081632653061224 - nodes in this community are weakly interconnected._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.06471631205673758 - nodes in this community are weakly interconnected._