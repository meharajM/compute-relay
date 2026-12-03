# Graph Report - compute-relay  (2026-12-04)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 795 nodes · 2137 edges · 44 communities (34 shown, 10 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 66 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `db519e84`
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

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 34 edges
2. `main()` - 31 edges
3. `mcp_tool_call()` - 28 edges
4. `default_config()` - 27 edges
5. `run_process()` - 26 edges
6. `request_worker()` - 25 edges
7. `read_json_object()` - 22 edges
8. `pair_worker()` - 21 edges
9. `integrate_agent()` - 20 edges
10. `Sandbox` - 20 edges

## Surprising Connections (you probably didn't know these)
- `HostScannerLifecycleTests` --uses--> `HostScanner`  [INFERRED]
  tests/test_discovery.py → app/discovery.py
- `pair_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/pairing.py → compute_handoff.py
- `active_worker_tasks()` --calls--> `request_worker()`  [EXTRACTED]
  app/relay_app.py → compute_handoff.py
- `connect_to_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/relay_app.py → compute_handoff.py
- `SandboxRuntimeTests` --uses--> `Sandbox`  [INFERRED]
  tests/test_sandbox_runtime.py → app/sandbox_runtime.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Core Application Logic** — app_relay_app, app_lifecycle, app_pairing [EXTRACTED 1.00]
- **Product Design and Strategy** — product_md, design_md, docs_host_worker_operating_model_md, plans_no_terminal_desktop_setup_md [EXTRACTED 1.00]
- **Setup and Diagnostics** — setup, doctor, packaging_linux_worker_helper [EXTRACTED 1.00]

## Communities (44 total, 10 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.12
Nodes (26): A2A Protocol, a2a_all_tasks(), a2a_card(), a2a_cpu_info(), a2a_directory(), a2a_list(), a2a_lock(), a2a_models() (+18 more)

### Community 1 - "Community 1"
Cohesion: 0.13
Nodes (15): _check_raw_depth(), _check_structure(), dispatch_request(), _error_response(), _finite_float(), _is_uuid4(), main(), _object_no_duplicates() (+7 more)

### Community 2 - "Community 2"
Cohesion: 0.15
Nodes (15): a2a_limits(), a2a_queue_loop(), a2a_rpc_payload(), a2a_rpc_result(), a2a_run_task(), a2a_token(), a2a_workspace(), A2AHandler (+7 more)

### Community 3 - "Community 3"
Cohesion: 0.13
Nodes (13): fingerprint(), firewall_hint(), mac_doctor(), main(), network_probe(), report(), run(), ssh_settings() (+5 more)

### Community 4 - "Community 4"
Cohesion: 0.11
Nodes (11): _askpass_environment(), pair_worker(), _private_file(), remove_managed_authorized_keys(), _run_ssh(), _scan_host_key(), _serve_askpass(), ssh_directory() (+3 more)

### Community 5 - "Community 5"
Cohesion: 0.17
Nodes (22): atomic_write_text(), _cancel_worker_jobs(), _ensure_worker_state_dir(), _linux_helper(), _prepare_ssh_runtime(), _remove_managed_ssh_keys(), set_worker_service_active(), _set_worker_stopping() (+14 more)

### Community 6 - "Community 6"
Cohesion: 0.06
Nodes (27): Acceptance, Boundary, Worker isolation requirement, Acceptance checks, Capability gates, Compute Relay Worker protocol v1, Envelope, Framing and limits (+19 more)

### Community 7 - "Community 7"
Cohesion: 0.18
Nodes (25): a2a_run(), agent_execute(), clear_job(), create_worktree(), create_worktree_locked(), is_termux(), job_directory(), job_lock() (+17 more)

### Community 8 - "Community 8"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 9 - "Community 9"
Cohesion: 0.17
Nodes (3): Sandbox, SandboxRuntimeTests, capture_process()

### Community 10 - "Community 10"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 11 - "Community 11"
Cohesion: 0.10
Nodes (5): build_gpu_status(), gpu_name(), parse_lspci(), record_job(), ComputeRelayTests

