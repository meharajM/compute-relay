# Graph Report - compute-relay  (2026-12-21)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 2107 nodes · 5065 edges · 119 communities (89 shown, 30 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 250 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9321930e`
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
- FakeModel
- Work queue
- test_desktop_backend_lifecycle.py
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
- `Build the status path and text handoff` --references--> `integrate_agent()`  [INFERRED]
  plans/single-install-setup.md → app/relay_app.py
- `Linux installation and recovery` --references--> `install_packages()`  [INFERRED]
  plans/single-install-setup.md → packaging/linux/worker_helper.py
- `Main-branch Worker Start recovery — 2026-12-19` --references--> `setup_worker()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Previous checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Physical Mint UX follow-up — 2026-12-18` --references--> `startBackend()`  [INFERRED]
  progress.md → desktop-app/main.js

## Import Cycles
- None detected.

## Communities (119 total, 30 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.07
Nodes (73): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate(), a2a_directory() (+65 more)

### Community 1 - "CredentialStore"
Cohesion: 0.05
Nodes (13): fetch_host_key(), HostKeyShare, PairingReview, _ShareHTTPServer, _normalize_host_public_key(), start_role(), validate_ed25519_public_key(), DesktopBackendSecurityTests (+5 more)

### Community 2 - "lifecycle.py"
Cohesion: 0.05
Nodes (39): ai_runtime_offer(), bind_runtime_owner(), _ensure_worker_state_dir(), install_ai_runtime(), install_desktop_repair(), install_desktop_update(), _linux_credential_helper(), _linux_helper() (+31 more)

### Community 3 - "CredentialStore"
Cohesion: 0.07
Nodes (12): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+4 more)

### Community 4 - "shutil"
Cohesion: 0.07
Nodes (55): _cancel_worker_refresh(), credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_ai_runtime() (+47 more)

### Community 5 - "task_socket.py"
Cohesion: 0.05
Nodes (20): MagnitudeBackend, _stream_lines(), check_ai_readiness(), _ai_inventory(), _bubblewrap(), _build_resources(), _cgroup(), inspect_setup() (+12 more)

### Community 7 - "Sandbox"
Cohesion: 0.08
Nodes (9): _Argument, _export_filter(), task_policy(), Sandbox, validate_worker_sandbox(), Previous checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests (+1 more)

### Community 8 - "Compute Relay no-terminal setup"
Cohesion: 0.04
Nodes (46): 0.2.14 end-to-end release acceptance — 2026-12-09, 0.2.19 preview release — 2026-12-18, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop archive consistency — 2026-12-18 (+38 more)

### Community 9 - "env"
Cohesion: 0.05
Nodes (42): 1. Establish the baseline without changing it, 2. Qualify the installed candidate, 3. Pair, authorize and complete a real handoff, 4. Exercise failure, recovery and resource limits, 5. Measure the Linux device and the user experience, 6. Record the result and restore the machines, A · Prove the owner controls access, B1 · Freeze one configuration (+34 more)

### Community 10 - "env"
Cohesion: 0.05
Nodes (38): description, required, ACCEPTANCE, GH_TOKEN, KEY_FINGERPRINT, PUBLIC_KEY, RUN_ID, SOURCE_SHA (+30 more)

### Community 11 - "read_json_object"
Cohesion: 0.08
Nodes (16): watch_desktop_parent(), acquire_exclusive_file_lock(), exclusive_file_lock(), release_exclusive_file_lock(), acquire(), _open(), release(), running() (+8 more)

### Community 12 - "magnitude_release.py"
Cohesion: 0.12
Nodes (23): connect_verified(), _inside(), _loopback_up(), owner_uid(), _peer_uid(), _receive_fd(), serve(), _bubblewrap_path() (+15 more)

### Community 13 - "MagnitudeBackend"
Cohesion: 0.11
Nodes (15): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), integrate_agent(), _check_owned_entry(), _copy_skill() (+7 more)

### Community 14 - "compute_handoff.py"
Cohesion: 0.13
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 15 - "LinuxWorkerHelperTests"
Cohesion: 0.17
Nodes (27): a2a_record_decision(), a2a_response(), cmd_a2a_dispatch(), cmd_browser_mcp(), cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_project() (+19 more)

