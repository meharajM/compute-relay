# Compute Relay Worker protocol v1

**Status:** Protocol proposal plus standalone fail-closed parser/dispatcher, Linux identity/credential helper foundations, and a Worker-local credential approval UI/API. No installed SSH forced-command entry uses the dispatcher, and no normal Worker route uses it. This does not restrict the installed app or current SSH connections; Package A is incomplete.

This protocol replaces Host-supplied Python over SSH with a fixed Worker dispatcher. MCP, CLI, desktop HTTP, A2A, browser, file, command, and Git adapters must converge on this contract; none may retain an owner-shell or direct-file fallback.

## Identity and transport

- Use one SSH stdio session per request. The Host sends one UTF-8 JSON line followed by EOF. The Worker returns one response line; progress frames use stderr. A session accepts exactly one request.
- Use a Relay-only SSH credential for each paired Host. The Worker binds the authenticated key to a credential record and Host ID using root-owned server configuration. The request cannot name or change its Host ID.
- The key's fixed forced command starts the installed root-owned dispatcher. OpenSSH's `restrict` disables PTY, port/agent/X11 forwarding, and user startup scripts; `command="..."` runs the fixed command instead of any client-supplied command and also applies to subsystem requests. The dispatcher ignores/rejects `SSH_ORIGINAL_COMMAND`. See the [OpenSSH authorized-keys manual](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT).
- Source helper actions now create/validate the dedicated Linux `compute-relay` account (`/var/lib/compute-relay`, locked password, `/bin/sh`, no supplementary groups) and root-managed state. A clean setup initializes the layout and marker only when no Relay state root exists; a marked identity validates every required directory and file and fails closed without recreating missing or mismatched state. Identity validation rejects authorized keys that do not exactly match the registry. Fixed add/revoke actions manage keys with `restrict,command="<installed-runtime> -B <worker_protocol.py> --credential-id <server UUID>"`; `-B` prevents Python bytecode writes into the root-owned app. Before root helper or dispatcher code uses credentials, it validates the trusted install resources and opens the adjacent credential source with no-follow semantics, then compiles the exact source bytes into a private module namespace. The helper also validates an optional package initializer. The dispatcher does not resolve an `app` package or import a credential module, so namespace-package shadowing and existing or crafted `.pyc` caches cannot select its credential code. Credential registry initially grants only `worker.status`. These actions are not connected to the current app install, Host pairing flow, service unit, or SSH daemon configuration.
- Fixed credential helper actions accept exactly one UTF-8 JSON object line followed by EOF, at most 16 KiB including LF and depth 32. `credential-add` accepts only a single `ssh-ed25519` key line up to 8 KiB; `credential-revoke` accepts only a server-issued credential UUID. Registry and `authorized_keys` are each capped at 1 MiB, with size checked before writes so overflow leaves both files unchanged. The registry is root-owned and group-readable by `compute-relay` (0640); its mutation lock is root-owned 0600 and its UID/GID identity marker root-owned 0640. `authorized_keys` is root-owned 0600 under a root-owned, service-group execute-only 0710 `.ssh` directory. The service can traverse and stat key metadata but cannot list the directory or read/write key contents. A same-key retry completes only the exact missing generated key line after a registry-first crash; orphan cleanup removes only an exact generated forced-command line for the installed runtime, dispatcher, and requested ID, rejecting mismatched key or comment collisions. Caller-supplied paths, commands, UIDs/GIDs, Host IDs, and grants are rejected or not part of the action schema.
- The local Linux Worker app now has a token-protected, loopback-only screen for approving a Host `ssh-ed25519` key and revoking saved credential IDs. Approval requires visible confirmation, runs the fixed packaged helper through `/usr/bin/pkexec`, validates its JSON result, and stores only the server-issued credential ID, Host ID, fingerprint, and grants in owner config. This is an enrollment prerequisite only: the existing Host connection/pairing route remains unrestricted and does not use these credential IDs. Do not treat it as the new secure transport.
- Do not use the owner's general SSH identity, remote shell, PTY, forwarding, arbitrary subsystem, startup files, or caller-selected executable for task authorization. A missing or mismatched forced-command configuration fails readiness.

## Framing and limits

