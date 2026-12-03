# Graph Report - compute-relay  (2026-12-02)

## Corpus Check
- Corpus is ~47,373 words - fits in a single context window. You may not need a graph.

## Extraction Notes
- This graph was generated from the feature workspace snapshot; it includes code changes not included in this main-branch commit.
- Semantic extraction is incomplete: five documents were omitted after the Gemini free-tier request quota was reached. Their manifest entries remain unstamped for retry with `graphify . --update`.
- Integrity check flagged 434 dangling-endpoint edges and 32 collapsed endpoint groups.

## Summary
- 545 nodes · 1539 edges · 22 communities (16 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 27 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Host Command Tools
- Worker Agent Runtime
- Discovery and Platform
- Config and Pairing
- Desktop App Interface
- Browser Session Control
- Worker Lifecycle Setup
- Relay App Runtime
- Continuous Integration
- Desktop Accessibility
- Worker Presence Beacon
- Process and GPU Status
- Desktop API Security
- A2A RPC Handling
- GPU Device Detection
- Installation Setup
- LAN Host Scanning
- Product Ecosystem Concepts
- Android Battery Tests
- Accessibility Integration Tests
- Python Runtime Packaging
- Termux Worker Script

## God Nodes (most connected - your core abstractions)
1. `main()` - 28 edges
2. `ComputeRelayTests` - 28 edges
3. `request_worker()` - 24 edges
4. `run_process()` - 24 edges
5. `mcp_tool_call()` - 19 edges
6. `read_json_object()` - 18 edges
7. `agent_execute()` - 18 edges
8. `config_lock()` - 17 edges
9. `pair_worker()` - 17 edges
10. `serve()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `pair_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/pairing.py → compute_handoff.py
- `main()` --calls--> `remove_managed_authorized_keys()`  [EXTRACTED]
  packaging/linux/worker_helper.py → app/pairing.py
- `connect_to_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/relay_app.py → compute_handoff.py
- `_write_launch_agent()` --calls--> `worker_ssh_port()`  [INFERRED]
  app/lifecycle.py → app/discovery.py
- `load_saved_role()` --calls--> `read_json_object()`  [EXTRACTED]
  app/relay_app.py → app/config_io.py

## Import Cycles
- None detected.

## Communities (22 total, 6 thin omitted)

### Community 0 - "Host Command Tools"
Cohesion: 0.06
Nodes (50): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_a2a_stats(), cmd_browser_mcp(), cmd_exec(), cmd_gpu() (+42 more)

### Community 1 - "Worker Agent Runtime"
Cohesion: 0.07
Nodes (72): a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate(), a2a_directory() (+64 more)

### Community 2 - "Discovery and Platform"
Cohesion: 0.07
Nodes (33): get_ssh_fingerprint(), parse_worker_datagram(), ssh_host_key_path(), battery_info(), live_resource_reasons(), memory_info(), fingerprint(), firewall_hint() (+25 more)

### Community 3 - "Config and Pairing"
Cohesion: 0.08
Nodes (27): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), _askpass_environment(), _fingerprint(), pair_worker(), _private_file() (+19 more)

### Community 4 - "Desktop App Interface"
Cohesion: 0.05
Nodes (39): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend(), author (+31 more)

### Community 5 - "Browser Session Control"
Cohesion: 0.16
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 6 - "Worker Lifecycle Setup"
Cohesion: 0.22
Nodes (13): _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), _prepare_ssh_runtime(), _remove_managed_ssh_keys(), ssh_server_ready(), start_worker(), stop_worker() (+5 more)

### Community 7 - "Relay App Runtime"
Cohesion: 0.23
Nodes (12): a2a_limits(), a2a_queue_loop(), a2a_run_task(), a2a_token(), a2a_workspace(), apply_mode(), _config(), load_saved_role() (+4 more)

### Community 8 - "Continuous Integration"
Cohesion: 0.12
Nodes (15): jobs, unittest, os, name, run, uses, with, matrix (+7 more)

### Community 9 - "Desktop Accessibility"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 10 - "Worker Presence Beacon"
Cohesion: 0.22
Nodes (4): get_local_ip(), worker_platform(), worker_ssh_port(), WorkerBeacon

### Community 11 - "Process and GPU Status"
Cohesion: 0.31
Nodes (6): gpu_snapshot(), Handler, parse_process_lines(), process_snapshot(), run_cmd(), stop_role()

### Community 13 - "A2A RPC Handling"
Cohesion: 0.33
Nodes (3): a2a_rpc_payload(), a2a_rpc_result(), A2AHandler

### Community 14 - "GPU Device Detection"
Cohesion: 0.24
Nodes (6): build_gpu_status(), collect_gpu_devices(), gpu_name(), parse_lspci(), sysfs_int(), sysfs_text()

### Community 15 - "Installation Setup"
Cohesion: 0.49
Nodes (9): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_termux_worker(), setup_worker(), setup.sh script, usage() (+1 more)

### Community 17 - "Product Ecosystem Concepts"
Cohesion: 0.50
Nodes (4): Antigravity, Codex, Compute Relay, Linux Worker

## Knowledge Gaps
- **3 isolated node(s):** `Codex`, `Linux Worker`, `Antigravity`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 103 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `request_worker()` connect `Host Command Tools` to `Config and Pairing`, `Relay App Runtime`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **What connects `Codex`, `Linux Worker`, `Antigravity` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Host Command Tools` be split into smaller, more focused modules?**
  _Cohesion score 0.05621500559910415 - nodes in this community are weakly interconnected._
- **Why does `ComputeRelayTests` connect `Host Command Tools` to `Worker Agent Runtime`, `Discovery and Platform`, `GPU Device Detection`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Should `Worker Agent Runtime` be split into smaller, more focused modules?**
  _Cohesion score 0.0696629213483146 - nodes in this community are weakly interconnected._
- **Should `Discovery and Platform` be split into smaller, more focused modules?**
  _Cohesion score 0.06613924050632912 - nodes in this community are weakly interconnected._
- **Should `Config and Pairing` be split into smaller, more focused modules?**
  _Cohesion score 0.08208020050125313 - nodes in this community are weakly interconnected._