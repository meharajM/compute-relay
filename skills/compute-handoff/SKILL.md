---
name: compute-handoff
description: Read aggregate status from a paired Linux Worker through Compute Relay. Worker task capabilities are unavailable.
---

# Compute Relay status

The current staged transport supports macOS and Linux Hosts with Linux Workers only. Mac and Android Termux Worker roles are unavailable until their credential and sandbox brokers exist. The source cutover has not yet been installed or live-Worker verified.

## Pair and verify

1. In Host mode, prepare a Relay-only SSH key for the Linux Worker's address and compare the displayed SSH fingerprint with the Worker screen.
2. Copy the public key into the Worker-local approval screen and explicitly approve it there.
3. Return to Host mode and select **Verify after Worker approval**. Pairing becomes active only after the fixed `compute-relay@host` transport returns a correlated, validated `worker.status` success response.
4. Keep the Compute Relay app running in Host mode before using MCP `remote_status`; MCP status calls are unavailable while Host mode is stopped. If verification fails, keep the pending pairing for retry and resolve the identity, fingerprint, or transport issue. Do not use an owner SSH account, password, default SSH identity, remote shell, or direct Git route.

## Read status

Use `remote_status` or `compute-handoff status` to read aggregate Worker status. The response contains platform, CPU count/load, memory totals/available memory, swap free, root filesystem free space, and sample time. It excludes battery, process command lines, owner paths, and task results. A status error does not prove successful authentication.

Only `worker.status` is enabled. Task submission and polling, coding/research delegation, shell and file operations, project setup, Git transfer, model inventory, browser/desktop, process/GPU, and A2A operations are unavailable. Unsupported MCP calls return `capability_unavailable` locally without starting SSH. Continue locally or report the unavailable capability; do not fall back to another Host, Worker, account, or transport.
