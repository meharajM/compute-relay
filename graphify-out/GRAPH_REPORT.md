# Graph Report - compute-relay  (2026-12-18)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 2003 nodes · 4885 edges · 140 communities (102 shown, 38 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 244 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1d7eabba`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- validate_ed25519_public_key
- CredentialStore
- doctor.py
- .handle
- task_socket.py
- doctor.py
- WorkerLifecycleTests
- discovery.py
- DesktopBackendSecurityTests
- os
- with
- DesktopBackendSecurityTests
- TaskWorkspaceStorageTests
- worker_protocol.py
- compute_relay_worker.py
- a2a_record_outcome
- mcp_server
- run_process
- .do_POST
- worker_protocol.py
- release_update.py
- validate_ed25519_public_key
- worker_service_main
- MagnitudeBackend
- fetch_local_agent_branch
- test_host_inference.py
- TaskService
- a2a_record_outcome
- WorkerAgentFailureTests
- subprocess
- Compute Relay
- sandbox_policy.py
- ProtocolError
- sandbox_runtime.py
- DesktopBackendSecurityTests
- read_json_object
- release_update.py
- lifecycle.py
- main
- Compute Relay master plan and implementation tracker
- Compute Relay • Mac lead agent and Linux model handoff
- server.py
- Compute Relay
- single-install-setup.md
- Compute Relay host and worker operating model
- Compute Relay resource sharing between a Mac and a Linux Worker
- worker_is_running
- Compute Relay security implementation plan
- FakeTaskCgroup
- Compute Relay master plan
- WorkerBeacon
- task_socket.py
- accessibility.py
- release
- a2a_run
- integrate_agent
- TaskCgroup
- HostStatusTransportTests
- A2AHandler
- validate_worker_sandbox
- .test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts
- .test_closed_stdio_wait_does_not_busy_spin
- Product
- .test_worker_credential_enrollment_ensures_then_adds_and_saves_only_server_metadata
- Sandbox functional completion
- setup.sh
- Compute Relay UI Design System
- Compute Relay Worker protocol v1
- Repository guidance
- Repository guidance
- re
- code-review-2026-12-03.md
- discovery.py
- voice.py
- Hardware acceptance and test procedures
- Compute Relay discovery and publishing
- Compute Relay model handoff
- Response
- main
- HostKeyShare
- run_process
- CgroupV2Tests
- Getting started with the v0.2.14 source preview
- Compute Relay project review, 13 December 2026
- SetupTests
- Local inference fixture
- a2a_read_task
- Antigravity sessions (compute-relay)
- stage-python-runtime.sh
- Compute Relay short
- Compute Relay Short, version 2
- worker.sh
- PackagingConfigTests
- after-install.sh
- _read_sshd_config_xattrs
- after-install.sh
- .test_effective_sshd_policy_is_checked_including_accepted_environment
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- .test_stop_disables_and_stops_fixed_unit_across_systemd_states
- .test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts
- Installation case catalog
- BuildInfoPackagingTests
- Compute Relay project review, 13 December 2026
- set_worker_service_active
- default_config
- mcp_server
- pairing_transfer.py
- _linux_credential_helper
- json
- lifecycle.py
- set_worker_service_active
- start_worker
- host_inference.py
- worker_protocol.py
- Launch blockers and fixes
- BuildInfoTests
- _Forward
- PairingAnnouncement
- CgroupRoot
- Work queue
- FakeModel
- Setup contract
- _write_launch_agent
- _ShareHTTPServer
- SetupUITests
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- worker.sh
- after-install.sh

