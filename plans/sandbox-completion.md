# Sandbox functional completion

Canonical requirements: `security-plan.md`. Base commit: `594b32b`.

## Shared constraints

- All Worker task code, parsers of untrusted repositories, model-generated actions, and subprocesses execute inside `Sandbox`. No owner-account shell, file, SSH, desktop, inference, or Git fallback.
- Existing root-managed Relay credentials bind each request to one Host. Worker-local approval alone changes grants. Existing credentials keep status-only grants until explicitly approved for tasks.
- The fixed forced-command dispatcher relays task requests to a fixed private Unix socket in the managed Worker systemd service. The service validates peer UID, reloads the root credential record, checks operation and capability grants, scopes IDs to credentials, and enforces request/response limits.
- One task executes at a time; at most eight queued tasks. Cancellation, Stop, revoked credentials, and timeouts clean up the entire task cgroup before results or deletion. Records, outputs, artifacts, uploaded inputs, and retention are bounded. Never log prompt or file contents by default.
- Capability discovery must report implemented and ready backing services accurately. Keep unavailable capabilities denied. Tests of source alone do not establish installed package acceptance.
- Preserve unrelated owner files, dirty checkouts, SSH settings, and keys. No automatic push or merge. macOS and Android Worker roles remain unavailable until their own isolation backends are implemented.

## Task 1 — task service and dispatcher

Implement `app/task_service.py` and `app/task_socket.py`; extend `app/worker_protocol.py` and `app/sandbox_runtime.py` only as needed; own their focused tests. Do not edit credentials, packaging, relay_app, compute_handoff, project_transfer, or network_broker files (controller/other agents own these).

Create authenticated asynchronous `task.submit`, `task.get`, `task.cancel`, `task.list`, `task.delete`, `task.artifact.read`, and `worker.capabilities`. Initial task kind is `process`: payload is `{kind:'process', argv:[...], timeout:1..3600, input?:text, capabilities:[]}`. Validate all fields, byte/count limits, no caller-selected host paths or executable outside sandbox. Processes execute only with `Sandbox.run`; no shell outside it. Return task object with id, state, timestamps, bounded result, truncation/cleanup status, and artifact metadata. Artifact read returns base64 bytes with offset, total size, SHA256, and EOF. Cleanup errors never produce successful results. Service Stop cancels and joins tasks. Automatic retention expiry and explicit deletion affect only owned records after cleanup. Control operations work during execution. Do not persist prompts.

Public integration API: `TaskService(credential_loader=..., sandbox_factory=...)`, `.handle(request, credential) -> result dict`, `.close()`, `.capabilities(credential) -> dict`. Use `TaskError(code,message)` for typed errors. Production defaults validate the installed service context. Tests may inject fake Sandbox and credentials, but must include Linux real Sandbox canary. Let `task.submit` support a registered executor for later project/model/research task kinds without accepting caller-selected modules or code. Define that API in report promptly.

Socket is fixed `/run/compute-relay-worker/tasks.sock`, mode 0600; production peer UID is exact compute-relay UID and source modules are root-owned. `TaskSocketServer(service).start()/close()` handles bounded JSONL connections. `request_task_service(request, credential_id)` is dispatcher-side client. Authenticate fresh credential on service side, not by trusting transmitted grants or Host IDs. `worker.status` remains independent of stopped task service. Harden loader imports against writable Python search paths. Socket/client timeouts and connection concurrency bounded.

If a new primitive is needed: `Sandbox.stage_input(data: bytes)` writes only fixed `.compute-relay-input` before execution via pinned workspace FD, regular file O_EXCL, capped 64 MiB, single link, no following paths. Reserve both `.compute-relay-input` and `.compute-relay-result` for project transfer. Keep result artifact limit 1 MiB until verified export path uses an explicit bound.

## Task 2 — committed project transfer and results

Implement `app/project_transfer.py` and `tests/test_project_transfer.py`; do not edit other files. Read existing Sandbox and report any required integration changes to controller.

Provide Host export of selected committed revision and validated Host import into separate worktree, plus Worker import/export routines that run all untrusted Git parsing inside Sandbox. Bound bundle bytes, expanded bytes, object count, path lengths, file count, output capture, and time. Reject submodules/LFS explicitly until dedicated handling exists; reject escaping symlinks, hardlinks, special files, reserved input/result names, unsafe refs/config/hooks/alternates. Source local Git configuration must not trigger credential, fsmonitor, external command, hooks, attributes, or network execution. Transfer only committed content. Host import validates bundle integrity, sole result ref, base ancestry, filenames, and symlinks before touching the Host checkout. Preserve dirty checkout, never merge/push, no caller-chosen Worker paths.

Public API should use bytes/explicit SHA hashes and a Sandbox argument; choose minimal cohesive names and report early for integration. Use controlled git environment and fixed argv, not shell commands. Add positive clean/dirty and adversarial malformed/config/links/submodule/LFS/base mismatch tests. Avoid claiming Host parsing is isolated if not; if macOS lacks a sandbox runner, use strict object parser or refuse unsafe import with actionable capability error until a verified method exists.

## Task 3 — scoped public network broker

Implement `app/network_broker.py` and `tests/test_network_broker.py`; do not edit other files. Interface `PublicNetworkBroker.fetch(url: str) -> dict` and `.search(query: str) -> dict` (if a reliable configured search endpoint exists; otherwise explicitly unavailable). Plain stdlib only unless repository dependency exists.

Only public HTTPS GET allowed. Resolve and validate every IPv4/IPv6 address, reject loopback/private/link-local/reserved/mapped/metadata and alternate address encodings, pin validated IP to connection with original hostname TLS/SNI/cert verification, revalidate every redirect, ignore proxy environment, forbid credentials/fragments/nonstandard ports. Bound redirects, DNS/connection/read/total time, headers, response bytes, content types, request count and total task bytes. Return source URL, provenance, untrusted-content marker, and bounded text. No workspace access or implicit query generation from task data. Dependency/repository network and private authenticated services remain separate explicit grants. Tests use mocked DNS/connections and never public network.

## Task 4 — integration and remaining capability brokers

Controller integrates service lifecycle, root-owned grants UI/helper, Host protocol/MCP/CLI/app adapters, project tasks, and capability discovery. Subsequent fresh subagents implement isolated model service and task-only browser/desktop using available supported runtimes; missing runtime/hardware is an explicit capability result. Package exact source; correct Mac signature verification; build Linux artifact; installed acceptance on physical Worker and independent whole-change review remain required before release.

## Evidence ledger

Each implementer writes a full report to `.superpowers/sdd/completion-task-N-report.md` and returns a short status. Include changed files, API, tests/commands/output, limits, concerns, and unmet requirements. Do not commit or push concurrently: controller commits reviewed integration. Controller updates `progress.md` with observed source, CI, package, and installed evidence separately.
