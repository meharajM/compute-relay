# Graph Report - compute-relay  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1103 nodes · 2838 edges · 69 communities (39 shown, 30 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 108 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `86dc6b4b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- os
- Worker Credential Management
- lifecycle.py
- worker_helper.py
- doctor.py
- worker_protocol.py
- Sandbox
- Host Identity and Pairing
- DesktopBackendSecurityTests
- relay_app.py
- ComputeRelayTests
- compute_relay_worker.py
- Handoff Command Dispatch
- run_process
- read_json_object
- Any
- CLI and MCP Tools
- main
- steps
- WorkerAgentFailureTests
- pairing.py
- HostScanner
- mcp_server
- Desktop Inspection and Actions
- server.py
- Electron Main Process
- time
- Build and Packaging Config
- default_config
- integrate_agent
- a2a_card
- A2AHostTests
- package.json
- build
- a2a_read_task
- HostStatusTransportTests
- .do_POST
- A2AHandler
- SearchResults
- _ssh_options
- scripts
- Packaging Resource Tests
- linux
- SetupTests
- stage-python-runtime.sh
- UI Design System
- Model Context Protocol
- Release Packaging Phase
- Discovery Trust Phase
- Connection Readiness Phase
- Managed Tunnels Phase
- author
- Local Model Phase
- Migration and Revocation Phase
- LAN Discovery Feature
- MCP Integration Feature
- Release Review Gates
- Version 0.2.0
- models.list
- task.cancel
- task.get
- Client Integration Refresh
- Worker Data-loss Incident
- Compute Handoff Skill
- worker.sh
- after-install.sh

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 40 edges
2. `LinuxWorkerHelperTests` - 36 edges
3. `request_worker()` - 33 edges
4. `CredentialStore` - 32 edges
5. `main()` - 31 edges
6. `WorkerCredentialTests` - 29 edges
7. `run_process()` - 26 edges
8. `read_json_object()` - 25 edges
9. `CredentialError` - 25 edges
10. `DesktopBackendSecurityTests` - 24 edges

## Surprising Connections (you probably didn't know these)
- `WorkerBeaconLifecycleTests` --uses--> `WorkerBeacon`  [INFERRED]
  tests/test_discovery.py → app/discovery.py
- `HostScannerLifecycleTests` --uses--> `HostScanner`  [INFERRED]
  tests/test_discovery.py → app/discovery.py
- `request_worker()` --calls--> `ssh_directory()`  [EXTRACTED]
  compute_handoff.py → app/pairing.py
- `request_worker()` --calls--> `_fingerprint()`  [EXTRACTED]
  compute_handoff.py → app/pairing.py
- `load_config()` --calls--> `_host_name()`  [EXTRACTED]
  compute_handoff.py → app/pairing.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **AI Agent Integrations** — mcp_bridge, compute_handoff_py, readme_md [EXTRACTED 0.90]
- **MCP Integration Flow** — compute_relay_app, codex, vs_code_copilot, compute_handoff_py [EXTRACTED 0.90]
- **Compute Relay System Architecture** — compute_relay_desktop, mcp_bridge, worker_status_transport [EXTRACTED 0.95]
- **Linux Worker Hardening Flow** — progress_linux_worker_service_identity, progress_linux_identity_foundation, app_sandbox_runtime [EXTRACTED 0.95]
- **Worker Capability Gates** — capability_gate_b, capability_gate_c, capability_gate_d, capability_gate_e, capability_gate_f [EXTRACTED 1.00]
- **Compute Relay Operating Model** — docs_host_worker_operating_model_host_mode, docs_host_worker_operating_model_worker_mode, docs_host_worker_operating_model_status_only_cutover [EXTRACTED 1.00]
- **Protocol Operations** — operation_worker_status, operation_models_list, operation_task_submit, operation_task_get, operation_task_cancel, operation_task_artifact_read [EXTRACTED 1.00]
- **Relay System Architecture** — electron_app, python_backend, worker_service, openssh [EXTRACTED 1.00]
- **Security Implementation Dependency Flow** — security_plan_package_a, security_plan_package_b, security_plan_package_c, security_plan_package_d, security_plan_package_e, security_plan_package_f, security_plan_package_g [EXTRACTED 1.00]
- **Security and Isolation Flow** — plans_worker_isolation, bubblewrap, openssh [INFERRED 0.85]
- **Status-only Transition** — progress_status_only_route_audit, progress_host_status_only_cutover, app_worker_protocol [INFERRED 0.85]
- **App Core Logic** — app_lifecycle_py, app_pairing_py, app_relay_app_py [INFERRED 0.90]

## Communities (69 total, 30 thin omitted)

### Community 0 - "os"
Cohesion: 0.07
Nodes (24): get_local_ip(), get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon, App Lifecycle, App Pairing (+16 more)

### Community 1 - "Worker Credential Management"
Cohesion: 0.07
Nodes (12): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+4 more)

### Community 2 - "lifecycle.py"
Cohesion: 0.06
Nodes (29): _ensure_worker_state_dir(), _linux_credential_helper(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), notify_systemd_ready(), _prepare_ssh_runtime(), process_start_ticks() (+21 more)

### Community 3 - "worker_helper.py"
Cohesion: 0.09
Nodes (40): credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages(), install_unit(), load_worker_credentials() (+32 more)

### Community 4 - "doctor.py"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 5 - "worker_protocol.py"
Cohesion: 0.09
Nodes (22): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential() (+14 more)

### Community 6 - "Sandbox"
Cohesion: 0.05
Nodes (12): CgroupRoot, _cleanup_task_cgroup(), _launch_in_cgroup(), Sandbox, TaskCgroup, CgroupV2Tests, launch(), FakeCgroupRoot (+4 more)

