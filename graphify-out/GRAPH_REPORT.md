# Graph Report - compute-relay  (2026-12-18)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 2068 nodes · 4985 edges · 136 communities (101 shown, 35 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 246 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3923c97e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- CredentialStore
- worker_helper.py
- lifecycle.py
- shutil
- task_socket.py
- json
- Sandbox
- Compute Relay no-terminal setup
- env
- pairing.py
- read_json_object
- magnitude_release.py
- MagnitudeBackend
- compute_handoff.py
- LinuxWorkerHelperTests
- relay_app.py
- TaskWorkspaceStorageTests
- ComputeRelayTests
- release_update.py
- validate_ed25519_public_key
- worker_protocol.py
- .do_POST
- DesktopBackendSecurityTests
- discovery.py
- os
- relay_browser.py
- steps
- WorkerAgentFailureTests
- HostScanner
- .handle
- ProtocolError
- main.js
- worker_is_running
- HostKeyShare
- default_config
- parse_request_frame
- Compute Relay
- mcp_server
- build-identity.test.js
- Hardware acceptance and test procedures
- pairing_transfer.py
- package.json
- build
- single-install-setup.md
- task_service.py
- Compute Relay host and worker operating model
- Compute Relay resource sharing between a Mac and a Linux Worker
- hashlib
- FakeTaskCgroup
- magnitude_broker.py
- CgroupV2Tests
- SetupOperationsTests
- request_worker
- env
- server.py
- TaskCgroup
- A2AHostTests
- _exchange_worker_frame
- BuildInfoTests
- BuildInfoPackagingTests
- verify-build.js
- sign-candidate
- A2AHandler
- electron-builder.config.js
- Installation case catalog
- .test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts
- HostStatusTransportTests
- ._systemd_output
- sandbox_policy.py
- Implementation order
- Launch blockers and fixes
- Product
- with
- Compute Relay master plan and implementation tracker
- Implementation tracker
- Implementation decisions for the remaining work
- setup.sh
- Repository guidance
- Compute Relay UI Design System
- Compute Relay Worker protocol v1
- package
- include
- signed_candidate
- Google Harness2 workflow
- ._state
- PackagingConfigTests
- PairingAnnouncement
- _Forward
- _ShareHTTPServer
- start_role
- SetupOperations
- scripts
- Getting started with the v0.2.14 source preview
- Compute Relay discovery and publishing
- steps
- Compute Relay model handoff
- Compute Relay project review, 13 December 2026
- render.cjs
- 3. Pair, authorize and complete a real handoff
- Work queue
- Delivery and verification
- test_desktop_backend_lifecycle.py
- ._package_commands
- FakeModel
- SetupTests
- voice.py
- Worker isolation requirement
- Antigravity sessions (compute-relay)
- 5. Measure the Linux device and the user experience
- Setup contract
- Security and deferred work
- stage-python-runtime.sh
- Local inference fixture
- Compute Relay short
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- worker.sh
- after-install.sh
- .test_effective_sshd_policy_is_checked_including_accepted_environment
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- .test_stop_disables_and_stops_fixed_unit_across_systemd_states
- .test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts
- .test_worker_refresh_gate_uses_the_private_task_socket
- _read_sshd_config_xattrs
- worker.sh
- after-install.sh
- .test_effective_sshd_policy_is_checked_including_accepted_environment
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions

## God Nodes (most connected - your core abstractions)
1. `LinuxWorkerHelperTests` - 52 edges
2. `DesktopBackendSecurityTests` - 50 edges
3. `ComputeRelayTests` - 41 edges
4. `request_worker()` - 41 edges
5. `Compute Relay no-terminal setup` - 41 edges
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

## Communities (136 total, 35 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.07
Nodes (12): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+4 more)

### Community 1 - "CredentialStore"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 2 - "worker_helper.py"
Cohesion: 0.07
Nodes (21): _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup(), _pkexec(), _run(), _runtime() (+13 more)

### Community 3 - "lifecycle.py"
Cohesion: 0.06
Nodes (14): cmd_browser_mcp(), cmd_inference(), cmd_init(), default_config(), fetch_local_agent_branch(), main(), mcp_server(), dispatch_tool() (+6 more)

