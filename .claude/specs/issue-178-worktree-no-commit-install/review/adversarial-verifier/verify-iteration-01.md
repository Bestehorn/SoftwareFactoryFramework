# Adversarial verification, iteration 01 (issue #178, head d4d6f49, PR #225)

Captures are under `evidence/verify/`. Wave 1 is `install_mode.py worktree-install` (paired tests:
`src/payload/test/test_install_mode_worktree.py` and, with `--workers 1 -o addopts=`, `test/e2e_installer/e2e_worktree_install.py`).
Wave 2 is the flow texts (paired tests: `test/test_worktree_install_texts.py` and `test/test_companion_texts.py`).
Baselines before any mutation: unit 29 passed, e2e 5 passed, texts 50 passed (`baseline-wave-*.txt`).

## 1. Whole suite

| Claim | Command | Result | Capture |
|---|---|---|---|
| The suite is green on the pushed SHA | `wait-run 53083428205`, then `get-run`, `get-jobs` and `ci runs --sha` | FAILED-TO-REFUTE. The run is `ci` #359 and its head_sha d4d6f49 equals the worktree HEAD. It ended success; all 10 jobs succeeded; `verify (tests)` reports 11333 passed with no skipped count. No client-contract run exists for the SHA. | full-suite.txt |
| AC-5.2: installer-e2e runs the new check on both operating systems | `get-logs 53083428205`, then searched | FAILED-TO-REFUTE. `e2e_worktree_install.py .....` appears in both legs: windows-latest 53 passed and ubuntu-latest 53 passed. | full-suite.txt |

## 2. Mutants (one at a time; each restored and confirmed by SHA-256)

| Id | Mutation | Criterion | Result | Killed by |
|---|---|---|---|---|
| 01-01 | `.claude/rules` dropped from `carried_roots` | AC-2.3 | killed | U1, U2, U4, U5, U6, U8 (12 failed) |
| 01-02 | TEMP variables not re-pointed | AC-2.5 | killed | U4; e2e E4 |
| 01-03 | `_undo` skipped | AC-4.1 | killed | U6 ×2 |
| 01-04 | R7 (tracked destination) disabled | AC-6.2 | SURVIVED, equivalent | see below |
| 01-05 | R8 check-ignore bypassed | AC-2.2 | killed | U5 r8 re-include |
| 01-06 | R2 accepts every mode | UB-1 | killed | U5 r2 ×2 |
| 01-07 | R5 resolved-path check disabled | AC-6.3 | killed | U5 r5 credentials link |
| 01-08 | `.claude/worktrees` created | AC-6.1 | killed | U8 ×2; e2e E3 |
| 01-09 | hard links instead of copies | D2, AC-6.1 | killed | U4, U6, U8; e2e E4 |
| 01-10 | a line appended to the exclude file | UB-3 | killed | U7 ×2; e2e E3, E7 |
| 01-11 | `.claude/hooks` root dropped | AC-2.1, AC-2.4 | killed | 9 unit rows; e2e E5, E6 |
| 01-12 | failure lines name no path | AC-4.1 | killed | U6 ×2 |
| 01-13 | refuses when a companion is bound | AC-1.2 | killed | U3, U7 ×2 |
| 01-14 | R6 hidden-entry check disabled | AC-2.2 | killed | U5 r6 |
| 01-15 | R4 dispatcher check disabled | AC-4.1 | killed | U5 r4 |
| 01-16 | R8 parent-resolve check disabled | AC-6.2 | killed | U5 r8 claude link |
| 01-17 | R9 not-an-object accepted | AC-2.5 | killed | U5 r9 not-an-object |
| 01-18 | R8 "already exists" disabled | AC-6.2 | killed | U5 r8 already present |
| 01-32 | R7 and R8 "already exists" both disabled | AC-6.2 | r7 row still refused | only U5 r8-already-present fails |
| 01-19…01-31 | 13 text mutants: placement, escalation, teardown clauses, Rule 8 and Part 13, the add span, no-step branch, companion clause, "as Step 3 cuts it", HAND_OFF, `get` trigger, MERGE_CLEANUP, "before any other command" | AC-1.1, AC-1.2, AC-4.2, AC-7.1, AC-7.2, UB-1, UB-4 | all 13 killed | T1 to T5 and `test_rule_8_keeps_its_text` |

