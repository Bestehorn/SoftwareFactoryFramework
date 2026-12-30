# Test architect — tasks review, iteration 01

Checked: every criterion is in a TEST task's `Validates:`. Each TEST task comes before its IMPL tasks, and the files
within each wave are disjoint. The test names match design § Testing Strategy and § Acceptance Criteria Mapping. Each
wave's run command lists every test file its TEST tasks write. Every new row can go red on an assertion: the check and
issue modules load in the row body behind `assert hasattr`, and the installer modules load through `fx.load_installer`.
The rollback verb and `--rollback` are absent before 3.4/4.3, so argparse exits 2 and the exit assertion fails.

### C1 — wave run commands leave out suites that pin text their IMPL tasks rewrite
Severity: C
Location: tasks.md § Wave 1, § Wave 2, § Wave 4, § Wave 5 (run commands), 5.2
Defect: Task 4.4 rewrites the update steps' `held` row and the Writers sentence of `docs/framework-update-check.md`.
Two suites pin that text: `test/test_framework_update_command_texts.py` `DOC_SITES` (`test_docs_name_the_verbs`, which
needs the held row's last cell to name `skip`) and `test/test_framework_update_issue_texts.py` (`test_docs_name_the_script`,
the Writers sentence in the doc and in `DocstringSource(path=CHECK_SOURCE)`). Neither suite is in wave 4's command, so
the first run to see a break is wave 5, and no wave-5 task owns those files. Waves 1 and 2 have the same gap: 1.3 and 2.5
rewrite the check's module docstring, which `CONTRACT_TEXTS` and that `DocstringSource` read. Wave 5 has it too: 5.4
edits both `framework-update` texts, which `test/test_wrapper_verb_instructions.py` reads (`KNOWN_LIMITS_CLAUDE`,
`KNOWN_LIMITS_KIRO`). 5.5's cap is checked by `test/test_instruction_corpus_budget.py` (`FOR_LLM_CAP_BYTES`).
Proposed-edit: add `test/test_framework_update_check_texts.py test/test_framework_update_issue_texts.py` to the wave 1
and wave 2 commands. Add `test/test_framework_update_command_texts.py test/test_framework_update_issue_texts.py` to
wave 4's command, and append to 4.2: "`test_docs_name_the_verbs` and `test_docs_name_the_script` unchanged". Add
`test/test_wrapper_verb_instructions.py test/test_instruction_corpus_budget.py` to wave 5's command and to 5.2's
`Files:`.

### C2 — 4.1's "third release" does not say that `FIXTURE_RELEASES` stays as it is
Severity: C
Location: tasks.md § Wave 4, 4.1 `Files:`
Defect: `framework_installer_fixtures.py` is imported by 13 modules, `test/e2e_installer/e2e_installer.py` among them.
`make_framework(releases=...)` takes its releases explicitly. If the third release is added to `FIXTURE_RELEASES` or
`INSTALLED`, the newest fixture tag changes for every importer, and wave 4 runs only three of them.
Proposed-edit: replace "(the third release)" with "(a third `Release` constant beside `FIXTURE_RELEASES`;
`FIXTURE_RELEASES` and `INSTALLED` unchanged)".

### C3 — rows that pass a keyword the change adds go red on `TypeError`
Severity: C
Location: tasks.md preamble; 1.1 (`decide(holds=)`), 2.1 (`Lock(holds=)`)
Defect: `decide` and `Lock` exist today, so the `hasattr` and `names=` guards pass. Before 1.3 or 2.4, the calls raise
`TypeError` (an unexpected keyword), not an assertion. The wave capture still passes `red_for_right_reason.py`, through
the other rows' assertions and Hypothesis's `Falsifying example`.
Proposed-edit: append to the preamble: "A row that passes a keyword this change adds first asserts that the keyword
exists (`inspect.signature(decide).parameters`, `dataclasses.fields(Lock)`)."

### C4 — two rows are green before their IMPL and can pass on a refusal or a crash
Severity: C
Location: tasks.md § Wave 4, 4.1 `test_rollback_moves_no_tag`; § Wave 5, 5.1 `test_verify_history_without_parent_or_lock`
Defect: The UB-3 row compares tag lists only. It passes when `rollback` exits 2 (before 4.3) or 22 (a refused call),
so on a fixture that is refused it never reaches steps 7 to 10. The AC-4.2 row checks only that no history line
appears. A `previous_release` that raises on a root commit names nothing and still passes it.
Proposed-edit: in 4.1, write "`test_rollback_moves_no_tag` (`rollback` and `apply --rollback`, each asserted to exit 0
before the tag lists are compared)". In 5.1, write "`test_verify_history_without_parent_or_lock` (each case exits 0
with no line on an untouched install)".

### C5 — AC-3.3's "lower-case" has no refusal case
Severity: C
Location: tasks.md § Wave 4, 4.1 `test_rollback_refusals_leave_the_tree`
Defect: AC-3.3 refuses a `--merge` value that is not lower-case hexadecimal, but Correctness Properties AC-3.3 lists
only "not hexadecimal". An implementation that accepts `[0-9a-fA-F]` passes every case listed.
Proposed-edit: append to 4.1: "the refusals include an upper-case hexadecimal `--merge` value".

## The pins and the Final task

- 1.2 is sound. Each pin is the existing test of one caller that 1.4 rewires: `read_blobs` → `test_names_only_on_stdin`
  and `test_every_call_is_isolated`; `on_main` → `test_non_ancestor_tag_refused`; `release_commit` → the `install`
  rows. All of them are in wave 1's command, and each fails if the refactor changes that caller's argv or its answer.
- 5.2's named pins are sound, but the set is incomplete (C1).
- F.1 matches the template's Final shape. Its oracle can fail: a check or `file` that ignores the hold exits 10, or calls
  the stub wrapper, which writes its argv file. `ci.yml` `verify` runs `run_checks.py --group tests` over the
  `testpaths` (`src/payload/test` included), and `installer-e2e` runs `test/e2e_installer`, so every suite UB-7 names
  runs in CI.

## Coverage

| Criterion | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | 1.1, 2.2, 4.2, F.1 | COVERED |
| AC-1.2 | 2.2, 4.2, F.1 | COVERED |
| AC-1.3 | 2.2 | COVERED |
| AC-2.1 | 2.3, 4.2, F.1 | COVERED |
| AC-3.1 | 4.1 | COVERED |
| AC-3.2 | 3.2 | COVERED |
| AC-3.3 | 4.1 | COVERED (C5) |
| AC-3.4 | 3.2 | COVERED |
| AC-4.1 | 3.1, 5.1 | COVERED |
| AC-4.2 | 5.1 | COVERED (C4) |
| AC-4.3 | 5.1 | COVERED |
| AC-5.1 | 1.1 | COVERED |
| AC-5.2 | 2.1, 3.2 | COVERED |
| UB-1 | 2.3, F.1 | COVERED |
| UB-2 | 2.3 | COVERED |
| UB-3 | 4.1 | COVERED (C4) |
| UB-4 | 1.1, 2.2, 2.3, 3.2 | COVERED |
| UB-5 | 2.1 | COVERED |
| UB-6 | 5.1 | COVERED |
| UB-7 | 1.2, 5.2, F.1 | COVERED (C1) |

Verdict: TEST-READY — CLEAN (0 A, 0 B, 5 C); 20 COVERED, 0 GAP
