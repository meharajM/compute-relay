# Graph Report - compute-relay  (2026-12-02)

## Corpus Check
- Corpus is ~26,818 words - fits in a single context window. You may not need a graph.

## Summary
- 358 nodes · 860 edges · 12 communities (11 shown, 1 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 28 edges (avg confidence: 0.86)
- Token cost: unavailable (semantic subagent usage was not returned)

## Community Hubs (Navigation)
- Worker Runtime
- Worker Discovery
- CLI Commands
- Browser Bridge
- Desktop App
- Runtime Tests
- System Diagnostics
- Project Concepts
- CI Workflows
- Desktop Automation
- Setup Scripts
- Output Capture

## God Nodes (most connected - your core abstractions)
1. `ComputeRelayTests` - 28 edges
2. `run_process()` - 24 edges
3. `main()` - 20 edges
4. `run_local_agent()` - 18 edges
5. `serve()` - 17 edges
6. `request_worker()` - 17 edges
7. `mac_doctor()` - 16 edges
8. `clone_project()` - 14 edges
9. `main()` - 13 edges
10. `sample()` - 12 edges

## Surprising Connections (you probably didn't know these)
- `Compute Relay` --semantically_similar_to--> `Compute Relay`  [INFERRED] [semantically similar]
  README.md → skills/compute-handoff/SKILL.md
- `Compute Relay` --semantically_similar_to--> `Compute Relay`  [INFERRED] [semantically similar]
  .opencode/antigravity-sessions.md → README.md
- `Linux Worker` --semantically_similar_to--> `Linux Worker`  [INFERRED] [semantically similar]
  README.md → skills/compute-handoff/SKILL.md
- `Resource Gates` --semantically_similar_to--> `Resource Guards`  [INFERRED] [semantically similar]
  README.md → skills/compute-handoff/SKILL.md
- `Security Model` --semantically_similar_to--> `Security Guardrails`  [INFERRED] [semantically similar]
  README.md → skills/compute-handoff/SKILL.md

## Import Cycles
- None detected.

## Communities (12 total, 1 thin omitted)

### Community 0 - "Worker Runtime"
Cohesion: 0.11
Nodes (48): agent_path(), battery_info(), bytes_to_mib(), cancel_job(), checked_branch(), checked_repo_url(), checkout_state(), clear_job() (+40 more)

### Community 1 - "Worker Discovery"
Cohesion: 0.07
Nodes (19): get_local_ip(), get_ssh_fingerprint(), HostScanner, WorkerBeacon, apply_mode(), connect_to_worker(), gpu_snapshot(), Handler (+11 more)

### Community 2 - "CLI Commands"
Cohesion: 0.13
Nodes (28): cmd_browser_mcp(), cmd_exec(), cmd_gpu(), cmd_init(), cmd_local_agent(), cmd_models(), cmd_project(), cmd_run() (+20 more)

### Community 3 - "Browser Bridge"
Cohesion: 0.11
Nodes (9): install(), main(), managed_root(), resource_problem(), serve(), stop_group(), verify_runtime(), BrowserBridgeTests (+1 more)

### Community 4 - "Desktop App"
Cohesion: 0.06
Nodes (31): createWindow(), getRelayRoot(), startBackend(), waitForServer(), author, email, name, build (+23 more)

### Community 5 - "Runtime Tests"
Cohesion: 0.08
Nodes (6): default_config(), build_gpu_status(), gpu_name(), parse_lspci(), ComputeRelayTests, fake_request_worker()

### Community 6 - "System Diagnostics"
Cohesion: 0.13
Nodes (12): fingerprint(), firewall_hint(), mac_doctor(), main(), network_probe(), report(), run(), ssh_settings() (+4 more)

### Community 7 - "Project Concepts"
Cohesion: 0.11
Nodes (17): Antigravity, Codex, Compute Relay, Linux Worker, Browser Bridge, CLI Recipes, Codex App, Compute Relay (+9 more)

### Community 8 - "CI Workflows"
Cohesion: 0.12
Nodes (15): jobs, unittest, os, name, run, uses, with, matrix (+7 more)

### Community 9 - "Desktop Automation"
Cohesion: 0.31
Nodes (11): action_names(), applications(), describe(), handle(), integer(), main(), screenshot(), string() (+3 more)

### Community 10 - "Setup Scripts"
Cohesion: 0.53
Nodes (8): fail(), install_cli(), install_mcp_config(), setup_mac(), setup_worker(), setup.sh script, usage(), write_config()

## Knowledge Gaps
- **9 isolated node(s):** `Codex`, `Linux Worker`, `Antigravity`, `Codex App`, `Worker Local Model Agent` (+4 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 88 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ComputeRelayTests` connect `Runtime Tests` to `Worker Runtime`, `Output Capture`, `Browser Bridge`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `run_process()` (e.g. with `send_stdin()` and `.text()`) actually correct?**
  _`run_process()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Codex`, `Linux Worker`, `Antigravity` to the rest of the system?**
  _9 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Worker Runtime` be split into smaller, more focused modules?**
  _Cohesion score 0.10650281618023553 - nodes in this community are weakly interconnected._
- **Why does `mcp_server()` connect `CLI Commands` to `Runtime Tests`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Should `Worker Discovery` be split into smaller, more focused modules?**
  _Cohesion score 0.06568832983927324 - nodes in this community are weakly interconnected._
- **Why does `run_process()` connect `Worker Runtime` to `Browser Bridge`, `Output Capture`, `Runtime Tests`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._