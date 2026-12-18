# Graph Report - compute-relay  (2026-12-18)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1970 nodes · 4840 edges · 121 communities (94 shown, 27 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 225 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `221ad303`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- json
- compute_relay_worker.py
- CredentialStore
- shutil
- LinuxWorkerHelperTests
- task_socket.py
- doctor.py
- pairing.py
- discovery.py
- WorkerLifecycleTests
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
- Compute Relay no-terminal setup
- Compute Relay
- fetch_local_agent_branch
- test_host_inference.py
- TaskService
- a2a_record_outcome
- WorkerAgentFailureTests
- steps
- Compute Relay
- sandbox_policy.py
- inspect_build
- sandbox_runtime.py
- time
- DesktopBackendSecurityTests
- read_json_object
- release_update.py
- lifecycle.py
- main
- magnitude_backend.py
- Compute Relay • Mac lead agent and Linux model handoff
- server.py
- Compute Relay
- single-install-setup.md
- Compute Relay host and worker operating model
- Compute Relay resource sharing between a Mac and a Linux Worker
- package.json
- Compute Relay security implementation plan
- FakeTaskCgroup
- Compute Relay master plan
- TaskCgroup
- worker_is_running
- accessibility.py
- release
- a2a_run
- progress.md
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
- PairingAnnouncement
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
- worker.sh
- after-install.sh
- .test_effective_sshd_policy_is_checked_including_accepted_environment
- .test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions
- .test_stop_disables_and_stops_fixed_unit_across_systemd_states
- .test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts
- Installation case catalog
- BuildInfoPackagingTests
- Compute Relay project review, 13 December 2026
- voice.py
- Worker isolation requirement
- Implementation order
- sample
- SearchResults
- Google Harness2 workflow
- 2. Qualify the installed candidate
- PairingAnnouncement
- 1. Establish the baseline without changing it
- 3. Pair, authorize and complete a real handoff
- Delivery and verification
- PackagingConfigTests

## God Nodes (most connected - your core abstractions)
1. `LinuxWorkerHelperTests` - 50 edges
2. `DesktopBackendSecurityTests` - 50 edges
3. `ComputeRelayTests` - 41 edges
4. `request_worker()` - 40 edges
5. `CredentialStore` - 33 edges
6. `Sandbox` - 33 edges
7. `validate_ed25519_public_key()` - 33 edges
8. `Compute Relay no-terminal setup` - 32 edges
9. `CredentialError` - 31 edges
10. `main()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Fixes` --references--> `lstat()`  [INFERRED]
  .superpowers/sdd/task-3-fix-report.md → tests/test_sandbox_runtime.py
- `TaskWorkspaceStorageTests` --uses--> `Sandbox`  [INFERRED]
  tests/test_sandbox_runtime.py → app/sandbox_runtime.py
- `TaskWorkspaceStorageTests` --uses--> `TaskCgroup`  [INFERRED]
  tests/test_sandbox_runtime.py → app/sandbox_runtime.py
- `request()` --calls--> `Handler`  [EXTRACTED]
  tests/test_desktop_security.py → app/relay_app.py
- `TaskServiceTests` --uses--> `TaskService`  [INFERRED]
  tests/test_model_task_service.py → app/task_service.py

## Import Cycles
- None detected.

## Communities (121 total, 27 thin omitted)

### Community 0 - "json"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 1 - "compute_relay_worker.py"
Cohesion: 0.06
Nodes (30): bind_runtime_owner(), _ensure_worker_state_dir(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), _linux_credential_helper(), _linux_helper(), _mac_remote_login_setup() (+22 more)

### Community 2 - "CredentialStore"
Cohesion: 0.06
Nodes (21): HostScanner, parse_worker_datagram(), ssh_host_key_path(), worker_platform(), WorkerBeacon, connect_verified(), _Forward, _handle_fd() (+13 more)

### Community 5 - "task_socket.py"
Cohesion: 0.10
Nodes (5): Sandbox, validate_worker_sandbox(), capture_process(), SandboxRuntimeTests, run()

### Community 6 - "doctor.py"
Cohesion: 0.10
Nodes (3): DesktopBackendSecurityTests, worker_status(), host_public_key()

### Community 7 - "pairing.py"
Cohesion: 0.07
Nodes (10): cmd_inference(), cmd_init(), default_config(), main(), mcp_server(), dispatch_tool(), finish_tool(), send() (+2 more)

### Community 8 - "discovery.py"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 9 - "WorkerLifecycleTests"
Cohesion: 0.12
Nodes (15): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing() (+7 more)

### Community 10 - "os"
Cohesion: 0.21
Nodes (4): canonical_uuid(), CredentialError, CredentialStore, _unique_object()

