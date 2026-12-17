# Graph Report - compute-relay  (2026-12-17)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1653 nodes · 4095 edges · 96 communities (70 shown, 26 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 184 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `144034f2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- time
- CredentialStore
- LinuxWorkerHelperTests
- LinuxWorkerHelperTests
- task_socket.py
- doctor.py
- pairing.py
- discovery.py
- compute_handoff.py
- os
- with
- relay_app.py
- TaskWorkspaceStorageTests
- lifecycle.py
- compute_relay_worker.py
- main
- mcp_server
- run_process
- Execution phases
- worker_protocol.py
- release_update.py
- validate_ed25519_public_key
- ComputeRelayTests
- HostKeyShare
- ProtocolError
- Sandbox
- task_service.py
- a2a_record_outcome
- WorkerAgentFailureTests
- steps
- Compute Relay
- sandbox_policy.py
- pairing_transfer.py
- sandbox_runtime.py
- Compute Relay no-terminal setup
- DesktopBackendSecurityTests
- read_json_object
- parse_request_frame
- default_config
- Compute Relay remote memory and RDMA research
- magnitude_backend.py
- Compute Relay • Mac lead agent and Linux model handoff
- server.py
- Compute Relay
- .do_POST
- integrate_agent
- CgroupV2Tests
- package.json
- Compute Relay security implementation plan
- FakeTaskCgroup
- .handle
- Compute Relay delivery plan
- Compute Relay host and worker operating model
- accessibility.py
- release
- build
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
- SearchResults
- scripts
- code-review-2026-12-03.md
- electron-builder.config.js
- Getting started with the v0.2.14 source preview
- Compute Relay discovery and publishing
- Compute Relay model handoff
- Response
- PairingAnnouncement
- _ShareHandler
- connect_to_worker
- linux
- Compute Relay project review, 13 December 2026
- SetupTests
- Local inference fixture
- Worker isolation requirement
- Antigravity sessions (compute-relay)
- stage-python-runtime.sh
- Compute Relay short
- Compute Relay Short, version 2
- worker.sh
- PackagingConfigTests
- after-install.sh

## God Nodes (most connected - your core abstractions)
1. `DesktopBackendSecurityTests` - 45 edges
2. `ComputeRelayTests` - 41 edges
3. `LinuxWorkerHelperTests` - 41 edges
4. `request_worker()` - 36 edges
5. `Sandbox` - 35 edges
6. `validate_ed25519_public_key()` - 33 edges
7. `CredentialStore` - 33 edges
8. `CredentialError` - 31 edges
9. `main()` - 31 edges
10. `ProtocolError` - 30 edges

## Surprising Connections (you probably didn't know these)
- `Shared constraints` --references--> `Sandbox`  [INFERRED]
  plans/sandbox-completion.md → app/sandbox_runtime.py
- `Previous checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Previous checkpoint — 2026-12-04` --references--> `Sandbox`  [INFERRED]
  progress.md → app/sandbox_runtime.py
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (96 total, 26 thin omitted)

### Community 1 - "time"
Cohesion: 0.26
Nodes (9): agent_execute(), agent_path(), execute_agent_action(), local_research(), ollama_chat(), ollama_models(), parse_agent_action(), validate_agent_request() (+1 more)

### Community 2 - "CredentialStore"
Cohesion: 0.07
Nodes (12): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+4 more)

### Community 3 - "LinuxWorkerHelperTests"
Cohesion: 0.09
Nodes (45): credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages(), install_unit() (+37 more)

### Community 4 - "LinuxWorkerHelperTests"
Cohesion: 0.05
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 5 - "task_socket.py"
Cohesion: 0.07
Nodes (10): worker_service_main(), CgroupRoot, _directory(), _encode(), _peer(), _receive(), request_task_service(), TaskSocketServer (+2 more)

### Community 6 - "doctor.py"
Cohesion: 0.14
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 7 - "pairing.py"
Cohesion: 0.11
Nodes (16): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing(), _private_file() (+8 more)

