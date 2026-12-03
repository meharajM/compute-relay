# Worker isolation implementation

## Binding requirements

Keep connect, task delegation, local inference, research, Git branch return, browser and desktop tasks available through the app. Run task operations only inside an isolated environment. Import the selected committed project revision; return a Git branch to a separate Host worktree. Do not expose the owner's checkout, home, credentials, desktop session, SSH agent, or runtime control sockets. Fail closed rather than execute on the owner's operating system when isolation fails. Do not touch the damaged Worker before recovery.

## Chosen boundary

Use a private Linux VM. Its SSH service, runtime, projects, inference models, browser, and desktop are guest resources. The trusted native control plane manages only VM lifecycle, bounded import/export, discovery, and connection setup. Configure Lima plain mode with no filesystem mounts, forwarding of agents or sockets, or operator-wide defaults. Existing owner-account SSH credentials must not be used as the task transport. CPU inference is the initial portable hardware path; native GPU support is an unresolved requirement and must be verified before claiming functional parity.

## Execution order and evidence

1. VM configuration and lifecycle foundation: private state, explicit no-sharing configuration, refuse adoption of arbitrary existing instances, missing-runtime failure. Unit checks cover these guards. Actual VM configuration creation and boot are separate checks.
2. Provision the complete guest Worker and its private SSH identity; add a bounded native TCP relay to the guest SSH endpoint. Verify guest identity independently of owner-system SSH. Test guest reboot and lifecycle failure. Add installer dependencies and readiness reporting for each OS.
3. Wire native app Start/Stop, discovery, pairing and status to the guest. Replace all owner-system task routes, including CLI/setup and browser/desktop integrations. Migrate Relay-owned credentials without modifying unrelated SSH access. Do not activate a partially migrated Worker.
4. Transfer committed Git objects through the authenticated guest endpoint into a fresh repository; export only the selected result branch. Preserve dirty Host data, reject external Git directories/alternates and hooks, validate the returned base and commit, and bound transfer sizes and timeouts.
5. Provision inference, research network policy, guest browser and desktop. Verify CPU and GPU capabilities instead of copying host model inventories. No silent access to owner-installed models or owner desktop sessions.
6. Security review and disposable-machine tests: traversal, links, guest `/proc`, environment and descriptor inheritance, host services, SSH bypass, legacy credentials, socket access, failed startup, cancellation, resource gates, and project export. Confirm marker files outside the guest remain unreadable and unchanged after destructive guest commands. Repeat on installed packages and update the PR with actual evidence.

## Current state

Implementation is incomplete. `app/worker_vm.py` is a configuration foundation and is not wired into the application. Existing app behavior is unrestricted. Unit checks are not evidence of a working or secure VM. The PR must remain a draft until all routes and acceptance checks above are complete.