### Community 11 - "with"
Cohesion: 0.06
Nodes (34): 0.2.14 end-to-end release acceptance — 2026-12-09, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop updater — 2026-12-09, Discovery and video — 2026-12-16 (+26 more)

### Community 12 - "DesktopBackendSecurityTests"
Cohesion: 0.09
Nodes (3): public_key(), run_worker_protocol(), WorkerCredentialTests

### Community 13 - "TaskWorkspaceStorageTests"
Cohesion: 0.18
Nodes (26): a2a_record_decision(), a2a_response(), cmd_a2a_dispatch(), cmd_browser_mcp(), cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_project() (+18 more)

### Community 14 - "worker_protocol.py"
Cohesion: 0.14
Nodes (15): inspect_build(), _open_file(), _unique_object(), _validate(), download_deb(), remove_managed_authorized_keys(), create(), digest() (+7 more)

### Community 15 - "compute_relay_worker.py"
Cohesion: 0.14
Nodes (22): a2a_limits(), a2a_run_task(), a2a_workspace(), approve_worker_pairing(), change_inference_access(), _config(), enroll_worker_credential(), _enroll_worker_credential() (+14 more)

### Community 16 - "a2a_record_outcome"
Cohesion: 0.17
Nodes (7): fetch_host_key(), HostKeyShare, PairingReview, _ShareHTTPServer, validate_ed25519_public_key(), host_public_key(), PairingTransferTests

### Community 17 - "mcp_server"
Cohesion: 0.15
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 18 - "run_process"
Cohesion: 0.15
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 19 - ".do_POST"
Cohesion: 0.13
Nodes (6): MagnitudeBackend, _stream_lines(), FragmentedResponse, MagnitudeBackendTests, backend(), Response

### Community 20 - "worker_protocol.py"
Cohesion: 0.17
Nodes (6): _credential_id_from_argv(), main(), parse_request_frame(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 21 - "release_update.py"
Cohesion: 0.13
Nodes (16): get_local_ip(), get_ssh_fingerprint(), list_pairing_requests(), worker_ssh_port(), apply_runtime(), Handler, installed_clients(), _normalize_host_public_key() (+8 more)

### Community 22 - "validate_ed25519_public_key"
Cohesion: 0.21
Nodes (20): battery_info(), clear_job(), create_worktree(), create_worktree_locked(), is_termux(), job_lock(), list_directory(), local_research() (+12 more)

### Community 24 - "Compute Relay"
Cohesion: 0.13
Nodes (6): inference_request(), validate_result(), _model_id(), _submit_payload(), _Task, FakeModel

### Community 25 - "fetch_local_agent_branch"
Cohesion: 0.22
Nodes (15): _worker_stopping(), _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents() (+7 more)

### Community 26 - "test_host_inference.py"
Cohesion: 0.12
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 28 - "a2a_record_outcome"
Cohesion: 0.17
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 29 - "WorkerAgentFailureTests"
Cohesion: 0.16
Nodes (8): available_tools(), host_role_ready(), host_target_ready(), load_config(), monitor_host_role(), request_worker(), HostInferenceTests, exchange()

### Community 30 - "steps"
Cohesion: 0.10
Nodes (21): jobs, sandbox-linux, unittest, os, name, runs-on, steps, id (+13 more)

### Community 31 - "Compute Relay"
Cohesion: 0.20
Nodes (11): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _check_owned_entry(), _update_codex_toml(), _update_json() (+3 more)

### Community 32 - "sandbox_policy.py"
Cohesion: 0.18
Nodes (8): parse_pairing_record(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request(), _ShareHandler, firewall_hint()

### Community 33 - "inspect_build"
Cohesion: 0.20
Nodes (5): SetupOperations, run(), SetupOperationsTests, apply(), inspect()

### Community 34 - "sandbox_runtime.py"
Cohesion: 0.19
Nodes (13): _check_structure(), dispatch_request(), _error_response(), _is_uuid4(), _load_credential(), _load_trusted_module(), _load_worker_credentials(), _object_no_duplicates() (+5 more)

### Community 35 - "time"
Cohesion: 0.20
Nodes (18): a2a_all_tasks(), a2a_directory(), a2a_list(), a2a_lock(), a2a_now(), a2a_submit(), a2a_task_file(), a2a_task_name() (+10 more)

### Community 36 - "DesktopBackendSecurityTests"
Cohesion: 0.16
Nodes (8): fingerprint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests, fake_run()

### Community 37 - "read_json_object"
Cohesion: 0.17
Nodes (6): TaskService, emit(), _check_raw_depth(), _finite_float(), ProtocolError, _reject_constant()

### Community 38 - "release_update.py"
Cohesion: 0.16
Nodes (13): API_ROUTES, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), getPythonBin(), getRelayRoot(), installDesktopUpdate(), installedBuildIdentity() (+5 more)

### Community 39 - "lifecycle.py"
Cohesion: 0.15
Nodes (8): ai_runtime_offer(), _allowed_url(), fetch_deb_offer(), _open(), _SafeRedirect, _unique(), verify_deb_offer(), MagnitudeReleaseTests

### Community 40 - "main"
Cohesion: 0.11
Nodes (19): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Compute Relay, Connect a coding agent, Contributing, Install v0.2.17 (+11 more)

### Community 41 - "magnitude_backend.py"
Cohesion: 0.18
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 42 - "Compute Relay • Mac lead agent and Linux model handoff"
Cohesion: 0.13
Nodes (4): _launch_in_cgroup(), launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 43 - "server.py"
Cohesion: 0.15
Nodes (13): a2a_card(), a2a_models(), build_gpu_status(), bytes_to_mib(), collect_gpu_devices(), gpu_name(), gpu_status(), live_resource_reasons() (+5 more)

### Community 44 - "Compute Relay"
Cohesion: 0.24
Nodes (4): Architecture, Code review: Worker handoff, Handoff fix token comparison, Compute Relay remote memory and RDMA research

### Community 45 - "single-install-setup.md"
Cohesion: 0.24
Nodes (12): release(), worker_is_running(), apply_mode(), apply_setup(), load_saved_role(), main(), persist_role_state(), _role_is_running() (+4 more)

### Community 46 - "Compute Relay host and worker operating model"
Cohesion: 0.27
Nodes (11): _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup(), _pkexec(), _run(), _runtime() (+3 more)

### Community 47 - "Compute Relay resource sharing between a Mac and a Linux Worker"
Cohesion: 0.23
Nodes (6): _directory(), _encode(), _peer(), _receive(), request_task_service(), TaskSocketServer

### Community 48 - "package.json"
Cohesion: 0.12
Nodes (16): Acceptance checklist, Compute Relay host and worker operating model, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview, Observed evidence from this work (+8 more)

### Community 49 - "Compute Relay security implementation plan"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 51 - "Compute Relay master plan"
Cohesion: 0.21
Nodes (8): group_exists(), ollama_chat(), pulse(), priority_command(), run_process(), send_heartbeat(), TailCapture, terminate_group()

### Community 52 - "TaskCgroup"
Cohesion: 0.15
Nodes (13): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+5 more)

