# Compute Relay security implementation plan

Updated: 2026-12-04

Status: implementation plan; not a security certification or a completed implementation.  
Scope: new application and clean installations. No legacy migration, compatibility mode, or unrestricted fallback.

## 1. Product requirements and current evidence

- Use the physical Linux Worker for development, tests, and task execution. No VM.
- Keep the connect → discover model → delegate → observe progress → review result workflow.
- Coding uses a copy of an explicitly selected committed project revision. Return a Git branch into a separate Host worktree; never modify the original checkout automatically.
- Preserve coding, builds, tests, public research, local inference, and browser/desktop automation within the sandbox.
- Owner home files, credentials, unrelated projects, personal browser profiles, and the actual desktop session are outside task scope.
- The user confirmed that data recovery is not required and authorized development/testing on the Worker. SSH access has been restored.
- Plan baseline: `f3c58c27011281bbd2e4e9600627082de0d496c5`. Follow-up commits `93b57c5`, `e9d4152`, `86ccbba`, and `d501e65` bound the standalone Bubblewrap primitive's input/output and cleanup, and updated fail-closed launch coverage. The primitive is still NOT connected to normal app execution.
- Physical Worker evidence: the original primitive had five passing isolation tests and the full suite ran 133 tests with one platform skip. After runner hardening, focused tests passed 11/11 and the full suite passed 139 tests with one platform skip on Bubblewrap 0.9.0. Neither result establishes end-to-end isolation.
- The physical Linux Worker runs the verification build with the fixed status-only service under `compute-relay`. Start, Stop, and Start with a live ordinary SSH session passed. The service reported ready after its sandbox probe. Project task submission remains gated on the scoped task brokers.
- **Package B delegated cgroup source slice (`86dc6b4b1f1ddb742f764e6be32bd1213694b8d3`):** The fixed Linux unit requests `cpu`, `memory`, and `pids` delegation and starts its service process in `manager`. Startup rejects missing unified cgroup v2 support, mismatched unit path or `compute-relay` UID, missing controllers/permissions, a nonempty unit cgroup, or missing `cgroup.kill`. The standalone Bubblewrap runner creates one task cgroup at a time with a 2-CPU quota, 4 GiB memory cap, no swap, and 256-process limit. A trusted Python launcher (`-B -I -S`) blocks until moved into that cgroup; cleanup uses `cgroup.kill`, waits for `populated=0`, then removes the cgroup. Task routes remain disabled. Mac full suite: 263 tests, 21 skips. Physical Worker Linux 6.14/systemd 255/cgroup v2 source suite at the exact commit: 263 tests, 0 skips; detached worktree clean afterward. The generated unit passes `systemd-analyze verify` on Worker systemd 255 from a temporary file. These tests use fake cgroup controls for ordering and do not establish live delegation, limit enforcement, or `cgroup.kill` behavior. No package, install, service, or Worker configuration changed. Worker `/var/lib` is on ext4 without a visible `prjquota` mount option; hard disk/inode limits and safe task storage/GC remain open. Keep routes disabled until those storage gates and live delegated-service tests pass.
- **Package B bounded task storage follow-up (`c0ffad84e031b891c3133ac3015f2c5b2af819e8`):** The fixed Worker unit source configures one 2 GiB, 65,536-inode task tmpfs. Each task now creates pinned-FD directories for `/workspace`, `/tmp`, `/home/relay`, and `/dev/shm`; those writable data paths bind to the same task volume. Bubblewrap remounts its private root and `/dev` read-only after task and optional GPU device mounts. A Worker canary confirmed Bubblewrap 0.9.0 keeps a writable child bind usable under read-only `/`, and the exact Linux source suite ran 286 tests with 0 skips on Python 3.12.3, kernel `6.14.0-37-generic`, systemd 255.4. macOS suite: 286 tests, 22 platform skips. Independent review found no actionable issue. `systemd-analyze verify` passed for a temporary generated unit after substituting the current login user because the planned `compute-relay` identity is not installed; the installed package remains `0.2.10`, its existing `compute-relay-worker@meharaj.service` remains active, and the new fixed unit is inactive. No package, service, or system configuration changed. The service-level tmpfs mount and quota exhaustion are not live-tested; `/proc` and `/dev/pts` remain kernel pseudo-filesystems outside the task tmpfs quota, with only indirect memory/process bounds. Task routes remain disabled and disk/inode acceptance stays open until the clean service install, live mount, quota, and cleanup gates pass. Hosted Actions on `4d7f863` passed Ubuntu/macOS unit suites but failed the `sandbox-linux` preflight with `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`; it ran no isolation tests. The physical Worker suite is evidence for the Linux code but does not satisfy the isolation-capable CI release gate.

