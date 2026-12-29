# Verifier report: issue #181, PR 200, head 8b6f3b0

## 1. Whole-suite verdict and affected tests

- `github_wrapper.py get-run 52439405270`: `head_sha` 8b6f3b065f2b39a594bb6e961154e3c550c13367 (= worktree HEAD = remote
  branch), `conclusion` success. `ci grep`: `verify (tests)` 8103 passed, 1273 passed, CHECK SUMMARY 2 passed 0 failed
  0 skipped.
- `run_tests.py .../test_dispatcher.py .../test_hook_interpreter.py`: 32 passed, exit 0.

## 2. Mutants

Each mutant is a copy of `src/hooks` with one anchored edit of `hooks.py`. The anchor matched exactly once. Each run is
`python scripts/run_tests.py tmp/verify-181/m/<id>/hooks/tests/test_dispatcher.py` (26 rows). Red rows: R records_the_full_form,
J judges_the_full_local_registration, B reports_a_registration_in_both_files, S selftest_lines_follow_the_file,
E the E2E row, W local_registration_writes_removes, P registration_check_reports_per_host_drift,
L without_the_library, C registration_check_runs_from_the_command_line, T python3_only_path_starts, H selftest_judges_the_per_host_record.

| Id | Criterion | Mutation | Failed of 26 | Red rows |
|---|---|---|---|---|
| m00 | control | none | 0 | - |
| m01 | AC-1.1 | `_registration_command` passes `full=False` | 1 | E |
| m02 | AC-1.1 | no marker for `python` in the no-commit block | 5 | R J B S E |
| m03 | AC-1.1 | `_recorded_block(full)` records the shared/per-host block | 3 | R B E |
| m04 | AC-1.2 | `--no-commit` also writes `settings.no-commit.json` | 1 | E |
| m05 | AC-1.2 | `--no-commit` rewrites tracked `README.md` | 1 | E |
| m06 | AC-2.1 | local check expects the block without `no_commit` | 3 | J S E |
| m06b | AC-2.1 | absent settings.json counts as registering | 3 | J S E |
| m07 | AC-2.2 | `_registration_line` ignores which file registers | 2 | S E |
| m08 | AC-3.1 | a no-commit hook steps aside | 1 | E |
| m09 | AC-3.1 | the `--no-commit` argv strip in `main` deleted | 0 (equivalent, see 6) | - |
| m10 | AC-3.1 | `_add_entries` appends every entry twice | 8 | W P R B S T H E |
| m11 | AC-3.1 | local check views only no-commit hooks | 1 | J |
| m12 | AC-3.1 | the pasted-copy "by hand" line dropped | 1 | J |
| m13 | AC-3.2 | `doubled` does not raise the exit | 1 | B |
| m14 | AC-3.2 | `_doubled_half` selects per-host hooks | 3 | P B S |
| m15 | AC-3.2 | self-test registration line ignores `doubled` | 1 | S |
| m16 | AC-4.1 | nothing registers exits 0 | 4 | J S C E |
| m17 | AC-4.1 | remedy names plain `registration --local` | 3 | J S E |
| m17b | AC-4.1 | nothing-registers report omits the path | 3 | J S E |
| m17c | AC-4.1 | local check reads `<project>/.claude/settings.local.json` | 1 | J |
| m26 | AC-4.1 | no-interpreter report omits the path | 1 | J |
| m18 | AC-4.2 | `python` host skips the local judgement | 2 | S E |
| m20 | UB-1 | unreadable settings.json routed local | 2 | J S |
| m20b | UB-1 | non-object settings.json routed local | 2 | J S |
| m21 | UB-1 | older dispatcher path is no framework entry | 2 | J S |
| m21b | DL-009 | any `hooks.py` text is a framework entry | 2 | J S |
| m22 | UB-1 | committed verdict drops the per-host half | 2 | P L |
| m23 | UB-2 | every launcher hook removed | 3 | W R J |
| m24 | UB-2 | any hook ending `--no-commit` removed | 2 | W R |
| m25 | UB-2 | removal ignores no-commit hooks | 3 | R B E |
| m27 | AC-3.2 | `_hook_interpreter_name` except removed | 0; other suites 169/169 green | - |
| m28 | UB-1 | `_doubled_half` `LocalSettingsError` except removed | 0; other suites 169/169 green | - |
| m29 | UB-1 | `_hook_launches` non-object guard removed | 0; other suites 169/169 green | - |
| W1 | wave 1 | `hooks.py` of b2c071c (= origin/main) | 5 | R J B S E |
| W2 | wave 2 | docs of a73e79f~1, 3 guard files | 0 of 41 (see 6) | - |

