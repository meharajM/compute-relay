---
name: project-learning
description: Apply and update verified Compute Relay workflow lessons during project tasks, including app, packaging, host and worker operations.
---

# Project learning

At the start of each project task, read the current checkpoint and relevant open work in `progress.md`. For Host, Worker, pairing, install, or service work, also read the relevant sections of `docs/host-worker-operating-model.md`. Inspect the current code and working tree; historical notes are evidence, not proof of current behavior.

Use lessons that affect the task. Prefer fixing a demonstrated root cause in the app, MCP server, or existing skill to adding a procedure that users must perform. Preserve existing SSH settings and unrelated keys. Treat screen lock, logout, and suspend as separate conditions, and distinguish a service design from a physical test. A successful build does not establish that its package was installed or that the running app came from that package.

When refreshing this repository's Graphify index, set `GRAPHIFY_BACKEND=none` for local-only extraction. The CLI auto-detects `GEMINI_API_KEY` and may send source files for semantic extraction; use an external backend only with explicit approval to transmit repository code.

Check live capability discovery before handing a task to Relay. An installed handoff skill can describe a previous release. Record the actual capability response and use it to decide whether the next step is pairing, a missing capability, or verification of a completed handoff.

Use the Linux Worker for Linux project operations when available. Check both repositories' commit and dirty state before syncing; never discard or overwrite uncommitted work. Record source commit, artifact identity, installed version, actual checks, failures, and remaining work separately when relevant. Do not claim tests or deployment succeeded without observing them.

When work reveals a reusable lesson, update `docs/host-worker-operating-model.md` for Host/Worker behavior or `progress.md` for task status and open follow-up. Include the observation, practical consequence, and verification status; correct superseded current-state claims. Change this skill only when evidence shows a broadly reusable workflow needs correction. Do not add secrets, private credentials, speculative conclusions, or unrelated tasks. Apply improvements within the user's authorized scope and report unfinished work honestly.
