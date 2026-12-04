# Graph Report - compute-relay  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1303 nodes · 3292 edges · 68 communities (51 shown, 17 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 148 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `89b4561b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- CredentialStore
- worker_helper.py
- LinuxWorkerHelperTests
- Sandbox
- worker_protocol.py
- stat
- pairing.py
- DesktopBackendSecurityTests
- subprocess
- relay_app.py
- Compute Relay security implementation plan
- ComputeRelayTests
- TaskWorkspaceStorageTests
- compute_handoff.py
- WorkerLifecycleTests
- shutil
- HostKeyShare
- relay_browser.py
- a2a_record_outcome
- steps
- HostScanner
- mcp_server
- WorkerAgentFailureTests
- sandbox_runtime.py
- main
- .do_POST
- TaskCgroup
- server.py
- Compute Relay
- CgroupV2Tests
- accessibility.py
- main.js
- package.json
- FakeTaskCgroup
- build
- Compute Relay host and worker operating model
- WorkerServiceStatusOnlyTests
- Execution phases
- CgroupRoot
- .test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts
- HostStatusTransportTests
- discovery.py
- WorkerBeacon
- sandbox_policy.py
- progress.md
- Plan: install, pair, and work without terminal commands
- Product
- Compute Relay no-terminal setup
- setup.sh
- A2AHandler
- Compute Relay UI Design System
- Repository guidance
- scripts
- Architectural decisions
- linux
- SetupTests
- _ShareHandler
- electron-builder.config.js
- Antigravity sessions (compute-relay)
- stage-python-runtime.sh
- Compute Relay status
- author
- worker.sh
- PackagingConfigTests
- after-install.sh

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 41 edges
2. `LinuxWorkerHelperTests` - 40 edges
3. `Sandbox` - 34 edges
4. `request_worker()` - 33 edges
5. `CredentialStore` - 32 edges
6. `main()` - 31 edges
7. `WorkerCredentialTests` - 29 edges
8. `DesktopBackendSecurityTests` - 29 edges
9. `TaskWorkspaceStorageTests` - 27 edges
10. `CredentialError` - 26 edges

## Surprising Connections (you probably didn't know these)
- `Current checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Current checkpoint — 2026-12-04` --references--> `Sandbox`  [INFERRED]
  progress.md → app/sandbox_runtime.py
- `Fixes` --references--> `lstat()`  [INFERRED]
  .superpowers/sdd/task-3-fix-report.md → tests/test_sandbox_runtime.py
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (68 total, 17 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.05
Nodes (89): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate(), a2a_directory() (+81 more)

### Community 1 - "CredentialStore"
Cohesion: 0.07
Nodes (11): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+3 more)

### Community 2 - "worker_helper.py"
Cohesion: 0.09
Nodes (43): credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages(), install_unit() (+35 more)

### Community 3 - "LinuxWorkerHelperTests"
Cohesion: 0.05
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 4 - "Sandbox"
Cohesion: 0.10
Nodes (6): Sandbox, validate_worker_sandbox(), Current checkpoint — 2026-12-04, capture_process(), SandboxRuntimeTests, run()

### Community 5 - "worker_protocol.py"
Cohesion: 0.10
Nodes (20): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential() (+12 more)

### Community 6 - "stat"
Cohesion: 0.11
Nodes (17): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), integrate_agent(), _copy_skill(), _resolve_user_symlink() (+9 more)

### Community 7 - "pairing.py"
Cohesion: 0.12
Nodes (16): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing() (+8 more)

### Community 8 - "DesktopBackendSecurityTests"
Cohesion: 0.11
Nodes (6): validate_ed25519_public_key(), AccessibilityIntegrationTests, call(), DesktopBackendSecurityTests, worker_status(), host_public_key()

### Community 9 - "subprocess"
Cohesion: 0.16
Nodes (23): worker_ssh_port(), _ensure_worker_state_dir(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), _prepare_ssh_runtime(), process_start_ticks(), _remove_managed_ssh_keys() (+15 more)

### Community 10 - "relay_app.py"
Cohesion: 0.11
Nodes (24): a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), _config(), enroll_worker_credential(), _enroll_worker_credential(), _is_server_uuid() (+16 more)

### Community 12 - "Compute Relay security implementation plan"
Cohesion: 0.06
Nodes (27): Acceptance, Boundary, Worker isolation requirement, Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits (+19 more)

### Community 13 - "ComputeRelayTests"
Cohesion: 0.09
Nodes (4): default_config(), mcp_tool_call(), ComputeRelayTests, messages()

### Community 14 - "TaskWorkspaceStorageTests"
Cohesion: 0.15
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 15 - "compute_handoff.py"
Cohesion: 0.18
Nodes (21): a2a_response(), cmd_browser_mcp(), cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_models(), cmd_project(), cmd_run() (+13 more)

### Community 16 - "WorkerLifecycleTests"
Cohesion: 0.10
Nodes (5): _linux_credential_helper(), notify_systemd_ready(), _run_bounded_credential_helper(), _trusted_pkexec(), WorkerLifecycleTests

### Community 17 - "shutil"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 18 - "HostKeyShare"
Cohesion: 0.16
Nodes (6): fetch_host_key(), HostKeyShare, _local_transfer_address(), _ShareHTTPServer, host_public_key(), PairingTransferTests

