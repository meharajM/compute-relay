# Graph Report - compute-relay  (2026-12-19)

## Corpus Check
- 107 files · ~174,686 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 4, .vtt 3, .srt 2)

## Summary
- 2083 nodes · 5044 edges · 136 communities (99 shown, 37 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 247 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `74198ca6`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- CredentialStore
- ComputeRelayTests
- run_process
- shutil
- task_socket.py
- json
- Compute Relay no-terminal setup
- env
- time
- read_json_object
- magnitude_release.py
- MagnitudeBackend
- compute_handoff.py
- LinuxWorkerHelperTests
- relay_app.py
- validate_ed25519_public_key
- BuildInfoTests
- release_update.py
- SetupUITests
- compute_relay_worker.py
- hashlib
- DesktopBackendSecurityTests
- ComputeRelayTests
- os
- relay_browser.py
- DesktopBackendSecurityTests
- WorkerAgentFailureTests
- worker_is_running
- .handle
- main
- main.js
- HostKeyShare
- WorkerLifecycleTests
- default_config
- parse_request_frame
- Compute Relay
- SetupChecksTests
- sandbox_runtime.py
- Hardware acceptance and test procedures
- pairing_transfer.py
- stat
- code-review-2026-12-03.md
- worker_service_main
- pairing_transfer.py
- Compute Relay host and worker operating model
- WorkerBeacon
- hashlib
- FakeTaskCgroup
- magnitude_broker.py
- CgroupV2Tests
- SetupOperationsTests
- request_worker
- shutil
- server.py
- TaskCgroup
- A2AHostTests
- _exchange_worker_frame
- BuildInfoTests
- BuildInfoPackagingTests
- Hardware acceptance and test procedures
- sign-candidate
- _exchange_worker_frame
- electron-builder.config.js
- .test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts
- HostStatusTransportTests
- mcp_server
- sandbox_policy.py
- server.py
- Launch blockers and fixes
- Product
- with
- lifecycle.py
- Installation case catalog
- Implementation decisions for the remaining work
- setup.sh
- Repository guidance
- a2a_run
- Compute Relay Worker protocol v1
- package
- include
- set_worker_service_active
- Google Harness2 workflow
- ._state
- cancel_job
- PairingAnnouncement
- TaskSocketServer
- re
- start_role
- SetupOperations
- scripts
- Getting started with the v0.2.14 source preview
- Compute Relay discovery and publishing
- steps
- Compute Relay model handoff
- Compute Relay project review, 13 December 2026
- BuildInfoPackagingTests
- _write_launch_agent
- Work queue
- Delivery and verification
- test_desktop_backend_lifecycle.py
- ._package_commands
- connect_to_worker
- SetupTests
- host_inference.py
- Worker isolation requirement
- Antigravity sessions (compute-relay)
- Implementation tracker
- start_worker
- SearchResults
- _ShareHTTPServer
- start_role
- Compute Relay short
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- Set up Codex on a Mac
- 5. Measure the Linux device and the user experience
- Delivery and verification
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- .test_stop_disables_and_stops_fixed_unit_across_systemd_states
- FakeModel
- .test_worker_refresh_gate_uses_the_private_task_socket
- _read_sshd_config_xattrs
- worker.sh
- after-install.sh
- .test_effective_sshd_policy_is_checked_including_accepted_environment
- 6. Record the result and restore the machines

## God Nodes (most connected - your core abstractions)
1. `LinuxWorkerHelperTests` - 52 edges
2. `DesktopBackendSecurityTests` - 50 edges
3. `Compute Relay no-terminal setup` - 49 edges
4. `ComputeRelayTests` - 41 edges
5. `request_worker()` - 41 edges
6. `Sandbox` - 34 edges
7. `CredentialStore` - 33 edges
8. `validate_ed25519_public_key()` - 33 edges
9. `ProtocolError` - 32 edges
10. `CredentialError` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Build the status path and text handoff` --references--> `integrate_agent()`  [INFERRED]
  plans/single-install-setup.md → app/relay_app.py
- `Linux installation and recovery` --references--> `install_packages()`  [INFERRED]
  plans/single-install-setup.md → packaging/linux/worker_helper.py
- `Physical Mint UX follow-up — 2026-12-18` --references--> `startBackend()`  [INFERRED]
  progress.md → desktop-app/main.js
- `Main-branch Worker Start recovery — 2026-12-19` --references--> `setup_worker()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (136 total, 37 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.07
Nodes (13): parse_pairing_record(), canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value() (+5 more)

### Community 1 - "CredentialStore"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 2 - "ComputeRelayTests"
Cohesion: 0.09
Nodes (3): main(), ComputeRelayTests, write()

### Community 3 - "run_process"
Cohesion: 0.26
Nodes (6): emit_event(), group_exists(), priority_command(), run_process(), TailCapture, terminate_group()

### Community 4 - "shutil"
Cohesion: 0.09
Nodes (6): Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests, run()

### Community 5 - "task_socket.py"
Cohesion: 0.04
Nodes (48): 0.2.14 end-to-end release acceptance — 2026-12-09, 0.2.19 preview release — 2026-12-18, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop archive consistency — 2026-12-18 (+40 more)

### Community 6 - "json"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 8 - "Compute Relay no-terminal setup"
Cohesion: 0.11
Nodes (17): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing() (+9 more)

### Community 9 - "env"
Cohesion: 0.26
Nodes (11): _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents(), _verify_directory(), _verify_task_tmpfs() (+3 more)

### Community 10 - "time"
Cohesion: 0.17
Nodes (6): list_pairing_requests(), _directory(), _encode(), _peer(), _receive(), request_task_service()

### Community 11 - "read_json_object"
Cohesion: 0.10
Nodes (8): MagnitudeBackend, _stream_lines(), check_ai_readiness(), FragmentedResponse, MagnitudeBackendTests, backend(), Response, AIReadinessTests

### Community 12 - "magnitude_release.py"
Cohesion: 0.08
Nodes (34): get_local_ip(), get_ssh_fingerprint(), PairingAnnouncement, ai_runtime_offer(), _linux_credential_helper(), a2a_limits(), a2a_workspace(), apply_mode() (+26 more)

### Community 13 - "MagnitudeBackend"
Cohesion: 0.14
Nodes (14): process_start_ticks(), download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect (+6 more)

### Community 14 - "compute_handoff.py"
Cohesion: 0.20
Nodes (25): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_exec(), cmd_local_agent(), cmd_project(), cmd_run() (+17 more)

### Community 15 - "LinuxWorkerHelperTests"
Cohesion: 0.14
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 17 - "validate_ed25519_public_key"
Cohesion: 0.13
Nodes (3): validate_ed25519_public_key(), worker_status(), host_public_key()

### Community 19 - "release_update.py"
Cohesion: 0.16
Nodes (13): _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _load_credential(), _load_trusted_module(), _load_worker_credentials(), main() (+5 more)

### Community 20 - "SetupUITests"
Cohesion: 0.29
Nodes (3): _worker_update_pending_message(), SetupUITests, request()

### Community 21 - "compute_relay_worker.py"
Cohesion: 0.13
Nodes (28): a2a_all_tasks(), a2a_card(), a2a_cpu_info(), a2a_decide(), a2a_directory(), a2a_list(), a2a_lock(), a2a_models() (+20 more)

### Community 22 - "hashlib"
Cohesion: 0.30
Nodes (7): inspect_build(), _open_file(), _unique_object(), _validate(), generate(), git(), main()

### Community 23 - "DesktopBackendSecurityTests"
Cohesion: 0.12
Nodes (19): API_ROUTES, { app, autoUpdater, BrowserWindow, dialog, ipcMain }, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), crypto, fs, getPythonBin() (+11 more)

### Community 24 - "ComputeRelayTests"
Cohesion: 0.13
Nodes (7): cmd_browser_mcp(), cmd_inference(), cmd_init(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 25 - "os"
Cohesion: 0.23
Nodes (4): cmd_gpu(), request_worker(), HostInferenceTests, exchange()

### Community 26 - "relay_browser.py"
Cohesion: 0.10
Nodes (22): jobs, sandbox-linux, unittest, os, name, on, pull_request, push (+14 more)

### Community 29 - "worker_is_running"
Cohesion: 0.12
Nodes (13): watch_desktop_parent(), acquire(), _open(), release(), running(), worker_is_running(), apply_setup(), load_saved_role() (+5 more)

### Community 30 - ".handle"
Cohesion: 0.18
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 31 - "main"
Cohesion: 0.21
Nodes (20): battery_info(), clear_job(), create_worktree(), create_worktree_locked(), is_termux(), job_lock(), list_directory(), local_research() (+12 more)

### Community 33 - "HostKeyShare"
Cohesion: 0.26
Nodes (4): HostKeyShare, PairingReview, host_public_key(), PairingTransferTests

### Community 34 - "WorkerLifecycleTests"
Cohesion: 0.11
Nodes (5): notify_systemd_ready(), _run_bounded_credential_helper(), setup_worker(), Main-branch Worker Start recovery — 2026-12-19, WorkerLifecycleTests

### Community 35 - "default_config"
Cohesion: 0.18
Nodes (7): _finite_float(), _object_no_duplicates(), parse_request_frame(), _reject_constant(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 36 - "parse_request_frame"
Cohesion: 0.18
Nodes (7): _allowed_url(), fetch_deb_offer(), _open(), _SafeRedirect, _unique(), verify_deb_offer(), MagnitudeReleaseTests

### Community 37 - "Compute Relay"
Cohesion: 0.17
Nodes (5): _Task, TaskService, emit(), _check_raw_depth(), ProtocolError

### Community 39 - "sandbox_runtime.py"
Cohesion: 0.15
Nodes (7): _Argument, _export_filter(), task_policy(), _bubblewrap_path(), validate_bubblewrap_version(), DesktopBackendLifecycleTests, process_is_running()

### Community 40 - "Hardware acceptance and test procedures"
Cohesion: 0.17
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 41 - "pairing_transfer.py"
Cohesion: 0.15
Nodes (13): Compute Relay, Connect a coding agent, Contributing, Install v0.2.17, License, Local AI text handoff — source preview, Preview transport, Public release v0.2.6 (+5 more)

### Community 42 - "stat"
Cohesion: 0.27
Nodes (12): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), change_inference_access(), _check_owned_entry(), _update_codex_toml(), _update_json() (+4 more)

### Community 43 - "code-review-2026-12-03.md"
Cohesion: 0.33
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 44 - "worker_service_main"
Cohesion: 0.12
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 45 - "pairing_transfer.py"
Cohesion: 0.21
Nodes (7): fetch_host_key(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request(), _ShareHandler

### Community 46 - "Compute Relay host and worker operating model"
Cohesion: 0.24
Nodes (3): SetupOperations, SetupOperationsTests, inspect()

### Community 47 - "WorkerBeacon"
Cohesion: 0.19
Nodes (5): ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon, WorkerBeaconLifecycleTests

### Community 48 - "hashlib"
Cohesion: 0.15
Nodes (10): reusableBackendPort(), buildIdentity(), crypto, installedBuildIdentity(), path, assert, crypto, os (+2 more)

### Community 49 - "FakeTaskCgroup"
Cohesion: 0.13
Nodes (15): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+7 more)

### Community 50 - "magnitude_broker.py"
Cohesion: 0.12
Nodes (17): build, appId, deb, extraResources, files, linux, mac, productName (+9 more)

### Community 52 - "SetupOperationsTests"
Cohesion: 0.12
Nodes (16): Acceptance checklist, Compute Relay host and worker operating model, Desktop installation and relaunch flow, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview (+8 more)

### Community 53 - "request_worker"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 54 - "shutil"
Cohesion: 0.06
Nodes (32): _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup(), _pkexec(), _run(), _runtime() (+24 more)

### Community 55 - "server.py"
Cohesion: 0.27
Nodes (9): connect_verified(), _handle_fd(), _inside(), handle(), _loopback_up(), owner_uid(), _peer_uid(), _receive_fd() (+1 more)

### Community 57 - "A2AHostTests"
Cohesion: 0.24
Nodes (5): cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 58 - "_exchange_worker_frame"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 60 - "BuildInfoPackagingTests"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 61 - "Hardware acceptance and test procedures"
Cohesion: 0.11
Nodes (18): 1. Establish the baseline without changing it, 3. Pair, authorize and complete a real handoff, 4. Exercise failure, recovery and resource limits, A · Prove the owner controls access, D · Discover capabilities in a fresh agent session, Execution order and safeguards, First execution — 17 December 2026, 05:10–05:12 UTC, First session checklist (+10 more)

### Community 62 - "sign-candidate"
Cohesion: 0.18
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 64 - "electron-builder.config.js"
Cohesion: 0.17
Nodes (8): archive, assert, crypto, { extractFile }, fs, manifest, packaged, path

### Community 67 - "HostStatusTransportTests"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 68 - "mcp_server"
Cohesion: 0.15
Nodes (9): available_tools(), host_role_ready(), host_target_ready(), load_config(), mcp_server(), dispatch_tool(), finish_tool(), monitor_host_role() (+1 more)

### Community 69 - "sandbox_policy.py"
Cohesion: 0.20
Nodes (6): { execFileSync }, fs, linuxExtraResources, path, protectRelayResources(), releaseKeyring

### Community 70 - "server.py"
Cohesion: 0.24
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 71 - "Launch blockers and fixes"
Cohesion: 0.20
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 73 - "with"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 74 - "lifecycle.py"
Cohesion: 0.22
Nodes (12): bind_runtime_owner(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), _linux_helper(), _remove_managed_ssh_keys(), runtime_binding(), _runtime_binding_action() (+4 more)

### Community 75 - "Installation case catalog"
Cohesion: 0.12
Nodes (16): 2. Qualify the installed candidate, Combined failures and retest rules, INSTALL-01 · Clean installation and startup, INSTALL-02 · Reuse, drift and partial installation, INSTALL-03 · Interruption and recovery, INSTALL-04 · Trust and isolation, INSTALL-05 · Reachability and lifetime, INSTALL-06 · AI acquisition and handoff (+8 more)

### Community 76 - "Implementation decisions for the remaining work"
Cohesion: 0.18
Nodes (11): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, 8. Select an existing Linux system utility (+3 more)

### Community 77 - "setup.sh"
Cohesion: 0.22
Nodes (9): Distribution and release evidence, Fix checkpoint — 18 December, Harness2 evaluation, Launch blockers and fixes, Linux installation and recovery, Local AI and agent handoff, Pairing and authorization, Parallel implementation checkpoint (+1 more)

### Community 78 - "Repository guidance"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 79 - "a2a_run"
Cohesion: 0.29
Nodes (10): a2a_cancel(), mutate(), mutate(), a2a_finish(), mutate(), a2a_get(), a2a_message(), a2a_read_task() (+2 more)

### Community 80 - "Compute Relay Worker protocol v1"
Cohesion: 0.24
Nodes (4): a2a_run_task(), a2a_token(), A2AHandler, run_worker_op()

### Community 81 - "package"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 82 - "include"
Cohesion: 0.12
Nodes (16): Completion order and scope decisions, Compute Relay master plan and implementation tracker, Coordinate changes and recover, Current text handoff contract, Decide the action for each component, Deferred acceptance, Deferred capabilities, Dependency ownership (+8 more)

### Community 83 - "set_worker_service_active"
Cohesion: 0.26
Nodes (7): _ensure_worker_state_dir(), set_worker_service_active(), _set_worker_stopping(), _worker_paths(), worker_service_active(), worker_service_state(), _worker_stopping()

### Community 84 - "Google Harness2 workflow"
Cohesion: 0.25
Nodes (8): Evidence needed to close the work, First work session, Implementation decisions for the remaining work, Linux setup and upgrades, Pairing, permissions and recovery, Private local inference, Receipts and real agent clients, Trusted installation and release

### Community 85 - "._state"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 86 - "cancel_job"
Cohesion: 0.27
Nodes (7): cancel_all_jobs(), cancel_job(), job_directory(), job_paths(), process_start_ticks(), record_job(), validate_job_token()

### Community 87 - "PairingAnnouncement"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 89 - "re"
Cohesion: 0.12
Nodes (15): download_deb(), agent_execute(), agent_path(), checked_branch(), checked_repo_url(), checkout_state(), clone_project(), execute_agent_action() (+7 more)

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
Cohesion: 0.25
Nodes (8): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Evaluation assignments and run record, First evaluation result, Google Harness2 workflow, Role-reconcile follow-up — 2026-12-19

### Community 100 - "_write_launch_agent"
Cohesion: 0.25
Nodes (5): _mac_remote_login_setup(), _mac_worker_command(), ssh_server_ready(), _write_launch_agent(), Observed evidence from this work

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

### Community 105 - "connect_to_worker"
Cohesion: 0.32
Nodes (3): connect_to_worker(), AndroidWorkerTests, ConfigIOTests

### Community 106 - "SetupTests"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 107 - "host_inference.py"
Cohesion: 0.27
Nodes (5): inference_request(), validate_result(), _model_id(), _submit_payload(), _is_uuid4()

### Community 108 - "Worker isolation requirement"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 110 - "Implementation tracker"
Cohesion: 0.15
Nodes (13): Build the status path and text handoff, Contracts to freeze in RLY-03, Current evidence, Decisions for implementation, Establish the baseline, Execution sequence, How to resume and track work, How to test each change (+5 more)

### Community 111 - "start_worker"
Cohesion: 0.29
Nodes (4): _prepare_ssh_runtime(), setup_worker_plan(), start_worker(), _wait_worker_active()

### Community 117 - "Compute Relay Short, version 2"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 118 - "_read_sshd_config_xattrs"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 119 - "Set up Codex on a Mac"
Cohesion: 0.33
Nodes (6): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Set up Codex on a Mac, Try a Linux test run

### Community 120 - "5. Measure the Linux device and the user experience"
Cohesion: 0.50
Nodes (4): 5. Measure the Linux device and the user experience, B1 · Freeze one configuration, B2 · Compare like with like, B3 · Measurement definitions and decision

### Community 121 - "Delivery and verification"
Cohesion: 0.40
Nodes (5): Decisions that still need evidence, Delivery and verification, Launch checklist, Release decision, Test ownership

### Community 125 - ".test_worker_refresh_gate_uses_the_private_task_socket"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

### Community 130 - "6. Record the result and restore the machines"
Cohesion: 0.50
Nodes (4): 6. Record the result and restore the machines, C1 · Acceptance decision, C2 · Cleanup and recovery, Run record

## Knowledge Gaps
- **37 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay master plan and implementation tracker` connect `include` to `CgroupV2Tests`, `Hardware acceptance and test procedures`, `Implementation decisions for the remaining work`, `setup.sh`, `Google Harness2 workflow`, `steps`, `Implementation tracker`, `Delivery and verification`?**
  _High betweenness centrality (0.075) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06867088607594937 - nodes in this community are weakly interconnected._
- **Why does `Compute Relay no-terminal setup` connect `task_socket.py` to `shutil`, `DesktopBackendSecurityTests`, `WorkerLifecycleTests`, `CgroupV2Tests`?**
  _High betweenness centrality (0.061) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `relay_app.py` to `Sandbox`, `with`, `2. Qualify the installed candidate`, `AccessibilityIntegrationTests`, `after-install.sh`, `.test_stop_disables_and_stops_fixed_unit_across_systemd_states`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Should `ComputeRelayTests` be split into smaller, more focused modules?**
  _Cohesion score 0.08923076923076922 - nodes in this community are weakly interconnected._
- **Should `shutil` be split into smaller, more focused modules?**
  _Cohesion score 0.09494949494949495 - nodes in this community are weakly interconnected._