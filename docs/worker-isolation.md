# Worker isolation requirement

Status: requirements background. The canonical clean-install implementation plan is [master plan](../plans/single-install-setup.md#security-and-deferred-work). The source includes a tested Bubblewrap primitive and a bounded text handoff. Broader project and desktop task routes remain deferred.

The Worker must expose CPU, memory, storage allocated to Relay, and supported GPU inference without exposing the machine owner's files, credentials, desktop, or other user data. The user selected isolated project copies: import a specified committed revision into Relay-owned storage, perform work there, and return a Git branch for review on the Host. Uncommitted files are not imported implicitly.

## Boundary

- Replace the current SSH execution of Host-supplied Python as the desktop user with an authenticated, restricted Worker endpoint under a separate OS identity. The credential must not permit a shell, arbitrary SSH commands, port forwarding, or access to the owner's home.
- Execute each task in an OS-enforced sandbox with a private filesystem, process namespace, environment, temporary directory, and explicit resource limits. Mount only Relay-owned task data and required runtime files. Fail closed when isolation is unavailable or cannot be verified.
- Import the committed project through a controlled Git transfer into a fresh repository. Do not mount the owner's checkout, Git directory, SSH agent, credential stores, or home into the task. Export only an explicitly identified branch and verify its base and commit before making a Host worktree.
- Treat model inference as a separate capability. Expose only the specific model endpoint or GPU devices needed; verify that those interfaces do not grant file or command access. Device access shares kernel drivers and does not provide an absolute guarantee against kernel or driver vulnerabilities.
- Disable existing unrestricted file, shell, desktop, and browser operations until they are replaced with sandbox-scoped equivalents. Desktop automation against the owner's session is incompatible with this boundary.
- Give tasks no network by default. Research needs a narrowly scoped public-search service; importing dependencies or repositories needs an explicit, separately controlled network policy. Never expose machine credentials to task code.
- Keep privileged installation, service management, and owner-facing UI outside the task sandbox as a minimal trusted control plane. They must not accept arbitrary commands, paths, or executable code from the Host.

## Acceptance

Test on disposable Linux and macOS installations before deployment. From a task, attempt absolute paths, relative traversal, symlinks, `/proc` access, inherited descriptors and environment, Unix sockets, network access, Git hooks, and desktop access. Verify owner files and credentials cannot be read, changed, or deleted, including when the sandbox runtime fails. Test CPU and available GPU inference, resource limits, cancellation, branch export, dirty Host checkout preservation, upgrade, and recovery. Verify the installed app uses the restricted endpoint and that older unrestricted credentials cannot bypass it.

The prior Worker experienced accidental home-directory deletion during an unrelated smoke test. The owner subsequently said recovery was not needed and authorized development/testing on it; SSH access was restored. Use synthetic fixtures for security tests and never use owner data as a destructive probe target.
