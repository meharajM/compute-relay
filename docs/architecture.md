# Architecture

Compute Relay connects an AI client on a Host to an approved Linux Worker's aggregate status endpoint. The current source-stage flow does not execute development commands or transfer project files or Git data. It does not combine the machines' memory.

```mermaid
flowchart LR
    User[Developer] --> Client[AI client on Host]
    Client -->|model requests| Provider[Configured model provider]
    Client -->|stdio MCP| Bridge[Compute Relay Host bridge]
    Bridge -->|bounded worker.status JSONL over fixed SSH| Worker[Linux Worker dispatcher]
    Worker --> Status[Aggregate CPU, memory, disk and platform status]
    Status --> Bridge
    Bridge --> Client
```

The current source-stage Host transport sends only aggregate `worker.status` to an approved Linux Worker. Task execution, local-model delegation, project files, Git transfer, browser/desktop, process/GPU reads, and A2A operations are unavailable until scoped Worker brokers are integrated. This source change has not been installed or live-Worker verified.

The desktop app manages setup, pairing, and service state; the bridge and Linux Worker implement the fixed status-only SSH transport. During this staged cutover, macOS and Linux Hosts are supported with Linux Workers only. Mac and Android Termux Worker roles are unavailable. Browser and accessible desktop control remain unavailable until their scoped brokers are integrated.

Explore the [interactive code graph](../graphify-out/graph.html), [graph report](../graphify-out/GRAPH_REPORT.md), and [code review findings](code-review-2026-12-03.md). The graph's freshness and extraction limits are recorded in its report.
