# Graph Report - compute-relay-graph.ZFaYLz  (2026-12-18)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 2032 nodes · 4929 edges · 130 communities (101 shown, 29 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 247 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1b7f069d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- CredentialStore
- setup_checks.py
- worker_helper.py
- MagnitudeBackend
- Sandbox
- pairing.py
- env
- Compute Relay no-terminal setup
- WorkerLifecycleTests
- DesktopBackendSecurityTests
- a2a_submit
- relay_app.py
- compute_handoff.py
- SetupOperations
- TaskWorkspaceStorageTests
- release_update.py
- LinuxWorkerHelperTests
- ComputeRelayTests
- read_json_object
- stat
- test_model_task_service.py
- os
- WorkerAgentFailureTests
- HostScanner
- .handle
- steps
- main.js
- re
- HostKeyShare
- integrate_agent
- build-identity.test.js
- parse_request_frame
- mcp_server
- Compute Relay
- start_worker
- discovery.py
- pairing_transfer.py
- default_config
- compute_relay_worker.py
- lifecycle.py
- .test_closed_stdio_wait_does_not_busy_spin
- worker_service_main
- host_session.py
- set_worker_service_active
- worker_protocol.py
- Compute Relay resource sharing between a Mac and a Linux Worker
- package.json
- Compute Relay host and worker operating model
- magnitude_broker.py
- request_worker
- env
- server.py
- call
- TaskCgroup
- ProtocolError
- A2AHostTests
- accessibility.py
- single-install-setup.md
- Hardware acceptance and test procedures
- Installation case catalog
- skipUnless
- doctor.py
- TailCapture
- build
- _write_launch_agent
- CgroupRoot
- _Forward
- sign-candidate
- Implementation decisions for the remaining work
- cancel_job
- _exchange_worker_frame
- Task 3 fix report: Linux Worker identity and credentials
- HostStatusTransportTests
- ._systemd_output
- 2. Qualify the installed candidate
- sandbox_policy.py
- Implementation order
- Product
- 1. Establish the baseline without changing it
- task_socket.py
- electron-builder.config.js
- with
- Compute Relay master plan and implementation tracker
- Implementation tracker
- Launch blockers and fixes
- setup.sh
- Repository guidance
- 3. Pair, authorize and complete a real handoff
- 6. Record the result and restore the machines
- SearchResults
- Compute Relay UI Design System
- Compute Relay Worker protocol v1
- package
- include
- signed_candidate
- Google Harness2 workflow
- PackagingConfigTests
- A2AHandler
- scripts
- Getting started with the v0.2.14 source preview
- Compute Relay discovery and publishing
- steps
- Compute Relay model handoff
- apply_mode
- connect_to_worker
- Compute Relay project review, 13 December 2026
- Work queue
- Delivery and verification
- SetupTests
- Worker isolation requirement
- Antigravity sessions (compute-relay)
- Setup contract
- Security and deferred work
- stage-python-runtime.sh
- Local inference fixture
- Compute Relay short
- Compute Relay Short, version 2
- _read_sshd_config_xattrs
- worker.sh
- after-install.sh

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
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Previous checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (130 total, 29 thin omitted)

### Community 0 - "CredentialStore"
Cohesion: 0.07
Nodes (13): parse_pairing_record(), canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value() (+5 more)

### Community 1 - "setup_checks.py"
Cohesion: 0.05
Nodes (18): inspect_build(), _unique_object(), check_ai_readiness(), _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup() (+10 more)

### Community 2 - "worker_helper.py"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 3 - "MagnitudeBackend"
Cohesion: 0.13
Nodes (6): MagnitudeBackend, _stream_lines(), FragmentedResponse, MagnitudeBackendTests, backend(), Response

### Community 4 - "Sandbox"
Cohesion: 0.11
Nodes (4): Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, SandboxRuntimeTests

### Community 5 - "pairing.py"
Cohesion: 0.12
Nodes (16): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing() (+8 more)

