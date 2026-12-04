# Graph Report - compute-relay-task-tmpfs  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1214 nodes · 3043 edges · 69 communities (55 shown, 14 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 119 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f37648b0`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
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
- Community 61
- Community 62
- Community 63
- Community 65
- Community 66
- Community 67
- Community 68

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 40 edges
2. `LinuxWorkerHelperTests` - 38 edges
3. `request_worker()` - 33 edges
4. `CredentialStore` - 32 edges
5. `main()` - 31 edges
6. `WorkerCredentialTests` - 29 edges
7. `Sandbox` - 26 edges
8. `run_process()` - 26 edges
9. `CredentialError` - 25 edges
10. `read_json_object()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `Observed evidence from this work` --references--> `_write_launch_agent()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Real-app checks` --references--> `_write_launch_agent()`  [INFERRED]
  progress.md → app/lifecycle.py
- `Observed evidence from this work` --references--> `_trusted_linux_helper()`  [INFERRED]
  docs/host-worker-operating-model.md → app/lifecycle.py
- `Current checkpoint — 2026-12-04` --references--> `_trusted_linux_helper()`  [INFERRED]
  progress.md → app/lifecycle.py
- `TaskWorkspaceStorageTests` --uses--> `Sandbox`  [INFERRED]
  tests/test_sandbox_runtime.py → app/sandbox_runtime.py

## Import Cycles
- None detected.

## Communities (69 total, 14 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.07
Nodes (11): canonical_uuid(), _check_helper_depth(), CredentialError, CredentialStore, forced_key_line(), parse_helper_frame(), _safe_options_value(), _unique_object() (+3 more)

### Community 1 - "Community 1"
Cohesion: 0.09
Nodes (41): credential_action(), ensure_relay_identity(), ensure_relay_sshd_policy(), ensure_task_tmpfs_mountpoint(), _environment_options_are_empty(), _expanded_sshd_config_lines(), install_packages(), install_unit() (+33 more)

### Community 2 - "Community 2"
Cohesion: 0.13
Nodes (37): a2a_all_tasks(), a2a_list(), a2a_run(), agent_execute(), agent_path(), battery_info(), checked_branch(), checked_repo_url() (+29 more)

### Community 3 - "Community 3"
Cohesion: 0.06
Nodes (6): _read_sshd_config_xattrs(), LinuxWorkerHelperTests, fake_systemctl(), fake_systemctl(), fake_systemctl(), fake_systemctl()

### Community 4 - "Community 4"
Cohesion: 0.08
Nodes (12): get_local_ip(), get_ssh_fingerprint(), HostScanner, parse_worker_datagram(), ssh_host_key_path(), worker_platform(), WorkerBeacon, A2AHandler (+4 more)

### Community 5 - "Community 5"
Cohesion: 0.10
Nodes (20): _check_raw_depth(), _check_structure(), _credential_id_from_argv(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), _load_credential() (+12 more)

### Community 7 - "Community 7"
Cohesion: 0.12
Nodes (15): _atomic_private_text(), current_host_identity(), ensure_host_identity(), _fingerprint(), _pairing_snapshot(), _pin_host_key(), prepare_worker_pairing(), _private_file() (+7 more)

### Community 8 - "Community 8"
Cohesion: 0.12
Nodes (23): worker_ssh_port(), _ensure_worker_state_dir(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), _prepare_ssh_runtime(), process_start_ticks(), _remove_managed_ssh_keys() (+15 more)

### Community 9 - "Community 9"
Cohesion: 0.13
Nodes (4): Sandbox, capture_process(), SandboxRuntimeTests, run()

### Community 10 - "Community 10"
Cohesion: 0.13
Nodes (5): validate_ed25519_public_key(), AccessibilityIntegrationTests, call(), DesktopBackendSecurityTests, host_public_key()

### Community 11 - "Community 11"
Cohesion: 0.12
Nodes (21): a2a_limits(), a2a_run_task(), a2a_token(), a2a_workspace(), apply_mode(), _config(), enroll_worker_credential(), _enroll_worker_credential() (+13 more)

### Community 12 - "Community 12"
Cohesion: 0.09
Nodes (6): main(), build_gpu_status(), gpu_name(), parse_lspci(), ComputeRelayTests, write()

### Community 13 - "Community 13"
Cohesion: 0.12
Nodes (16): cancel_all_jobs(), cancel_job(), emit_event(), group_exists(), job_directory(), live_resource_reasons(), memory_info(), pulse() (+8 more)

### Community 14 - "Community 14"
Cohesion: 0.08
Nodes (26): Architectural decisions, Completion standard, Confirmed requirements, Current gaps and module scope, Distribution and runtimes, Documentation consulted, Execution phases, Inputs needed during execution (+18 more)

### Community 15 - "Community 15"
Cohesion: 0.16
Nodes (4): _create_task_workspace(), TaskWorkspaceStorageTests, active_run(), create_workspace()

### Community 16 - "Community 16"
Cohesion: 0.16
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 17 - "Community 17"
Cohesion: 0.15
Nodes (9): validate_agent_request(), fingerprint(), mac_doctor(), main(), report(), run(), worker_doctor(), DoctorTests (+1 more)

### Community 18 - "Community 18"
Cohesion: 0.12
Nodes (5): _linux_credential_helper(), notify_systemd_ready(), _run_bounded_credential_helper(), _trusted_pkexec(), WorkerLifecycleTests

### Community 19 - "Community 19"
Cohesion: 0.12
Nodes (13): _host_name(), discover_project(), git_value(), host_role_ready(), load_config(), mcp_server(), cancel_remote(), dispatch_tool() (+5 more)

### Community 20 - "Community 20"
Cohesion: 0.21
Nodes (13): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), connect_to_worker(), _update_codex_toml(), _update_json(), _update_opencode() (+5 more)

### Community 21 - "Community 21"
Cohesion: 0.17
Nodes (20): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_directory(), a2a_finish(), mutate(), a2a_get() (+12 more)

### Community 22 - "Community 22"
Cohesion: 0.12
Nodes (19): jobs, sandbox-linux, unittest, os, name, runs-on, steps, name (+11 more)

### Community 23 - "Community 23"
Cohesion: 0.25
Nodes (14): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_init(), format_age(), format_task(), format_task_table() (+6 more)

### Community 24 - "Community 24"
Cohesion: 0.22
Nodes (14): cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_models(), cmd_project(), cmd_run(), cmd_status(), cmd_worktree() (+6 more)

### Community 26 - "Community 26"
Cohesion: 0.15
Nodes (5): cmd_browser_mcp(), default_config(), fetch_local_agent_branch(), mcp_tool_call(), HostHandoffRecoveryTests

### Community 27 - "Community 27"
Cohesion: 0.19
Nodes (5): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _verify_mcp_server(), AgentConfigTests

### Community 29 - "Community 29"
Cohesion: 0.23
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 30 - "Community 30"
Cohesion: 0.14
Nodes (13): Check or troubleshoot setup, Compute Relay, Desktop app installation, Development, Host / Worker status flow, How it works, License, Linux (Debian/Ubuntu, amd64) (+5 more)

### Community 31 - "Community 31"
Cohesion: 0.16
Nodes (3): launch(), FakeCgroupRoot, FakeTaskCgroup

### Community 32 - "Community 32"
Cohesion: 0.23
Nodes (3): worker_service_main(), WorkerServiceStatusOnlyTests, service_state()

### Community 33 - "Community 33"
Cohesion: 0.24
Nodes (5): cmd_a2a_stats(), delegations_path(), read_delegations(), A2AHostTests, make_task()

### Community 34 - "Community 34"
Cohesion: 0.33
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 35 - "Community 35"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 36 - "Community 36"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 37 - "Community 37"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 38 - "Community 38"
Cohesion: 0.17
Nodes (12): Acceptance checklist, Compute Relay host and worker operating model, Current source-stage transport cutover, Follow-up findings not fixed here, Install, repair, and app identity, Observed evidence from this work, Pairing, security, and tunnels, Role and request flow (+4 more)

### Community 39 - "Community 39"
Cohesion: 0.35
Nodes (6): _create_task_workspace_locked(), _delete_task_workspace(), _open_storage_root(), _open_task_directory(), _remove_directory_contents(), _verify_directory()

### Community 42 - "Community 42"
Cohesion: 0.18
Nodes (8): Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits, Identity and transport, Operations and route mapping, Worker isolation implementation

### Community 43 - "Community 43"
Cohesion: 0.28
Nodes (9): a2a_card(), a2a_cpu_info(), a2a_models(), bytes_to_mib(), collect_gpu_devices(), gpu_status(), ollama_ps(), sysfs_int() (+1 more)

### Community 44 - "Community 44"
Cohesion: 0.25
Nodes (3): Architecture, Code review: Worker handoff, Handoff fix token comparison

### Community 45 - "Community 45"
Cohesion: 0.22
Nodes (8): Accessibility & Inclusion, Anti-references, Brand Personality, Design Principles, Product, Product Purpose, Register, Users

### Community 46 - "Community 46"
Cohesion: 0.22
Nodes (9): Compute Relay no-terminal setup, Current checkpoint — 2026-12-04, Current source, sync, and build, Host/Worker learning and follow-through, Real-app checks, Remaining acceptance work, Risks and constraints, Updated build from operating-model fixes (+1 more)

### Community 48 - "Community 48"
Cohesion: 0.43
Nodes (3): Handler, run_cmd(), _unique_request_object()

### Community 49 - "Community 49"
Cohesion: 0.25
Nodes (8): 1. Product requirements and current evidence, 2. Threat model and limits, 3. Target trust boundary, 5. Dependencies and implementation order, 6. Verification matrix, 7. Review and release gates, 8. Immediate next implementation tasks, Compute Relay security implementation plan

### Community 50 - "Community 50"
Cohesion: 0.25
Nodes (8): 4. Implementation work packages, A. Restricted identity, transport, and protocol, B. Complete the sandbox runtime, C. Project import, Git results, and artifacts, D. Inference, CPU/GPU access, and discovery, E. Controlled network, research, and dependencies, F. Browser, desktop, and user experience, G. Clean installation, packaging, and operational security

### Community 51 - "Community 51"
Cohesion: 0.61
Nodes (7): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage()

### Community 53 - "Community 53"
Cohesion: 0.29
Nodes (6): Color tokens, Compute Relay UI Design System, Interaction and accessibility, Layout and components, Typography, Visual direction

### Community 54 - "Community 54"
Cohesion: 0.33
Nodes (4): Codebase exploration, Project learning, Repository guidance, Project learning

### Community 56 - "Community 56"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 57 - "Community 57"
Cohesion: 0.33
Nodes (5): Files changed, Fixes, Limits and remaining unverified behavior, Task 3 fix report: Linux Worker identity and credentials, Verification

### Community 58 - "Community 58"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 60 - "Community 60"
Cohesion: 0.50
Nodes (3): Acceptance, Boundary, Worker isolation requirement

### Community 61 - "Community 61"
Cohesion: 0.50
Nodes (3): Antigravity sessions (compute-relay), Local artifacts, Main session highlights (`45246d00…`)

### Community 63 - "Community 63"
Cohesion: 0.50
Nodes (3): Compute Relay status, Pair and verify, Read status

### Community 65 - "Community 65"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `LinuxWorkerHelperTests` connect `Community 3` to `Community 6`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.07229832572298325 - nodes in this community are weakly interconnected._
- **Why does `Compute Relay no-terminal setup` connect `Community 46` to `Community 44`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.09254901960784313 - nodes in this community are weakly interconnected._
- **Why does `_write_launch_agent()` connect `Community 8` to `Community 38`, `Community 6`, `Community 13`, `Community 46`, `Community 18`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.12943262411347517 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.05550416281221091 - nodes in this community are weakly interconnected._