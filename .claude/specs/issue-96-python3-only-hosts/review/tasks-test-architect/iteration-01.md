# Test-architect — issue #96 tasks, iteration 01

Reviewed `tasks.md` at 507d549 against `requirements.md` and design § Test plan and § End-to-end check. The file is
under its tier-M cap with no line over 120 characters. Each wave's files are disjoint. Each capture names files that
exist or that its wave's TEST task creates (Glob checked). Every design § Test plan row is in exactly one TEST task.

### B1 — AC-4.3's docstring sites are implemented two waves before their test
Severity: B
Location: tasks.md § Wave 1 T2, § Wave 2 T6, § Wave 3 T7
Defect: T2 (Wave 1) and T6 (Wave 2) edit the `hooklib.py` and `kiro_hooks.py` docstrings and claim AC-4.3, but T7 in
  Wave 3 is the only test of those sites. Their assertions are therefore green at Wave 3's red capture, and no Wave 3
  IMPL task declares `src/hooks/hooklib.py` or `src/hooks/kiro_hooks.py` to fix them if Wave 3's green fails there.
  Wave 2's green also does not run `test/test_release_install_instructions.py`, which asserts the `kiro_hooks.py`
  module docstring holds `PostCompact` and lacks "no compaction hook".
Material-because: no TEST task precedes the IMPL tasks for the docstring half of AC-4.3. The wave ordering breaks
  test-first, and the wave that tests it cannot reach green through its own tasks.
Proposed-edit: T2: delete `the module docstring drops "resolves on PATH on every machine";` and `AC-4.3,` from
  Validates. T6: delete `, the docstring without "`python` resolves on PATH"` and `, AC-4.3` from Validates.
  T8: "… per D7, and the `hooklib.py` module docstring per D1 — Files: `prompts/setup-claude.txt`,
  `prompts/update.txt`, `src/hooks/hooklib.py` — Depends: T7 — Validates: AC-4.1, AC-4.3".
  T9: "`prompts/setup-kiro.txt` per D7 and the `kiro_hooks.py` docstring per D6 — Files: `prompts/setup-kiro.txt`,
  `src/hooks/kiro_hooks.py` — Depends: T7 — Validates: AC-4.2, AC-4.3".

### B2 — the final wave names neither the end-to-end check nor its CI job
Severity: B
Location: tasks.md § Verify T11
Defect: T11 asks only for "green in every job". A skipped test is still green, because pytest and `run_checks.py` exit
  0 on a skip. T11 names neither the subprocess rows of design § End-to-end check nor CI's `verify` job, so no task
  checks that those tests ran there.
Material-because: no task checks AC-5.3 (the tests run in CI's `verify` job with no skip). The push gate's skip check
  reads only the local green capture.
Proposed-edit: T11 → "push; the CI run on the head SHA is green in every job, and the `tests` leg of its `verify` job
  (`.github/workflows/ci.yml`, `run_checks.py --group tests`) reports every subprocess test of T3 passed and none
  skipped. That leg is the end-to-end check of design § End-to-end check. Then `adversarial-verifier` plus the five
  lanes on the diff; `evidence/REPORT.md` — Depends: T1–T10 — Validates: AC-5.3".

### Non-gating
- C1 — T6's `kiro_command` default is `hooks.SHARED_INTERPRETER` (D6), which T5 adds in the same wave, but T6 declares
  only T4. Proposed-edit: T6 "— Depends: T4; reads `hooks.SHARED_INTERPRETER`, which T5 adds, so T4's test is green
  only with T5 in".
- C2 — T10 depends on T8 and T9 of its own wave, but what it documents (D2–D5) needs only T5 and T6.
  Proposed-edit: T10 "— Depends: T5, T6".
- C3 — Wave 3's green leaves out the guards of T10's files: `test/test_instruction_corpus_budget.py` (the byte caps of
  the map and the ledger) and `src/hooks/tests/test_reinject.py` (`REVISION_NOTICE.md` opens with `Valid-until:`).
  Proposed-edit: Wave 3 "green adds" also lists `test/test_instruction_corpus_budget.py
  src/hooks/tests/test_reinject.py`.
- C4 — The red rule covers only new attributes. T1's `write_json_atomic(…, sort_keys=False)` and T3's
  `registration_block(interpreter=…)` pass new keywords to existing functions, so they go red on `TypeError`, not on
  an assertion. Proposed-edit: append to the red paragraph "a new keyword of an existing function is passed after an
  `assert` naming it in `inspect.signature(...).parameters`".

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
| AC-3.4 | T4 `test_kiro_hook_commands.py` (T6) | COVERED |
| AC-3.5 | T3 `without_the_library` (T5) | COVERED |
| AC-4.1 | T7 (T8) | COVERED |
| AC-4.2 | T7 (T9) | COVERED |
| AC-4.3 | T7 (T8, T9; docstrings in T2, T6 before T7) | GAP (B1) |
| AC-5.1 | T3 `python3_only_path` (T5) | COVERED |
| AC-5.2 | T3 `python_only_path`, `steps_aside_on_a_both_path` (T5) | COVERED |
| AC-5.3 | T3 (local suite); T11 does not check the CI `verify` leg for skips | GAP (B2) |
| UB-1 | T3 `per_host_block` (T5) | COVERED |
| UB-2 | T3 `per_host_drift` + the three existing `--check` tests (T5) | COVERED |
| UB-3 | T1 `is_store_alias`; T3 `host_without_an_interpreter` (T2, T5) | COVERED |
| UB-4 | T1 `python_interpreter_is_unchanged` (T2) | COVERED |
| UB-5 | T3 fail-open test + per-host spawn (T5) | COVERED |

COVERED 23, GAP 2.

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
