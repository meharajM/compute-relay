---
name: compute-handoff
description: Read aggregate status from a paired Linux Worker through Compute Relay. Worker task capabilities are unavailable.
---

# Compute Relay status

The current staged transport supports macOS and Linux Hosts with Linux Workers only. Mac and Android Termux Worker roles are unavailable until their credential and sandbox brokers exist. Mac Host `0.2.11` includes the short-code public-key transfer UI; the Linux Worker still runs `0.2.10`, so the transfer and current pairing attempt remain unverified on the physical Worker.

## Pair and verify

1. In Host mode, prepare a Relay-only SSH key for the Linux Worker's address and compare the displayed SSH fingerprint with the Worker screen.
2. On Host, select **Share key for 2 minutes**. On Worker, enter the Host LAN/VPN IPv4 address, share port, and eight-digit code, then fetch the public key. Compare its fingerprint with the Host screen before explicit Worker-local approval. Manual public-key paste remains available.
3. Return to Host mode and select **Verify after Worker approval**. Pairing becomes active only after the fixed `compute-relay@host` transport returns a correlated, validated `worker.status` success response.
4. Keep the Compute Relay app running in Host mode before using MCP `remote_status`; MCP status calls are unavailable while Host mode is stopped. If verification fails, keep the pending pairing for retry and resolve the identity, fingerprint, or transport issue. Do not use an owner SSH account, password, default SSH identity, remote shell, or direct Git route.

## Read status

Use `remote_status` or `compute-handoff status` to read aggregate Worker status. The response contains platform, CPU count/load, memory totals/available memory, swap free, root filesystem free space, and sample time. It excludes battery, process command lines, owner paths, and task results. A status error does not prove successful authentication.

Only `worker.status` is enabled. Task submission and polling, coding/research delegation, shell and file operations, project setup, Git transfer, model inventory, browser/desktop, process/GPU, and A2A operations are unavailable. Unsupported MCP calls return `capability_unavailable` locally without starting SSH. Continue locally or report the unavailable capability; do not fall back to another Host, Worker, account, or transport.

For an explicitly requested subagent handoff, let the native dispatcher check `remote_a2a_card` before it sends any project context. On `capability_unavailable`, record the result once and stop remote dispatch. In a learn and improve loop, capture the observed result, apply a concrete fix where possible, and verify it before attempting the next step. A successful status call verifies pairing only.