### Community 6 - "env"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 8 - "Compute Relay no-terminal setup"
Cohesion: 0.05
Nodes (42): 0.2.14 end-to-end release acceptance — 2026-12-09, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop archive consistency — 2026-12-18, Desktop relaunch loop — 2026-12-18 (+34 more)

### Community 9 - "WorkerLifecycleTests"
Cohesion: 0.15
Nodes (4): _linux_credential_helper(), notify_systemd_ready(), _run_bounded_credential_helper(), WorkerLifecycleTests

### Community 10 - "DesktopBackendSecurityTests"
Cohesion: 0.10
Nodes (4): validate_ed25519_public_key(), DesktopBackendSecurityTests, worker_status(), host_public_key()

### Community 11 - "a2a_submit"
Cohesion: 0.17
Nodes (20): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_directory(), a2a_finish(), mutate(), a2a_get() (+12 more)

### Community 12 - "relay_app.py"
Cohesion: 0.09
Nodes (32): get_local_ip(), get_ssh_fingerprint(), list_pairing_requests(), a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), apply_runtime() (+24 more)

### Community 13 - "compute_handoff.py"
Cohesion: 0.20
Nodes (25): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_exec(), cmd_local_agent(), cmd_project(), cmd_run() (+17 more)

### Community 14 - "SetupOperations"
Cohesion: 0.27
Nodes (5): SetupOperations, run(), SetupOperationsTests, apply(), inspect()

### Community 15 - "TaskWorkspaceStorageTests"
Cohesion: 0.13
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 16 - "release_update.py"
Cohesion: 0.15
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 18 - "ComputeRelayTests"
Cohesion: 0.08
Nodes (5): main(), build_gpu_status(), parse_lspci(), ComputeRelayTests, write()

### Community 19 - "read_json_object"
Cohesion: 0.21
Nodes (15): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), change_inference_access(), _check_owned_entry(), _update_codex_toml(), _update_json() (+7 more)

### Community 20 - "stat"
Cohesion: 0.25
Nodes (11): _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents(), validate_bubblewrap_version() (+3 more)

### Community 21 - "test_model_task_service.py"
Cohesion: 0.14
Nodes (6): inference_request(), validate_result(), _model_id(), _submit_payload(), _is_uuid4(), FakeModel

### Community 22 - "os"
Cohesion: 0.18
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 24 - "HostScanner"
Cohesion: 0.18
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 26 - "steps"
Cohesion: 0.10
Nodes (22): jobs, sandbox-linux, unittest, os, name, runs-on, steps, id (+14 more)

### Community 27 - "main.js"
Cohesion: 0.19
Nodes (13): API_ROUTES, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), getPythonBin(), getRelayRoot(), installDesktopUpdate(), loadRelayDocument() (+5 more)

### Community 28 - "re"
Cohesion: 0.10
Nodes (18): _open_file(), _validate(), ai_runtime_offer(), _allowed_url(), download_deb(), fetch_deb_offer(), _open(), _SafeRedirect (+10 more)

### Community 29 - "HostKeyShare"
Cohesion: 0.17
Nodes (5): HostKeyShare, PairingReview, _ShareHTTPServer, host_public_key(), PairingTransferTests

### Community 30 - "integrate_agent"
Cohesion: 0.17
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 31 - "build-identity.test.js"
Cohesion: 0.15
Nodes (5): buildIdentity(), installedBuildIdentity(), archive, manifest, packaged

