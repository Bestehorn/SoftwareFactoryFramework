# Test architect — tasks review, iteration 01 (issue #90)

## Findings

### TT1-1 — No task writes `test_the_record_source_command_reads_the_named_clone`
Severity: B
Location: tasks.md § T2, the AC-7.2, AC-7.3 bullet
Defect: The preamble has a TEST task write "by test name, the rows of design § Acceptance Criteria Mapping that it
names". T2 names `test_record_source_stores_the_url_without_user_information` and
`test_a_failed_get_url_records_nothing` only. No task names the mapping row's third test, the one child-process run of
`record-source --framework <clone>` from a project that has its own `origin`.
Material-because: AC-7.2 ("run `git -C <framework> remote get-url origin`"): without that row, a `main` that passes
`framework=Path.cwd()` passes every task's tests and records the project's own `origin`. That is the design's TA3-1
defect, back at implementation (wrong-behaviour).
Proposed-edit: in T2 replace "`test_record_source_stores_the_url_without_user_information` and
`test_a_failed_get_url_records_nothing` (AC-7.2, AC-7.3)" with
"`test_record_source_stores_the_url_without_user_information`, `test_a_failed_get_url_records_nothing` and
`test_the_record_source_command_reads_the_named_clone` (AC-7.2, AC-7.3)". In the wave-1 red run that row fails on its
child's exit code: Python exits 2 for the missing script, and the row expects 0.

### TT1-2 — D9's docstring is written in wave 1 and first tested in wave 3
Severity: C
Location: tasks.md § T3; § T7; § T10
Defect: T3 writes "D9's contract as the module docstring". Its only oracle is T7's `test_the_call_contract_is_stated`
"over `docs/framework-update-check.md` and the script's docstring", two waves later. So the docstring half is never
seen red. If the row is parametrized per source, the wave-3 line "every row of
`test/test_framework_update_check_texts.py` fails on today's texts" is false for it.
Proposed-edit: T3: replace "D9's contract as the module docstring" with "a module docstring naming the script's two
forms". T10: add "`framework_update_check.py`: D9's contract in its module docstring", and add
`src/payload/scripts/framework_update_check.py` to its Files. No other wave-3 task owns that file.

### TT1-3 — A child-process row that expects exit 2 passes against a missing script
Severity: C
Location: tasks.md § the conventions, "Red for the right reason", second bullet
Defect: Python exits 2 when the script file does not exist (design D9, exit row 2). So, run as a child, the AC-7.2
case "`record-source` without `--framework` exits 2" holds in the wave-1 red run unless a path assertion comes first.
Proposed-edit: replace "A child-process row is red on its exit code or its output." with "A child-process row asserts
the script's path is a file before it starts the child; it is red on that assertion, its exit code or its output."

### TT1-4 — The final checks record no verdict for the end-to-end check
Severity: C
Location: tasks.md § Final checks
Defect: T5 names the module and the `verify` job's `tests` leg. No final item captures that job's verdict on the pushed
SHA, which is the end-to-end evidence (`always-test-e2e.md`).
Proposed-edit: add "- [ ] The `.github/workflows/ci.yml` run on the pushed SHA: the `verify` job's `tests` leg is
green, with `test_framework_update_check_e2e.py` among its passed tests, captured under `evidence/`."

## Checked, no finding

- **Order.** T1 and T2 precede T3; T4 and T5 precede T6; T7 precedes T8, T9 and T10. T4, T5 and T7 depend on T3,
  which is in an earlier wave.
- **Disjoint files.** Wave 1: T1 owns `test_framework_settings.py`, T2 the new check test, and T3 the two scripts.
  Wave 2: T4 owns `test_framework_update_line.py` and wave 1's check test, T5 the E2E module, and T6 `hooklib.py` and
  `gate_reinject.py`. Wave 3: T7 owns the texts module, T8 the six client texts, T9 the three prompts and T10 the two
  docs.
- **Wave 1 is red on assertions.**
  - `test_the_schema_holds_exactly_…` fails `names == list(TODAYS_DEFAULTS)`, and `test_every_default_is_todays` fails
    its first `tagged` comparison. `test_a_later_layer_wins_for_every_key[update.*]` fails
    `assert key in [… SCHEMA]`. `test_schema_json_prints_one_object_per_key` and
    `test_list_json_maps_every_key_to_value_and_origin` fail on their key lists.
  - The other rows over `TODAYS_DEFAULTS` meet `_known`'s `SettingsError` ("unknown key").
  - Hypothesis is a dev dependency (`pyproject.toml`), so T2's two property rows import.
  - These pass: `test_the_built_in_defaults_equal_the_schema`, which reads only `KEY_PREFIX + name` for the delivery
    defaults; `test_framework_settings_readers.py`, which scans a fixed `READERS` list and the accessor's imports; and
    every other test, since none names `_write_atomically`.
- **Wave 2 is red on assertions.** `gate_reinject.update_report` and the `UPDATE_*` names do not exist yet. What T4's
  fixtures and T5's dispatcher runs need does exist: `hooklib.release_tag_key`, `marker_tag`, `local_marker`,
  `_git_common_dir_noexec` and `read_text`, `gate_reinject.NO_RELEASE_TAG`, `kiro_hooks.py` and
  `test_reinject.copy_hooks`. Scenarios 2, 4, 5 and 6 need only wave 1 and today's silent start, and pass, as the
  tasks state.
- **Wave 3.** The `test` capture collects no forge test (`test/forge/conftest.py`: "default collection … collects no
  forge test"). Its new rows find no section text today.
- **Commands.** Every capture is `python scripts/run_tests.py <paths>`. The widest are `src/hooks/tests` and `test`;
  no capture runs all three `testpaths`.
- **E2E.** T5 names the module and `.github/workflows/ci.yml` `verify`, `tests` leg. `run_checks.py --group tests`
  runs `run_tests.py` over the `testpaths`, `src/payload/test` among them.

## Coverage

| Criterion | TEST tasks | State |
|---|---|---|
| AC-1.1, AC-1.2 | T1 | COVERED |
| AC-1.3 to AC-1.5 | T2; T5 | COVERED |
| AC-2.1, AC-2.3, AC-2.5 | T2 | COVERED |
| AC-2.2, AC-2.4 | T2; T5 | COVERED |
| AC-3.1, AC-3.3 to AC-3.5 | T2; T5 | COVERED |
| AC-3.2 | T2 | COVERED |
| AC-4.1 | T2; T4 | COVERED |
| AC-4.2 to AC-4.5 | T2; T5 | COVERED |
| AC-5.1 to AC-5.3 | T4; T5 | COVERED |
| AC-5.4 | T4 | COVERED |
| AC-6.1, AC-6.2 | T7 | COVERED |
| AC-7.1, AC-7.4, AC-7.5 | T7 | COVERED |
| AC-7.2 | T2; T7 | GAP (TT1-1) |
| AC-7.3 | T2; T7 | COVERED |
| AC-8.1 | T5 | COVERED |
| UB-1 | T4; T7 | COVERED |
| UB-2 | T7 (the unchanged `test_release_install_instructions.py` in the wave-3 capture) | COVERED |
| UB-3 | T1; T4 (the unchanged `test_delivery_gates.py` in the wave-1 capture) | COVERED |

NOT-CLEAN (0 A, 1 B, 3 C); 34 COVERED, 1 GAP.

Verdict: NOT-READY