### Community 16 - "relay_app.py"
Cohesion: 0.12
Nodes (20): get_local_ip(), PairingAnnouncement, worker_is_running(), apply_mode(), apply_runtime(), apply_setup(), Handler, installed_clients() (+12 more)

### Community 17 - "re"
Cohesion: 0.13
Nodes (15): _inspect_build_windows(), _open_file(), _unique_object(), _validate(), download_deb(), _unique(), verify_deb_offer(), validate_agent_request() (+7 more)

### Community 18 - "worker_service_main"
Cohesion: 0.09
Nodes (4): worker_service_main(), TaskSocketServer, WorkerServiceStatusOnlyTests, service_state()

### Community 19 - "release_update.py"
Cohesion: 0.08
Nodes (5): main(), build_gpu_status(), parse_lspci(), ComputeRelayTests, write()

### Community 20 - "inspect_build"
Cohesion: 0.13
Nodes (3): inspect_build(), BuildInfoTests, BuildInfoPackagingTests

### Community 21 - "relay_app.py"
Cohesion: 0.15
Nodes (22): a2a_limits(), a2a_run_task(), a2a_workspace(), approve_worker_pairing(), change_inference_access(), _config(), enroll_worker_credential(), _enroll_worker_credential() (+14 more)

### Community 23 - "DesktopBackendSecurityTests"
Cohesion: 0.12
Nodes (12): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing(), _private_file(), ssh_directory() (+4 more)

### Community 24 - "steps"
Cohesion: 0.09
Nodes (26): jobs, sandbox-linux, unittest, windows-host-smoke, os, name, on, pull_request (+18 more)

### Community 25 - "os"
Cohesion: 0.17
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 26 - "relay_browser.py"
Cohesion: 0.15
Nodes (13): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), release_for_version(), ReleaseRedirect, select_update() (+5 more)

### Community 27 - "main.js"
Cohesion: 0.12
Nodes (19): API_ROUTES, { app, autoUpdater, BrowserWindow, dialog, ipcMain }, checkForDesktopUpdate(), checkInstalledBuild(), createWindow(), crypto, fs, getPythonBin() (+11 more)

