# Graph Report - compute-relay  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1163 nodes · 2910 edges · 61 communities (50 shown, 11 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 103 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9d6ceb43`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- CredentialStore
- Sandbox
- worker_helper.py
- worker_protocol.py
- LinuxWorkerHelperTests
- DesktopBackendSecurityTests
- WorkerLifecycleTests
- Compute Relay security implementation plan
- HostScanner
- os
- relay_app.py
- ComputeRelayTests
- doctor.py
- shutil
- read_json_object
- Any
- steps
- compute_handoff.py
- WorkerAgentFailureTests
- mcp_server
- default_config
- pairing.py
- prepare_worker_pairing
- integrate_agent
- server.py
- Compute Relay
- A2AHostTests
- accessibility.py
- main.js
- package.json
- .do_POST
- build
- WorkerServiceStatusOnlyTests
- discovery.py
- A2AHandler
- Execution phases
- progress.md
- Compute Relay host and worker operating model
- Plan: install, pair, and work without terminal commands
- Product
- Compute Relay no-terminal setup
- HostStatusTransportTests
- sandbox_runtime.py
- setup.sh
- Compute Relay UI Design System
- Repository guidance
- _ssh_options
- scripts
- Architectural decisions
- Task 3 fix report: Linux Worker identity and credentials
- linux
- SetupTests
- Antigravity sessions (compute-relay)
- stage-python-runtime.sh
- Compute Relay status
- author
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
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Current checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Observed evidence from this work` --references--> `_write_launch_agent()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `WorkerBeaconLifecycleTests` --uses--> `WorkerBeacon`  [INFERRED]
  tests/test_discovery.py → app/discovery.py

## Import Cycles
- None detected.

## Communities (61 total, 11 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.05
Nodes (90): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate(), a2a_directory() (+82 more)

### Community 1 - "CredentialStore"
Cohesion: 0.07
Nodes (12): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+4 more)

### Community 2 - "Sandbox"
Cohesion: 0.05
Nodes (12): CgroupRoot, _cleanup_task_cgroup(), _launch_in_cgroup(), Sandbox, TaskCgroup, CgroupV2Tests, launch(), FakeCgroupRoot (+4 more)

### Community 3 - "worker_helper.py"
Cohesion: 0.09
Nodes (39): credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages(), install_unit(), load_worker_credentials() (+31 more)

### Community 4 - "worker_protocol.py"
Cohesion: 0.10
Nodes (20): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential() (+12 more)

### Community 5 - "LinuxWorkerHelperTests"
Cohesion: 0.06
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 6 - "DesktopBackendSecurityTests"
Cohesion: 0.11
Nodes (4): AccessibilityIntegrationTests, call(), DesktopBackendSecurityTests, host_public_key()

### Community 7 - "WorkerLifecycleTests"
Cohesion: 0.09
Nodes (9): _linux_credential_helper(), _mac_remote_login_setup(), _mac_worker_command(), notify_systemd_ready(), _run_bounded_credential_helper(), ssh_server_ready(), _write_launch_agent(), Observed evidence from this work (+1 more)

### Community 8 - "Compute Relay security implementation plan"
Cohesion: 0.06
Nodes (27): Acceptance, Boundary, Worker isolation requirement, Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits (+19 more)

### Community 9 - "HostScanner"
Cohesion: 0.12
Nodes (8): HostScanner, parse_worker_datagram(), WorkerBeacon, Role and request flow, Screen lock, logout, and suspend, DiscoveryValidationTests, HostScannerLifecycleTests, WorkerBeaconLifecycleTests

### Community 11 - "os"
Cohesion: 0.21
Nodes (17): _ensure_worker_state_dir(), _linux_helper(), _prepare_ssh_runtime(), process_start_ticks(), _remove_managed_ssh_keys(), set_worker_service_active(), _set_worker_stopping(), start_worker() (+9 more)

### Community 12 - "relay_app.py"
Cohesion: 0.14
Nodes (18): a2a_limits(), a2a_workspace(), _config(), enroll_worker_credential(), _enroll_worker_credential(), _is_server_uuid(), load_saved_role(), main() (+10 more)

### Community 13 - "ComputeRelayTests"
Cohesion: 0.09
Nodes (3): main(), ComputeRelayTests, write()

### Community 14 - "doctor.py"
Cohesion: 0.15
Nodes (9): fingerprint(), firewall_hint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 15 - "shutil"
Cohesion: 0.18
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 16 - "read_json_object"
Cohesion: 0.19
Nodes (12): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _update_codex_toml(), _update_json(), _update_opencode() (+4 more)

### Community 17 - "Any"
Cohesion: 0.20
Nodes (14): cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_models(), cmd_project(), cmd_run(), cmd_status(), cmd_worktree() (+6 more)

### Community 18 - "steps"
Cohesion: 0.12
Nodes (19): jobs, sandbox-linux, unittest, os, name, runs-on, steps, name (+11 more)

### Community 19 - "compute_handoff.py"
Cohesion: 0.25
Nodes (14): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_init(), format_age(), format_task(), format_task_table() (+6 more)