### Community 4 - "shutil"
Cohesion: 0.09
Nodes (6): Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests, run()

### Community 5 - "task_socket.py"
Cohesion: 0.05
Nodes (42): 0.2.14 end-to-end release acceptance — 2026-12-09, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop archive consistency — 2026-12-18, Desktop relaunch loop — 2026-12-18 (+34 more)

### Community 6 - "json"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 8 - "Compute Relay no-terminal setup"
Cohesion: 0.12
Nodes (15): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing(), _private_file() (+7 more)

### Community 9 - "env"
Cohesion: 0.13
Nodes (20): _open_file(), _open(), running(), _Argument, _export_filter(), task_policy(), _bubblewrap_path(), _create_task_workspace_locked() (+12 more)

### Community 10 - "pairing.py"
Cohesion: 0.11
Nodes (11): get_ssh_fingerprint(), list_pairing_requests(), ssh_host_key_path(), _directory(), _encode(), _peer(), _receive(), request_task_service() (+3 more)

### Community 11 - "read_json_object"
Cohesion: 0.10
Nodes (8): MagnitudeBackend, _stream_lines(), check_ai_readiness(), FragmentedResponse, MagnitudeBackendTests, backend(), Response, AIReadinessTests

### Community 12 - "magnitude_release.py"
Cohesion: 0.13
Nodes (23): _linux_credential_helper(), a2a_limits(), a2a_run_task(), a2a_workspace(), approve_worker_pairing(), change_inference_access(), _config(), enroll_worker_credential() (+15 more)

### Community 13 - "MagnitudeBackend"
Cohesion: 0.12
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 14 - "compute_handoff.py"
Cohesion: 0.18
Nodes (24): a2a_record_decision(), a2a_response(), cmd_a2a_dispatch(), cmd_exec(), cmd_local_agent(), cmd_project(), cmd_run(), cmd_status() (+16 more)

### Community 15 - "LinuxWorkerHelperTests"
Cohesion: 0.14
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 17 - "TaskWorkspaceStorageTests"
Cohesion: 0.12
Nodes (5): _normalize_host_public_key(), prepare_worker_pairing_review(), validate_ed25519_public_key(), worker_status(), host_public_key()

### Community 18 - "ComputeRelayTests"
Cohesion: 0.14
Nodes (4): inspect_build(), _unique_object(), BuildInfoTests, BuildInfoPackagingTests

### Community 19 - "release_update.py"
Cohesion: 0.14
Nodes (16): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _load_credential(), _load_trusted_module(), _load_worker_credentials() (+8 more)

### Community 20 - "validate_ed25519_public_key"
Cohesion: 0.12
Nodes (14): get_local_ip(), ai_runtime_offer(), apply_runtime(), Handler, installed_clients(), review_runtime(), review_setup(), _role_is_running() (+6 more)

### Community 21 - "worker_protocol.py"
Cohesion: 0.24
Nodes (20): a2a_run(), agent_execute(), clear_job(), create_worktree(), create_worktree_locked(), is_termux(), job_lock(), job_paths() (+12 more)

### Community 22 - ".do_POST"
Cohesion: 0.14
Nodes (10): _validate(), create(), digest(), names(), verify(), generate(), git(), main() (+2 more)

### Community 23 - "DesktopBackendSecurityTests"
Cohesion: 0.13
Nodes (18): API_ROUTES, { app, autoUpdater, BrowserWindow, dialog, ipcMain }, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), crypto, fs, getPythonBin() (+10 more)

### Community 24 - "discovery.py"
Cohesion: 0.17
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 25 - "os"
Cohesion: 0.15
Nodes (9): available_tools(), cmd_gpu(), host_role_ready(), host_target_ready(), load_config(), monitor_host_role(), request_worker(), HostInferenceTests (+1 more)

### Community 26 - "relay_browser.py"
Cohesion: 0.10
Nodes (22): jobs, sandbox-linux, unittest, os, name, on, pull_request, push (+14 more)