### Community 28 - "WorkerAgentFailureTests"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 29 - "discovery.py"
Cohesion: 0.14
Nodes (10): get_ssh_fingerprint(), list_pairing_requests(), parse_pairing_record(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon, _local_transfer_address() (+2 more)

### Community 30 - ".handle"
Cohesion: 0.18
Nodes (15): _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _is_uuid4(), _load_credential(), _load_trusted_module(), _load_worker_credentials() (+7 more)

### Community 32 - "main.js"
Cohesion: 0.18
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 34 - "ProtocolError"
Cohesion: 0.16
Nodes (7): _Task, TaskService, emit(), _check_raw_depth(), _finite_float(), ProtocolError, _reject_constant()

### Community 35 - "default_config"
Cohesion: 0.18
Nodes (4): parse_request_frame(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 36 - "parse_request_frame"
Cohesion: 0.14
Nodes (11): agent_execute(), agent_path(), execute_agent_action(), local_research(), ollama_chat(), pulse(), ollama_models(), parse_agent_action() (+3 more)

### Community 37 - "Compute Relay"
Cohesion: 0.12
Nodes (6): cmd_inference(), cmd_init(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 38 - "mcp_server"
Cohesion: 0.16
Nodes (10): _host_name(), available_tools(), host_role_ready(), host_target_ready(), load_config(), mcp_server(), dispatch_tool(), finish_tool() (+2 more)

### Community 39 - "SetupOperations"
Cohesion: 0.24
Nodes (3): SetupOperations, SetupOperationsTests, inspect()

### Community 40 - "Hardware acceptance and test procedures"
Cohesion: 0.14
Nodes (4): _launch_in_cgroup(), launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 41 - "pairing_transfer.py"
Cohesion: 0.15
Nodes (10): reusableBackendPort(), buildIdentity(), crypto, installedBuildIdentity(), path, assert, crypto, os (+2 more)

### Community 42 - "package.json"
Cohesion: 0.13
Nodes (15): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+7 more)

### Community 43 - "build"
Cohesion: 0.12
Nodes (17): build, appId, deb, extraResources, files, linux, mac, productName (+9 more)

### Community 44 - "pairing_transfer.py"
Cohesion: 0.20
Nodes (5): _fetch_json(), _review_code(), _review_digest(), review_host_request(), _ShareHandler

### Community 45 - "Compute Relay host and worker operating model"
Cohesion: 0.12
Nodes (16): Acceptance checklist, Compute Relay host and worker operating model, Desktop installation and relaunch flow, Direct Ethernet between the Mac and Linux, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview (+8 more)

### Community 46 - "Compute Relay host and worker operating model"
Cohesion: 0.12
Nodes (16): 1. Improve handoff and connection reliability, 2. Check a commit on Linux while the Mac stays interactive, 3. Keep large, reusable state on the Worker, 4. Schedule only work that benefits from Linux, Apple RDMA and EXO, Compute Relay resource sharing between a Mac and a Linux Worker, Direct cable setup for a later comparison, Direct Ethernet and HDMI (+8 more)

### Community 47 - "a2a_record_outcome"
Cohesion: 0.24
Nodes (6): a2a_record_outcome(), cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 48 - "hashlib"
Cohesion: 0.14
Nodes (14): APPLE_APP_SPECIFIC_PASSWORD, APPLE_ID, APPLE_TEAM_ID, COMPUTE_RELAY_ADHOC_SIGN, CSC_IDENTITY_AUTO_DISCOVERY, CSC_KEY_PASSWORD, CSC_LINK, EXPECTED_ARCH (+6 more)

### Community 49 - "FakeTaskCgroup"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 51 - "CgroupV2Tests"
Cohesion: 0.15
Nodes (13): Compute Relay, Connect a coding agent, Contributing, Install v0.2.17, License, Local AI text handoff — source preview, Preview transport, Public release v0.2.6 (+5 more)

### Community 52 - "SetupOperationsTests"
Cohesion: 0.27
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 53 - "request_worker"
Cohesion: 0.26
Nodes (4): inference_request(), validate_result(), _model_id(), _submit_payload()

### Community 54 - "request_worker"
Cohesion: 0.27
Nodes (3): request_worker(), HostInferenceTests, exchange()

### Community 55 - "server.py"
Cohesion: 0.17
Nodes (8): archive, assert, crypto, { extractFile }, fs, manifest, packaged, path

### Community 58 - "_exchange_worker_frame"
Cohesion: 0.20
Nodes (10): jobs, sign-candidate, name, permissions, contents, environment, if, needs (+2 more)

### Community 59 - "BuildInfoTests"
Cohesion: 0.18
Nodes (11): 1. Make the release reproducible, 2. Add one shared setup and repair flow, 3. Provision and verify the Linux Worker, 4. Make connectivity diagnosable from both screens, 5. Provision local AI from Compute Relay, 6. Finish Host and agent setup, 7. Protect upgrades, repair and removal, 8. Select an existing Linux system utility (+3 more)

### Community 61 - "_exchange_worker_frame"
Cohesion: 0.20
Nodes (3): _ssh_options(), _exchange_worker_frame(), AndroidWorkerTests

### Community 63 - "electron-builder.config.js"
Cohesion: 0.20
Nodes (6): { execFileSync }, fs, linuxExtraResources, path, protectRelayResources(), releaseKeyring

### Community 64 - "electron-builder.config.js"
Cohesion: 0.27
Nodes (4): fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 65 - "pairing.py"
Cohesion: 0.31
Nodes (3): _fingerprint(), remove_managed_authorized_keys(), _scan_host_key()

### Community 66 - ".test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts"
Cohesion: 0.22
Nodes (9): Distribution and release evidence, Fix checkpoint — 18 December, Harness2 evaluation, Launch blockers and fixes, Linux installation and recovery, Local AI and agent handoff, Pairing and authorization, Parallel implementation checkpoint (+1 more)

### Community 67 - "HostStatusTransportTests"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 68 - "_Forward"
Cohesion: 0.32
Nodes (3): _Forward, _handle_fd(), handle()

### Community 70 - "with"
Cohesion: 0.25
Nodes (8): with, compression-level, if-no-files-found, name, node-version, path, persist-credentials, python-version

### Community 71 - "Launch blockers and fixes"
Cohesion: 0.25
Nodes (8): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Evaluation assignments and run record, First evaluation result, Google Harness2 workflow, Role-reconcile follow-up — 2026-12-19

### Community 72 - "Product"
Cohesion: 0.25
Nodes (8): Completion order and scope decisions, Compute Relay master plan and implementation tracker, Current text handoff contract, Dependency ownership, Earlier source review and remaining requirements, Planning and tracking rules, Release and pilot evidence, What the user does

### Community 73 - "with"
Cohesion: 0.25
Nodes (8): Current evidence, Decisions for implementation, Execution sequence, How to resume and track work, How to test each change, Implementation tracker, Luna handoff, Parallel work rules

### Community 74 - "Implementation decisions for the remaining work"
Cohesion: 0.25
Nodes (8): Evidence needed to close the work, First work session, Implementation decisions for the remaining work, Linux setup and upgrades, Pairing, permissions and recovery, Private local inference, Receipts and real agent clients, Trusted installation and release

### Community 75 - "setup.sh"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 76 - "Implementation decisions for the remaining work"
Cohesion: 0.29
Nodes (5): Codebase exploration, Planning and documentation, Project learning, Repository guidance, Project learning

### Community 77 - "setup.sh"
Cohesion: 0.29
Nodes (3): _worker_update_pending_message(), SetupUITests, request()

### Community 78 - "Repository guidance"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 79 - "Compute Relay Worker protocol v1"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 80 - "Compute Relay Worker protocol v1"
Cohesion: 0.29
Nodes (7): run, package, defaults, environment, runs-on, timeout-minutes, working-directory

### Community 81 - "package"
Cohesion: 0.29
Nodes (7): arch, runner, target, include, strategy, fail-fast, matrix

### Community 82 - "include"
Cohesion: 0.29
Nodes (7): signed_candidate, on, workflow_dispatch, default, description, type, inputs

### Community 83 - "Task 3 fix report: Linux Worker identity and credentials"
Cohesion: 0.29
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 88 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 89 - "code-review-2026-12-03.md"
Cohesion: 0.33
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 90 - "start_role"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 91 - "SetupOperations"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 92 - "scripts"
Cohesion: 0.47
Nodes (6): steps, steps, if, name, run, uses

### Community 93 - "Getting started with the v0.2.14 source preview"
Cohesion: 0.33
Nodes (6): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Set up Codex on a Mac, Try a Linux test run

### Community 94 - "Compute Relay discovery and publishing"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 95 - "steps"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 97 - "Compute Relay model handoff"
Cohesion: 0.40
Nodes (5): Build the status path and text handoff, Contracts to freeze in RLY-03, Establish the baseline, Validate and deliver, Work queue

### Community 98 - "Compute Relay project review, 13 December 2026"
Cohesion: 0.40
Nodes (5): Decisions that still need evidence, Delivery and verification, Launch checklist, Release decision, Test ownership

### Community 103 - "test_desktop_backend_lifecycle.py"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 104 - "._package_commands"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 105 - "Setup contract"
Cohesion: 0.50
Nodes (4): Coordinate changes and recover, Decide the action for each component, Determine what is needed, Setup contract

### Community 106 - "SetupTests"
Cohesion: 0.50
Nodes (4): Deferred acceptance, Deferred capabilities, Required for this milestone, Security and deferred work

### Community 109 - "Antigravity sessions (compute-relay)"
Cohesion: 0.67
Nodes (3): Input, Local inference fixture, Record

## Knowledge Gaps
- **30 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay no-terminal setup` connect `Compute Relay no-terminal setup` to `lifecycle.py`, `Sandbox`, `main.js`, `magnitude_broker.py`?**
  _High betweenness centrality (0.066) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06730506155950752 - nodes in this community are weakly interconnected._
- **Why does `Compute Relay master plan and implementation tracker` connect `Product` to `env`, `magnitude_broker.py`, `BuildInfoTests`, `.test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts`, `Launch blockers and fixes`, `with`, `Implementation decisions for the remaining work`, `Compute Relay project review, 13 December 2026`, `Setup contract`, `SetupTests`?**
  _High betweenness centrality (0.059) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.052941176470588235 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `LinuxWorkerHelperTests` to `json`, `electron-builder.config.js`, `Google Harness2 workflow`, `._package_commands`, `_read_sshd_config_xattrs`, `AccessibilityIntegrationTests`, `.test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions`, `Compute Relay short`, `Compute Relay Short, version 2`, `_read_sshd_config_xattrs`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Should `lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05030864197530864 - nodes in this community are weakly interconnected._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.06978253813696851 - nodes in this community are weakly interconnected._