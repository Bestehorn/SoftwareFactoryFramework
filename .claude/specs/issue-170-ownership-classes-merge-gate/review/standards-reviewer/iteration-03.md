# Standards review — iteration 03 (delta, issue #170, tier L)

Measured: requirements.md 21,335 B (cap 40,000), design.md 68,475 B (cap 120,000). The `## Residuals` section of each
file holds 10 lines: requirements has six bullets and design has five. The bound in `proportionality.md` § Scope
freeze is met. DL-024 and DL-025 give one sentence per field and number on from DL-023. DL-025 supersedes DL-021. Every
edit in the delta is to a product path.

## Closure of iteration 02

| Id | Status | Evidence |
|---|---|---|
| N1 | CLOSED | D12 now reads "`lib._git_bytes(args=["symbolic-ref", "--quiet", "HEAD"], cwd=root)`". `src/hooks/hooklib.py` has `_git_bytes(args: List[str], cwd: Path, stdin=None, timeout=GIT_TIMEOUT_SECONDS) -> Tuple[int, bytes]`, which "Raises GitCallError when git cannot be started or does not finish within `timeout`". The call uses keywords that exist in that signature, the return shape it reads is `(exit status, stdout bytes)`, and the `GitCallError` route is the one the docstring documents. Because `--short` is dropped, status 0 prints the full refname, and the test stub `(0, b"refs/heads/main\n")` is consistent with that. The gate no longer has its own `subprocess.run`. The Security line "The gate's one git call (reftable only) takes fixed arguments" still holds. |
| N2 | CLOSED | D4 says "`structured.LAUNCHER` and `structured.DISPATCHER_PATHS`, the engine's pinned copies of `hooks.LAUNCHER` and `hooks.DISPATCHER_PATHS`". The Components row `structured.py` now lists `LAUNCHER` and `DISPATCHER_PATHS`. `test/test_framework_entries.py::test_dispatcher_recognition_is_the_hooks_one` is in Testing Strategy and is mapped under AC-4.1. Both oracles exist: `src/hooks/hooks.py` `LAUNCHER` and `DISPATCHER_PATHS = (".claude/hooks/hooks.py", ".claude\\hooks\\hooks.py")`. |
| N3 | CLOSED | Components row: "`clients/claude/rules/native-tools-over-shell.md` \| D13 \| its "Why" sentence: Write and Edit start the PreToolUse dispatcher". This is the product file. The row does not name the installed `.claude/rules/` copy, which follows `project-specific.md` rule 1. A Glob finds only those two copies of the file. A Grep of `prompts/`, `clients/` and `templates/` for "fire no hook" / "spawn nothing" matches only the product file. The Kiro steering text in `prompts/setup-kiro.txt` § 8.37 makes no such claim, so no second product copy goes stale. The parked design Residual bullet is deleted. |

## Delta checked, no finding

- AC-1.2's restated second sentence keeps the `project` class and reason through `apply` and adds no criterion id.
- `test_apply_leaves_a_customised_structured_file` and the `.bak.1`/`.bak.9`/`.bak.10` cases sit in the commands test
  module, as `testing.md` rule 3 requires. The AC-4.2 row names the new test.
- `fx.load_installer(monkeypatch=...)` follows `test/test_framework_install_layout.py`'s own call.
- The Rollback bullet and the #171 Residual line restate existing text. They add no requirement, and the Residual
  section stays at 10 lines.
- The Deployment bullet ("every write tool call starts the hook dispatcher") agrees with D13 and with the N3 row.

## New findings

None.

CLEAN
Verdict: READY
A+B = 0