### Community 53 - "worker_is_running"
Cohesion: 0.13
Nodes (15): Completion order and scope decisions, Compute Relay master plan, Coordinate changes and recover, Current text handoff contract, Decide the action for each component, Dependency ownership, Determine what is needed, Harness² evaluation (+7 more)

### Community 55 - "release"
Cohesion: 0.24
Nodes (7): a2a_record_outcome(), cmd_a2a_stats(), delegations_path(), ledger_append(), read_delegations(), A2AHostTests, make_task()

### Community 56 - "a2a_run"
Cohesion: 0.23
Nodes (8): a2a_run(), cancel_all_jobs(), cancel_job(), job_directory(), job_paths(), process_start_ticks(), record_job(), validate_job_token()

### Community 57 - "progress.md"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 58 - "TaskCgroup"
Cohesion: 0.15
Nodes (13): 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, B1 · Freeze one configuration, B2 · Compare like with like, B3 · Measurement definitions and decision, Execution order and safeguards, First execution — 17 December 2026, 05:10–05:12 UTC, First session checklist (+5 more)

### Community 59 - "HostStatusTransportTests"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 60 - "A2AHandler"
Cohesion: 0.17
Nodes (12): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH, KEY_FINGERPRINT (+4 more)

### Community 62 - ".test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts"
Cohesion: 0.18
Nodes (3): _ssh_options(), _exchange_worker_frame(), AndroidWorkerTests

### Community 63 - ".test_closed_stdio_wait_does_not_busy_spin"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 67 - "setup.sh"
Cohesion: 0.33
Nodes (10): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_finish(), mutate(), a2a_get(), a2a_message() (+2 more)

### Community 68 - "Compute Relay UI Design System"
Cohesion: 0.20
Nodes (10): INSTALL-01 · Clean installation and startup, INSTALL-02 · Reuse, drift and partial installation, INSTALL-03 · Interruption and recovery, INSTALL-04 · Trust and isolation, INSTALL-05 · Reachability and lifetime, INSTALL-06 · AI acquisition and handoff, INSTALL-07 · Updates, migration and removal, INSTALL-08 · Roles, accounts and agent clients (+2 more)

### Community 69 - "Compute Relay Worker protocol v1"
Cohesion: 0.20
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 70 - "Repository guidance"
Cohesion: 0.20
Nodes (4): messages(), AccessibilityIntegrationTests, call(), request_start()

