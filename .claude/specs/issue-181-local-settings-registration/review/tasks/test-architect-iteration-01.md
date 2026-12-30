# Test-architect lane — tasks iteration 01 (issue #181)

Selections, from `python scripts/run_tests.py src/hooks/tests/test_dispatcher.py -k "<expr>" --collect-only -q` on
pytest 9.2.0 in the worktree:

- New-rows expression: it collects 1/21 today, `test_the_selftest_judges_the_per_host_record`. I evaluated it with
  `_pytest.mark.expression.Expression` against the six planned names, and it matches all six (TA3).
- Unchanged-rows expression: it collects 6/21. Those are exactly the six rows that design § Testing Strategy lists,
  and the expression matches none of the five new names.

I traced the red-run rule against `hooks.py` and the test module:

- Every new attribute and keyword T1 reads has its guard listed.
- The new `--no-commit` lookalike in `_local_settings_before` holds no launcher. `_is_per_host_hook` keeps it today and
  `_is_marked_hook` keeps it after T2, so `test_local_registration_writes_removes_and_preserves` stays green in both
  runs.
- The changed row passes today with the paste: `registration_check` returns 0, and `_hooks_start_line` keeps today's
  marks.
- Each new row is red today on an assertion or on a subprocess's output.

The other structure checks hold:

- Test-first order: T2 depends on T1's red capture.
- Wave 1's files are disjoint: T1 owns `test_dispatcher.py` and T2 owns `hooks.py`.
- The E2E row is named with `verify (tests)`. `ci.yml` job `verify`, matrix `tests`, runs `run_tests.py`, and
  `testpaths` holds `src/hooks/tests`.

### TA1 — T1's case lists restate § Correctness Properties only in part
Severity: C
Location: tasks.md § Wave 1, T1 (`test_the_check_judges_the_full_local_registration`,
`test_the_check_reports_a_registration_in_both_files`, `test_the_selftest_lines_follow_the_file_that_registers`)
Defect: The `..._records_the_full_form` bullet carries its whole Correctness Properties oracle. The other three bullets
each omit part of theirs:
- AC-2.1: the full form beside `_local_settings_before` without its pasted copy.
- AC-4.1: the three Local-drift routes, and the local file plus the `--no-commit` command in every failing Local
  report, the no-interpreter report included.
- UB-1: the exit codes and report content for the `{not json`, `[]` and older-path cases.
- AC-3.2: "for both answers".
- AC-4.2: "for `python` and for `python3`".
Material-because: clarification only. The header's "asserting what § Correctness Properties assigns each" already binds
these assertions, so every criterion is still tested.
Proposed-edit: Replace "the new and changed rows of design § Testing Strategy —" with "the new and changed rows of
design § Testing Strategy, each asserting every bullet § Correctness Properties assigns it, for both answers where that
section says so; the lists below name each row's fixtures and cases, not its whole oracle —".

### TA2 — Three commands are wrapped inside their code spans
Severity: C
Location: tasks.md § Wave 1, T1 "Proves"; § Wave 2 "Capture"
Defect: Line breaks fall inside the two T1 proving commands and the Wave 2 capture. Rendered Markdown joins each break
with a space, so the rendered commands are correct. A copy from the raw file is not:
- The first `-k` expression breaks inside its quotes, and it does not parse: pytest 9.2.0 `Expression.compile` on the
  wrapped text raises `SyntaxError: unexpected character "\n"`.
- The second command breaks between `run_tests.py` and its path. Bash then runs a bare `run_tests.py`, which is the
  full local suite.
- The Wave 2 capture runs only the first of its three files.
Material-because: clarification only. The rendered commands select what they claim.
Proposed-edit: Move the three commands into fenced `bash` blocks, one command per line, under T1 and under the Wave 2
heading. The prose keeps "Proves (red, then green after T2):", "the unchanged rows, green in both runs:" and
"Capture, green:" as their labels.

### TA3 — The new-rows selection also collects the changed row
Severity: D
Location: tasks.md § Wave 1, T1 "Proves"
Defect: `judges_the` matches `test_the_selftest_judges_the_per_host_record` as well as
`test_the_check_judges_the_full_local_registration`. The "red" selection therefore holds six rows, and one of them is
green in both runs.
Material-because: wording. The wave's red-run rule already expects the changed row to pass.
Proposed-edit: After the first proving command, add "(the five new rows and the changed row, which passes in both
runs)".

## Coverage

| Criterion | Test task(s) and rows | Fails today because | Status |
|---|---|---|---|
| AC-1.1 | T1 `..._records_the_full_form` (`_as_no_commit` literal oracle, `written == expected`, `_WriteSpy`); T1 E2E step 3; T4 | `NO_COMMIT_MARKER` is absent; `--no-commit` writes the per-host record | COVERED |
| AC-1.2 | T1 E2E step 3 (`git status --untracked-files=no`, `_file_list`); T4 | guard: fails on any other write or tracked change | COVERED |
| AC-2.1 | T1 `..._judges_the_full_local_registration` (absent, `project_guard.py`, `format_hooks.py`); E2E step 3; T4 | an absent `settings.json` exits 2 | COVERED |
| AC-2.2 | T1 `..._follow_the_file_that_registers`; E2E step 3; T4 | `_registration_line` WARNs | COVERED |
| AC-3.1 | T1 E2E step 3 (one launcher hook per event, one blocking spawn on both PATHs); the pasted-copy Local-drift case; T4 | no `--no-commit` hook to count | COVERED |
| AC-3.2 | T1 `..._in_both_files`; the Both case of `..._follow_the_file_that_registers` | `python` exits 0; no report names both files | COVERED |
| AC-4.1 | T1 `..._judges_the_full_local_registration` (Local rows, the patched path, no interpreter, no library); E2E steps 2 and 4; T4 | no report names `--no-commit` | COVERED |
| AC-4.2 | T1 `..._follow_the_file_that_registers` (both answers); E2E step 2; T4 | a `python` host PASSes | COVERED |
| UB-1 | the six unchanged rows; the changed `..._judges_the_per_host_record`; `{not json`, `[]`, both older-path spellings | guard: fails for a predicate that is too narrow or too wide | COVERED |
| UB-2 | the unchanged `..._writes_removes_and_preserves`; the preserving half of `..._records_the_full_form` | guard: the lookalike hook that holds no launcher | COVERED |

Every criterion is in T1's `Validates:`, and the end-to-end criteria are also in T4's. Example tests remain the right
kind. COVERED 10, GAP 0. TEST-READY.

CLEAN