### Community 21 - "mcp_server"
Cohesion: 0.16
Nodes (11): discover_project(), git_value(), host_role_ready(), load_config(), mcp_server(), cancel_remote(), dispatch_tool(), report_progress() (+3 more)

### Community 22 - "default_config"
Cohesion: 0.15
Nodes (5): cmd_browser_mcp(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 23 - "pairing.py"
Cohesion: 0.28
Nodes (9): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _pin_host_key(), _private_file(), _scan_host_key(), ssh_directory() (+1 more)

### Community 24 - "prepare_worker_pairing"
Cohesion: 0.21
Nodes (5): _host_name(), _pairing_snapshot(), prepare_worker_pairing(), verify_worker_pairing(), PairingTests

### Community 25 - "integrate_agent"
Cohesion: 0.19
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 26 - "server.py"
Cohesion: 0.25
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 27 - "Compute Relay"
Cohesion: 0.14
Nodes (13): Check or troubleshoot setup, Compute Relay, Desktop app installation, Development, Host / Worker status flow, How it works, License, Linux (Debian/Ubuntu, amd64) (+5 more)

### Community 28 - "A2AHostTests"
Cohesion: 0.24
Nodes (5): cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 29 - "accessibility.py"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 30 - "main.js"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 31 - "package.json"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 32 - ".do_POST"
Cohesion: 0.24
Nodes (7): apply_mode(), Handler, persist_role_state(), run_cmd(), start_role(), stop_role(), _unique_request_object()

### Community 33 - "build"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 35 - "discovery.py"
Cohesion: 0.33
Nodes (5): get_local_ip(), get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), worker_ssh_port()

### Community 36 - "A2AHandler"
Cohesion: 0.24
Nodes (4): a2a_run_task(), a2a_token(), A2AHandler, run_worker_op()

### Community 37 - "Execution phases"
Cohesion: 0.18
Nodes (11): Execution phases, Phase 10: supported-machine acceptance and release packaging, Phase 1: establish a safe baseline and recoverable configuration, Phase 2: self-contained application startup, Phase 3: graphical worker setup and owned background lifecycle, Phase 4: trustworthy discovery and public-key pairing, Phase 5: real connection readiness, agent activation, and remote work, Phase 6: managed tunnels, reconnect, cancellation, and shutdown (+3 more)

### Community 38 - "progress.md"
Cohesion: 0.25
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 39 - "Compute Relay host and worker operating model"
Cohesion: 0.22
Nodes (9): Acceptance checklist, Compute Relay host and worker operating model, Current source-stage transport cutover, Follow-up findings not fixed here, Install, repair, and app identity, Pairing, security, and tunnels, Source areas, Source, build, and machine sync (+1 more)

### Community 40 - "Plan: install, pair, and work without terminal commands"
Cohesion: 0.22
Nodes (9): Completion standard, Confirmed requirements, Current gaps and module scope, Documentation consulted, Inputs needed during execution, Phase dependencies and execution order, Plan: install, pair, and work without terminal commands, Resume instructions (+1 more)

### Community 41 - "Product"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 42 - "Compute Relay no-terminal setup"
Cohesion: 0.22
Nodes (9): Compute Relay no-terminal setup, Current checkpoint — 2026-12-04, Current source, sync, and build, Host/Worker learning and follow-through, Real-app checks, Remaining acceptance work, Risks and constraints, Updated build from operating-model fixes (+1 more)

### Community 45 - "setup.sh"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 46 - "Compute Relay UI Design System"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 47 - "Repository guidance"
Cohesion: 0.33
Nodes (4): Codebase exploration, Project learning, Repository guidance, Project learning

### Community 49 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 50 - "Architectural decisions"
Cohesion: 0.33
Nodes (6): Architectural decisions, Distribution and runtimes, Network and firewall, SSH connection and pairing, State, configuration, and integrations, UI and background worker ownership

### Community 51 - "Task 3 fix report: Linux Worker identity and credentials"
Cohesion: 0.33
Nodes (5): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification

### Community 52 - "linux"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 54 - "Antigravity sessions (compute-relay)"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 56 - "Compute Relay status"
Cohesion: 0.50
Nodes (3): Compute Relay status, Pair and verify, Read status

### Community 58 - "author"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay no-terminal setup` connect `Compute Relay no-terminal setup` to `progress.md`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05051312808210049 - nodes in this community are weakly interconnected._
- **Why does `_write_launch_agent()` connect `WorkerLifecycleTests` to `discovery.py`, `subprocess`, `os`, `Compute Relay no-terminal setup`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.0669753086419753 - nodes in this community are weakly interconnected._
- **Why does `LinuxWorkerHelperTests` connect `LinuxWorkerHelperTests` to `subprocess`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Should `Sandbox` be split into smaller, more focused modules?**
  _Cohesion score 0.05487269534679543 - nodes in this community are weakly interconnected._
- **Should `worker_helper.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09438775510204081 - nodes in this community are weakly interconnected._