### Community 32 - "parse_request_frame"
Cohesion: 0.17
Nodes (6): _credential_id_from_argv(), main(), parse_request_frame(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 33 - "mcp_server"
Cohesion: 0.16
Nodes (9): available_tools(), host_role_ready(), host_target_ready(), load_config(), mcp_server(), dispatch_tool(), finish_tool(), monitor_host_role() (+1 more)

### Community 34 - "Compute Relay"
Cohesion: 0.11
Nodes (19): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Compute Relay, Connect a coding agent, Contributing, Install v0.2.17 (+11 more)

### Community 35 - "start_worker"
Cohesion: 0.19
Nodes (8): _prepare_ssh_runtime(), setup_worker(), setup_worker_plan(), start_worker(), _wait_worker_active(), worker_is_running(), apply_setup(), _start_role()

### Community 36 - "discovery.py"
Cohesion: 0.19
Nodes (5): ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon, WorkerBeaconLifecycleTests

### Community 37 - "pairing_transfer.py"
Cohesion: 0.19
Nodes (7): fetch_host_key(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request(), _ShareHandler

### Community 38 - "default_config"
Cohesion: 0.13
Nodes (7): cmd_browser_mcp(), cmd_inference(), cmd_init(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 39 - "compute_relay_worker.py"
Cohesion: 0.09
Nodes (58): a2a_all_tasks(), a2a_card(), a2a_cpu_info(), a2a_list(), a2a_models(), a2a_run(), agent_execute(), agent_path() (+50 more)

### Community 40 - "lifecycle.py"
Cohesion: 0.17
Nodes (12): bind_runtime_owner(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), _linux_helper(), _remove_managed_ssh_keys(), runtime_binding(), _runtime_binding_action() (+4 more)

### Community 42 - "worker_service_main"
Cohesion: 0.12
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 43 - "host_session.py"
Cohesion: 0.33
Nodes (5): acquire(), _open(), release(), running(), load_saved_role()

### Community 44 - "set_worker_service_active"
Cohesion: 0.24
Nodes (8): _ensure_worker_state_dir(), process_start_ticks(), set_worker_service_active(), _set_worker_stopping(), _worker_paths(), worker_service_active(), worker_service_state(), _worker_stopping()

### Community 45 - "worker_protocol.py"
Cohesion: 0.17
Nodes (14): _check_raw_depth(), _check_structure(), dispatch_request(), _error_response(), _finite_float(), _load_credential(), _load_trusted_module(), _load_worker_credentials() (+6 more)

### Community 46 - "Compute Relay resource sharing between a Mac and a Linux Worker"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 47 - "package.json"
Cohesion: 0.15
Nodes (13): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+5 more)

### Community 48 - "Compute Relay host and worker operating model"
Cohesion: 0.12
Nodes (16): Acceptance checklist, Compute Relay host and worker operating model, Desktop installation and relaunch flow, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview (+8 more)

### Community 49 - "magnitude_broker.py"
Cohesion: 0.23
Nodes (7): connect_verified(), _inside(), _loopback_up(), owner_uid(), _peer_uid(), _receive_fd(), serve()

### Community 50 - "request_worker"
Cohesion: 0.23
Nodes (4): cmd_gpu(), request_worker(), HostInferenceTests, exchange()

### Community 51 - "env"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 52 - "server.py"
Cohesion: 0.24
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 53 - "call"
Cohesion: 0.14
Nodes (5): start_role(), messages(), AccessibilityIntegrationTests, call(), request_start()

### Community 54 - "TaskCgroup"
Cohesion: 0.09
Nodes (7): _cleanup_task_cgroup(), _launch_in_cgroup(), TaskCgroup, CgroupV2Tests, launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 55 - "ProtocolError"
Cohesion: 0.17
Nodes (5): _Task, TaskService, emit(), ProtocolError, _reject_constant()

### Community 56 - "A2AHostTests"
Cohesion: 0.23
Nodes (5): cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 57 - "accessibility.py"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 58 - "single-install-setup.md"
Cohesion: 0.24
Nodes (4): Architecture, Code review: Worker handoff, Handoff fix token comparison, Compute Relay remote memory and RDMA research

### Community 59 - "Hardware acceptance and test procedures"
Cohesion: 0.15
Nodes (13): 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, B1 · Freeze one configuration, B2 · Compare like with like, B3 · Measurement definitions and decision, Execution order and safeguards, First execution — 17 December 2026, 05:10–05:12 UTC, First session checklist (+5 more)

### Community 60 - "Installation case catalog"
Cohesion: 0.20
Nodes (10): INSTALL-01 · Clean installation and startup, INSTALL-02 · Reuse, drift and partial installation, INSTALL-03 · Interruption and recovery, INSTALL-04 · Trust and isolation, INSTALL-05 · Reachability and lifetime, INSTALL-06 · AI acquisition and handoff, INSTALL-07 · Updates, migration and removal, INSTALL-08 · Roles, accounts and agent clients (+2 more)

### Community 62 - "doctor.py"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 64 - "build"
Cohesion: 0.12
Nodes (17): build, appId, deb, extraResources, files, linux, mac, productName (+9 more)

### Community 65 - "_write_launch_agent"
Cohesion: 0.25
Nodes (5): _mac_remote_login_setup(), _mac_worker_command(), ssh_server_ready(), _write_launch_agent(), Observed evidence from this work

### Community 67 - "_Forward"
Cohesion: 0.32
Nodes (3): _Forward, _handle_fd(), handle()

### Community 68 - "sign-candidate"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 69 - "Implementation decisions for the remaining work"
Cohesion: 0.25
Nodes (8): Evidence needed to close the work, First work session, Implementation decisions for the remaining work, Linux setup and upgrades, Pairing, permissions and recovery, Private local inference, Receipts and real agent clients, Trusted installation and release

### Community 70 - "cancel_job"
Cohesion: 0.27
Nodes (6): cancel_all_jobs(), cancel_job(), process_start_ticks(), record_job(), worker_service_active(), worker_stopping()

### Community 72 - "Task 3 fix report: Linux Worker identity and credentials"
Cohesion: 0.29
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 74 - "._systemd_output"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 75 - "2. Qualify the installed candidate"
Cohesion: 0.33
Nodes (6): 2. Qualify the installed candidate, Combined failures and retest rules, M · Establish a direct Linux model baseline, One-install acceptance, P · Source, packages and recovery, S · Verify Linux service isolation

### Community 76 - "sandbox_policy.py"
Cohesion: 0.31
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 77 - "Implementation order"
Cohesion: 0.22
Nodes (9): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, Implementation order (+1 more)

### Community 78 - "Product"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 79 - "1. Establish the baseline without changing it"
Cohesion: 0.40
Nodes (5): 1. Establish the baseline without changing it, N1 · Linux console and hardware inventory, N2 · Reconcile package, files and running service on Linux, N3 · Isolate the network failure, N4 · Authenticate the existing pairing from the Mac

### Community 80 - "task_socket.py"
Cohesion: 0.24
Nodes (6): _directory(), _encode(), _peer(), _receive(), request_task_service(), TaskSocketServer

### Community 81 - "electron-builder.config.js"
Cohesion: 0.33
Nodes (4): linuxExtraResources, protectRelayResources(), releaseKeyring, version

### Community 82 - "with"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 83 - "Compute Relay master plan and implementation tracker"
Cohesion: 0.25
Nodes (8): Completion order and scope decisions, Compute Relay master plan and implementation tracker, Current text handoff contract, Dependency ownership, Earlier source review and remaining requirements, Planning and tracking rules, Release and pilot evidence, What the user does

### Community 84 - "Implementation tracker"
Cohesion: 0.25
Nodes (8): Current evidence, Decisions for implementation, Execution sequence, How to resume and track work, How to test each change, Implementation tracker, Luna handoff, Parallel work rules

### Community 85 - "Launch blockers and fixes"
Cohesion: 0.22
Nodes (9): Distribution and release evidence, Fix checkpoint — 18 December, Harness2 evaluation, Launch blockers and fixes, Linux installation and recovery, Local AI and agent handoff, Pairing and authorization, Parallel implementation checkpoint (+1 more)

### Community 86 - "setup.sh"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 87 - "Repository guidance"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 88 - "3. Pair, authorize and complete a real handoff"
Cohesion: 0.40
Nodes (5): 3. Pair, authorize and complete a real handoff, A · Prove the owner controls access, D · Discover capabilities in a fresh agent session, J · Run the same task through three clients, timeout()

### Community 89 - "6. Record the result and restore the machines"
Cohesion: 0.50
Nodes (4): 6. Record the result and restore the machines, C1 · Acceptance decision, C2 · Cleanup and recovery, Run record

### Community 91 - "Compute Relay UI Design System"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 92 - "Compute Relay Worker protocol v1"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 93 - "package"
Cohesion: 0.29
Nodes (7): run, package, defaults, environment, runs-on, timeout-minutes, working-directory

### Community 94 - "include"
Cohesion: 0.29
Nodes (7): arch, runner, target, include, strategy, fail-fast, matrix

### Community 95 - "signed_candidate"
Cohesion: 0.29
Nodes (7): signed_candidate, default, description, type, True, workflow_dispatch, inputs

### Community 96 - "Google Harness2 workflow"
Cohesion: 0.29
Nodes (7): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Evaluation assignments and run record, First evaluation result, Google Harness2 workflow

### Community 102 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 103 - "Getting started with the v0.2.14 source preview"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 104 - "Compute Relay discovery and publishing"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 105 - "steps"
Cohesion: 0.47
Nodes (6): steps, steps, if, name, run, uses

### Community 107 - "Compute Relay model handoff"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 108 - "apply_mode"
Cohesion: 0.22
Nodes (7): PairingAnnouncement, apply_mode(), main(), start_pairing_review(), stop_pairing_review(), stop_role(), _stop_role()

### Community 109 - "connect_to_worker"
Cohesion: 0.32
Nodes (3): connect_to_worker(), AndroidWorkerTests, ConfigIOTests

### Community 112 - "Compute Relay project review, 13 December 2026"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 115 - "Work queue"
Cohesion: 0.40
Nodes (5): Build the status path and text handoff, Contracts to freeze in RLY-03, Establish the baseline, Validate and deliver, Work queue

### Community 116 - "Delivery and verification"
Cohesion: 0.40
Nodes (5): Decisions that still need evidence, Delivery and verification, Launch checklist, Release decision, Test ownership

### Community 122 - "Worker isolation requirement"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 123 - "Antigravity sessions (compute-relay)"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 125 - "Setup contract"
Cohesion: 0.50
Nodes (4): Coordinate changes and recover, Decide the action for each component, Determine what is needed, Setup contract

### Community 126 - "Security and deferred work"
Cohesion: 0.50
Nodes (4): Deferred acceptance, Deferred capabilities, Required for this milestone, Security and deferred work

### Community 128 - "Local inference fixture"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

## Knowledge Gaps
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay no-terminal setup` connect `Compute Relay no-terminal setup` to `single-install-setup.md`, `Sandbox`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.06867088607594937 - nodes in this community are weakly interconnected._
- **Why does `_write_launch_agent()` connect `_write_launch_agent` to `start_worker`, `discovery.py`, `json`, `lifecycle.py`, `Compute Relay no-terminal setup`, `os`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **Should `setup_checks.py` be split into smaller, more focused modules?**
  _Cohesion score 0.053555750658472345 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `LinuxWorkerHelperTests` to `._state`, `_read_sshd_config_xattrs`, `.test_effective_sshd_policy_is_checked_including_accepted_environment`, `json`, `.test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions`, `._systemd_output`, `.test_stop_disables_and_stops_fixed_unit_across_systemd_states`, `.test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts`, `.test_worker_refresh_gate_uses_the_private_task_socket`, `._package_commands`, `call`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Should `worker_helper.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Should `MagnitudeBackend` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._