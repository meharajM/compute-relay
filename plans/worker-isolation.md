# Worker isolation implementation

## Binding requirements

Keep connect, task delegation, local inference, research, Git branch return, browser and desktop tasks available through the app. Run task operations only inside an isolated environment. Import the selected committed project revision; return a Git branch to a separate Host worktree. Do not expose the owner's checkout, home, credentials, desktop session, SSH agent, or runtime control sockets. Fail closed rather than execute on the owner's operating system when isolation fails. Do not touch the damaged Worker before recovery.

## Chosen boundary

Use the physical Linux Worker, as requested by the user. Separate the task endpoint from the owner's Linux account and execute tasks in a rootless container with private storage and process namespaces. Do not expose host directories, SSH agents, container engine sockets, or the owner's desktop session. Existing owner-account SSH credentials must not be used as the task transport. Grant only the specific GPU devices required for inference, and verify actual hardware support on the Worker. The trusted native control plane manages lifecycle, bounded import/export, discovery, and connection setup. Containers share the host kernel and GPU drivers; review that remaining attack surface explicitly.

## Execution order and evidence

1. After the owner confirms recovery, inspect Worker availability, source state, rootless runtime support, namespaces, GPU devices, and disk space using read-only checks.
2. Provision a separate task identity and restricted endpoint; container tasks must have no shell route into the owner's account. Use private storage, a minimal environment, capability restrictions, resource limits, and fail-closed startup checks. Test lifecycle and package setup on the Worker.
3. Wire native app Start/Stop, discovery, pairing and status to the restricted endpoint. Replace all owner-system task routes, including CLI/setup and browser/desktop integrations. Migrate Relay-owned credentials without modifying unrelated SSH access. Do not activate a partially migrated Worker.
4. Transfer committed Git objects through the authenticated endpoint into a fresh sandbox repository; export only the selected result branch. Preserve dirty Host data, reject external Git directories/alternates and hooks, validate the returned base and commit, and bound transfer sizes and timeouts.
5. Provision inference, research network policy, sandbox browser and desktop. Verify CPU and GPU capabilities instead of copying host model inventories. No silent access to owner-installed models or owner desktop sessions.
6. Security review and isolated-fixture tests: traversal, links, `/proc`, environment and descriptor inheritance, host services, SSH bypass, legacy credentials, socket access, failed startup, cancellation, resource gates, and project export. Confirm synthetic files outside the sandbox remain unreadable and unchanged. Repeat on installed packages and update the PR with actual evidence. Do not run destructive probes against the owner's real home.

## Current state

Implementation is incomplete. The VM foundation was removed after the user selected the physical Worker. Existing app behavior is unrestricted. The PR must remain a draft until all routes and acceptance checks above are complete. Worker recovery readiness is awaiting confirmation.