| Item | Limit / rule |
|---|---|
| Request | One JSON object, UTF-8, newline then EOF; maximum 16 MiB including newline |
| JSON structure | Maximum depth 32, 128 object members, 256 array items; reject duplicate keys, unknown top-level fields, trailing data, malformed UTF-8, and invalid operation fields |
| Decoded text value | Maximum 2 MiB UTF-8; supports current text-write size while JSON escaping remains within the frame bound |
| Response | One typed JSON object, maximum 16 MiB |
| Progress | One JSON event per stderr line, maximum 64 KiB each and 16 MiB total per task; sequence numbers increase monotonically |
| Binary artifacts | Separate task-scoped chunk stream, at most 4 MiB raw per chunk; unavailable until Work Package C validates import/export |
| Concurrency | At most one active task and eight queued tasks per Worker; control/status and cancellation requests remain serviceable while a task runs |
| Time | Control calls: 15 seconds; task wall time: at most 7,200 seconds |

The parser enforces bounds before dispatch. Invalid frames create no task and start no process. Text read/write limits remain 1 MiB and 2 MiB respectively. Larger source repositories and result bundles use the bounded artifact stream rather than inline JSON. Current dispatcher accepts an empty object for every operation payload and returns `capability_unavailable` for every valid request; no operation backend is enabled. Its focused parser tests do not establish SSH, identity, installation, or route security.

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

| Protocol operation | Purpose | Existing route families mapped to it | Availability gate |
|---|---|---|---|
| `worker.status` | Readiness and aggregate hardware/resource status; no owner paths or unrelated process command lines | Host status, app connect/readiness, CLI status | A1–A4 |
| `models.list` | Installed model names and supported inference capabilities; no model storage paths | Model discovery and A2A card model inventory | A1–A4 and D |
| `task.submit` | Submit a bounded task kind, prompt, selected project reference, and requested capabilities; Worker creates the task ID | Local agent, local research, A2A run/submit, recipes, `remote_exec`, project setup/worktree, task-scoped file operations | A1–A6 and backing B–F capabilities; reject unavailable capabilities |
| `task.get` | Read progress/result for an owned task | A2A task/list/get, Host progress and result polling | A1–A6 |
| `task.cancel` | Cancel one owned task and its full process group | MCP/CLI/A2A cancellation and app Stop | A1–A6 and B |
| `task.artifact.read` | Stream a bounded artifact from an owned task | Host Git branch fetch and approved result download | A1–A4 and C |

There is no `remote_exec`, arbitrary file-path, shell, Python-source, Git-command, browser-SSH, or host-ID operation. Existing user-facing intents become task submissions or task-scoped capabilities. If a command/script is retained as task input, it is data handled only by the sandbox executor after B passes; the dispatcher and service identity never execute it as a host shell. File paths are task-relative. Project content enters from an explicitly selected committed revision and leaves as a validated artifact under C.

**Target behavior:** the app's loopback HTTP API and A2A queue become adapters to the same Worker dispatcher and task store; they must not invoke a second worker interpreter. Browser/desktop and public-network requests use scoped capability brokers. Until each backing package is verified, the dispatcher returns `capability_unavailable` and creates no fallback task.

**Current behavior:** the existing Host connection/pairing and task routes remain unrestricted, use the legacy owner SSH path, and do not consume locally approved credential IDs. The loopback A2A queue still launches `compute_relay_worker.py` through `run_worker_op()`; browser and Git result paths still use separate SSH commands. None is routed through this protocol. Do not describe them as adapters until a later cutover changes and verifies those routes.

## Capability gates

| Capability | Required package | Default before package passes |
|---|---|---|
| Committed project import, task-relative files, branch/artifact export | B and C | Deny |
| Sandboxed process/recipe execution and resource bounds | B | Deny |
| Local model inference and selected CPU/GPU devices | D | Deny |
| Public web research and dependency access | E | Deny |
| Isolated browser and desktop session | F | Deny |

The Host may request a capability but cannot grant it. The Worker validates the paired Host's stored grants and per-task policy before creating work. The source helper currently grants `worker.status` only; protocol dispatcher rejects unknown/revoked IDs and any operation absent from the credential record with `unauthorized`, and returns `capability_unavailable` for the granted status operation because no backend is enabled. The Worker-local screen provisions these credentials, but the current Host route does not use them. Missing policy, identity, namespace, or runtime blocks readiness.

## Acceptance checks

- Arbitrary SSH command, shell, PTY, forwarding, subsystem, Python injection, forged Host ID, unknown/revoked credential, malformed/oversized/deep/duplicate-key frame, cross-Host task ID, and unavailable capability all fail before task creation or process launch.
- Status, model discovery, submit/get/cancel, progress, and artifact responses have bounded frames and correlate to the correct request/task.
- MCP, CLI, app HTTP, A2A, browser, file, command, and Git paths all use this dispatcher or are unavailable. Static route audit finds no direct SSH/Git/shell/file bypass.
- Exact installed Linux Worker package proves forced-command restrictions and denied fallbacks. Unsupported macOS/Android Worker roles report unavailable; they do not use the old owner-shell path.