### Community 8 - "discovery.py"
Cohesion: 0.10
Nodes (10): HostScanner, parse_pairing_record(), parse_worker_datagram(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon, DiscoveryValidationTests (+2 more)

### Community 9 - "compute_handoff.py"
Cohesion: 0.19
Nodes (17): _host_name(), a2a_response(), cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_project(), cmd_run(), cmd_status() (+9 more)

### Community 10 - "os"
Cohesion: 0.15
Nodes (12): acquire(), _open(), running(), install(), main(), managed_root(), resource_problem(), serve() (+4 more)

### Community 11 - "with"
Cohesion: 0.06
Nodes (35): run, CSC_IDENTITY_AUTO_DISCOVERY, EXPECTED_ARCH, PACKAGE_TARGET, arch, runner, target, jobs (+27 more)

### Community 12 - "relay_app.py"
Cohesion: 0.15
Nodes (17): _linux_credential_helper(), a2a_limits(), a2a_workspace(), approve_worker_pairing(), _config(), enroll_worker_credential(), _enroll_worker_credential(), _is_server_uuid() (+9 more)

### Community 13 - "TaskWorkspaceStorageTests"
Cohesion: 0.14
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 14 - "lifecycle.py"
Cohesion: 0.08
Nodes (25): _ensure_worker_state_dir(), install_desktop_update(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), notify_systemd_ready(), _prepare_ssh_runtime(), process_start_ticks() (+17 more)

### Community 15 - "compute_relay_worker.py"
Cohesion: 0.11
Nodes (36): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate(), a2a_directory() (+28 more)

### Community 16 - "main"
Cohesion: 0.17
Nodes (25): a2a_run(), battery_info(), checked_branch(), checked_repo_url(), checkout_state(), clear_job(), clone_project(), create_worktree() (+17 more)

### Community 17 - "mcp_server"
Cohesion: 0.11
Nodes (12): available_tools(), discover_project(), git_value(), host_role_ready(), host_target_ready(), load_config(), mcp_server(), dispatch_tool() (+4 more)

### Community 18 - "run_process"
Cohesion: 0.12
Nodes (17): cancel_all_jobs(), cancel_job(), emit_event(), group_exists(), job_directory(), job_paths(), pulse(), priority_command() (+9 more)

### Community 19 - "Execution phases"
Cohesion: 0.07
Nodes (26): Architectural decisions, Completion standard, Confirmed requirements, Current gaps and module scope, Distribution and runtimes, Documentation consulted, Execution phases, Inputs needed during execution (+18 more)

### Community 20 - "worker_protocol.py"
Cohesion: 0.14
Nodes (14): _check_raw_depth(), _credential_id_from_argv(), dispatch_request(), _error_response(), _load_credential(), _load_trusted_module(), _load_worker_credentials(), main() (+6 more)

### Community 21 - "release_update.py"
Cohesion: 0.18
Nodes (9): download_package(), install_linux_update(), latest_update(), linux_package_state(), open_release_url(), ReleaseRedirect, select_update(), version_parts() (+1 more)

### Community 22 - "validate_ed25519_public_key"
Cohesion: 0.14
Nodes (3): validate_ed25519_public_key(), worker_status(), host_public_key()

### Community 23 - "ComputeRelayTests"
Cohesion: 0.09
Nodes (3): main(), ComputeRelayTests, write()

### Community 24 - "HostKeyShare"
Cohesion: 0.18
Nodes (5): HostKeyShare, PairingReview, _ShareHTTPServer, host_public_key(), PairingTransferTests

### Community 25 - "ProtocolError"
Cohesion: 0.14
Nodes (6): _Task, TaskService, emit(), _finite_float(), ProtocolError, FakeModel

### Community 27 - "task_service.py"
Cohesion: 0.23
Nodes (7): inference_request(), validate_result(), _model_id(), _submit_payload(), _check_structure(), _is_uuid4(), _text_size()

### Community 28 - "a2a_record_outcome"
Cohesion: 0.17
Nodes (16): a2a_record_decision(), a2a_record_outcome(), cmd_a2a_dispatch(), cmd_a2a_stats(), delegations_path(), format_age(), format_task(), format_task_table() (+8 more)

### Community 30 - "steps"
Cohesion: 0.10
Nodes (21): jobs, sandbox-linux, unittest, os, name, runs-on, steps, id (+13 more)

### Community 31 - "Compute Relay"
Cohesion: 0.17
Nodes (11): API_ROUTES, checkForDesktopUpdate(), createWindow(), getPythonBin(), getRelayRoot(), installDesktopUpdate(), loadRelayDocument(), requestBackend() (+3 more)

### Community 32 - "sandbox_policy.py"
Cohesion: 0.24
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 33 - "pairing_transfer.py"
Cohesion: 0.27
Nodes (6): fetch_host_key(), _fetch_json(), _local_transfer_address(), _review_code(), _review_digest(), review_host_request()

### Community 34 - "sandbox_runtime.py"
Cohesion: 0.23
Nodes (11): _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents(), validate_bubblewrap_version() (+3 more)

### Community 35 - "Compute Relay no-terminal setup"
Cohesion: 0.10
Nodes (21): 0.2.14 end-to-end release acceptance — 2026-12-09, Agent-assisted setup — 2026-12-16, Compute Relay no-terminal setup, Compute Relay short — 2026-12-16, Continuation check — 2026-12-09, Current source, sync, and build, Desktop updater — 2026-12-09, Discovery and video — 2026-12-16 (+13 more)

### Community 37 - "read_json_object"
Cohesion: 0.25
Nodes (12): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), change_inference_access(), _update_codex_toml(), _update_json(), _update_opencode() (+4 more)

