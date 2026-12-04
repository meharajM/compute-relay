# Graph Report - compute-relay  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1021 nodes · 2689 edges · 59 communities (33 shown, 26 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 87 edges (avg confidence: 0.85)
- Token cost: 3,123 input · 679 output

## Graph Freshness
- Built from commit: `af18df07`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Process and Sandbox Runtime
- Worker Credential Management
- Worker Lifecycle and SSH
- Worker Protocol Validation
- Worker Discovery and Scanning
- System Configuration and Setup
- SSH Policy Testing
- Host Identity and Pairing
- Relay App Task Queue
- Architecture and Design Docs
- Desktop Security and Accessibility
- GPU and Hardware Testing
- Handoff Command Dispatch
- System Diagnostic Doctor
- Sandbox Workspace Management
- Atomic Config IO
- CLI and MCP Tools
- CI/CD Workflow Configuration
- Agent Failure and Cancellation
- Host Status and GPU CLI
- Project and Tool Dispatch
- Agent Skill Integration
- Web UI Backend
- Desktop Inspection and Actions
- A2A Stats and Ledger
- Electron Main Process
- Electron Package Metadata
- Build and Packaging Config
- Role State Management
- Process Group Management
- HTML Search Parser
- Output Tail Capture
- Build and Stage Scripts
- Project Progress and Versioning
- Linux Packaging Resources
- Platform Setup Tests
- Python Runtime Staging
- Agent and Skill Docs
- Product Design Documents
- Author Metadata
- Worker Shell Script
- Packaging Resource Tests
- Project Session Summaries
- Post-Install Scripts
- Application Architecture
- UI Design System
- Model Context Protocol
- Release Packaging Phase
- Discovery Trust Phase
- Connection Readiness Phase
- Managed Tunnels Phase
- Browser Capabilities Phase
- Local Model Phase
- Migration and Revocation Phase
- LAN Discovery Feature
- MCP Integration Feature
- Release Review Gates
- Version 0.2.0

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 40 edges
2. `LinuxWorkerHelperTests` - 33 edges
3. `request_worker()` - 33 edges
4. `CredentialStore` - 32 edges
5. `main()` - 31 edges
6. `WorkerCredentialTests` - 29 edges
7. `run_process()` - 26 edges
8. `CredentialError` - 25 edges
9. `read_json_object()` - 25 edges
10. `DesktopBackendSecurityTests` - 24 edges

## Surprising Connections (you probably didn't know these)
- `Compute Relay Overview Diagram` --conceptually_related_to--> `No-Terminal Desktop Setup Plan`  [INFERRED]
  docs/images/compute-relay-overview.png → plans/no-terminal-desktop-setup.md
- `SandboxRuntimeTests` --uses--> `Sandbox`  [INFERRED]
  tests/test_sandbox_runtime.py → app/sandbox_runtime.py
- `HostScannerLifecycleTests` --uses--> `HostScanner`  [INFERRED]
  tests/test_discovery.py → app/discovery.py
- `mac_doctor()` --calls--> `_host_name()`  [EXTRACTED]
  doctor.py → app/pairing.py