The "other suites" are `test_delivery_gates.py test_round3.py test_tdd_gate.py test_hook_interpreter.py`. The control
passed 169/169 on them. Each new row and the changed row H turns red under at least one mutant.

## 3. Vacuity scan

The added test lines hold no skip, xfail, `pytest.mark`, deselect or commented-out test. The one hit is the comment
"never a skip". No test was deleted: the removed lines are helper signatures and docstrings, restated in the diff.

## 4. Red for the right reason

`evidence/red-wave-1.txt`: 26 collected, 5 failed, 21 passed. Each failure is an `AssertionError`: four `hasattr`
guards, and in E the AC-4.1 report assertion. No collection error. Regenerated as W1: the same 5 rows fail on the same
assertions, and 21 pass, the changed row H among them.

## 5. Coverage of the change

In CI's `verify (tests)` coverage line, `src/hooks/hooks.py` misses 506, 788, 891-892, 904-905, 932, 1008-1011 and
1076-1100. The in-process local run misses the same lines in changed ranges.

- 1008-1011 and 1076-1077 run in the subprocess rows: m01 and m08 are killed by E.
- 788 and 932 cannot be reached from the command line. `_local_command` resolves first and raises without the
  library, and `registration_verdict` returns at its own library check. They serve no criterion.
- Three reachable branches run in no test:
  - R1, AC-3.2: lines 891-892, both files registered while no hook interpreter resolves. m27 survives.
  - R2, UB-1: lines 904-905, a committed install whose local file `_read_local_settings` refuses (D3 "Committed,
    per-host drift ... unreadable", D4 "today"), through `--check` and `selftest`. m28 survives.
  - R3, UB-1: lines 505-506, a settings.json whose event array holds a non-object entry. The branch is reached by
    `_shared_file_registers` (design Error handling: "raises nothing") and `registration_check`. m29 survives.

## 6. Design D1 to D5

- D1 is met, and m08 is killed. The strip is redundant code: after it, `main` reads only `argv[1]`, which the strip
  does not change. m09 is therefore an equivalent mutant, and no criterion depends on the strip.
- D2 is met (m01, m03, m10, m23 to m25).
- D3 is met, including every table row. Every local report starts with the path, because each `LocalSettingsError`
  message begins `{path}:`. The no-library row follows DL-010.
- D4 is met (m07, m15, m18).
- D5: the text matches word for word. W2 shows that no test pins the new sentences, and the docs alone carry no
  criterion.
- E2E step 4 ran its Windows branch locally (test lines 1902-1908 covered) and its POSIX branch in CI (1902-1908
  missed there).

## 7. Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite | `get-run`, `ci grep` 52439405270 | FAILED-TO-REFUTE | 1 |
| AC-1.1 | m01 m02 m03 | FAILED-TO-REFUTE | 2 |
| AC-1.2 | m04 m05 | FAILED-TO-REFUTE | 2 |
| AC-2.1 | m06 m06b | FAILED-TO-REFUTE | 2 |
| AC-2.2 | m07 | FAILED-TO-REFUTE | 2 |
| AC-3.1 | m08 m10 m11 m12 | FAILED-TO-REFUTE | 2 |
| AC-3.2 | m13 m14 m15; m27 | REFUTED (R1) | 2, 5 |
| AC-4.1 | m16 m17 m17b m17c m26 m21b | FAILED-TO-REFUTE | 2 |
| AC-4.2 | m18 | FAILED-TO-REFUTE | 2 |
| UB-1 | m20 m20b m21 m22; m28 m29 | REFUTED (R2, R3) | 2, 5 |
| UB-2 | m23 m24 m25 | FAILED-TO-REFUTE | 2 |
| Vacuity, red audit | scan, W1 | FAILED-TO-REFUTE | 3, 4 |

The tree is restored. Every mutant ran on a copy under `tmp/verify-181/`, which is deleted. The in-place W2 revert
was restored with `git checkout HEAD --`. Before this file was written, `git -C <worktree> status --porcelain`
listed only `evidence/ci-verdict.txt`, with HEAD at 8b6f3b0.

REFUTED AC-3.2 UB-1