## God Nodes (most connected - your core abstractions)
1. `LinuxWorkerHelperTests` - 52 edges
2. `DesktopBackendSecurityTests` - 50 edges
3. `ComputeRelayTests` - 41 edges
4. `request_worker()` - 41 edges
5. `Compute Relay no-terminal setup` - 37 edges
6. `Sandbox` - 34 edges
7. `CredentialStore` - 33 edges
8. `validate_ed25519_public_key()` - 33 edges
9. `ProtocolError` - 32 edges
10. `CredentialError` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Linux installation and recovery` --references--> `install_packages()`  [INFERRED]
  plans/single-install-setup.md → packaging/linux/worker_helper.py
- `Build the status path and text handoff` --references--> `integrate_agent()`  [INFERRED]
  plans/single-install-setup.md → app/relay_app.py
- `Previous checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Observed evidence from this work` --references--> `_write_launch_agent()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (140 total, 38 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.07
Nodes (13): parse_pairing_record(), canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value() (+5 more)

### Community 1 - "validate_ed25519_public_key"
Cohesion: 0.05
Nodes (27): check_ai_readiness(), _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup(), _pkexec(), _run() (+19 more)

### Community 2 - "CredentialStore"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 3 - "doctor.py"
Cohesion: 0.06
Nodes (9): MagnitudeBackend, _stream_lines(), worker_service_main(), FragmentedResponse, MagnitudeBackendTests, backend(), Response, WorkerServiceStatusOnlyTests (+1 more)

### Community 4 - ".handle"
Cohesion: 0.09
Nodes (6): Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests, run()

### Community 5 - "task_socket.py"
Cohesion: 0.10
Nodes (16): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing(), _private_file() (+8 more)

### Community 6 - "doctor.py"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 8 - "discovery.py"
Cohesion: 0.05
Nodes (38): 0.2.14 end-to-end release acceptance — 2026-12-09, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop updater — 2026-12-09, Discovery and video — 2026-12-16 (+30 more)

### Community 9 - "DesktopBackendSecurityTests"
Cohesion: 0.11
Nodes (9): inspect_build(), _open_file(), _unique_object(), _validate(), generate(), git(), main(), BuildInfoTests (+1 more)

### Community 11 - "with"
Cohesion: 0.14
Nodes (25): a2a_all_tasks(), a2a_card(), a2a_decide(), a2a_directory(), a2a_list(), a2a_lock(), a2a_models(), a2a_now() (+17 more)

### Community 12 - "DesktopBackendSecurityTests"
Cohesion: 0.12
Nodes (20): list_pairing_requests(), _linux_credential_helper(), a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), approve_worker_pairing(), _config() (+12 more)

### Community 13 - "TaskWorkspaceStorageTests"
Cohesion: 0.20
Nodes (22): a2a_record_decision(), a2a_response(), cmd_a2a_dispatch(), cmd_exec(), cmd_local_agent(), cmd_project(), cmd_run(), cmd_status() (+14 more)

### Community 14 - "worker_protocol.py"
Cohesion: 0.12
Nodes (19): get_local_ip(), apply_mode(), apply_runtime(), apply_setup(), Handler, installed_clients(), persist_role_state(), review_runtime() (+11 more)

### Community 15 - "compute_relay_worker.py"
Cohesion: 0.15
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 16 - "a2a_record_outcome"
Cohesion: 0.15
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 18 - "run_process"
Cohesion: 0.09
Nodes (5): cmd_inference(), cmd_init(), main(), ComputeRelayTests, write()

### Community 19 - ".do_POST"
Cohesion: 0.19
Nodes (16): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), change_inference_access(), _check_owned_entry(), _update_codex_toml(), _update_json() (+8 more)

### Community 20 - "worker_protocol.py"
Cohesion: 0.22
Nodes (15): _open(), running(), _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage() (+7 more)

### Community 21 - "release_update.py"
Cohesion: 0.15
Nodes (12): _Task, emit(), _check_raw_depth(), _check_structure(), _finite_float(), _load_credential(), _load_trusted_module(), _load_worker_credentials() (+4 more)

### Community 22 - "validate_ed25519_public_key"
Cohesion: 0.17
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 24 - "MagnitudeBackend"
Cohesion: 0.18
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 26 - "test_host_inference.py"
Cohesion: 0.10
Nodes (21): jobs, sandbox-linux, unittest, os, name, runs-on, steps, id (+13 more)

### Community 27 - "TaskService"
Cohesion: 0.16
Nodes (13): API_ROUTES, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), getPythonBin(), getRelayRoot(), installDesktopUpdate(), installedBuildIdentity() (+5 more)

### Community 28 - "a2a_record_outcome"
Cohesion: 0.16
Nodes (8): _allowed_url(), download_deb(), fetch_deb_offer(), _open(), _SafeRedirect, _unique(), verify_deb_offer(), MagnitudeReleaseTests

### Community 29 - "WorkerAgentFailureTests"
Cohesion: 0.26
Nodes (4): HostKeyShare, PairingReview, host_public_key(), PairingTransferTests