- `connect_to_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/relay_app.py → compute_handoff.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **v0.2.5 Release Artifacts** — v0_2_5, packaging_linux_worker_helper_py, app_lifecycle_py [EXTRACTED 0.85]
- **Compute Relay Core Logic** — app_lifecycle_py, app_pairing_py, app_relay_app_py, packaging_linux_worker_helper_py [EXTRACTED 0.90]
- **Core System Components** — setup, doctor, compute_handoff [EXTRACTED 0.90]
- **Status-Only Transport Cutover Pattern** — docs_architecture_doc, operating_model, security_plan_tasks [EXTRACTED 0.90]
- **Worker Isolation Stack** — app_sandbox_runtime, compute_relay_worker, bubblewrap [EXTRACTED 0.90]
- **Worker Security and Isolation** — security_plan, app_sandbox_runtime, app_worker_protocol, docs_worker_protocol [EXTRACTED 0.90]
- **Worker Security Boundary Enforcement** — security_plan_review_gates, superpowers_sdd_task_3_fix_report, operating_model, packaging_linux_worker_helper [EXTRACTED 0.95]
- **No-Terminal Setup Architecture** — plans_no_terminal_desktop_setup_electron_app, plans_no_terminal_desktop_setup_python_backend, plans_no_terminal_desktop_setup_ssh_worker_protocol [EXTRACTED 1.00]
- **Application Setup and Lifecycle Phases** — phase_3_graphical_worker_setup, phase_4_trustworthy_discovery, phase_5_real_connection_readiness, phase_6_managed_tunnels, phase_7_optional_capabilities, phase_8_local_model_setup, phase_9_migration_revocation, phase_10_release_packaging [EXTRACTED 1.00]
- **Project Documentation Suite** — readme_md, design_md, product_md, progress_md, agents_md [INFERRED 0.80]
- **Worker Security Boundary** — docs_worker_isolation_md, docs_worker_protocol_md, docs_worker_protocol_py, packaging_linux_worker_helper_py [INFERRED 0.85]

## Communities (59 total, 26 thin omitted)

### Community 0 - "Process and Sandbox Runtime"
Cohesion: 0.06
Nodes (90): install(), main(), resource_problem(), serve(), verify_runtime(), a2a_all_tasks(), a2a_cancel(), mutate() (+82 more)

### Community 1 - "Worker Credential Management"
Cohesion: 0.07
Nodes (13): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+5 more)

### Community 2 - "Worker Lifecycle and SSH"
Cohesion: 0.08
Nodes (28): worker_ssh_port(), _ensure_worker_state_dir(), _linux_credential_helper(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), _prepare_ssh_runtime(), process_start_ticks() (+20 more)

### Community 3 - "Worker Protocol Validation"
Cohesion: 0.08
Nodes (20): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential() (+12 more)

### Community 4 - "Worker Discovery and Scanning"
Cohesion: 0.06
Nodes (19): get_local_ip(), get_ssh_fingerprint(), HostScanner, parse_worker_datagram(), ssh_host_key_path(), worker_platform(), WorkerBeacon, App Lifecycle (+11 more)

### Community 5 - "System Configuration and Setup"
Cohesion: 0.09
Nodes (42): compute-relay-worker@USER.service, Host and Worker Operating Model, credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages() (+34 more)

### Community 6 - "SSH Policy Testing"
Cohesion: 0.07
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 7 - "Host Identity and Pairing"
Cohesion: 0.12
Nodes (15): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing() (+7 more)

### Community 8 - "Relay App Task Queue"
Cohesion: 0.12
Nodes (24): a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), _config(), enroll_worker_credential(), _enroll_worker_credential(), _is_server_uuid() (+16 more)

### Community 9 - "Architecture and Design Docs"
Cohesion: 0.09
Nodes (28): Bubblewrap, compute-handoff init, Compute Relay Application, Architecture Overview, Code Review: Worker Handoff, Handoff Fix Token Comparison, Compute Relay Overview Diagram, Worker Isolation Requirement (+20 more)

### Community 10 - "Desktop Security and Accessibility"
Cohesion: 0.13
Nodes (4): AccessibilityIntegrationTests, call(), DesktopBackendSecurityTests, host_public_key()

### Community 11 - "GPU and Hardware Testing"
Cohesion: 0.08
Nodes (5): main(), build_gpu_status(), parse_lspci(), ComputeRelayTests, write()

### Community 12 - "Handoff Command Dispatch"
Cohesion: 0.21
Nodes (23): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_exec(), cmd_project(), cmd_run(), cmd_status() (+15 more)

### Community 13 - "System Diagnostic Doctor"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 14 - "Sandbox Workspace Management"
Cohesion: 0.17
Nodes (3): Sandbox, SandboxRuntimeTests, capture_process()

### Community 15 - "Atomic Config IO"
Cohesion: 0.20
Nodes (9): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _update_codex_toml(), _update_json(), _update_opencode() (+1 more)

### Community 16 - "CLI and MCP Tools"
Cohesion: 0.12
Nodes (7): cmd_browser_mcp(), cmd_init(), cmd_local_agent(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 17 - "CI/CD Workflow Configuration"
Cohesion: 0.12
Nodes (19): jobs, sandbox-linux, unittest, os, name, runs-on, steps, name (+11 more)

### Community 19 - "Host Status and GPU CLI"
Cohesion: 0.16
Nodes (5): cmd_gpu(), cmd_models(), request_worker(), _validated_worker_status(), HostStatusTransportTests

### Community 20 - "Project and Tool Dispatch"
Cohesion: 0.16
Nodes (11): discover_project(), git_value(), host_role_ready(), load_config(), mcp_server(), cancel_remote(), dispatch_tool(), report_progress() (+3 more)

### Community 21 - "Agent Skill Integration"
Cohesion: 0.19
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 22 - "Web UI Backend"
Cohesion: 0.23
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 23 - "Desktop Inspection and Actions"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 24 - "A2A Stats and Ledger"
Cohesion: 0.24
Nodes (5): cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 25 - "Electron Main Process"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 26 - "Electron Package Metadata"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 27 - "Build and Packaging Config"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 28 - "Role State Management"
Cohesion: 0.29
Nodes (6): apply_mode(), Handler, persist_role_state(), run_cmd(), stop_role(), _unique_request_object()

### Community 29 - "Process Group Management"
Cohesion: 0.27
Nodes (3): managed_root(), stop_group(), BrowserBridgeTests

### Community 32 - "Build and Stage Scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 33 - "Project Progress and Versioning"
Cohesion: 0.33
Nodes (5): Host-Worker Operating Model, SKILL.md, Project Learning Skill, v0.2.5, v0.2.6

### Community 34 - "Linux Packaging Resources"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 40 - "Author Metadata"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **36 isolated node(s):** `App Pairing`, `Relay App`, `Worker Protocol Dispatcher`, `Remote Operations Delegation Rules`, `compute-handoff init` (+31 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 234 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Current checkpoint — 2026-12-04` connect `Architecture and Design Docs` to `Process and Sandbox Runtime`, `Electron Main Process`, `Worker Lifecycle and SSH`, `Worker Protocol Validation`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **What connects `App Pairing`, `Relay App`, `Worker Protocol Dispatcher` to the rest of the system?**
  _36 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Process and Sandbox Runtime` be split into smaller, more focused modules?**
  _Cohesion score 0.05611714690599905 - nodes in this community are weakly interconnected._
- **Why does `electron` connect `Electron Package Metadata` to `Electron Main Process`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Should `Worker Credential Management` be split into smaller, more focused modules?**
  _Cohesion score 0.0691333982473223 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `SSH Policy Testing` to `Process and Sandbox Runtime`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Should `Worker Lifecycle and SSH` be split into smaller, more focused modules?**
  _Cohesion score 0.07597402597402597 - nodes in this community are weakly interconnected._