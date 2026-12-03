# Task 3 fix report: Linux Worker identity and credentials

**Status:** Complete on isolated branch `codex/linux-relay-identity`, based on `d73358cbf7ea055c175b2f9951fe3e8d99d80e85`.

## Fixes

1. `.ssh` is root-owned with the Relay service group and mode `0710`. Metadata checks use `lstat`, so the service can traverse and stat `authorized_keys` without directory read permission. The key file remains root-owned `0600`.
2. Identity setup initializes only a clean, unmarked state. Marked identities validate the marker, home, `.ssh`, `authorized_keys`, config directory, registry, and lock file, and fail closed on missing or mismatched state without recreating it.
3. Before root uses credential code, the helper validates the install root, app directory, dispatcher, credential module, and optional `app/__init__.py` as regular root-owned non-writable resources. It opens the exact module with `O_NOFOLLOW`, compiles those source bytes into a private module namespace, and avoids `app` package resolution and bytecode caches. A regression test places a conflicting regular `app` package before and after the trusted namespace directory on `sys.path`.
4. A same-key retry validates all registry/key bindings while permitting only that credential's exact missing key line; it writes the line and returns the existing credential ID. Other inconsistencies still fail closed.
5. Orphan revoke parses the key, reconstructs the expected forced-command line from the installed runtime/dispatcher and requested ID, rejects command/comment/key mismatches and collisions with active credentials, then validates remaining bindings before cleanup.
6. Registry and `authorized_keys` serialization enforce the 1 MiB limit before any add write. Overflow tests verify state remains unchanged.

## Files changed

- `app/worker_credentials.py`
- `packaging/linux/worker_helper.py`
- `tests/test_worker_credentials.py`
- `docs/worker-protocol.md`
- `progress.md`

## Verification

- `python3 -B -m unittest tests.test_worker_credentials tests.test_worker_protocol tests.test_linux_worker_helper` — 39 tests passed.
- `python3 -B -m unittest discover -s tests` — 176 tests passed, 18 skipped.
- `git diff --check` — passed.

All tests used temporary directories and mocks. No OS user/group, `/etc`, SSH configuration, installed package, or physical Worker state was changed.

## Limits and remaining unverified behavior

- Helper JSONL remains capped at 16 KiB including LF and nesting depth 32; public keys at 8 KiB; registry and `authorized_keys` at 1 MiB each.
- No physical Linux ownership/access check, OpenSSH forced-command acceptance test, or package install was run. Those require the actual packaged Worker environment.
- Host pairing and normal Worker routes remain unintegrated; the A2A loopback still starts legacy `compute_relay_worker.py`. Package A remains incomplete.
