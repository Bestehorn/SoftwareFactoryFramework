# DevOps / IaC review — iteration 03 (delta: Testing Strategy, D4, D12, Operability, Residuals)

## Closure of iteration-02 findings

| ID | Status | Evidence |
|---|---|---|
| N1 | CLOSED | Testing Strategy: "The shipped module loads it from its own `HOOKS_DIR` (`Path(__file__).resolve().parent.parent`, as `src/hooks/tests/test_dispatcher.py` names it); a `test/` module loads `src/hooks/` modules as `test/test_kiro_hook_commands.py` loads `kiro_hooks.py`." `test_dispatcher.py`, `conftest.py`, `test_delivery_gates.py` and `test_framework_follow.py` define exactly that `HOOKS_DIR`. In an installed project it resolves to `.claude/hooks/`, where the gate ships. |
| N2 | CLOSED | Rollback: "A merge-committed update is rolled back by reverting its merge, which restores the lock and the engine of the state before it; a squash-merged one by #171's `apply --release <previous> --rollback` (Residuals)." The #171 Residual ends: "Its `apply --release <previous> --rollback` to a release without a `structured` member removes every entry the lock records as the framework's own (D4, AC-4.1); this is routed with #171." I checked both routes against branch `issue-171-rollback-hold-in-lock`. Its `framework_install.py` USAGE lists `plan`/`apply --release TAG [--rollback]`, and `rollback --merge COMMIT`, which "reverts the update merge COMMIT, writes its first parent's lock". Its design sends a squash-merged update to `plan`/`apply --rollback` (D5). |
| C1 (partial in 02) | CLOSED | Deployment: "From then on every write tool call starts the hook dispatcher, in a project without a lock too (D13)." The Components row for `clients/claude/rules/native-tools-over-shell.md` restates its "Why" sentence. That rule holds the only product copy of "spawn nothing and fire no hook". There is no copy under `clients/kiro/`, `clients/common/`, `templates/`, `docs/` or `test/`, so no pin breaks. |
| C4 (partial in 02) | STILL PARTLY | D6's first point stays closed. Operability "Logs" is unchanged. No Residual records that the gate writes no `ctx.log` line, or that an unapplied overlay or an unparsable copy is named `changed since install` with no reason. The iteration-02 aggregate did not carry it forward, and the gate the design follows (`gate_toolchain_paths`) logs nothing either. Not gating, not re-raised. |

## Delta checked and CLEAN

- **D12, reftable read.**
  - `hooklib._git_bytes(args, cwd, stdin=None, timeout=GIT_TIMEOUT_SECONDS) -> Tuple[int, bytes]` raises `GitCallError` on `OSError` and on `subprocess.SubprocessError`, a timeout included. Every failure therefore reaches the fail-open branch the design names.
  - A raise the gate does not catch is still skipped by `hooks.dispatch`. Its docstring says: "pre-tool-use: ... a gate that raises is skipped".
  - The statuses match git-scm.com git-symbolic-ref, EXIT STATUS: "status 0 if the contents of the symbolic ref were printed correctly, with status 1 if the requested name is not a symbolic ref, or 128 if another error occurs". They also match `--quiet`: "exit with non-zero status silently".
  - Without `--short`, the command prints the full refname, as the test's `(0, b"refs/heads/main\n")` expects.
  - The process starts only for the reftable stub, so D13's cost per write call is unchanged.
- **D4, pinned copies.**
  - `hooks.LAUNCHER` and `hooks.DISPATCHER_PATHS` exist in `src/hooks/hooks.py`.
  - The pin test is in `test/`, which no layout row ships, and `structured.py` stays standard library only under the `scripts/framework_installer/` prefix row.
  - A later change to the launcher turns CI red in the release that makes it, before any project receives a mismatched engine.
- **Contract test.** It loads the engine with `fx.load_installer(monkeypatch=...)`. `test/test_framework_install_layout.py` already loads `src/payload/test/framework_installer_fixtures.py` by path and calls it there. Nothing shipped changes.
- **Rollback against D1 and D10.**
  - On the merge-revert route, the restored lock is the state before the update, and #171's `rollback --merge` writes the first parent's lock.
  - On the squash route, D10 gives no record to a judged structured path the target does not carry. The lock written therefore holds no structured path in `left_to_merge`, and the previous release's engine reads it.
  - So D1's one exception (an older engine refuses a lock whose `left_to_merge` holds a structured path) arises on neither route.
- **Other test additions.** The AC-4.2 test and the Kiro `.bak.1`/`.bak.9`/`.bak.10` cases are `src/payload/test/` cases on temporary repositories. They change no CI job and no collection.
- **End-to-end check.** It is still the `installer-e2e` job's automated module, with no human step.

## New findings

None.

CLEAN

Verdict: READY
A+B = 0
