# Graph Report - compute-relay  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1219 nodes · 3054 edges · 65 communities (53 shown, 12 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 122 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3e81f6a8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17
- Community 18
- Community 19
- Community 20
- Community 21
- Community 22
- Community 23
- Community 24
- Community 25
- Community 26
- Community 27
- Community 28
- Community 29
- Community 30
- Community 31
- Community 32
- Community 33
- Community 34
- Community 35
- Community 36
- Community 37
- Community 38
- Community 39
- Community 40
- Community 41
- Community 42
- Community 43
- Community 44
- Community 45
- Community 46
- Community 47
- Community 48
- Community 49
- Community 50
- Community 51
- Community 52
- Community 53
- Community 54
- Community 55
- Community 56
- Community 57
- Community 58
- Community 59
- Community 60
- Community 62
- Community 63
- Community 64

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 40 edges
2. `LinuxWorkerHelperTests` - 38 edges
3. `request_worker()` - 33 edges
4. `CredentialStore` - 32 edges
5. `main()` - 31 edges
6. `WorkerCredentialTests` - 29 edges
7. `Sandbox` - 27 edges
8. `run_process()` - 26 edges
9. `CredentialError` - 25 edges
10. `read_json_object()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Current checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Observed evidence from this work` --references--> `_write_launch_agent()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py
- `CgroupV2Tests` --uses--> `CgroupRoot`  [INFERRED]
  tests/test_sandbox_runtime.py → app/sandbox_runtime.py

## Import Cycles
- None detected.

## Communities (65 total, 12 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.05
Nodes (34): get_local_ip(), get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command() (+26 more)

### Community 1 - "Community 1"
Cohesion: 0.07
Nodes (12): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+4 more)

### Community 2 - "Community 2"
Cohesion: 0.09
Nodes (41): credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages(), install_unit() (+33 more)

### Community 3 - "Community 3"
Cohesion: 0.06
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 4 - "Community 4"
Cohesion: 0.10
Nodes (20): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential() (+12 more)

### Community 5 - "Community 5"
Cohesion: 0.07
Nodes (8): _linux_credential_helper(), notify_systemd_ready(), _run_bounded_credential_helper(), _trusted_pkexec(), worker_service_main(), WorkerLifecycleTests, WorkerServiceStatusOnlyTests, service_state()

### Community 6 - "Community 6"
Cohesion: 0.12
Nodes (16): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _host_name(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing() (+8 more)

### Community 7 - "Community 7"
Cohesion: 0.12
Nodes (4): Sandbox, capture_process(), SandboxRuntimeTests, run()

### Community 8 - "Community 8"
Cohesion: 0.06
Nodes (27): Acceptance, Boundary, Worker isolation requirement, Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits (+19 more)

### Community 9 - "Community 9"
Cohesion: 0.13
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 10 - "Community 10"
Cohesion: 0.13
Nodes (4): AccessibilityIntegrationTests, call(), DesktopBackendSecurityTests, host_public_key()

### Community 11 - "Community 11"
Cohesion: 0.21
Nodes (23): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_exec(), cmd_project(), cmd_run(), cmd_worktree() (+15 more)

### Community 12 - "Community 12"
Cohesion: 0.16
Nodes (22): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_directory(), a2a_finish(), mutate() (+14 more)

### Community 13 - "Community 13"
Cohesion: 0.14
Nodes (19): a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), _config(), enroll_worker_credential(), _enroll_worker_credential(), _is_server_uuid() (+11 more)

### Community 14 - "Community 14"
Cohesion: 0.19
Nodes (22): checked_branch(), checked_repo_url(), checkout_state(), clear_job(), clone_project(), create_worktree(), create_worktree_locked(), git_output() (+14 more)

### Community 15 - "Community 15"
Cohesion: 0.11
Nodes (7): emit_event(), group_exists(), priority_command(), run_process(), TailCapture, terminate_group(), ComputeRelayTests

### Community 16 - "Community 16"
Cohesion: 0.19
Nodes (12): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _update_codex_toml(), _update_json(), _update_opencode() (+4 more)

### Community 17 - "Community 17"
Cohesion: 0.23
Nodes (14): _ensure_worker_state_dir(), set_worker_service_active(), _set_worker_stopping(), _worker_paths(), worker_service_active(), _worker_stopping(), _create_task_workspace_locked(), _delete_task_workspace() (+6 more)

### Community 18 - "Community 18"
Cohesion: 0.17
Nodes (12): _remove_managed_ssh_keys(), stop_worker(), worker_is_running(), apply_mode(), Handler, load_saved_role(), main(), persist_role_state() (+4 more)

### Community 19 - "Community 19"
Cohesion: 0.12
Nodes (19): jobs, sandbox-linux, unittest, os, name, runs-on, steps, name (+11 more)

### Community 20 - "Community 20"
Cohesion: 0.15
Nodes (11): host_role_ready(), load_config(), mcp_server(), cancel_remote(), dispatch_tool(), report_progress(), finish_tool(), monitor_host_role() (+3 more)

### Community 21 - "Community 21"
Cohesion: 0.13
Nodes (14): a2a_card(), a2a_cpu_info(), a2a_models(), build_gpu_status(), bytes_to_mib(), collect_gpu_devices(), gpu_name(), gpu_status() (+6 more)

### Community 23 - "Community 23"
Cohesion: 0.20
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 24 - "Community 24"
Cohesion: 0.16
Nodes (5): cmd_gpu(), cmd_models(), request_worker(), _validated_worker_status(), HostStatusTransportTests

### Community 25 - "Community 25"
Cohesion: 0.15
Nodes (6): cmd_browser_mcp(), cmd_local_agent(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 26 - "Community 26"
Cohesion: 0.19
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 28 - "Community 28"
Cohesion: 0.19
Nodes (11): agent_execute(), agent_path(), execute_agent_action(), local_research(), ollama_chat(), pulse(), ollama_models(), parse_agent_action() (+3 more)

### Community 29 - "Community 29"
Cohesion: 0.23
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 30 - "Community 30"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 31 - "Community 31"
Cohesion: 0.21
Nodes (8): a2a_run(), cancel_all_jobs(), cancel_job(), job_directory(), job_paths(), process_start_ticks(), record_job(), validate_job_token()

### Community 32 - "Community 32"
Cohesion: 0.14
Nodes (13): Check or troubleshoot setup, Compute Relay, Desktop app installation, Development, Host / Worker status flow, How it works, License, Linux (Debian/Ubuntu, amd64) (+5 more)

### Community 33 - "Community 33"
Cohesion: 0.16
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 34 - "Community 34"
Cohesion: 0.23
Nodes (5): cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 35 - "Community 35"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 36 - "Community 36"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 37 - "Community 37"
Cohesion: 0.17
Nodes (4): cmd_init(), cmd_status(), main(), write()

### Community 38 - "Community 38"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 39 - "Community 39"
Cohesion: 0.17
Nodes (12): Acceptance checklist, Compute Relay host and worker operating model, Current source-stage transport cutover, Follow-up findings not fixed here, Install, repair, and app identity, Observed evidence from this work, Pairing, security, and tunnels, Role and request flow (+4 more)

### Community 42 - "Community 42"
Cohesion: 0.18
Nodes (11): Execution phases, Phase 10: supported-machine acceptance and release packaging, Phase 1: establish a safe baseline and recoverable configuration, Phase 2: self-contained application startup, Phase 3: graphical worker setup and owned background lifecycle, Phase 4: trustworthy discovery and public-key pairing, Phase 5: real connection readiness, agent activation, and remote work, Phase 6: managed tunnels, reconnect, cancellation, and shutdown (+3 more)

### Community 44 - "Community 44"
Cohesion: 0.25
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 45 - "Community 45"
Cohesion: 0.22
Nodes (9): Completion standard, Confirmed requirements, Current gaps and module scope, Documentation consulted, Inputs needed during execution, Phase dependencies and execution order, Plan: install, pair, and work without terminal commands, Resume instructions (+1 more)

### Community 46 - "Community 46"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 47 - "Community 47"
Cohesion: 0.22
Nodes (9): Compute Relay no-terminal setup, Current checkpoint — 2026-12-04, Current source, sync, and build, Host/Worker learning and follow-through, Real-app checks, Remaining acceptance work, Risks and constraints, Updated build from operating-model fixes (+1 more)

### Community 48 - "Community 48"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 51 - "Community 51"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 52 - "Community 52"
Cohesion: 0.33
Nodes (4): Codebase exploration, Project learning, Repository guidance, Project learning

### Community 53 - "Community 53"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 54 - "Community 54"
Cohesion: 0.33
Nodes (6): Architectural decisions, Distribution and runtimes, Network and firewall, SSH connection and pairing, State, configuration, and integrations, UI and background worker ownership

### Community 55 - "Community 55"
Cohesion: 0.33
Nodes (5): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification

### Community 56 - "Community 56"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 58 - "Community 58"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 60 - "Community 60"
Cohesion: 0.50
Nodes (3): Compute Relay status, Pair and verify, Read status

### Community 62 - "Community 62"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Compute Relay no-terminal setup` connect `Community 47` to `Community 44`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.052623261694058156 - nodes in this community are weakly interconnected._
- **Why does `_write_launch_agent()` connect `Community 0` to `Community 17`, `Community 5`, `Community 47`, `Community 39`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.07177033492822966 - nodes in this community are weakly interconnected._
- **Why does `Real-app checks` connect `Community 47` to `Community 0`?**
  _High betweenness centrality (0.068) - this node is a cross-community bridge._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.08708272859216255 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.05550416281221091 - nodes in this community are weakly interconnected._