# Repository guidance

## Planning and documentation

- Read and follow [agent.json](agent.json) for every task. It identifies the single master plan and the rules for notifying the user, tracking work, updating documentation, and publishing authorized changes.
- Keep the full plan and implementation status in [the master plan](plans/single-install-setup.md). Use its existing sections and checkboxes when possible.

## Project learning

- For every task in this repository, read and apply [project learning](skills/project-learning/SKILL.md). Use its recorded evidence and update the project learning record when the task reveals a reusable lesson.

## Codebase exploration

- Use Graphify first for questions about this codebase's architecture, file relationships, or data flow. If `graphify-out/graph.json` exists, query it with `graphify query "<question>"` before rebuilding.
- If the graph is missing or stale, build or refresh it with `graphify .` or `graphify . --update`.
- Keep the shareable outputs `graphify-out/graph.json`, `graphify-out/graph.html`, `graphify-out/GRAPH_REPORT.md`, and `graphify-out/manifest.json` together when updating the graph. Do not commit machine-specific `.graphify_python`, `.graphify_root`, or cache files.