### Community 29 - "HostScanner"
Cohesion: 0.15
Nodes (13): watch_desktop_parent(), acquire(), release(), worker_is_running(), apply_mode(), apply_setup(), load_saved_role(), main() (+5 more)

### Community 30 - ".handle"
Cohesion: 0.18
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 31 - "ProtocolError"
Cohesion: 0.12
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 33 - "worker_is_running"
Cohesion: 0.20
Nodes (11): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _check_owned_entry(), _update_codex_toml(), _update_json() (+3 more)

### Community 34 - "HostKeyShare"
Cohesion: 0.13
Nodes (6): install_desktop_repair(), install_desktop_update(), _linux_helper(), notify_systemd_ready(), _trusted_pkexec(), WorkerLifecycleTests

### Community 35 - "default_config"
Cohesion: 0.20
Nodes (4): parse_request_frame(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 36 - "parse_request_frame"
Cohesion: 0.16
Nodes (8): _allowed_url(), download_deb(), fetch_deb_offer(), _open(), _SafeRedirect, _unique(), verify_deb_offer(), MagnitudeReleaseTests

### Community 37 - "Compute Relay"
Cohesion: 0.18
Nodes (5): _Task, TaskService, emit(), _finite_float(), ProtocolError

### Community 38 - "mcp_server"
Cohesion: 0.17
Nodes (20): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_directory(), a2a_finish(), mutate(), a2a_get() (+12 more)

### Community 39 - "build-identity.test.js"
Cohesion: 0.26
Nodes (4): HostKeyShare, PairingReview, host_public_key(), PairingTransferTests

### Community 40 - "Hardware acceptance and test procedures"
Cohesion: 0.17
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 41 - "pairing_transfer.py"
Cohesion: 0.11
Nodes (19): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Compute Relay, Connect a coding agent, Contributing, Install v0.2.17 (+11 more)

### Community 42 - "package.json"
Cohesion: 0.24
Nodes (10): _ensure_worker_state_dir(), process_start_ticks(), _remove_managed_ssh_keys(), set_worker_service_active(), _set_worker_stopping(), stop_worker(), _worker_paths(), worker_service_active() (+2 more)

### Community 43 - "build"
Cohesion: 0.14
Nodes (14): a2a_card(), a2a_cpu_info(), a2a_models(), build_gpu_status(), bytes_to_mib(), collect_gpu_devices(), gpu_name(), gpu_status() (+6 more)

### Community 44 - "single-install-setup.md"
Cohesion: 0.15
Nodes (8): emit_event(), group_exists(), pulse(), priority_command(), run_process(), send_heartbeat(), TailCapture, terminate_group()

### Community 45 - "task_service.py"
Cohesion: 0.21
Nodes (8): parse_pairing_record(), fetch_host_key(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request(), _ShareHandler

### Community 46 - "Compute Relay host and worker operating model"
Cohesion: 0.26
Nodes (3): SetupOperations, SetupOperationsTests, inspect()

### Community 47 - "Compute Relay resource sharing between a Mac and a Linux Worker"
Cohesion: 0.19
Nodes (13): a2a_all_tasks(), a2a_list(), checked_branch(), checked_repo_url(), checkout_state(), clone_project(), git_output(), list_directory() (+5 more)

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
Cohesion: 0.24
Nodes (4): Architecture, Code review: Worker handoff, Handoff fix token comparison, Compute Relay remote memory and RDMA research

### Community 52 - "SetupOperationsTests"
Cohesion: 0.12
Nodes (16): Acceptance checklist, Compute Relay host and worker operating model, Desktop installation and relaunch flow, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview (+8 more)

### Community 53 - "request_worker"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 54 - "env"
Cohesion: 0.23
Nodes (4): worker_platform(), worker_ssh_port(), WorkerBeacon, WorkerBeaconLifecycleTests

### Community 55 - "server.py"
Cohesion: 0.27
Nodes (9): connect_verified(), _handle_fd(), _inside(), handle(), _loopback_up(), owner_uid(), _peer_uid(), _receive_fd() (+1 more)

### Community 57 - "A2AHostTests"
Cohesion: 0.25
Nodes (7): a2a_record_outcome(), cmd_a2a_stats(), delegations_path(), ledger_append(), read_delegations(), A2AHostTests, make_task()

### Community 58 - "_exchange_worker_frame"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 60 - "BuildInfoPackagingTests"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 61 - "verify-build.js"
Cohesion: 0.15
Nodes (13): 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, B1 · Freeze one configuration, B2 · Compare like with like, B3 · Measurement definitions and decision, Execution order and safeguards, First execution — 17 December 2026, 05:10–05:12 UTC, First session checklist (+5 more)

### Community 62 - "sign-candidate"
Cohesion: 0.18
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 63 - "A2AHandler"
Cohesion: 0.17
Nodes (4): _fingerprint(), _ssh_options(), _exchange_worker_frame(), AndroidWorkerTests

### Community 64 - "electron-builder.config.js"
Cohesion: 0.17
Nodes (8): archive, assert, crypto, { extractFile }, fs, manifest, packaged, path

### Community 65 - "Installation case catalog"
Cohesion: 0.20
Nodes (7): bind_runtime_owner(), install_ai_runtime(), _run_bounded_credential_helper(), runtime_binding(), _runtime_binding_action(), _trusted_linux_helper(), Observed evidence from this work

### Community 67 - "HostStatusTransportTests"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 68 - "._systemd_output"
Cohesion: 0.22
Nodes (5): _prepare_ssh_runtime(), setup_worker(), setup_worker_plan(), start_worker(), _wait_worker_active()

### Community 69 - "sandbox_policy.py"
Cohesion: 0.20
Nodes (6): { execFileSync }, fs, linuxExtraResources, path, protectRelayResources(), releaseKeyring

### Community 70 - "Implementation order"
Cohesion: 0.20
Nodes (10): INSTALL-01 · Clean installation and startup, INSTALL-02 · Reuse, drift and partial installation, INSTALL-03 · Interruption and recovery, INSTALL-04 · Trust and isolation, INSTALL-05 · Reachability and lifetime, INSTALL-06 · AI acquisition and handoff, INSTALL-07 · Updates, migration and removal, INSTALL-08 · Roles, accounts and agent clients (+2 more)

### Community 71 - "Launch blockers and fixes"
Cohesion: 0.20
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 73 - "with"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 74 - "Compute Relay master plan and implementation tracker"
Cohesion: 0.36
Nodes (5): inference_request(), validate_result(), _model_id(), _submit_payload(), _is_uuid4()

### Community 75 - "Implementation tracker"
Cohesion: 0.31
Nodes (5): cancel_all_jobs(), cancel_job(), job_directory(), process_start_ticks(), record_job()

### Community 76 - "Implementation decisions for the remaining work"
Cohesion: 0.22
Nodes (9): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, Implementation order (+1 more)

### Community 77 - "setup.sh"
Cohesion: 0.22
Nodes (9): Distribution and release evidence, Fix checkpoint — 18 December, Harness2 evaluation, Launch blockers and fixes, Linux installation and recovery, Local AI and agent handoff, Pairing and authorization, Parallel implementation checkpoint (+1 more)

### Community 78 - "Repository guidance"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 79 - "Compute Relay UI Design System"
Cohesion: 0.29
Nodes (4): _mac_remote_login_setup(), _mac_worker_command(), ssh_server_ready(), _write_launch_agent()

### Community 81 - "package"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 82 - "include"
Cohesion: 0.25
Nodes (8): Completion order and scope decisions, Compute Relay master plan and implementation tracker, Current text handoff contract, Dependency ownership, Earlier source review and remaining requirements, Planning and tracking rules, Release and pilot evidence, What the user does

### Community 83 - "signed_candidate"
Cohesion: 0.25
Nodes (8): Current evidence, Decisions for implementation, Execution sequence, How to resume and track work, How to test each change, Implementation tracker, Luna handoff, Parallel work rules

### Community 84 - "Google Harness2 workflow"
Cohesion: 0.25
Nodes (8): Evidence needed to close the work, First work session, Implementation decisions for the remaining work, Linux setup and upgrades, Pairing, permissions and recovery, Private local inference, Receipts and real agent clients, Trusted installation and release

### Community 85 - "._state"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 86 - "PackagingConfigTests"
Cohesion: 0.43
Nodes (4): Handler, parse_process_lines(), process_snapshot(), run_cmd()

### Community 87 - "PairingAnnouncement"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 90 - "start_role"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 91 - "SetupOperations"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 92 - "scripts"
Cohesion: 0.29
Nodes (7): run, package, defaults, environment, runs-on, timeout-minutes, working-directory

### Community 93 - "Getting started with the v0.2.14 source preview"
Cohesion: 0.29
Nodes (7): arch, runner, target, include, strategy, fail-fast, matrix

### Community 94 - "Compute Relay discovery and publishing"
Cohesion: 0.29
Nodes (7): signed_candidate, on, workflow_dispatch, default, description, type, inputs

### Community 95 - "steps"
Cohesion: 0.29
Nodes (7): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Evaluation assignments and run record, First evaluation result, Google Harness2 workflow

### Community 101 - "Work queue"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 102 - "Delivery and verification"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 103 - "test_desktop_backend_lifecycle.py"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 104 - "._package_commands"
Cohesion: 0.47
Nodes (6): steps, steps, if, name, run, uses

### Community 105 - "FakeModel"
Cohesion: 0.33
Nodes (6): 2. Qualify the installed candidate, Combined failures and retest rules, M · Establish a direct Linux model baseline, One-install acceptance, P · Source, packages and recovery, S · Verify Linux service isolation

### Community 106 - "SetupTests"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 108 - "Worker isolation requirement"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 110 - "5. Measure the Linux device and the user experience"
Cohesion: 0.40
Nodes (5): 1. Establish the baseline without changing it, N1 · Linux console and hardware inventory, N2 · Reconcile package, files and running service on Linux, N3 · Isolate the network failure, N4 · Authenticate the existing pairing from the Mac

### Community 111 - "Setup contract"
Cohesion: 0.40
Nodes (5): 3. Pair, authorize and complete a real handoff, A · Prove the owner controls access, D · Discover capabilities in a fresh agent session, J · Run the same task through three clients, timeout()

### Community 112 - "Security and deferred work"
Cohesion: 0.40
Nodes (5): Build the status path and text handoff, Contracts to freeze in RLY-03, Establish the baseline, Validate and deliver, Work queue

### Community 113 - "stage-python-runtime.sh"
Cohesion: 0.40
Nodes (5): Decisions that still need evidence, Delivery and verification, Launch checklist, Release decision, Test ownership

### Community 117 - "Compute Relay Short, version 2"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 118 - "_read_sshd_config_xattrs"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 119 - "worker.sh"
Cohesion: 0.50
Nodes (4): 6. Record the result and restore the machines, C1 · Acceptance decision, C2 · Cleanup and recovery, Run record

### Community 120 - "after-install.sh"
Cohesion: 0.50
Nodes (4): Coordinate changes and recover, Decide the action for each component, Determine what is needed, Setup contract

### Community 121 - ".test_effective_sshd_policy_is_checked_including_accepted_environment"
Cohesion: 0.50
Nodes (4): Deferred acceptance, Deferred capabilities, Required for this milestone, Security and deferred work

### Community 125 - ".test_worker_refresh_gate_uses_the_private_task_socket"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

## Knowledge Gaps
- **35 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `_write_launch_agent()` connect `Compute Relay UI Design System` to `task_socket.py`, `Sandbox`, `env`, `package.json`, `env`, `Installation case catalog`, `._systemd_output`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06978253813696851 - nodes in this community are weakly interconnected._
- **Why does `Compute Relay no-terminal setup` connect `task_socket.py` to `shutil`, `CgroupV2Tests`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `relay_app.py` to `Sandbox`, `with`, `2. Qualify the installed candidate`, `AccessibilityIntegrationTests`, `after-install.sh`, `.test_stop_disables_and_stops_fixed_unit_across_systemd_states`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Should `worker_helper.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06766917293233082 - nodes in this community are weakly interconnected._
- **Should `lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0611764705882353 - nodes in this community are weakly interconnected._