Survivor 01-04 is an equivalent mutant for AC-6.2. AC-6.2 requires that the step write no tracked path. With R7 off, the
U5 r7 row is still refused, by R8 "already exists". Under 01-32, with both R7 and R8 "already exists" off, the row is
still refused, by R8's `_unignored`, because `git check-ignore` never reports a tracked path as ignored. A tracked
destination is therefore refused by two independent guards, and removing R7 leaves the AC-6.2 behaviour in place.
Only R7's own reason text ("the worktree ... tracks it") is left unpinned; that text is design wording, not an
acceptance criterion.

Re-confirmed green after all restores (`post-restore-*.txt`): unit 29 passed, e2e 5 passed, texts 50 passed, each
exit 0. `mutate.py check` shows all 5 mutated files at their pushed SHA-256.

## 3. Vacuity scan

| Claim | Command | Result | Capture |
|---|---|---|---|
| No dodged or empty tests in the change | Grep of the four new or changed test files and `test/e2e_installer/pytest.ini` for skip, xfail, skipif, importorskip, deselect, collect_ignore and mark filters, plus a read of every row | FAILED-TO-REFUTE. No dodge is present: the hits are the names `GIT_SKIPPED` and "skipped" and quoted "skipped: #N" prose. Every row asserts, and E4 asserts both its Windows branch and its other branch. | this report |

## 4. Red for the right reason

| Claim | Command | Result | Capture |
|---|---|---|---|
| The wave-1 red failed on assertions | read `evidence/red/wave-1.txt` | FAILED-TO-REFUTE. 29 unit and 5 e2e failures, all AssertionError: exit 2 (argparse "invalid choice: 'worktree-install'") against an expected 0 or 1, or `require` missing `local_settings_bytes`. No import or collection error. | red/wave-1.txt |
| The wave-2 red failed on assertions | read `evidence/red/wave-2.txt` | FAILED-TO-REFUTE. 21 AssertionErrors on missing phrases or positions, plus the `RULE_8_TEXT` pin difference. | red/wave-2.txt |

## 5. Coverage of the change

| Claim | Command | Result | Capture |
|---|---|---|---|
| Every new or changed line of `install_mode.py` is exercised | the CI `verify (tests)` coverage row (whole suite, 11333 tests) and the local unit baseline with `--cov` | REFUTED (AC-4.1) | full-suite.txt, baseline-wave-1-unit.txt |

No test in the whole suite runs these new lines: `_worktree_clone`'s except branch (R1 "not in git"; U5's only R1
example is the linked-worktree case), `_settings_source`'s return after `_source` fails, `_carried_sources`'s early
return, `_destination_problems`'s return when `_tracked` fails, `_placed`'s read-back `OSError` branch (U6 covers only
the other-bytes read-back), and `_undo`'s two "could not be deleted" branches plus its skip of a directory that is
already gone. The changed error lines that name the verb are also never run in `_working_trees`, `_unignored`,
`ignore_problems` (early return), `CheckoutWalk._names`, `_tracked` and `_read_bytes`. All of these lines implement
P-4.1 and AC-4.1: each refusal names its path, a write or read-back failure names the path and its error, and every
path `_undo` could not delete is listed. Because no test executes them, a defect there fails no test.

## Tree restoration

Every mutation was made from saved bytes and restored from them, with the SHA-256 confirmed after each one; no
`git checkout` was used. After verification `git -C <worktree> diff --stat` is empty. The only new paths are this
file and `evidence/verify/`. The worktree `tmp/` is empty. The `.coverage` file from the baseline coverage run and
the main checkout's `tmp/verify-178/` are deleted. Nothing was committed.

REFUTED AC-4.1
