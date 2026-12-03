# Graph Report - compute-relay  (2026-12-03)

## Corpus Check
- 45 files · ~62,964 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 4)

## Summary
- 658 nodes · 1828 edges · 34 communities (23 shown, 11 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 39 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from the code now committed as `51c9ca07214bcea00a4728a67d2e1009c3cc3bac`; those changes were uncommitted when extraction ran.
- This update refreshed code extraction only. Documentation and image relationships may be stale.
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- compute_relay_worker.py
- mcp_tool_call
- relay_app.py
- doctor.py
- pairing.py
- os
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
- project-learning/SKILL.md
- worker_helper.py
- json
- compute_handoff.py
- ComputeRelayTests
- request_worker
- fetch_local_agent_branch
- mcp_server
- HostScanner
- TailCapture
- SearchResults
- after-install.sh

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 34 edges
2. `main()` - 31 edges
3. `mcp_tool_call()` - 26 edges
4. `run_process()` - 26 edges
5. `request_worker()` - 25 edges
6. `default_config()` - 23 edges
7. `read_json_object()` - 22 edges
8. `pair_worker()` - 21 edges
9. `integrate_agent()` - 20 edges
10. `config_lock()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `HostScannerLifecycleTests` --uses--> `HostScanner`  [INFERRED]
  tests/test_discovery.py → app/discovery.py
- `_cancel_worker_jobs()` --calls--> `cancel_all_jobs()`  [EXTRACTED]
  app/lifecycle.py → compute_relay_worker.py
- `pair_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/pairing.py → compute_handoff.py
- `active_worker_tasks()` --calls--> `request_worker()`  [EXTRACTED]
  app/relay_app.py → compute_handoff.py
- `connect_to_worker()` --calls--> `request_worker()`  [EXTRACTED]
  app/relay_app.py → compute_handoff.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Core Application Logic** — app_relay_app, app_lifecycle, app_pairing [EXTRACTED 1.00]
- **Product Design and Strategy** — product_md, design_md, docs_host_worker_operating_model_md, plans_no_terminal_desktop_setup_md [EXTRACTED 1.00]
- **Setup and Diagnostics** — setup, doctor, packaging_linux_worker_helper [EXTRACTED 1.00]

## Communities (34 total, 11 thin omitted)

### Community 0 - "compute_relay_worker.py"
Cohesion: 0.06
Nodes (84): A2A Protocol, a2a_all_tasks(), a2a_cancel(), mutate(), a2a_card(), a2a_cpu_info(), a2a_decide(), mutate() (+76 more)

### Community 1 - "mcp_tool_call"
Cohesion: 0.14
Nodes (10): cmd_a2a_stats(), default_config(), delegations_path(), format_local_agent(), format_local_research(), mcp_tool_call(), read_delegations(), A2AHostTests (+2 more)

### Community 2 - "relay_app.py"
Cohesion: 0.05
Nodes (42): atomic_write_json(), atomic_write_text(), config_lock(), read_json_object(), a2a_limits(), a2a_queue_loop(), a2a_rpc_payload(), a2a_rpc_result() (+34 more)

### Community 3 - "doctor.py"
Cohesion: 0.13
Nodes (13): fingerprint(), firewall_hint(), mac_doctor(), main(), network_probe(), report(), run(), ssh_settings() (+5 more)

### Community 4 - "pairing.py"
Cohesion: 0.11
Nodes (12): _askpass_environment(), _fingerprint(), pair_worker(), _private_file(), remove_managed_authorized_keys(), _run_ssh(), _scan_host_key(), _serve_askpass() (+4 more)

### Community 5 - "os"
Cohesion: 0.09
Nodes (30): get_local_ip(), get_ssh_fingerprint(), ssh_host_key_path(), worker_platform(), worker_ssh_port(), WorkerBeacon, _cancel_worker_jobs(), _ensure_worker_state_dir() (+22 more)

### Community 6 - "relay_browser.py"
Cohesion: 0.16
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
Cohesion: 0.17
Nodes (12): build, appId, deb, extraResources, files, mac, productName, afterInstall (+4 more)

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

### Community 22 - "worker_helper.py"
Cohesion: 0.18
Nodes (12): install_packages(), install_unit(), main(), prepare_ssh(), run(), service_unit(), ssh_active(), ssh_ports() (+4 more)

### Community 23 - "json"
Cohesion: 0.11
Nodes (5): parse_worker_datagram(), AccessibilityIntegrationTests, DiscoveryValidationTests, LinuxWorkerHelperTests, PackagingConfigTests

### Community 24 - "compute_handoff.py"
Cohesion: 0.21
Nodes (16): a2a_record_decision(), a2a_record_outcome(), a2a_response(), cmd_a2a_dispatch(), cmd_init(), format_age(), format_task(), format_task_table() (+8 more)

### Community 26 - "request_worker"
Cohesion: 0.22
Nodes (14): cmd_exec(), cmd_gpu(), cmd_local_agent(), cmd_models(), cmd_project(), cmd_run(), cmd_status(), cmd_worktree() (+6 more)

### Community 27 - "fetch_local_agent_branch"
Cohesion: 0.16
Nodes (6): cmd_browser_mcp(), fetch_local_agent_branch(), load_config(), ssh_identity_options(), ssh_port_options(), AndroidWorkerTests

### Community 28 - "mcp_server"
Cohesion: 0.23
Nodes (10): discover_project(), git_value(), host_role_ready(), mcp_server(), cancel_remote(), dispatch_tool(), report_progress(), finish_tool() (+2 more)

## Knowledge Gaps
- **5 isolated node(s):** `Antigravity`, `Codex`, `Linux Worker`, `A2A Protocol`, `MCP Server`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 135 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `request_worker()` connect `request_worker` to `mcp_tool_call`, `relay_app.py`, `pairing.py`, `compute_handoff.py`, `fetch_local_agent_branch`, `mcp_server`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **What connects `Antigravity`, `Codex`, `Linux Worker` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `compute_relay_worker.py` be split into smaller, more focused modules?**
  _Cohesion score 0.061239731142643763 - nodes in this community are weakly interconnected._
- **Why does `ComputeRelayTests` connect `ComputeRelayTests` to `compute_relay_worker.py`, `mcp_tool_call`, `json`, `request_worker`, `fetch_local_agent_branch`, `mcp_server`, `TailCapture`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Should `mcp_tool_call` be split into smaller, more focused modules?**
  _Cohesion score 0.13548387096774195 - nodes in this community are weakly interconnected._
- **Should `relay_app.py` be split into smaller, more focused modules?**
  _Cohesion score 0.050940438871473356 - nodes in this community are weakly interconnected._
- **Should `doctor.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
