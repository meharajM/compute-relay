---
name: compute-handoff
description: Read aggregate status from a paired Linux Worker through Compute Relay. Worker task capabilities are unavailable.
---

# Compute Relay status

This source build supports macOS and Linux Hosts with Linux Workers. MCP discovery offers one diagnostic, `remote_status`. It stays visible when the Worker is offline or unpaired.

## Pair and verify

1. Start Host and Worker. On the Host, choose **Pair Worker** beside the discovered Linux machine and send the pairing request.
2. On the Worker, open the request under **Pair with a Host**. Compare the five-digit code on both screens. If they match, confirm on the Worker and select **Approve Host**.
3. On the Host, confirm approval and select **Verify Worker status**. Pairing becomes active after the dedicated Relay credential returns a validated status response from the pinned Worker.
4. Keep the app running in Host mode. A successful local MCP setup confirms tool discovery. Call `remote_status` to check the connection and read its sample time. On failure, report the pairing, Host mode, or transport message.

## Read status

Use `remote_status` or `compute-handoff status` to read aggregate Worker status. The response contains platform, CPU count/load, memory totals/available memory, swap free, root filesystem free space, and sample time. It excludes battery, process command lines, owner paths, and task results. A status error does not prove successful authentication.

Only `worker.status` is enabled. Task submission and polling, coding/research delegation, shell and file operations, project setup, Git transfer, model inventory, browser/desktop, process/GPU, and A2A operations are unavailable. Unsupported MCP calls return `capability_unavailable` locally without starting SSH. Continue locally or report the unavailable capability; do not fall back to another Host, Worker, account, or transport.

For a subagent handoff, check the tools advertised in the current client before sending project context. When only `remote_status` is listed, report that the Worker has no task capability. A successful status call verifies the status connection only.
