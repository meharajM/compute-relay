# Graph Report - compute-relay  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1280 nodes · 3237 edges · 66 communities (54 shown, 12 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 140 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0b8d6324`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- CredentialStore
- worker_helper.py
- lifecycle.py
- Sandbox
- LinuxWorkerHelperTests
- shutil
- compute_relay_worker.py
- worker_protocol.py
- main
- os
- pairing.py
- compute_handoff.py
- DesktopBackendSecurityTests
- Compute Relay security implementation plan
- relay_app.py
- ComputeRelayTests
- TaskWorkspaceStorageTests
- read_json_object
- default_config
- HostScanner
- steps
- sandbox_runtime.py
- request_worker
- WorkerAgentFailureTests
- discovery.py
- mcp_server
- integrate_agent
- CgroupV2Tests
- server.py
- .do_POST
- Compute Relay
- worker_service_main
- accessibility.py
- main.js
- package.json
- FakeTaskCgroup
- cancel_job
- build
- Compute Relay host and worker operating model
- TaskCgroup
- Execution phases
- CgroupRoot
- .test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts
- sandbox_policy.py
- progress.md
- Plan: install, pair, and work without terminal commands
- Product
- Compute Relay no-terminal setup
- setup.sh
- Compute Relay UI Design System
- Repository guidance
- battery_info
- SearchResults
- TailCapture
- scripts
- Architectural decisions
- linux
- SetupTests
- electron-builder.config.js
- Antigravity sessions (compute-relay)
- stage-python-runtime.sh
- Compute Relay status
- author
- worker.sh
- PackagingConfigTests
- after-install.sh

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 40 edges
2. `LinuxWorkerHelperTests` - 40 edges
3. `request_worker()` - 33 edges
4. `CredentialStore` - 32 edges
5. `Sandbox` - 31 edges
6. `main()` - 31 edges
7. `WorkerCredentialTests` - 29 edges
8. `CredentialError` - 28 edges
9. `DesktopBackendSecurityTests` - 28 edges
10. `read_json_object()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `Current checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Current checkpoint — 2026-12-04` --references--> `Sandbox`  [INFERRED]
  progress.md → app/sandbox_runtime.py
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Observed evidence from this work` --references--> `_write_launch_agent()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py

## Import Cycles
- None detected.

## Communities (66 total, 12 thin omitted)

### Community 0 - "CredentialStore"
Cohesion: 0.05
Nodes (19): fetch_host_key(), HostKeyShare, _local_transfer_address(), _ShareHandler, _ShareHTTPServer, canonical_uuid(), _check_helper_depth(), CredentialError (+11 more)

### Community 1 - "worker_helper.py"
Cohesion: 0.09
Nodes (43): credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages(), install_unit() (+35 more)

### Community 2 - "lifecycle.py"
Cohesion: 0.08
Nodes (24): _ensure_worker_state_dir(), _linux_credential_helper(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), notify_systemd_ready(), _prepare_ssh_runtime(), _run_bounded_credential_helper() (+16 more)

### Community 3 - "Sandbox"
Cohesion: 0.08
Nodes (8): WorkerBeacon, Sandbox, validate_worker_sandbox(), Current checkpoint — 2026-12-04, WorkerBeaconLifecycleTests, capture_process(), SandboxRuntimeTests, run()

### Community 4 - "LinuxWorkerHelperTests"
Cohesion: 0.05
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 5 - "shutil"
Cohesion: 0.08
Nodes (17): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), fingerprint() (+9 more)

### Community 6 - "compute_relay_worker.py"
Cohesion: 0.09
Nodes (41): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_decide(), mutate(), a2a_directory(), a2a_finish() (+33 more)

### Community 7 - "worker_protocol.py"
Cohesion: 0.10
Nodes (20): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential() (+12 more)

### Community 8 - "main"
Cohesion: 0.14
Nodes (32): a2a_run(), agent_execute(), agent_path(), checked_branch(), checked_repo_url(), checkout_state(), clear_job(), clone_project() (+24 more)

### Community 9 - "os"
Cohesion: 0.21
Nodes (4): process_start_ticks(), a2a_cpu_info(), emit_event(), worktree_listing()

### Community 10 - "pairing.py"
Cohesion: 0.11
Nodes (17): _remove_managed_ssh_keys(), _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key() (+9 more)

### Community 11 - "compute_handoff.py"
Cohesion: 0.17
Nodes (28): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_a2a_stats(), cmd_exec(), cmd_local_agent(), cmd_project() (+20 more)

### Community 12 - "DesktopBackendSecurityTests"
Cohesion: 0.12
Nodes (5): AccessibilityIntegrationTests, call(), DesktopBackendSecurityTests, worker_status(), host_public_key()

### Community 13 - "Compute Relay security implementation plan"
Cohesion: 0.06
Nodes (27): Acceptance, Boundary, Worker isolation requirement, Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits (+19 more)

### Community 14 - "relay_app.py"
Cohesion: 0.12
Nodes (20): a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), _config(), enroll_worker_credential(), _enroll_worker_credential(), _is_server_uuid() (+12 more)

### Community 15 - "ComputeRelayTests"
Cohesion: 0.08
Nodes (5): cmd_browser_mcp(), cmd_init(), main(), ComputeRelayTests, write()

### Community 16 - "TaskWorkspaceStorageTests"
Cohesion: 0.15
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 17 - "read_json_object"
Cohesion: 0.19
Nodes (12): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _update_codex_toml(), _update_json(), _update_opencode() (+4 more)

### Community 18 - "default_config"
Cohesion: 0.13
Nodes (6): default_config(), delegations_path(), fetch_local_agent_branch(), mcp_tool_call(), A2AHostTests, HostHandoffRecoveryTests

### Community 19 - "HostScanner"
Cohesion: 0.20
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 20 - "steps"
Cohesion: 0.12
Nodes (19): jobs, sandbox-linux, unittest, os, name, runs-on, steps, name (+11 more)

### Community 21 - "sandbox_runtime.py"
Cohesion: 0.21
Nodes (11): _bubblewrap_path(), _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _open_task_storage(), _remove_directory_contents(), validate_bubblewrap_version() (+3 more)

### Community 22 - "request_worker"
Cohesion: 0.15
Nodes (5): cmd_gpu(), cmd_models(), request_worker(), _validated_worker_status(), HostStatusTransportTests

### Community 24 - "discovery.py"
Cohesion: 0.18
Nodes (6): get_local_ip(), get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), A2AHandler

### Community 25 - "mcp_server"
Cohesion: 0.17
Nodes (9): host_role_ready(), load_config(), mcp_server(), cancel_remote(), dispatch_tool(), report_progress(), finish_tool(), monitor_host_role() (+1 more)

### Community 26 - "integrate_agent"
Cohesion: 0.19
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 28 - "server.py"
Cohesion: 0.23
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 29 - ".do_POST"
Cohesion: 0.25
Nodes (7): apply_mode(), Handler, persist_role_state(), run_cmd(), start_role(), stop_role(), _unique_request_object()

### Community 30 - "Compute Relay"
Cohesion: 0.14
Nodes (13): Check or troubleshoot setup, Compute Relay, Desktop app installation, Development, Host / Worker status flow, How it works, License, Linux (Debian/Ubuntu, amd64) (+5 more)

### Community 31 - "worker_service_main"
Cohesion: 0.23
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 32 - "accessibility.py"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 33 - "main.js"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 34 - "package.json"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 35 - "FakeTaskCgroup"
Cohesion: 0.18
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 36 - "cancel_job"
Cohesion: 0.21
Nodes (8): cancel_all_jobs(), cancel_job(), group_exists(), process_start_ticks(), record_job(), terminate_group(), worker_service_active(), worker_stopping()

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

### Community 43 - "sandbox_policy.py"
Cohesion: 0.31
Nodes (3): _Argument, _export_filter(), task_policy()

### Community 44 - "progress.md"
Cohesion: 0.25
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 45 - "Plan: install, pair, and work without terminal commands"
Cohesion: 0.22
Nodes (9): Completion standard, Confirmed requirements, Current gaps and module scope, Documentation consulted, Inputs needed during execution, Phase dependencies and execution order, Plan: install, pair, and work without terminal commands, Resume instructions (+1 more)

### Community 46 - "Product"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 47 - "Compute Relay no-terminal setup"
Cohesion: 0.25
Nodes (8): Compute Relay no-terminal setup, Current source, sync, and build, Host/Worker learning and follow-through, Real-app checks, Remaining acceptance work, Risks and constraints, Updated build from operating-model fixes, Worker-start fix and next build

### Community 48 - "setup.sh"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 49 - "Compute Relay UI Design System"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 50 - "Repository guidance"
Cohesion: 0.33
Nodes (4): Codebase exploration, Project learning, Repository guidance, Project learning

### Community 51 - "battery_info"
Cohesion: 0.33
Nodes (4): battery_info(), is_termux(), parse_termux_battery(), AndroidWorkerTests

### Community 54 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 55 - "Architectural decisions"
Cohesion: 0.33
Nodes (6): Architectural decisions, Distribution and runtimes, Network and firewall, SSH connection and pairing, State, configuration, and integrations, UI and background worker ownership

### Community 56 - "linux"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 59 - "Antigravity sessions (compute-relay)"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 61 - "Compute Relay status"
Cohesion: 0.50
Nodes (3): Compute Relay status, Pair and verify, Read status

### Community 62 - "author"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay no-terminal setup` connect `Compute Relay no-terminal setup` to `Sandbox`, `progress.md`?**
  _High betweenness centrality (0.123) - this node is a cross-community bridge._
- **Should `CredentialStore` be split into smaller, more focused modules?**
  _Cohesion score 0.05115758028379388 - nodes in this community are weakly interconnected._
- **Why does `_write_launch_agent()` connect `lifecycle.py` to `discovery.py`, `os`, `Compute Relay no-terminal setup`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Should `worker_helper.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08665269042627533 - nodes in this community are weakly interconnected._
- **Why does `Real-app checks` connect `Compute Relay no-terminal setup` to `lifecycle.py`?**
  _High betweenness centrality (0.075) - this node is a cross-community bridge._
- **Should `lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0783744557329463 - nodes in this community are weakly interconnected._
- **Should `Sandbox` be split into smaller, more focused modules?**
  _Cohesion score 0.08 - nodes in this community are weakly interconnected._