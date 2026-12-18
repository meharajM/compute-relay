# Graph Report - compute-relay-graph.4F8RGy  (2026-12-18)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 2009 nodes · 4895 edges · 126 communities (91 shown, 35 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 245 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4240ef97`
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
- hashlib
- DesktopBackendSecurityTests
- compute_relay_worker.py
- relay_app.py
- compute_handoff.py
- .do_POST
- TaskWorkspaceStorageTests
- release_update.py
- LinuxWorkerHelperTests
- ComputeRelayTests
- read_json_object
- stat
- ProtocolError
- os
- WorkerAgentFailureTests
- HostScanner
- .handle
- steps
- main.js
- magnitude_release.py
- validate_ed25519_public_key
- integrate_agent
- WorkerCredentialTests
- parse_request_frame
- mcp_server
- Compute Relay
- CredentialError
- WorkerBeacon
- discovery.py
- fetch_local_agent_branch
- main
- lifecycle.py
- FakeTaskCgroup
- SetupOperations
- worker_is_running
- BuildInfoTests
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
- TaskService
- a2a_record_outcome
- accessibility.py
- single-install-setup.md
- Hardware acceptance and test procedures
- BuildInfoPackagingTests
- SetupUITests
- re
- time
- build
- candidate_manifest.py
- CgroupRoot
- mac
- sign-candidate
- cancel_job
- Task 3 fix report: Linux Worker identity and credentials
- HostStatusTransportTests
- ._systemd_output
- sandbox_policy.py
- Implementation order
- Product
- task_socket.py
- electron-builder.config.js
- with
- Compute Relay master plan and implementation tracker
- Implementation tracker
- Launch blockers and fixes
- setup.sh
- Repository guidance
- SearchResults
- Compute Relay UI Design System
- Compute Relay Worker protocol v1
- package
- include
- signed_candidate
- Google Harness2 workflow
- PackagingConfigTests
- _ShareHTTPServer
- A2AHandler
- scripts
- Getting started with the v0.2.14 source preview
- Compute Relay discovery and publishing
- steps
- Compute Relay model handoff
- PairingAnnouncement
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
5. `Compute Relay no-terminal setup` - 39 edges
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
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Previous checkpoint — 2026-12-04` --references--> `Sandbox`  [INFERRED]
  progress.md → app/sandbox_runtime.py

## Import Cycles
- None detected.

## Communities (126 total, 35 thin omitted)

### Community 1 - "setup_checks.py"
Cohesion: 0.09
Nodes (14): check_ai_readiness(), _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup(), _pkexec(), _run() (+6 more)

### Community 2 - "worker_helper.py"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 3 - "MagnitudeBackend"
Cohesion: 0.13
Nodes (6): MagnitudeBackend, _stream_lines(), FragmentedResponse, MagnitudeBackendTests, backend(), Response

### Community 4 - "Sandbox"
Cohesion: 0.10
Nodes (6): Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests, run()

### Community 5 - "pairing.py"
Cohesion: 0.10
Nodes (16): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing(), _private_file() (+8 more)

### Community 6 - "env"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 8 - "Compute Relay no-terminal setup"
Cohesion: 0.05
Nodes (40): 0.2.14 end-to-end release acceptance — 2026-12-09, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop relaunch loop — 2026-12-18, Desktop updater — 2026-12-09 (+32 more)

### Community 9 - "hashlib"
Cohesion: 0.29
Nodes (7): inspect_build(), _open_file(), _unique_object(), _validate(), generate(), git(), main()

### Community 10 - "DesktopBackendSecurityTests"
Cohesion: 0.09
Nodes (3): DesktopBackendSecurityTests, worker_status(), host_public_key()

### Community 11 - "compute_relay_worker.py"
Cohesion: 0.11
Nodes (34): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate(), a2a_directory() (+26 more)

### Community 12 - "relay_app.py"
Cohesion: 0.11
Nodes (23): worker_ssh_port(), _linux_credential_helper(), a2a_limits(), a2a_run_task(), a2a_workspace(), apply_runtime(), approve_worker_pairing(), _config() (+15 more)

### Community 13 - "compute_handoff.py"
Cohesion: 0.17
Nodes (26): a2a_record_decision(), a2a_response(), cmd_a2a_dispatch(), cmd_browser_mcp(), cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_project() (+18 more)

### Community 14 - ".do_POST"
Cohesion: 0.25
Nodes (10): get_local_ip(), apply_mode(), Handler, review_runtime(), review_setup(), _role_is_running(), run_cmd(), start_host_key_share() (+2 more)

### Community 15 - "TaskWorkspaceStorageTests"
Cohesion: 0.13
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 16 - "release_update.py"
Cohesion: 0.15
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 18 - "ComputeRelayTests"
Cohesion: 0.06
Nodes (10): cmd_inference(), cmd_init(), default_config(), main(), mcp_tool_call(), build_gpu_status(), gpu_name(), parse_lspci() (+2 more)

### Community 19 - "read_json_object"
Cohesion: 0.26
Nodes (13): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), change_inference_access(), _check_owned_entry(), _update_codex_toml(), _update_json() (+5 more)

### Community 20 - "stat"
Cohesion: 0.25
Nodes (11): _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents(), validate_bubblewrap_version() (+3 more)

### Community 21 - "ProtocolError"
Cohesion: 0.18
Nodes (8): validate_result(), _model_id(), _submit_payload(), _Task, emit(), _check_structure(), ProtocolError, _text_size()

### Community 22 - "os"
Cohesion: 0.14
Nodes (12): _open(), running(), _remove_managed_ssh_keys(), install(), main(), managed_root(), resource_problem(), serve() (+4 more)

### Community 24 - "HostScanner"
Cohesion: 0.18
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 26 - "steps"
Cohesion: 0.10
Nodes (21): jobs, sandbox-linux, unittest, os, name, runs-on, steps, id (+13 more)

### Community 27 - "main.js"
Cohesion: 0.15
Nodes (15): API_ROUTES, buildIdentity(), checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), getPythonBin(), getRelayRoot(), installDesktopUpdate() (+7 more)

### Community 28 - "magnitude_release.py"
Cohesion: 0.15
Nodes (9): ai_runtime_offer(), _allowed_url(), download_deb(), fetch_deb_offer(), _open(), _SafeRedirect, _unique(), verify_deb_offer() (+1 more)

### Community 29 - "validate_ed25519_public_key"
Cohesion: 0.23
Nodes (6): fetch_host_key(), HostKeyShare, PairingReview, validate_ed25519_public_key(), host_public_key(), PairingTransferTests

### Community 30 - "integrate_agent"
Cohesion: 0.17
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 32 - "parse_request_frame"
Cohesion: 0.16
Nodes (7): _credential_id_from_argv(), main(), parse_request_frame(), run_worker_protocol(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 33 - "mcp_server"
Cohesion: 0.16
Nodes (9): available_tools(), host_role_ready(), host_target_ready(), load_config(), mcp_server(), dispatch_tool(), finish_tool(), monitor_host_role() (+1 more)

### Community 34 - "Compute Relay"
Cohesion: 0.11
Nodes (19): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Compute Relay, Connect a coding agent, Contributing, Install v0.2.17 (+11 more)

### Community 35 - "CredentialError"
Cohesion: 0.33
Nodes (8): parse_pairing_record(), _check_helper_depth(), CredentialError, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object(), _utf8_size()

### Community 36 - "WorkerBeacon"
Cohesion: 0.20
Nodes (4): worker_platform(), WorkerBeacon, AndroidWorkerTests, WorkerBeaconLifecycleTests

### Community 37 - "discovery.py"
Cohesion: 0.16
Nodes (10): get_ssh_fingerprint(), list_pairing_requests(), ssh_host_key_path(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request() (+2 more)

### Community 39 - "main"
Cohesion: 0.14
Nodes (32): a2a_run(), agent_execute(), battery_info(), checked_branch(), checked_repo_url(), checkout_state(), clear_job(), clone_project() (+24 more)

### Community 40 - "lifecycle.py"
Cohesion: 0.06
Nodes (31): bind_runtime_owner(), _ensure_worker_state_dir(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command() (+23 more)

### Community 41 - "FakeTaskCgroup"
Cohesion: 0.15
Nodes (4): _launch_in_cgroup(), launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 42 - "SetupOperations"
Cohesion: 0.09
Nodes (7): SetupOperations, run(), SetupOperationsTests, apply(), inspect(), WorkerServiceStatusOnlyTests, service_state()

### Community 43 - "worker_is_running"
Cohesion: 0.19
Nodes (11): acquire(), release(), worker_is_running(), apply_setup(), load_saved_role(), main(), persist_role_state(), start_role() (+3 more)

### Community 45 - "worker_protocol.py"
Cohesion: 0.16
Nodes (14): _check_raw_depth(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential(), _load_trusted_module(), _load_worker_credentials() (+6 more)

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
Cohesion: 0.17
Nodes (10): connect_verified(), _Forward, _handle_fd(), _inside(), handle(), _loopback_up(), owner_uid(), _peer_uid() (+2 more)

### Community 50 - "request_worker"
Cohesion: 0.16
Nodes (6): inference_request(), _host_name(), _exchange_worker_frame(), request_worker(), HostInferenceTests, exchange()

### Community 51 - "env"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 52 - "server.py"
Cohesion: 0.24
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 53 - "call"
Cohesion: 0.18
Nodes (4): messages(), AccessibilityIntegrationTests, call(), request_start()

### Community 54 - "TaskCgroup"
Cohesion: 0.16
Nodes (3): _cleanup_task_cgroup(), TaskCgroup, CgroupV2Tests

### Community 56 - "a2a_record_outcome"
Cohesion: 0.26
Nodes (7): a2a_record_outcome(), cmd_a2a_stats(), delegations_path(), ledger_append(), read_delegations(), A2AHostTests, make_task()

### Community 57 - "accessibility.py"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 58 - "single-install-setup.md"
Cohesion: 0.24
Nodes (4): Architecture, Code review: Worker handoff, Handoff fix token comparison, Compute Relay remote memory and RDMA research

### Community 59 - "Hardware acceptance and test procedures"
Cohesion: 0.05
Nodes (43): 1. Establish the baseline without changing it, 2. Qualify the installed candidate, 3. Pair, authorize and complete a real handoff, 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, 6. Record the result and restore the machines, A · Prove the owner controls access, B1 · Freeze one configuration (+35 more)

### Community 61 - "SetupUITests"
Cohesion: 0.33
Nodes (3): _worker_update_pending_message(), SetupUITests, request()

### Community 62 - "re"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 63 - "time"
Cohesion: 0.14
Nodes (11): agent_path(), emit_event(), execute_agent_action(), group_exists(), ollama_chat(), pulse(), priority_command(), run_process() (+3 more)

### Community 64 - "build"
Cohesion: 0.15
Nodes (13): build, appId, deb, extraResources, files, linux, productName, afterInstall (+5 more)

### Community 65 - "candidate_manifest.py"
Cohesion: 0.60
Nodes (4): create(), digest(), names(), verify()

### Community 67 - "mac"
Cohesion: 0.50
Nodes (4): mac, category, icon, target

### Community 68 - "sign-candidate"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 70 - "cancel_job"
Cohesion: 0.24
Nodes (7): cancel_all_jobs(), cancel_job(), job_directory(), process_start_ticks(), record_job(), worker_service_active(), worker_stopping()

### Community 72 - "Task 3 fix report: Linux Worker identity and credentials"
Cohesion: 0.29
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 74 - "._systemd_output"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 76 - "sandbox_policy.py"
Cohesion: 0.27
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 77 - "Implementation order"
Cohesion: 0.22
Nodes (9): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, Implementation order (+1 more)

### Community 78 - "Product"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 80 - "task_socket.py"
Cohesion: 0.23
Nodes (7): worker_service_main(), _directory(), _encode(), _peer(), _receive(), request_task_service(), TaskSocketServer

### Community 81 - "electron-builder.config.js"
Cohesion: 0.25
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
- **35 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay master plan and implementation tracker` connect `Compute Relay master plan and implementation tracker` to `Google Harness2 workflow`, `Implementation order`, `Delivery and verification`, `Implementation tracker`, `Launch blockers and fixes`, `single-install-setup.md`, `Hardware acceptance and test procedures`, `Setup contract`, `Security and deferred work`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Should `setup_checks.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08536585365853659 - nodes in this community are weakly interconnected._
- **Why does `integrate_agent()` connect `integrate_agent` to `Work queue`, `read_json_object`, `relay_app.py`, `.do_POST`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Should `worker_helper.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `Compute Relay no-terminal setup` connect `Compute Relay no-terminal setup` to `single-install-setup.md`, `Sandbox`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Should `MagnitudeBackend` be split into smaller, more focused modules?**
  _Cohesion score 0.12535612535612536 - nodes in this community are weakly interconnected._
- **Should `Sandbox` be split into smaller, more focused modules?**
  _Cohesion score 0.09966777408637874 - nodes in this community are weakly interconnected._