### Community 30 - "subprocess"
Cohesion: 0.17
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 31 - "Compute Relay"
Cohesion: 0.21
Nodes (3): validate_ed25519_public_key(), worker_status(), host_public_key()

### Community 32 - "sandbox_policy.py"
Cohesion: 0.23
Nodes (4): parse_request_frame(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 33 - "ProtocolError"
Cohesion: 0.16
Nodes (10): available_tools(), discover_project(), git_value(), host_role_ready(), load_config(), mcp_server(), dispatch_tool(), finish_tool() (+2 more)

### Community 34 - "sandbox_runtime.py"
Cohesion: 0.11
Nodes (19): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Compute Relay, Connect a coding agent, Contributing, Install v0.2.17 (+11 more)

### Community 36 - "DesktopBackendSecurityTests"
Cohesion: 0.17
Nodes (7): get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon, AndroidWorkerTests, WorkerBeaconLifecycleTests

### Community 37 - "read_json_object"
Cohesion: 0.19
Nodes (7): fetch_host_key(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request(), _ShareHandler

### Community 38 - "release_update.py"
Cohesion: 0.14
Nodes (5): cmd_browser_mcp(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 39 - "lifecycle.py"
Cohesion: 0.28
Nodes (16): clear_job(), create_worktree(), create_worktree_locked(), job_lock(), list_directory(), local_research(), main(), ollama_models() (+8 more)

### Community 40 - "main"
Cohesion: 0.19
Nodes (11): ai_runtime_offer(), bind_runtime_owner(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), runtime_binding(), _runtime_binding_action(), setup_worker_plan() (+3 more)

### Community 41 - "Compute Relay master plan and implementation tracker"
Cohesion: 0.14
Nodes (4): _launch_in_cgroup(), launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 42 - "Compute Relay • Mac lead agent and Linux model handoff"
Cohesion: 0.27
Nodes (5): SetupOperations, run(), SetupOperationsTests, apply(), inspect()

### Community 43 - "server.py"
Cohesion: 0.17
Nodes (8): acquire(), release(), _host_name(), load_saved_role(), main(), _exchange_worker_frame(), host_target_ready(), messages()

### Community 44 - "Compute Relay"
Cohesion: 0.17
Nodes (3): notify_systemd_ready(), _run_bounded_credential_helper(), WorkerLifecycleTests

### Community 45 - "single-install-setup.md"
Cohesion: 0.20
Nodes (8): _credential_id_from_argv(), dispatch_request(), _error_response(), main(), _read_request_frame(), _sample_worker_status(), _unauthorized(), _write_response()

### Community 46 - "Compute Relay host and worker operating model"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 47 - "Compute Relay resource sharing between a Mac and a Linux Worker"
Cohesion: 0.15
Nodes (13): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+5 more)

### Community 48 - "worker_is_running"
Cohesion: 0.13
Nodes (15): Acceptance checklist, Compute Relay host and worker operating model, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview, Pairing, security, and tunnels (+7 more)

### Community 49 - "Compute Relay security implementation plan"
Cohesion: 0.27
Nodes (9): connect_verified(), _handle_fd(), _inside(), handle(), _loopback_up(), owner_uid(), _peer_uid(), _receive_fd() (+1 more)

### Community 50 - "FakeTaskCgroup"
Cohesion: 0.23
Nodes (4): cmd_gpu(), request_worker(), HostInferenceTests, exchange()

### Community 51 - "Compute Relay master plan"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 52 - "WorkerBeacon"
Cohesion: 0.24
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 53 - "task_socket.py"
Cohesion: 0.14
Nodes (5): AccessibilityIntegrationTests, call(), request_start(), SetupUITests, request()

### Community 56 - "a2a_run"
Cohesion: 0.27
Nodes (7): a2a_record_outcome(), cmd_a2a_stats(), delegations_path(), ledger_append(), read_delegations(), A2AHostTests, make_task()

### Community 57 - "integrate_agent"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 59 - "HostStatusTransportTests"
Cohesion: 0.15
Nodes (13): 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, B1 · Freeze one configuration, B2 · Compare like with like, B3 · Measurement definitions and decision, Execution order and safeguards, First execution — 17 December 2026, 05:10–05:12 UTC, First session checklist (+5 more)

### Community 60 - "A2AHandler"
Cohesion: 0.20
Nodes (6): _prepare_ssh_runtime(), setup_worker(), start_worker(), _wait_worker_active(), worker_is_running(), worker_service_state()

### Community 61 - "validate_worker_sandbox"
Cohesion: 0.27
Nodes (11): a2a_cancel(), mutate(), mutate(), a2a_finish(), mutate(), a2a_get(), a2a_message(), a2a_read_task() (+3 more)

### Community 62 - ".test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts"
Cohesion: 0.21
Nodes (7): build_gpu_status(), collect_gpu_devices(), gpu_name(), parse_lspci(), sysfs_int(), sysfs_text(), validate_agent_request()

### Community 63 - ".test_closed_stdio_wait_does_not_busy_spin"
Cohesion: 0.26
Nodes (6): emit_event(), group_exists(), priority_command(), run_process(), TailCapture, terminate_group()

### Community 64 - "Product"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 65 - ".test_worker_credential_enrollment_ensures_then_adds_and_saves_only_server_metadata"
Cohesion: 0.31
Nodes (7): _ensure_worker_state_dir(), process_start_ticks(), set_worker_service_active(), _set_worker_stopping(), _worker_paths(), worker_service_active(), _worker_stopping()

### Community 68 - "Compute Relay UI Design System"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 69 - "Compute Relay Worker protocol v1"
Cohesion: 0.22
Nodes (8): agent_execute(), agent_path(), execute_agent_action(), ollama_chat(), pulse(), parse_agent_action(), send_heartbeat(), worktree_listing()

### Community 70 - "Repository guidance"
Cohesion: 0.31
Nodes (6): cancel_all_jobs(), cancel_job(), job_directory(), job_paths(), process_start_ticks(), record_job()

### Community 71 - "Repository guidance"
Cohesion: 0.20
Nodes (10): INSTALL-01 · Clean installation and startup, INSTALL-02 · Reuse, drift and partial installation, INSTALL-03 · Interruption and recovery, INSTALL-04 · Trust and isolation, INSTALL-05 · Reachability and lifetime, INSTALL-06 · AI acquisition and handoff, INSTALL-07 · Updates, migration and removal, INSTALL-08 · Roles, accounts and agent clients (+2 more)

### Community 72 - "re"
Cohesion: 0.20
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 74 - "discovery.py"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 75 - "voice.py"
Cohesion: 0.36
Nodes (5): inference_request(), validate_result(), _model_id(), _submit_payload(), _is_uuid4()

### Community 76 - "Hardware acceptance and test procedures"
Cohesion: 0.31
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 77 - "Compute Relay discovery and publishing"
Cohesion: 0.22
Nodes (9): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, Implementation order (+1 more)

### Community 78 - "Compute Relay model handoff"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 79 - "Response"
Cohesion: 0.29
Nodes (4): _mac_remote_login_setup(), _mac_worker_command(), ssh_server_ready(), _write_launch_agent()

### Community 80 - "main"
Cohesion: 0.46
Nodes (5): _directory(), _encode(), _peer(), _receive(), request_task_service()

### Community 81 - "HostKeyShare"
Cohesion: 0.25
Nodes (4): linuxExtraResources, protectRelayResources(), releaseKeyring, version

### Community 82 - "run_process"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 83 - "CgroupV2Tests"
Cohesion: 0.25
Nodes (8): Completion order and scope decisions, Compute Relay master plan and implementation tracker, Current text handoff contract, Dependency ownership, Earlier source review and remaining requirements, Planning and tracking rules, Release and pilot evidence, What the user does

### Community 84 - "Getting started with the v0.2.14 source preview"
Cohesion: 0.25
Nodes (8): Current evidence, Decisions for implementation, Execution sequence, How to resume and track work, How to test each change, Implementation tracker, Luna handoff, Parallel work rules

### Community 85 - "Compute Relay project review, 13 December 2026"
Cohesion: 0.25
Nodes (8): Distribution and release evidence, Harness2 evaluation, Launch blockers and fixes, Linux installation and recovery, Local AI and agent handoff, Pairing and authorization, Parallel implementation checkpoint, Review outcome

### Community 86 - "SetupTests"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 87 - "Local inference fixture"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 88 - "a2a_read_task"
Cohesion: 0.29
Nodes (3): _linux_helper(), _remove_managed_ssh_keys(), stop_worker()

### Community 91 - "Compute Relay short"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 92 - "Compute Relay Short, version 2"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 93 - "worker.sh"
Cohesion: 0.29
Nodes (7): run, package, defaults, environment, runs-on, timeout-minutes, working-directory

### Community 94 - "PackagingConfigTests"
Cohesion: 0.29
Nodes (7): arch, runner, target, include, strategy, fail-fast, matrix

### Community 95 - "after-install.sh"
Cohesion: 0.29
Nodes (7): signed_candidate, default, description, type, True, workflow_dispatch, inputs

### Community 96 - "_read_sshd_config_xattrs"
Cohesion: 0.29
Nodes (7): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Evaluation assignments and run record, First evaluation result, Google Harness2 workflow

### Community 102 - ".test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 103 - "Installation case catalog"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 104 - "BuildInfoPackagingTests"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 105 - "Compute Relay project review, 13 December 2026"
Cohesion: 0.47
Nodes (6): steps, steps, if, name, run, uses

### Community 106 - "set_worker_service_active"
Cohesion: 0.33
Nodes (6): 2. Qualify the installed candidate, Combined failures and retest rules, M · Establish a direct Linux model baseline, One-install acceptance, P · Source, packages and recovery, S · Verify Linux service isolation

### Community 107 - "default_config"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 110 - "_linux_credential_helper"
Cohesion: 0.40
Nodes (5): checked_branch(), checked_repo_url(), checkout_state(), clone_project(), git_output()

### Community 111 - "json"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 112 - "lifecycle.py"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 113 - "set_worker_service_active"
Cohesion: 0.40
Nodes (5): 1. Establish the baseline without changing it, N1 · Linux console and hardware inventory, N2 · Reconcile package, files and running service on Linux, N3 · Isolate the network failure, N4 · Authenticate the existing pairing from the Mac

### Community 114 - "start_worker"
Cohesion: 0.40
Nodes (5): 3. Pair, authorize and complete a real handoff, A · Prove the owner controls access, D · Discover capabilities in a fresh agent session, J · Run the same task through three clients, timeout()

### Community 115 - "host_inference.py"
Cohesion: 0.40
Nodes (5): Build the status path and text handoff, Contracts to freeze in RLY-03, Establish the baseline, Validate and deliver, Work queue

### Community 116 - "worker_protocol.py"
Cohesion: 0.40
Nodes (5): Decisions that still need evidence, Delivery and verification, Launch checklist, Release decision, Test ownership

### Community 122 - "PairingAnnouncement"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 123 - "CgroupRoot"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 124 - "Work queue"
Cohesion: 0.50
Nodes (4): 6. Record the result and restore the machines, C1 · Acceptance decision, C2 · Cleanup and recovery, Run record

### Community 125 - "FakeModel"
Cohesion: 0.50
Nodes (4): Coordinate changes and recover, Decide the action for each component, Determine what is needed, Setup contract

### Community 126 - "Setup contract"
Cohesion: 0.50
Nodes (4): Deferred acceptance, Deferred capabilities, Required for this milestone, Security and deferred work

### Community 128 - "_ShareHTTPServer"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

## Knowledge Gaps
- **38 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `_write_launch_agent()` connect `Response` to `DesktopBackendSecurityTests`, `WorkerLifecycleTests`, `main`, `discovery.py`, `worker_protocol.py`, `a2a_read_task`, `A2AHandler`?**
  _High betweenness centrality (0.087) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06867088607594937 - nodes in this community are weakly interconnected._
- **Why does `Compute Relay no-terminal setup` connect `discovery.py` to `TaskCgroup`, `.handle`?**
  _High betweenness centrality (0.085) - this node is a cross-community bridge._
- **Should `validate_ed25519_public_key` be split into smaller, more focused modules?**
  _Cohesion score 0.05136986301369863 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `mcp_server` to `worker.sh`, `_read_sshd_config_xattrs`, `.test_effective_sshd_policy_is_checked_including_accepted_environment`, `WorkerLifecycleTests`, `.test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions`, `discovery.py`, `.test_stop_disables_and_stops_fixed_unit_across_systemd_states`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`, `Implementation tracker`, `task_socket.py`?**
  _High betweenness centrality (0.079) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Should `doctor.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06183574879227053 - nodes in this community are weakly interconnected._