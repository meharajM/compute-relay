# Architecture

Compute Relay connects an AI client on a Host to a user's other computer, so development commands, files, and Git work can use the Worker's resources. It does not combine the machines' memory. The artwork in the README is conceptual; this diagram shows the actual boundaries.

```mermaid
flowchart LR
    User[Developer] --> Client[AI client on Host]
    Client -->|model requests| Provider[Configured model provider]
    Client -->|stdio MCP| Bridge[Compute Relay Host bridge]
    Bridge -->|SSH| Worker[Worker on Linux]
    Worker --> Tools[Files, commands and Git worktrees]
    Worker -. optional local inference .-> Ollama[Ollama model]
    Ollama -. result .-> Worker
    Tools --> Worker
    Worker -->|results; optional Git branch| Bridge
    Bridge --> Client
```

The normal remote-tool path runs commands on the Worker while inference remains with the client's configured provider. For optional local-model tasks, a native subagent can dispatch work to the Worker's Ollama model. A completed coding task may be committed to a Worker-local branch and fetched into a separate Host worktree for review; it is not automatically merged or pushed. Worktrees begin at committed revisions and exclude uncommitted changes. Availability depends on SSH, resource gates, and the Worker staying awake.

The desktop app manages setup, pairing and service state; the bridge and Worker implement the SSH-backed tools. Browser and accessible desktop control have additional requirements described in the [README](../README.md#browser-and-desktop-access). Android Termux supports a more limited, user-started command-line Worker.

Explore the [interactive code graph](../graphify-out/graph.html), [graph report](../graphify-out/GRAPH_REPORT.md), and [code review findings](code-review-2026-12-03.md). The graph's freshness and extraction limits are recorded in its report.
