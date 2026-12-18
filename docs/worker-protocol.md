# Compute Relay Worker protocol v1

**Verified installed baseline:** the physical Linux Worker package `0.2.10` passed status-only Host transport checks (SHA-256 `b67f5ad0c84f46ada5c74125f0a2811374c92092256dc530529a1a56d46db811`). **Current source preview:** this checkout additionally implements credential-scoped text generation through a Worker-local Magnitude service, Host MCP/CLI operations, and desktop model/task controls. Source tests pass; the updated package, live model, and two-machine handoff have not been verified. The preview is Linux Worker only and does not enable project, shell, file, Git, browser, desktop, process, GPU, or A2A tasks. Installed v0.2.10 and later status-only packages remain status-only.

This protocol replaces Host-supplied Python over SSH with a fixed Worker dispatcher. MCP, CLI, desktop HTTP, A2A, browser, file, command, and Git adapters must converge on this contract; none may retain an owner-shell or direct-file fallback.

## Identity and transport

- Use one SSH stdio session per request. The Host sends one UTF-8 JSON line followed by EOF. The Worker returns one response line; progress frames use stderr. A session accepts exactly one request.
- The dispatcher reads through an OS-pipe/file descriptor with a fixed 15-second absolute deadline and fails closed for streams that cannot be deadline-read. Incomplete or slow frames return `request_timeout`; the deadline leaves five seconds within the Host's 20-second status-request timeout for parsing and response.
- Use a Relay-only SSH credential for each paired Host. The Worker binds the authenticated key to a credential record and Host ID using root-owned server configuration. The request cannot name or change its Host ID.
- The key's fixed forced command starts the installed root-owned dispatcher. OpenSSH's `restrict` disables PTY, port/agent/X11 forwarding, and user startup scripts; `command="..."` runs the fixed command instead of any client-supplied command and also applies to subsystem requests. The dispatcher ignores/rejects `SSH_ORIGINAL_COMMAND`. See the [OpenSSH authorized-keys manual](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT).
- Source helper actions enforce a Relay-only `Match User compute-relay` OpenSSH policy before creating the dedicated Linux account (`/var/lib/compute-relay`, locked password, `/bin/sh`, no supplementary groups) or changing credentials. The policy fixes the only authorized-keys file, uses absolute disabled CA/principals sources, sets fixed failing commands for external key/principal lookups, restricts accepted client environment variables to locale variables, and disables TTY, forwarding, and user RC. The helper validates the service command, environment options, active daemon executable/arguments, parsed and effective sshd policy, and reloads any active managed SSH service on every policy ensure so an interrupted prior update cannot leave stale daemon policy. It fails closed on an earlier applicable Match rule or unmanaged sshd process. Atomic config replacement preserves unrelated bytes, ownership, mode, ACLs, and extended attributes. The Worker-local credential screen invokes the fixed packaged helper for enrollment and revocation; the Host status transport uses the approved Relay identity. A clean setup initializes the layout and marker only when no Relay state root exists; a marked identity validates required files and fails closed without recreating missing or mismatched state. Fixed add/revoke actions manage keys with `restrict,command="<installed-runtime> -B <worker_protocol.py> --credential-id <server UUID>"`. The dispatcher validates the trusted source and compiles exact bytes in a private namespace, without package or bytecode resolution. The helper does not install the application; user-triggered Worker Start may install OpenSSH Server and manages the Relay Worker service. The installed package passed live Start/Stop, aggregate status over LAN, and credential revocation checks. The physical test verified a temporary credential and removed it afterward.
- Fixed credential helper actions accept exactly one UTF-8 JSON object line followed by EOF, at most 16 KiB including LF and depth 32. `credential-add` accepts only a single `ssh-ed25519` key line up to 8 KiB; `credential-revoke` accepts only a server-issued credential UUID. Registry and `authorized_keys` are each capped at 1 MiB, with size checked before writes so overflow leaves both files unchanged. The registry is root-owned and group-readable by `compute-relay` (0640); its mutation lock is root-owned 0600 and its UID/GID identity marker root-owned 0640. `authorized_keys` is root-owned and service-group readable (0640) because OpenSSH reads the approved public keys as `compute-relay`. The root-owned `.ssh` directory grants the service group traversal (0710) and reserves listing and writes for root. A same-key retry completes only the exact missing generated key line after a registry-first crash; orphan cleanup removes only an exact generated forced-command line for the installed runtime, dispatcher, and requested ID, rejecting mismatched key or comment collisions. Caller-supplied paths, commands, UIDs/GIDs, Host IDs, and grants are rejected or not part of the action schema.
- The local Linux Worker app has a token-protected, loopback-only screen for approving a Host `ssh-ed25519` key and revoking saved credential IDs. Approval requires visible confirmation, runs the fixed packaged helper through `/usr/bin/pkexec`, validates its JSON result, and stores only the server-issued credential ID, Host ID, fingerprint, and grants in owner config. The Host cutover uses a separate Relay-only key and marks pairing active only after a matching, schema-validated successful `worker.status` response. An error response, including `capability_unavailable`, does not verify pairing.
- Stopping the Worker service does not revoke approved Relay credentials. The forced-command dispatcher continues to serve only aggregate `worker.status` to approved credentials until a user revokes each credential in the Worker-local screen. Revocation removes the credential from the root-managed registry and `authorized_keys`. The Host MCP bridge requires the app to be running in Host mode; stopping Host prevents MCP status requests, while stopping the Worker service leaves approved credentials able to read aggregate status until explicit revocation.
- The Host SSH invocation uses `-F /dev/null`, no TTY, a dedicated identity only, an exact Relay-owned known_hosts file, no password/keyboard-interactive auth, and no remote command. It sends one bounded request frame and requires one bounded correlated response frame. No owner-account key, arbitrary shell, supplied Python, direct Git fetch, or browser SSH fallback remains in the Host paths.
- Do not use the owner's general SSH identity, remote shell, PTY, forwarding, arbitrary subsystem, startup files, or caller-selected executable for task authorization. A missing or mismatched forced-command configuration fails readiness.