### Community 12 - "Community 12"
Cohesion: 0.22
Nodes (9): atomic_write_json(), config_lock(), read_json_object(), active_worker_tasks(), connect_to_worker(), _update_json(), _update_opencode(), persist_role_state() (+1 more)

### Community 13 - "Community 13"
Cohesion: 0.19
Nodes (4): HostScanner, parse_worker_datagram(), DiscoveryValidationTests, HostScannerLifecycleTests

### Community 15 - "Community 15"
Cohesion: 0.16
Nodes (6): integrate_agent(), _copy_skill(), _resolve_user_symlink(), _update_codex_toml(), _verify_mcp_server(), AgentConfigTests

### Community 16 - "Community 16"
Cohesion: 0.50
Nodes (4): Antigravity, Codex, Compute Relay, Linux Worker

### Community 17 - "Community 17"
Cohesion: 0.15
Nodes (7): emit_event(), ollama_chat(), pulse(), priority_command(), run_process(), send_heartbeat(), TailCapture

### Community 18 - "Community 18"
Cohesion: 0.12
Nodes (15): jobs, unittest, os, name, run, uses, with, matrix (+7 more)

### Community 22 - "Community 22"
Cohesion: 0.14
Nodes (13): Architecture, Code review: Worker handoff, Handoff fix token comparison, fail(), install_cli(), install_mcp_config(), setup_mac(), setup_termux_worker() (+5 more)

### Community 23 - "Community 23"
Cohesion: 0.08
Nodes (24): _fingerprint(), install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime() (+16 more)

### Community 24 - "Community 24"
Cohesion: 0.06
Nodes (57): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_a2a_stats(), cmd_browser_mcp(), cmd_exec(), cmd_gpu() (+49 more)

### Community 25 - "Community 25"
Cohesion: 0.21
Nodes (6): get_local_ip(), get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon

### Community 26 - "Community 26"
Cohesion: 0.25
Nodes (6): Handler, main(), parse_process_lines(), process_snapshot(), run_cmd(), serve()

### Community 27 - "Community 27"
Cohesion: 0.34
Nodes (4): HostHandoffRecoveryTests, competing_fetch(), competing_fetch(), timeout_after_fetch()

### Community 28 - "Community 28"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 29 - "Community 29"
Cohesion: 0.27
Nodes (7): gpu_snapshot(), Handler, parse_process_lines(), process_snapshot(), run_cmd(), start_role(), stop_role()

### Community 30 - "Community 30"
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

### Community 31 - "Community 31"
Cohesion: 0.27
Nodes (5): _mac_remote_login_setup(), _mac_worker_command(), ssh_server_ready(), _write_launch_agent(), WorkerLifecycleTests

### Community 33 - "Community 33"
Cohesion: 0.33
Nodes (10): a2a_cancel(), mutate(), a2a_decide(), mutate(), a2a_finish(), mutate(), a2a_get(), a2a_message() (+2 more)

### Community 36 - "Community 36"
Cohesion: 0.33
Nodes (5): checked_branch(), checked_repo_url(), checkout_state(), clone_project(), git_output()

### Community 37 - "Community 37"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 38 - "Community 38"
Cohesion: 0.40
Nodes (3): agent_path(), execute_agent_action(), parse_agent_action()

### Community 39 - "Community 39"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 42 - "Community 42"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **5 isolated node(s):** `Antigravity`, `Codex`, `Linux Worker`, `A2A Protocol`, `MCP Server`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 179 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Sandbox` connect `Community 9` to `Community 23`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **What connects `Antigravity`, `Codex`, `Linux Worker` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.12298387096774194 - nodes in this community are weakly interconnected._
- **Why does `request_worker()` connect `Community 24` to `Community 2`, `Community 11`, `Community 4`, `Community 12`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.12857142857142856 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.13118279569892474 - nodes in this community are weakly interconnected._
- **Should `Community 4` be split into smaller, more focused modules?**
  _Cohesion score 0.11051693404634581 - nodes in this community are weakly interconnected._