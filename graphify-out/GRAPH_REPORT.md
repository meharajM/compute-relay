# Graph Report - compute-relay  (2026-12-03)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 612 nodes · 1721 edges · 23 communities (17 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 35 edges (avg confidence: 0.85)
- Token cost: 1,068 input · 49 output

## Graph Freshness
- Built from commit: `0efe5ca0`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- compute_handoff.py
- relay_app.py
- doctor.py
- os
- subprocess
- relay_browser.py
- unittest
- accessibility.py
- setup.sh
- main.js
- package.json
- build
- DesktopBackendSecurityTests
- scripts
- linux
- Compute Relay
- stage-python-runtime.sh
- author

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 33 edges
2. `main()` - 30 edges
3. `run_process()` - 26 edges
4. `request_worker()` - 24 edges
5. `mcp_tool_call()` - 22 edges
6. `pair_worker()` - 21 edges
7. `default_config()` - 20 edges
8. `read_json_object()` - 20 edges
9. `agent_execute()` - 18 edges
10. `config_lock()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `HostScannerLifecycleTests` --uses--> `HostScanner`  [INFERRED]
  tests/test_discovery.py → app/discovery.py
- `_cancel_worker_jobs()` --calls--> `cancel_all_jobs()`  [EXTRACTED]
  app/lifecycle.py → compute_relay_worker.py
- `pair_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/pairing.py → compute_handoff.py
- `connect_to_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/relay_app.py → compute_handoff.py
- `set_worker_service_active()` --calls--> `process_start_ticks()`  [EXTRACTED]
  app/lifecycle.py → compute_relay_worker.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Core Application Logic** — app_relay_app, app_lifecycle, app_pairing [EXTRACTED 1.00]
- **Product Design and Strategy** — product_md, design_md, docs_host_worker_operating_model_md, plans_no_terminal_desktop_setup_md [EXTRACTED 1.00]
- **Setup and Diagnostics** — setup, doctor, packaging_linux_worker_helper [EXTRACTED 1.00]

## Communities (23 total, 6 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.06
Nodes (83): A2A Protocol, a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate() (+75 more)

### Community 1 - "compute_handoff.py"
Cohesion: 0.05
Nodes (53): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_a2a_stats(), cmd_browser_mcp(), cmd_exec(), cmd_gpu() (+45 more)

### Community 2 - "relay_app.py"
Cohesion: 0.05
Nodes (40): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), a2a_limits(), a2a_queue_loop(), a2a_rpc_payload(), a2a_rpc_result() (+32 more)

### Community 3 - "doctor.py"
Cohesion: 0.06
Nodes (23): get_local_ip(), get_ssh_fingerprint(), HostScanner, parse_worker_datagram(), ssh_host_key_path(), worker_platform(), WorkerBeacon, fingerprint() (+15 more)

### Community 4 - "os"
Cohesion: 0.07
Nodes (14): _askpass_environment(), _fingerprint(), pair_worker(), _private_file(), remove_managed_authorized_keys(), _run_ssh(), _scan_host_key(), _serve_askpass() (+6 more)

### Community 5 - "subprocess"
Cohesion: 0.10
Nodes (36): worker_ssh_port(), _cancel_worker_jobs(), _ensure_worker_state_dir(), _linux_helper(), _mac_remote_login_setup(), _mac_worker_command(), _prepare_ssh_runtime(), _remove_managed_ssh_keys() (+28 more)

### Community 6 - "relay_browser.py"
Cohesion: 0.17
Nodes (8): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests

### Community 7 - "unittest"
Cohesion: 0.12
Nodes (15): jobs, unittest, os, name, run, uses, with, matrix (+7 more)

### Community 8 - "accessibility.py"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 9 - "setup.sh"
Cohesion: 0.29
Nodes (10): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_termux_worker(), setup_worker(), setup.sh script, usage() (+2 more)

### Community 10 - "main.js"
Cohesion: 0.24
Nodes (7): API_ROUTES, createWindow(), getPythonBin(), getRelayRoot(), loadRelayDocument(), showStartupError(), startBackend()

### Community 11 - "package.json"
Cohesion: 0.18
Nodes (11): description, desktopName, devDependencies, electron@45.6.0, electron-builder@26.18.1, homepage, main, name (+3 more)

### Community 12 - "build"
Cohesion: 0.18
Nodes (11): build, appId, deb, extraResources, files, mac, productName, depends (+3 more)

### Community 14 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build:linux, build:mac, stage:runtime:linux, stage:runtime:mac, start

### Community 15 - "linux"
Cohesion: 0.40
Nodes (5): linux, category, extraResources, icon, target

### Community 16 - "Compute Relay"
Cohesion: 0.50
Nodes (4): Antigravity, Codex, Compute Relay, Linux Worker

### Community 18 - "author"
Cohesion: 0.67
Nodes (3): author, email, name

## Knowledge Gaps
- **5 isolated node(s):** `Antigravity`, `Codex`, `Linux Worker`, `A2A Protocol`, `MCP Server`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 121 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `request_worker()` connect `compute_handoff.py` to `relay_app.py`, `os`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **What connects `Antigravity`, `Codex`, `Linux Worker` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05606523955147808 - nodes in this community are weakly interconnected._
- **Why does `ComputeRelayTests` connect `compute_handoff.py` to `compute_relay_worker.py`, `os`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Should `compute_handoff.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05 - nodes in this community are weakly interconnected._
- **Why does `pair_worker()` connect `os` to `compute_relay_worker.py`, `compute_handoff.py`, `relay_app.py`, `subprocess`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `relay_app.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05389942788316772 - nodes in this community are weakly interconnected._