Security acceptance is based on the checks below, not a promised numerical score.

**Package B live mount and cleanup acceptance.** The installed service verified the exact 2 GiB/65,536-inode `noswap,nodev,nosuid` tmpfs and removed its readiness workspace. A separate protected system unit used the same runtime and a real 1 MiB/32-inode `noswap` tmpfs. Sandbox writes hit `ENOSPC` at both bounds, and cancellation killed the recorded descendants and removed the task cgroup and workspace. Runtime integration with project tasks, cancellation reporting, and retention remain open. [Linux `noswap` privilege check](https://github.com/torvalds/linux/blob/v6.14/mm/shmem.c#L4394-L4400)

## 2. Threat model and limits

Protect the Worker owner's data and system integrity against mistaken, malicious, or prompt-injected task instructions; compromised project code and dependencies; untrusted model output; and malicious authenticated task requests.

Also address unauthorized network requests, stolen pairing credentials, cross-task access, resource exhaustion, unsafe artifact import, and compromised update artifacts.

Trust only the minimum installed control plane: OS/kernel, sandbox runtime, fixed privileged installer, authenticated operation dispatcher, capability brokers, and reviewed artifact importer. Treat all task text, repositories, model responses, returned files, and discovery advertisements as untrusted.

Containers share the kernel; GPU access also shares driver attack surface. Isolation cannot promise protection against every kernel/driver exploit or a compromised OS administrator. Direct task access to root, owner-account shells, display sockets, service-manager sockets, and container-control sockets is forbidden. A separate AI tool holding the owner's administrative SSH credential would remain an independent route outside Relay; Relay must neither distribute nor rely on that credential for tasks.

## 3. Target trust boundary

```mermaid
flowchart LR
    H["Host agent / native dispatcher<br/>untrusted task requests"] -->|"authenticated fixed protocol"| E["Restricted Worker endpoint<br/>separate service identity"]
    U["Worker owner / native app"] -->|"fixed lifecycle and setup actions"| C["Minimal trusted control plane"]
    C --> E
    E --> P["Policy validation<br/>task identity + capabilities + quotas"]
    P --> S
    subgraph S["Task sandbox on physical Linux Worker"]
        W["Private project copy / branch"]
        X["Commands, tests, browser<br/>separate desktop session"]
        W <--> X
    end
    P -->|"scoped request"| B["Capability brokers<br/>inference / public network"]
    B -->|"approved model inputs"| M["Isolated model runtime<br/>approved model storage + GPU grant"]
    B -->|"public destinations only"| N["Public internet"]
    S -->|"bounded result objects"| R["Validated Git/artifact export"]
    R -->|"reviewable branch"| H
    O["Owner home, credentials,<br/>personal desktop, unrelated files"]
    O -. "no task mounts, sockets, or shell route" .-> S
```

The dotted edge denotes a prohibited connection, not an implemented security guarantee.

Separate lifecycle/setup from task execution. No remote task may supply executable Python for the control plane, arbitrary host paths, mount options, environment, devices, shell commands, or privileged helper arguments.

## 4. Implementation work packages

### A. Restricted identity, transport, and protocol

Primary areas: `compute_handoff.py`, `app/pairing.py`, `app/lifecycle.py`, `packaging/linux/worker_helper.py`, `app/relay_app.py`, CLI/setup paths.

The v1 framing, operation matrix, exact limits, route mapping, and capability gates are documented in [Worker protocol v1](docs/worker-protocol.md). Package `0.2.10` is installed on the physical Linux Worker. Its status-only transport and credential revocation passed live LAN checks. Package A remains incomplete because task operations are unavailable and all app entry points still need the complete capability cutover. Keep Package A acceptance checkboxes open until that work passes its clean-install gate.

- [ ] Create a dedicated unprivileged Relay service identity, private state, and task storage with no sudo membership or access to the owner's home.
- [ ] Replace SSH execution of Host-supplied Python with a fixed, installed, versioned dispatcher. If SSH remains the transport, enforce its command at the server boundary; disable shell, PTY, forwarding, user startup scripts, and arbitrary subsystem execution.
- [ ] Generate Relay-specific keys during clean pairing. Do not reuse the owner's general-purpose SSH identity. Compare Worker fingerprints locally; do not trust unauthenticated LAN advertisements.
- [ ] Bind each credential to a paired Host and allowed operations; support explicit revocation, replacement, and task cancellation without exposing other Hosts' jobs.
- [ ] Enforce request schemas, protocol versions, size/depth limits, timeouts, concurrency limits, identifiers, and capability authorization before task creation.
- [ ] Apply the same policy to MCP, CLI, app HTTP routes, A2A, file tools, Git operations, and browser/desktop bridges. No alternate unrestricted endpoint.
- [ ] Keep privileged setup fixed and root-owned. Preserve unrelated OS settings and keys; do not accept caller-chosen paths, commands, or service names.
- [ ] Fail readiness if required identity, runtime, protocol, or namespace protections are unavailable. Never execute a task on the owner OS as fallback.

Acceptance: malformed requests, arbitrary SSH commands, forwarding, unrelated job IDs, revoked keys, and endpoint bypass attempts are rejected before task execution.

### B. Complete the sandbox runtime

Primary areas are `app/sandbox_runtime.py`, `app/sandbox_policy.py`, the Worker service, and Linux packaging.

- [x] The installed Worker service used packaged Python 3.13.18 and system Bubblewrap 0.9.0. Its startup probe passed inside the sandbox before Worker readiness on the physical Worker.
- [ ] Run the entire task worker inside isolation, including Python file operations, Git commands, model-generated actions, and subprocesses. Wrapping only shell commands is insufficient.
- [x] The installed probe verified private mount, PID, IPC, user, and network namespaces. Bubblewrap drops capabilities, and the task syscall filter blocks namespace changes.
- [ ] Replace broad runtime mounts where practical with a controlled runtime image. Audit runtime files for host-specific data. Expose only required read-only software and approved task storage.
- [x] Pin sandbox task directories and writable paths through validated, descriptor-relative handles on the verified service tmpfs. Task workspaces reject unexpected owners, modes, types, and devices. Task file and artifact API validation remains open with Package C.
- [x] Clear the task environment and provide synthetic passwd/group data, sandbox-owned HOME, temporary/cache directories, and a fixed workspace working directory.
- [ ] Review the task seccomp deny rules and explicit device list. Source tests cover normal Python threads, blocked namespace changes, absent PTYs, and inaccessible host runtime paths. Apply the same verified boundary to all task kinds.
- [x] Bound task CPU, memory, swap, processes, output, wall time, and shared task tmpfs bytes/inodes. Source tests passed on both platforms; the physical Worker verified actual delegated cgroup enforcement, the installed tmpfs ceilings, and a separate privileged byte/inode exhaustion canary.
- [x] Replace unbounded output capture in the standalone primitive with bounded per-stream capture and truncation indicators. This does not enable or protect normal app task routes.
- [ ] Connect full-cgroup cleanup to task cancellation, disconnect, and resource-limit reporting. The standalone runtime uses the same cleanup on timeout, cancellation, and supervision failure. Physical Linux user- and system-unit tests verified descendant termination and cgroup removal. The unavailable task transport has no disconnect or result-reporting integration.
- [ ] Implement explicit retention and safe garbage collection for Relay-owned task directories. The standalone primitive preserves one workspace until explicit deletion and blocks another workspace while it remains. The local result reader opens only the fixed workspace basename, caps opaque bytes at 1 MiB, and requires proof that its latest cgroup was removed. Reserve that output path during project import. Authenticated retrieval, artifact provenance, and scheduled collection remain open.

Acceptance: synthetic files outside the sandbox cannot be read, changed, or deleted through normal paths, traversal, links, descriptors, /proc, or subprocesses. Exhaustion and cancellation tests leave owner data intact and no task processes running.

### C. Project import, Git results, and artifacts

Primary areas: Host handoff/import logic, Worker project/worktree creation, file APIs.

- [ ] Export only the user-selected committed revision through bounded Git object transfer into a fresh sandbox repository. Do not bind the original checkout or copy uncommitted/untracked files implicitly.
- [ ] Handle submodules and LFS explicitly; neither may silently read local paths, reuse owner credentials, or contact arbitrary services.
- [ ] Do not import source Git hooks, global configuration, alternates, credential helpers, external Git directories, or SSH commands. Use controlled Git configuration.
- [ ] Scope file APIs to task IDs and sandbox-relative paths rather than arbitrary Worker paths. Perform race-resistant validation; reject escaping links and special files.
- [ ] Return a bounded bundle/branch with base and result commit IDs. Validate object integrity, ancestry, reference names, size/expansion limits, filenames, and link behavior before Host import.
- [ ] Import into a separate Host worktree with controlled Git configuration. Review untrusted outputs before executing code or previewing active content.
- [ ] Preserve dirty Host checkouts. Test retry, partial transfer, cancellation, malformed bundles, and empty-change results. No automatic push or merge.

Acceptance: the selected revision reaches the sandbox, the returned commit matches the Host worktree, and neither original checkout changes. Malicious repositories/artifacts cannot trigger Host commands or write outside the result destination.

### D. Inference, CPU/GPU access, and discovery

- [ ] Run inference in an isolated model service with approved model files and a narrow authenticated interface. Do not expose owner model directories or general file/command APIs.
- [ ] Discover actual usable models and device limits through the broker. Report sandbox readiness and CPU/GPU availability without exposing unrelated process command lines or personal metadata.
- [ ] Start with CPU support, then test each supported GPU backend on hardware. Grant only selected render/compute devices, never every device or the personal display session.
- [ ] Validate model names and inference parameters; bind requests to a task and enforce context, token, time, memory, and concurrency budgets.
- [ ] Treat model-supplied tool calls as untrusted task requests subject to the same policy. Never let the model change sandbox policy or escalate capabilities.
- [ ] Require an explicit owner action to import model weights; verify source/checksum, storage bounds, and supported file formats. Do not silently install or execute custom model code.

Acceptance: real inference succeeds inside the approved boundary; missing or failed GPU support is reported accurately. GPU tests must include file/socket escape attempts. Passing a device-visibility check alone is insufficient.

### E. Controlled network, research, and dependencies

- [ ] Deny task networking by default. Preserve research and dependency fetching through scoped brokers rather than sharing the host network namespace.
- [ ] Reject loopback, private/link-local ranges, cloud metadata endpoints, Unix sockets, owner services, and LAN targets. Revalidate DNS results and every redirect; address IPv6, rebinding, proxies, and alternate address encodings.
- [ ] Limit methods, protocols, destinations, request sizes, response sizes, content types, rates, and total transfer budget per capability.
- [ ] Keep research workspace-free. Prevent private task data from entering search queries automatically; return source provenance and mark web content untrusted.
- [ ] Support dependency/repository access with explicit task capabilities and ephemeral scoped credentials when necessary. Never forward owner credentials or agents.
- [ ] Run downloaded code, package scripts, parsers, and browser content only inside isolation. Private data intentionally sent to an allowed external destination is still disclosure; expose that capability to the owner.

Acceptance: public research and approved dependency operations work; private-address, redirect, DNS, and credential-exfiltration probes fail under the configured policy.

### F. Browser, desktop, and user experience

- [ ] Run a separate browser profile, display server, desktop session, and accessibility bridge inside the sandbox.
- [ ] Exclude personal sessions, cookies, clipboard, keyrings, downloads, extensions, and system accessibility bus. Provide explicit bounded artifact transfer for task outputs.
- [ ] Route screenshots, application lists, process views, and desktop actions to the task session only. Scope status to aggregate hardware and Relay tasks.
- [ ] Keep familiar connect/delegate/progress/results controls. Show isolation readiness, task capability grants, resource use, errors, cancellation, and retained result location.
- [ ] Make unsafe/missing-runtime states actionable and fail closed. Do not label a task sandboxed merely because the primitive exists.
- [ ] Refresh all supported client skills and MCP instructions from the app's packaged resources. Explain new task-relative paths and branch import; do not rely on prompts for enforcement.
- [ ] Keep macOS Host support. A macOS or Android Worker must not silently use the Linux-unrestricted path; full Worker parity requires a separately implemented and verified OS-specific boundary.

Acceptance: complete coding, research, and desktop workflows through the native app and configured MCP client. Verify keyboard/accessibility, setup failures, and cancellation. Any unsupported capability is visible and blocks the affected task.

### G. Clean installation, packaging, and operational security

- [ ] Ship secure defaults only. Do not implement migration or legacy compatibility. Retire the old unrestricted task implementation from new app entry points and setup scripts.
- [ ] Package verified runtime resources, required isolation dependencies, fixed helper permissions, and separate service identity. Record source revision and artifact checksums.
- [ ] Verify sandbox readiness before advertising Worker Available. Start/Stop must operate only on Relay services/tasks; never stop unrelated user processes.
- [ ] Review native app IPC/API authentication, loopback binding, origin checks, request validation, renderer isolation, and secret handling.
- [ ] Inventory dependencies, pin reproducible inputs, generate an SBOM, review vulnerabilities, and verify update signatures/provenance and package integrity.
- [ ] Log bounded task/security events without prompts, file contents, credentials, or unrelated owner data by default. Define retention and redaction.
- [ ] Add owner-controlled credential revocation, task/data deletion, service repair, and uninstall. Remove only Relay-owned material; preserve results unless explicitly selected.
- [ ] Document security reporting, incident response, supported kernel/runtime versions, updates, and residual kernel/GPU risks.

Acceptance: fresh install, launch, pairing, task, stop/start, reboot, repair, and uninstall pass on supported targets. Tests must inspect the installed package, not just the source tree.

## 5. Dependencies and implementation order

```mermaid
flowchart TD
    A["A: restricted identity and dispatcher"] --> B["B: complete sandbox runtime"]
    B --> C["C: committed project transfer"]
    B --> D["D: inference and GPU broker"]
    B --> E["E: controlled network"]
    B --> F["F: sandbox browser / desktop"]
    E --> D
    E --> F
    C --> I["Wire every app / MCP / CLI / A2A route"]
    D --> I
    F --> I
    G["G: clean installer and supply-chain checks"] --> I
    I --> T["Full security and functionality acceptance"]
    T --> R["Independent review and release gate"]
```

Implement and review each package in a separate, testable change. Do not enable a partially protected task route. Keep the PR draft until the release gates pass.

## 6. Verification matrix

Use synthetic marker files and disposable task data on the physical Worker. Never use real owner files for destructive probes. Record OS/kernel, runtime, GPU, source commit, artifact checksum, commands, pass/fail, and retained task IDs for every run.

| Suite | Required evidence |
|---|---|
| Runtime containment | Paths, symlinks, hard links, races, descriptors, /proc, mounts, sockets, environment, privilege and namespace attempts |
| Transport and policy | Authentication, replay/session abuse, malformed/oversized requests, unauthorized capability/job access, shell/subsystem/forwarding bypass |
| Resource safety | CPU, memory, PID, output, disk/inode exhaustion; timeout/disconnect/cancellation; descendant cleanup |
| Data transfer | Clean/dirty source, submodule/LFS policy, malicious Git configuration, bundle expansion, reference/ancestry checks, retries |
| Network | IPv4/IPv6 private destinations, metadata, redirects, DNS rebinding, proxy escape, rate and size limits |
| Models and devices | Actual CPU and supported GPU inference, model failure, contention, invalid tool actions, device restrictions |
| Desktop and browser | Isolated profile/display/bus, clipboard and cookie separation, task-only screenshots/files |
| Product functionality | Native app → paired client → native dispatcher → Worker task → validated Host branch/result |
| Packaging | Clean installation, helper/identity permissions, startup/reboot, update verification, uninstall scope |

The required hosted job checks namespace support before running Linux isolation tests and fails if any test skips. Run `47319024954` passed all 45 isolation tests. The job temporarily changes the GitHub runner's AppArmor user namespace setting and restores it after the tests. Keep hardware verification on the physical Worker. [Hosted CI run](https://github.com/meharajM/compute-relay/actions/runs/47319024954)

## 7. Review and release gates

- [ ] Every executable path from every supported entry point has a documented enforced boundary.
- [ ] No owner-account task execution or unrestricted fallback remains in new installations.
- [ ] All work packages and applicable verification matrix rows pass on the exact release artifacts.
- [ ] Critical/high-impact findings from threat-model, code, dependency, and boundary review are fixed; any accepted lower-risk findings have written rationale.
- [ ] A reviewer other than the implementer reviews the complete branch and test evidence. If no independent reviewer is available, record that gap and do not claim independent approval.
- [ ] UI, README, skills, MCP descriptions, and capability discovery match observed behavior.
- [ ] Residual limitations, especially shared kernel/GPU drivers and intentionally granted network disclosures, are documented.
- [ ] Promote the draft PR only after these gates; do not equate a green unit suite or a target score with security completion.

## 8. Immediate next implementation tasks

1. Finish remaining Package B requirements, including full task transport integration, artifact bounds, retention, and cancellation reporting.
2. Keep the required Linux isolation job green on each release candidate. The hosted job passed namespace preflight and all 45 sandbox tests without skips at `89b4561`. The physical Worker passed the earlier systemd task mount, delegated limits, and descendant cleanup checks. [Hosted CI run](https://github.com/meharajM/compute-relay/actions/runs/47319024954)
3. Implement committed-project import and validated branch export before enabling project tasks.
4. Add the brokers and sandbox desktop/browser needed for functional parity.
5. Complete clean-install app integration, security review, and installed-artifact acceptance on the physical Worker.

No migration work is included. Earlier isolation documents are historical context; this file is the canonical full security plan.
