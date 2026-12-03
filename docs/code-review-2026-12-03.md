# Code review: Worker handoff

Reviewed source at `51c9ca07214bcea00a4728a67d2e1009c3cc3bac`, focusing on local-model execution and Git handoff. The fixes below have local regression coverage; live SSH handoff and a complete security audit have not been verified.

1. **Failed model tasks looked successful.** Model errors and interrupted runs returned `ok: True` even without a commit. The Worker now reports failure and preserves recovery details through MCP, CLI and A2A; regression tests cover errors, timeout, cancellation, exhausted steps, Git failure and no-change success.
2. **A failed Host import blocked retry.** A failed worktree creation left a tracking ref behind. Imports now use a unique temporary ref and clean up their own refs using compare-and-delete; tests cover retry and concurrent ref changes.
3. **Host checkout identity was not checked before import.** Import now requires the Worker base commit to be reachable from a Host ref or HEAD before fetching. Tests verify that an unrelated repository is rejected. A Host checkout that lacks the Worker base must first obtain that history.

The initial review ran 109 tests, with 7 skipped. After the fixes, the local Python suite ran 127 tests, with 7 skipped. A later temporary-ref cleanup refinement was not rerun. This does not establish clean-machine installation, live service behavior, or cross-platform acceptance.