### Community 38 - "parse_request_frame"
Cohesion: 0.23
Nodes (4): parse_request_frame(), request_frame(), run_main_from_pipe(), WorkerProtocolTests

### Community 39 - "default_config"
Cohesion: 0.14
Nodes (7): cmd_browser_mcp(), cmd_inference(), cmd_init(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 40 - "Compute Relay remote memory and RDMA research"
Cohesion: 0.11
Nodes (19): 1. Apple's RDMA design is transport plus a distributed runtime, 2. EXO is a practical Apple-cluster prototype, 3. Magnitude's tiering is local to the machine running Magnitude, 4. Existing generic RPC is not a safe production shortcut, 5. Compute Relay already has the right control-plane direction, but no released inference flow, Answer, Apple RDMA cluster backend, Compute Relay remote memory and RDMA research (+11 more)

### Community 41 - "magnitude_backend.py"
Cohesion: 0.20
Nodes (3): MagnitudeBackend, _stream_lines(), MagnitudeBackendTests

### Community 42 - "Compute Relay • Mac lead agent and Linux model handoff"
Cohesion: 0.11
Nodes (18): 1. Prepare a reproducible task, 2. Compare the baseline with a proposed improvement, 3. Evaluate Relay behavior, 4. Keep, revise or discard, Compute Relay • Mac lead agent and Linux model handoff, First evaluation result, Frozen interface, Google Harness2 workflow (+10 more)

### Community 43 - "server.py"
Cohesion: 0.24
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 44 - "Compute Relay"
Cohesion: 0.11
Nodes (18): 1. Check for an existing installation, 2. Install the CLI and skill on a fresh Mac, 3. Authorize the Linux Worker, 4. Verify before running a task, Compute Relay, Connect a coding agent, Contributing, License (+10 more)

### Community 45 - ".do_POST"
Cohesion: 0.20
Nodes (11): get_local_ip(), get_ssh_fingerprint(), list_pairing_requests(), Handler, _normalize_host_public_key(), prepare_worker_pairing_review(), _role_is_running(), run_cmd() (+3 more)

### Community 46 - "integrate_agent"
Cohesion: 0.19
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 48 - "package.json"
Cohesion: 0.14
Nodes (14): author, email, name, description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1 (+6 more)

### Community 49 - "Compute Relay security implementation plan"
Cohesion: 0.12
Nodes (16): 1. Product requirements and current evidence, 2. Threat model and limits, 3. Target trust boundary, 4. Implementation work packages, 5. Dependencies and implementation order, 6. Verification matrix, 7. Review and release gates, 8. Immediate next implementation tasks (+8 more)

### Community 50 - "FakeTaskCgroup"
Cohesion: 0.15
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 52 - "Compute Relay delivery plan"
Cohesion: 0.13
Nodes (15): A1. Match public instructions to downloadable packages, A2. Verify installation and upgrade using release artifacts, A3. Make MCP discovery and desktop readiness truthful, Acceptance, rollout and adoption, B1. Establish one usable configuration and one repeatable fixture, B2. Complete the authenticated task boundary, B3. Run Magnitude on the Worker machine and submit Host subtasks, B4. Deliver Worker model choice and streamed subtask results to the Host agent (+7 more)

### Community 53 - "Compute Relay host and worker operating model"
Cohesion: 0.14
Nodes (14): Acceptance checklist, Compute Relay host and worker operating model, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Installed status baseline and source inference preview, Pairing, security, and tunnels, Remote memory and RDMA (+6 more)

### Community 54 - "accessibility.py"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 55 - "release"
Cohesion: 0.26
Nodes (9): release(), apply_mode(), load_saved_role(), main(), start_role(), _start_role(), stop_pairing_review(), stop_role() (+1 more)

### Community 56 - "build"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 60 - "A2AHandler"
Cohesion: 0.27
Nodes (4): a2a_run_task(), a2a_token(), A2AHandler, run_worker_op()

### Community 62 - ".test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts"
Cohesion: 0.20
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 64 - "Product"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 65 - ".test_worker_credential_enrollment_ensures_then_adds_and_saves_only_server_metadata"
Cohesion: 0.22
Nodes (4): messages(), AccessibilityIntegrationTests, call(), request_start()

### Community 66 - "Sandbox functional completion"
Cohesion: 0.25
Nodes (7): Evidence ledger, Sandbox functional completion, Shared constraints, Task 1 — task service and dispatcher, Task 2 — committed project transfer and results, Task 3 — scoped public network broker, Task 4 — integration and remaining capability brokers

### Community 67 - "setup.sh"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 68 - "Compute Relay UI Design System"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 69 - "Compute Relay Worker protocol v1"
Cohesion: 0.29
Nodes (7): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping

### Community 70 - "Repository guidance"
Cohesion: 0.33
Nodes (4): Codebase exploration, Project learning, Repository guidance, Project learning

### Community 72 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 73 - "code-review-2026-12-03.md"
Cohesion: 0.33
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 76 - "Getting started with the v0.2.14 source preview"
Cohesion: 0.33
Nodes (6): CLI and troubleshooting, Connect an agent, Getting started with the v0.2.14 source preview, Install and pair, Preview updates, What you grant

### Community 77 - "Compute Relay discovery and publishing"
Cohesion: 0.33
Nodes (5): Compute Relay discovery and publishing, GitHub About, Measurement, Publish and maintain, What readers are looking for

### Community 78 - "Compute Relay model handoff"
Cohesion: 0.33
Nodes (5): Command line, Compute Relay model handoff, Delegate one task, Pair and verify, Read status

### Community 84 - "linux"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 85 - "Compute Relay project review, 13 December 2026"
Cohesion: 0.40
Nodes (5): Compute Relay project review, 13 December 2026, Earning users and contributors, Findings in priority order, Integrating Magnitude, Verification scope

### Community 87 - "Local inference fixture"
Cohesion: 0.50
Nodes (3): Input, Local inference fixture, Record

### Community 88 - "Worker isolation requirement"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 89 - "Antigravity sessions (compute-relay)"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

## Knowledge Gaps
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay no-terminal setup` connect `Compute Relay no-terminal setup` to `progress.md`, `validate_worker_sandbox`?**
  _High betweenness centrality (0.141) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.0712280701754386 - nodes in this community are weakly interconnected._
- **Why does `_write_launch_agent()` connect `lifecycle.py` to `discovery.py`, `json`, `os`, `Compute Relay no-terminal setup`?**
  _High betweenness centrality (0.140) - this node is a cross-community bridge._
- **Should `LinuxWorkerHelperTests` be split into smaller, more focused modules?**
  _Cohesion score 0.08571428571428572 - nodes in this community are weakly interconnected._
- **Why does `Real-app checks` connect `Compute Relay no-terminal setup` to `lifecycle.py`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Should `LinuxWorkerHelperTests` be split into smaller, more focused modules?**
  _Cohesion score 0.05019607843137255 - nodes in this community are weakly interconnected._
- **Should `task_socket.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06859903381642513 - nodes in this community are weakly interconnected._