## Framing and limits

The [current inference implementation](../app/task_service.py) accepts up to 16 KiB of UTF-8 input, 32 KiB of output, 1–1,024 tokens and a 1–300 second deadline. [Task request frames](../app/worker_protocol.py) are capped at 128 KiB and [private socket frames](../app/task_socket.py) at 512 KiB. The general limits below include future task types. They do not enlarge inference limits or enable file or project access.

| Item | Limit / rule |
|---|---|
| Dispatcher request | One JSON object, UTF-8, newline then EOF; maximum 16 MiB including newline |
| Request read deadline | 15 seconds absolute until EOF; incomplete or slow frames return `request_timeout` |
| Current Host status request | Fixed `worker.status` request; maximum 16 KiB including newline |
| JSON structure | Maximum depth 32, 128 object members, 256 array items; reject duplicate keys, unknown top-level fields, trailing data, malformed UTF-8, and invalid operation fields |
| Decoded text value | Maximum 2 MiB UTF-8; supports current text-write size while JSON escaping remains within the frame bound |
| Dispatcher response | One typed JSON object, maximum 16 MiB |
| Current Host status response | One correlated JSONL response; maximum 16 KiB, 20-second timeout |
| Progress | One JSON event per stderr line, maximum 64 KiB each and 16 MiB total per task; sequence numbers increase monotonically |
| Binary artifacts | Separate task-scoped chunk stream, at most 4 MiB raw per chunk; unavailable until Work Package C validates import/export |
| Concurrency | At most one active task and eight queued tasks per Worker; control/status and cancellation requests remain serviceable while a task runs |
| Time | Control calls: 15 seconds; task wall time: at most 7,200 seconds |

The parser enforces bounds before dispatch. Invalid frames create no task and start no process. The proposed file and artifact limits apply only to deferred work. The installed status-only baseline sends `worker.status`; in this source preview, approved Host operations add model inventory and bounded text `task.submit`, `task.get`, and `task.cancel` through the same pinned identity. The source request path checks the exact selected model against a fresh inventory. The source Worker task service rechecks grants and keeps text output in a private task store. Neither behavior has been verified with an updated installed package. Aggregate status still includes only platform, CPU count/load, memory totals/available memory, swap free, root filesystem free space, and sample time; it omits battery, process command lines, owner paths, and task results. Approved status credentials can read status while the Worker task service is stopped; `worker.status` does not report task-service readiness.

## Envelope

Request:

```json
{"protocol_version":1,"request_id":"<UUIDv4>","operation":"task.submit","payload":{}}
```

`task_id` is omitted for `worker.status`, `models.list`, and `task.submit`, and required for `task.get`, `task.cancel`, or `task.artifact.read`. The current dispatcher validates task IDs as 32 lowercase hexadecimal characters; the Worker will create opaque random IDs. It binds each task to the authenticated Host credential; a different Host cannot inspect, cancel, or export it. Request IDs correlate frames and are not authentication tokens.

Success response:

```json
{"protocol_version":1,"request_id":"<same UUIDv4>","ok":true,"result":{}}
```

Error response:

```json
{"protocol_version":1,"request_id":"<same UUIDv4>","ok":false,"error":{"code":"capability_unavailable","message":"Capability is not available on this Worker.","retryable":false}}
```

Errors use bounded typed codes such as `invalid_request`, `unsupported_version`, `unauthorized`, `not_found`, `capability_unavailable`, `queue_full`, `resource_limit`, `cancelled`, and `internal_error`. The standalone parser currently emits `invalid_request`, `unsupported_version`, `capability_unavailable`, and `internal_error`. They contain no stack traces, credentials, prompts, or unrelated local paths.

Progress frame:

```json
{"protocol_version":1,"request_id":"<same UUIDv4>","task_id":"<opaque task ID>","sequence":1,"event":"task.progress","payload":{}}
```

Cancellation is idempotent and scoped to one task owned by the authenticated Host. Queue-full, timeout, revoke, and worker-stop conditions return typed failures; they never retry via an unrestricted route.

## Operations and route mapping