### Community 7 - "Host Identity and Pairing"
Cohesion: 0.06
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 8 - "DesktopBackendSecurityTests"
Cohesion: 0.13
Nodes (4): AccessibilityIntegrationTests, call(), DesktopBackendSecurityTests, host_public_key()

### Community 9 - "relay_app.py"
Cohesion: 0.11
Nodes (25): a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), apply_mode(), _config(), enroll_worker_credential(), _enroll_worker_credential() (+17 more)

### Community 10 - "ComputeRelayTests"
Cohesion: 0.09
Nodes (3): main(), ComputeRelayTests, write()

### Community 11 - "compute_relay_worker.py"
Cohesion: 0.16
Nodes (18): a2a_all_tasks(), a2a_directory(), a2a_list(), a2a_lock(), a2a_now(), a2a_submit(), a2a_task_file(), a2a_task_name() (+10 more)

### Community 12 - "Handoff Command Dispatch"
Cohesion: 0.15
Nodes (19): Codex, Host MCP Bridge, Compute Relay Desktop App, Host Mode, compute-relay-worker.service, Worker Mode, linux_worker_helper.py, MCP Bridge (+11 more)

### Community 13 - "run_process"
Cohesion: 0.14
Nodes (14): cancel_all_jobs(), cancel_job(), group_exists(), job_directory(), job_paths(), priority_command(), process_start_ticks(), record_job() (+6 more)

### Community 14 - "read_json_object"
Cohesion: 0.19
Nodes (12): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _update_codex_toml(), _update_json(), _update_opencode() (+4 more)

### Community 15 - "Any"
Cohesion: 0.20
Nodes (14): cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_models(), cmd_project(), cmd_run(), cmd_status(), cmd_worktree() (+6 more)

### Community 16 - "CLI and MCP Tools"
Cohesion: 0.25
Nodes (14): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_init(), format_age(), format_task(), format_task_table() (+6 more)

### Community 17 - "main"
Cohesion: 0.26
Nodes (16): a2a_run(), battery_info(), checked_repo_url(), clear_job(), clone_project(), create_worktree(), is_termux(), job_lock() (+8 more)

### Community 18 - "steps"
Cohesion: 0.12
Nodes (19): jobs, sandbox-linux, unittest, os, name, runs-on, steps, name (+11 more)

### Community 20 - "pairing.py"
Cohesion: 0.13
Nodes (15): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing() (+7 more)

### Community 21 - "HostScanner"
Cohesion: 0.20
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 22 - "mcp_server"
Cohesion: 0.16
Nodes (11): discover_project(), git_value(), host_role_ready(), load_config(), mcp_server(), cancel_remote(), dispatch_tool(), report_progress() (+3 more)

### Community 23 - "Desktop Inspection and Actions"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 24 - "server.py"
Cohesion: 0.23
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 25 - "Electron Main Process"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 26 - "time"
Cohesion: 0.18
Nodes (14): agent_execute(), agent_path(), checkout_state(), create_worktree_locked(), execute_agent_action(), git_output(), local_research(), ollama_chat() (+6 more)

### Community 27 - "Build and Packaging Config"
Cohesion: 0.10
Nodes (24): Bubblewrap, Compute Relay, Compute Relay Overview Diagram, Security Plan, Worker Isolation, Compute Relay Worker protocol v1, Electron Application, OpenSSH (+16 more)

### Community 28 - "default_config"
Cohesion: 0.15
Nodes (5): cmd_browser_mcp(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 29 - "integrate_agent"
Cohesion: 0.19
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 30 - "a2a_card"
Cohesion: 0.17
Nodes (13): a2a_card(), a2a_models(), build_gpu_status(), bytes_to_mib(), collect_gpu_devices(), gpu_name(), gpu_status(), live_resource_reasons() (+5 more)

### Community 31 - "A2AHostTests"
Cohesion: 0.24
Nodes (5): cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 32 - "package.json"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 33 - "build"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 34 - "a2a_read_task"
Cohesion: 0.33
Nodes (10): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_finish(), mutate(), a2a_get(), a2a_message() (+2 more)

### Community 36 - ".do_POST"
Cohesion: 0.43
Nodes (3): Handler, run_cmd(), _unique_request_object()

### Community 41 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 42 - "Packaging Resource Tests"
Cohesion: 0.67
Nodes (3): Architecture, Code Review: Worker Handoff, Handoff Fix Token Comparison

### Community 43 - "linux"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 52 - "author"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **45 isolated node(s):** `Work Package G: Clean Installation, Packaging, and Operational Security`, `Architecture`, `Handoff Fix Token Comparison`, `Antigravity Sessions (compute-relay)`, `WorkerBeacon` (+40 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 261 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **30 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `LinuxWorkerHelperTests` connect `Host Identity and Pairing` to `os`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **What connects `Work Package G: Clean Installation, Packaging, and Operational Security`, `Architecture`, `Handoff Fix Token Comparison` to the rest of the system?**
  _45 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `os` be split into smaller, more focused modules?**
  _Cohesion score 0.06856187290969899 - nodes in this community are weakly interconnected._
- **Why does `Sandbox` connect `Sandbox` to `os`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Should `Worker Credential Management` be split into smaller, more focused modules?**
  _Cohesion score 0.07059607059607059 - nodes in this community are weakly interconnected._
- **Should `lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05575065847234416 - nodes in this community are weakly interconnected._
- **Should `worker_helper.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08862745098039215 - nodes in this community are weakly interconnected._