### Community 73 - "code-review-2026-12-03.md"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 74 - "discovery.py"
Cohesion: 0.33
Nodes (4): acquire(), _open(), running(), write()

### Community 75 - "voice.py"
Cohesion: 0.31
Nodes (5): _check_helper_depth(), forced_key_line(), parse_helper_frame(), _safe_options_value(), _utf8_size()

### Community 76 - "Hardware acceptance and test procedures"
Cohesion: 0.22
Nodes (9): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, Implementation order (+1 more)

### Community 77 - "Compute Relay discovery and publishing"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 81 - "PairingAnnouncement"
Cohesion: 0.29
Nodes (6): agent_execute(), agent_path(), execute_agent_action(), parse_agent_action(), validate_agent_request(), worktree_listing()

### Community 82 - "run_process"
Cohesion: 0.25
Nodes (4): linuxExtraResources, protectRelayResources(), releaseKeyring, version

### Community 83 - "CgroupV2Tests"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 84 - "Getting started with the v0.2.14 source preview"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 85 - "Compute Relay project review, 13 December 2026"
Cohesion: 0.43
Nodes (4): Handler, parse_process_lines(), process_snapshot(), run_cmd()

### Community 86 - "SetupTests"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 88 - "a2a_read_task"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 89 - "Antigravity sessions (compute-relay)"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 90 - "stage-python-runtime.sh"
Cohesion: 0.29
Nodes (7): run, package, defaults, environment, runs-on, timeout-minutes, working-directory

### Community 91 - "Compute Relay short"
Cohesion: 0.29
Nodes (7): arch, runner, target, include, strategy, fail-fast, matrix

### Community 92 - "Compute Relay Short, version 2"
Cohesion: 0.29
Nodes (7): signed_candidate, default, description, type, True, workflow_dispatch, inputs

### Community 93 - "worker.sh"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 94 - "PackagingConfigTests"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 95 - "after-install.sh"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 96 - "_read_sshd_config_xattrs"
Cohesion: 0.47
Nodes (6): steps, steps, if, name, run, uses

### Community 97 - "worker.sh"
Cohesion: 0.33
Nodes (6): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, First evaluation result, Google Harness2 workflow

### Community 98 - "after-install.sh"
Cohesion: 0.33
Nodes (6): 2. Qualify the installed candidate, Combined failures and retest rules, M · Establish a direct Linux model baseline, One-install acceptance, P · Source, packages and recovery, S · Verify Linux service isolation

### Community 99 - ".test_effective_sshd_policy_is_checked_including_accepted_environment"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 102 - ".test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 103 - "Installation case catalog"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 104 - "BuildInfoPackagingTests"
Cohesion: 0.40
Nodes (5): 1. Establish the baseline without changing it, N1 · Linux console and hardware inventory, N2 · Reconcile package, files and running service on Linux, N3 · Isolate the network failure, N4 · Authenticate the existing pairing from the Mac

### Community 107 - "voice.py"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 108 - "Worker isolation requirement"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 109 - "Implementation order"
Cohesion: 0.50
Nodes (4): 3. Pair, authorize and complete a real handoff, A · Prove the owner controls access, D · Discover capabilities in a fresh agent session, J · Run the same task through three clients

### Community 110 - "sample"
Cohesion: 0.50
Nodes (4): 6. Record the result and restore the machines, C1 · Acceptance decision, C2 · Cleanup and recovery, Run record

### Community 111 - "SearchResults"
Cohesion: 0.50
Nodes (4): Decisions that still need evidence, Delivery and verification, Release decision, Test ownership

### Community 112 - "Google Harness2 workflow"
Cohesion: 0.50
Nodes (4): Deferred acceptance, Deferred capabilities, Required for this milestone, Security and deferred work

### Community 114 - "PairingAnnouncement"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

## Knowledge Gaps
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `LinuxWorkerHelperTests` connect `shutil` to `code-review-2026-12-03.md`, `LinuxWorkerHelperTests`, `Repository guidance`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `CredentialStore` connect `os` to `voice.py`, `DesktopBackendSecurityTests`, `Security and deferred work`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06277436347673397 - nodes in this community are weakly interconnected._
- **Why does `DesktopBackendSecurityTests` connect `doctor.py` to `LinuxWorkerHelperTests`, `Repository guidance`, `Repository guidance`, `single-install-setup.md`, `compute_relay_worker.py`, `a2a_record_outcome`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.055178652193577565 - nodes in this community are weakly interconnected._
- **Should `shutil` be split into smaller, more focused modules?**
  _Cohesion score 0.0473469387755102 - nodes in this community are weakly interconnected._