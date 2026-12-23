# Test-architect — issue #96 tasks, iteration 02

Delta review of `tasks.md` from 507d549 to 3d691f5, checked against `requirements.md` and against design § Test plan
and § End-to-end check at 3d691f5. The file is under its tier-M cap with no line over 120 characters. Each wave's
files are disjoint: `hooklib.py` belongs to T2 in Wave 1 and to T6 in Wave 3. Every dependency points to an earlier
wave or to a TEST task of the same wave. Every capture names a file that exists or that its wave's TEST task creates
(Glob checked). Every design § Test plan row is in exactly one TEST task: the D1 rows in T1, the dispatcher rows in
T3, the Kiro row in T4 and the text row in T7.

Wave 3's red run fails for the right reason. T4 reads the new `kiro_hooks` attributes after an `assert hasattr`, and
by D6 no descriptor changes. T7's anchors exist today, but the commands they must precede do not: Part 6.2's
`hooks.py selftest` sentence, the `selftest` line of Part 12.1's bash block, the `selftest` of `update.txt` step 9
and the `mkdir -p .kiro/agents` of 8A.1. Both negative strings are in the current `hooklib.py` and `kiro_hooks.py`
docstrings.

## Iteration-01 findings

- B1 — RESOLVED. T2 leaves the module docstring alone. T6, in Wave 3, owns the `hooklib.py` and `kiro_hooks.py`
  docstrings and depends on T7. Wave 3's green run includes `test/test_release_install_instructions.py`, which pins
  the `kiro_hooks.py` docstring.
- B2 — RESOLVED. T11 names the `tests` leg of the `verify` job (`.github/workflows/ci.yml`, matrix group `tests`,
  `run_checks.py --group tests`). It requires every subprocess test of T3 to pass with none skipped, as design
  § End-to-end check states.
- C1 — RESOLVED. T4 and T6 are in Wave 3, and T6 depends on T4, T5 and T7.
- C2 — RESOLVED. T10 now depends only on T5.
- C3 — RESOLVED. Wave 3's green run adds `test/test_instruction_corpus_budget.py` and
  `src/hooks/tests/test_reinject.py`.
- C4 — RESOLVED. The red paragraph now covers a new keyword of an existing function, through
  `inspect.signature(...).parameters`.

## New findings

### C1 — AC-5.3 is no longer in any TEST task's Validates
Severity: C
Location: tasks.md § Wave 2 T3, § Verify T11
Defect: The revision narrowed T3's `AC-5.1..AC-5.3` to `AC-5.1, AC-5.2` and moved AC-5.3 to T11, which is a VERIFY
  task. `spec-phase-tasks.md` § Traceability requires every criterion to appear in a TEST task's `Validates:`.
  AC-5.3 is still tested. T3 writes the subprocess rows, which the design writes with no pytest marker, and T11
  holds CI's `verify` leg to every row passing with none skipped. Only the trace label is missing.
Proposed-edit: T3 "— Validates: AC-1.1..AC-1.5, AC-2.1..AC-2.4, AC-3.1..AC-3.3, AC-3.5, AC-5.1..AC-5.3, UB-1, UB-2,
  UB-5"; T11 keeps "Validates: AC-5.3".

## Coverage

| Criterion | TEST task (IMPL) | Status |
|---|---|---|
| AC-1.1 | T3 `local_registration`, `per_host_block` (T5) | COVERED |
| AC-1.2 | T3 `python3_only_path` (T5) | COVERED |
| AC-1.3 | T3 `selftest_judges` (T5) | COVERED |
| AC-1.4 | T3 `per_host_drift` (T5) | COVERED |
| AC-1.5 | T3 `local_registration` (T5) | COVERED |
| AC-2.1 | T3 `per_host_block` + existing exec-form test (T5) | COVERED |
| AC-2.2 | T3 `local_registration` (T5) | COVERED |
| AC-2.3 | T3 `steps_aside_on_a_both_path` (T5) | COVERED |
| AC-2.4 | T3 `selftest_judges` (T5) | COVERED |
| AC-3.1 | T1 resolver; T3 AST scan (T2, T5) | COVERED |
| AC-3.2 | T1 resolver; T3 `local_registration`, `host_without_an_interpreter` (T2, T5) | COVERED |
| AC-3.3 | T3 `per_host_block` + existing exec-form test (T5) | COVERED |
| AC-3.4 | T4 `test_kiro_hook_commands.py`, Wave 3 (T6) | COVERED |
| AC-3.5 | T3 `without_the_library` (T5) | COVERED |
| AC-4.1 | T7 (T8) | COVERED |
| AC-4.2 | T7 (T9) | COVERED |
| AC-4.3 | T7 (T6 docstrings, T8, T9), all in Wave 3 | COVERED |
| AC-5.1 | T3 `python3_only_path` (T5) | COVERED |
| AC-5.2 | T3 `python_only_path`, `steps_aside_on_a_both_path` (T5) | COVERED |
| AC-5.3 | T3 subprocess rows; T11 `verify` `tests` leg, none skipped | COVERED (label: C1) |
| UB-1 | T3 `per_host_block` (T5) | COVERED |
| UB-2 | T3 `per_host_drift` + the three existing `--check` tests (T5) | COVERED |
| UB-3 | T1 `is_store_alias`; T3 `host_without_an_interpreter` (T2, T5) | COVERED |
| UB-4 | T1 `python_interpreter_is_unchanged` (T2) | COVERED |
| UB-5 | T3 fail-open test + per-host spawn (T5) | COVERED |

COVERED 25, GAP 0.

Verdict: READY — CLEAN