### Community 19 - "relay_browser.py"
Cohesion: 0.17
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 20 - "a2a_record_outcome"
Cohesion: 0.19
Nodes (15): a2a_record_decision(), a2a_record_outcome(), cmd_a2a_dispatch(), cmd_a2a_stats(), delegations_path(), format_age(), format_task(), format_task_table() (+7 more)

### Community 21 - "steps"
Cohesion: 0.10
Nodes (21): jobs, sandbox-linux, unittest, os, name, runs-on, steps, id (+13 more)

### Community 22 - "HostScanner"
Cohesion: 0.20
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 23 - "mcp_server"
Cohesion: 0.15
Nodes (10): host_role_ready(), load_config(), mcp_server(), cancel_remote(), dispatch_tool(), report_progress(), finish_tool(), monitor_host_role() (+2 more)

### Community 25 - "sandbox_runtime.py"
Cohesion: 0.21
Nodes (11): _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents(), validate_bubblewrap_version() (+3 more)

### Community 26 - "main"
Cohesion: 0.12
Nodes (4): cmd_init(), main(), write(), HostHandoffRecoveryTests

### Community 28 - ".do_POST"
Cohesion: 0.23
Nodes (8): apply_mode(), Handler, _role_is_running(), run_cmd(), start_role(), _start_role(), _unique_request_object(), request_start()

### Community 30 - "server.py"
Cohesion: 0.25
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 31 - "Compute Relay"
Cohesion: 0.14
Nodes (13): Check or troubleshoot setup, Compute Relay, Desktop app installation, Development, Host / Worker status flow, How it works, License, Linux (Debian/Ubuntu, amd64) (+5 more)

### Community 33 - "accessibility.py"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 34 - "main.js"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 35 - "package.json"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 36 - "FakeTaskCgroup"
Cohesion: 0.18
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 37 - "build"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 38 - "Compute Relay host and worker operating model"
Cohesion: 0.17
Nodes (12): Acceptance checklist, Compute Relay host and worker operating model, Current status-only transport, Follow-up findings not fixed here, Host lifecycle fixes verified in source, Install, repair, and app identity, Pairing, security, and tunnels, Role and request flow (+4 more)

### Community 40 - "Execution phases"
Cohesion: 0.18
Nodes (11): Execution phases, Phase 10: supported-machine acceptance and release packaging, Phase 1: establish a safe baseline and recoverable configuration, Phase 2: self-contained application startup, Phase 3: graphical worker setup and owned background lifecycle, Phase 4: trustworthy discovery and public-key pairing, Phase 5: real connection readiness, agent activation, and remote work, Phase 6: managed tunnels, reconnect, cancellation, and shutdown (+3 more)

### Community 42 - ".test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts"
Cohesion: 0.20
Nodes (6): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification, lstat()

### Community 44 - "discovery.py"
Cohesion: 0.36
Nodes (4): get_local_ip(), get_ssh_fingerprint(), ssh_host_key_path(), worker_platform()

### Community 46 - "sandbox_policy.py"
Cohesion: 0.31
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 47 - "progress.md"
Cohesion: 0.25
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 48 - "Plan: install, pair, and work without terminal commands"
Cohesion: 0.22
Nodes (9): Completion standard, Confirmed requirements, Current gaps and module scope, Documentation consulted, Inputs needed during execution, Phase dependencies and execution order, Plan: install, pair, and work without terminal commands, Resume instructions (+1 more)

### Community 49 - "Product"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 50 - "Compute Relay no-terminal setup"
Cohesion: 0.25
Nodes (8): Compute Relay no-terminal setup, Current source, sync, and build, Host/Worker learning and follow-through, Real-app checks, Remaining acceptance work, Risks and constraints, Updated build from operating-model fixes, Worker-start fix and next build

### Community 51 - "setup.sh"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 53 - "Compute Relay UI Design System"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 54 - "Repository guidance"
Cohesion: 0.33
Nodes (4): Codebase exploration, Project learning, Repository guidance, Project learning

### Community 55 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 56 - "Architectural decisions"
Cohesion: 0.33
Nodes (6): Architectural decisions, Distribution and runtimes, Network and firewall, SSH connection and pairing, State, configuration, and integrations, UI and background worker ownership

### Community 57 - "linux"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 61 - "Antigravity sessions (compute-relay)"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 63 - "Compute Relay status"
Cohesion: 0.50
Nodes (3): Compute Relay status, Pair and verify, Read status

### Community 64 - "author"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **17 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay no-terminal setup` connect `Compute Relay no-terminal setup` to `Sandbox`, `progress.md`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0515596068936049 - nodes in this community are weakly interconnected._
- **Why does `_write_launch_agent()` connect `subprocess` to `compute_relay_worker.py`, `WorkerLifecycleTests`, `Compute Relay no-terminal setup`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.07229832572298325 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `LinuxWorkerHelperTests` to `json`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `worker_helper.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08665269042627533 - nodes in this community are weakly interconnected._
- **Should `LinuxWorkerHelperTests` be split into smaller, more focused modules?**
  _Cohesion score 0.05142857142857143 - nodes in this community are weakly interconnected._