The table includes future routes. In the current source, `worker.capabilities` returns `operations` and `models` for the authenticated credential. It does not advertise `task.lookup`. Project, artifact and A2A routes remain disabled.

| Protocol operation | Purpose | Existing route families mapped to it | Availability gate |
|---|---|---|---|
| `worker.status` | Read aggregate platform/resource status; does not report task-service readiness or owner paths | Host pairing/status verification, CLI status | A1–A4 |
| `models.list` | Installed model names and supported inference capabilities; no model storage paths | Model discovery and A2A card model inventory | A1–A4 and D |
| `task.submit` | Submit a bounded task kind, prompt, selected project reference, and requested capabilities; Worker creates the task ID | Local agent, local research, A2A run/submit, recipes, `remote_exec`, project setup/worktree, task-scoped file operations | A1–A6 and backing B–F capabilities; reject unavailable capabilities |
| `task.get` | Read progress/result for an owned task | A2A task/list/get, Host progress and result polling | A1–A6 |
| `task.lookup` | Recover an existing receipt by original submission UUID and normalized payload digest | Internal source-preview recovery after a lost acknowledgement | Requires the original credential, current inference permission generation and `task.get` grant. Creates no task. |
| `task.cancel` | Cancel one owned task and its full process group | MCP/CLI/A2A cancellation and app Stop | A1–A6 and B |
| `task.artifact.read` | Stream a bounded artifact from an owned task | Host Git branch fetch and approved result download | A1–A4 and C |

There is no `remote_exec`, arbitrary file-path, shell, Python-source, Git-command, browser-SSH, or host-ID operation. Existing user-facing intents become task submissions or task-scoped capabilities. If a command/script is retained as task input, it is data handled only by the sandbox executor after B passes; the dispatcher and service identity never execute it as a host shell. File paths are task-relative. Project content enters from an explicitly selected committed revision and leaves as a validated artifact under C.

**Target behavior:** the app's loopback HTTP API and A2A queue become adapters to the same Worker dispatcher and task store; they must not invoke a second worker interpreter. Browser/desktop and public-network requests use scoped capability brokers. Until each backing package is verified, the dispatcher returns `capability_unavailable` and creates no fallback task.

**Stable v0.2.17** supports status only. **Current source preview:** `remote_models`, `remote_model_submit`, `remote_task_status`, and `remote_task_cancel` are available when the Host runs, the Worker has the inference grant, the task service is ready, and a local model is listed. Model submissions require the `worker_fingerprint` returned by `remote_models`. The Host rechecks the live session and pairing before sending text. The desktop `/api/local-agent` endpoint binds each request to the selected Worker fingerprint. Changing a grant invalidates tasks from the previous permission generation. The Worker service starts the private inference task socket; it does not start an A2A listener. Project task execution, process/GPU inspection, browser MCP, branch fetch, files, shell, and Git remain unavailable. Do not describe the source path as a released or live-verified capability.

**Recovery in the source preview.** The Host makes one immediate read-only lookup on a submission transport error or timeout. The desktop also uses a read-only receipt check. No prompt is included. The Worker holds records in memory and expires finished tasks after five minutes. A missing record cannot establish whether generation started. Never send a second submit to discover an earlier outcome. A separately approved new generation needs a fresh UUID.

Lookup support is not yet negotiated independently. Keep the strict v1 capability response unchanged for older peers. The [planned feature check and private Host receipts](../plans/single-install-setup.md#receipts-and-real-agent-clients) still require implementation and mixed-version tests.

## Capability gates

| Capability | Required package | Default before package passes |
|---|---|---|
| Committed project import, task-relative files, branch/artifact export | B and C | Deny |
| Sandboxed process/recipe execution and resource bounds | B | Deny |
| Local model inference and selected CPU/GPU devices | Source text-only path implemented; installed acceptance pending | Deny unless explicit Host grant and local model are present |
| Public web research and dependency access | E | Deny |
| Isolated browser and desktop session | F | Deny |

The Host may request a capability but cannot grant it. The Worker validates the paired Host's stored grants and per-task policy before dispatch. Existing credentials default to `worker.status`; the current source Worker UI lets its owner explicitly grant or revoke inference and its required task operations. The dispatcher rejects unknown/revoked IDs and any operation absent from the credential record with `unauthorized`. The status backend returns only the bounded aggregate fields listed above. The Host route uses the approved Relay credential through the fixed transport. Missing policy, identity, namespace, or runtime blocks readiness.

## Acceptance checks

- Arbitrary SSH command, shell, PTY, forwarding, subsystem, Python injection, forged Host ID, unknown/revoked credential, malformed/oversized/deep/duplicate-key frame, cross-Host task ID, and unavailable capability all fail before task creation or process launch.
- Status, model discovery, submit/get/cancel, progress, and artifact responses have bounded frames and correlate to the correct request/task.
- MCP, CLI, app HTTP, A2A, browser, file, command, and Git paths all use this dispatcher or are unavailable. Static route audit finds no direct SSH/Git/shell/file bypass.
- Exact installed Linux Worker package proves forced-command restrictions and denied fallbacks. Unsupported macOS/Android Worker roles report unavailable; they do not use the old owner-shell path.
