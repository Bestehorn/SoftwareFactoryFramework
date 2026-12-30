# Verifier report: issue 177, the no-commit install question

Verdict: REFUTED

Subject: branch `issue-177-no-commit-install-question`, HEAD `c9aea2d2fd1bc863e2c180690a1ca6c448143695`, PR 203; the
change is `git diff refs/remotes/origin/main...HEAD`. The verifier regenerated every capture it grades:
`evidence/verify/mutant-wave-1.txt`, `evidence/verify/mutant-wave-2.txt`.

## 1. Whole-suite verdict

CI run 52495200431 (read through `scripts/github_wrapper.py wait-run` and `get-jobs`): exit 0, completed, conclusion
success, head_sha `c9aea2d2fd1bc863e2c180690a1ca6c448143695`, which is the worktree HEAD. All 9 jobs completed success:

| Job | Count from the job log |
|---|---|
| forge-gitlab | 50 passed |
| forge | 53 passed |
| verify (lint) | CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| verify (types) | CHECK SUMMARY 1 passed, 0 failed, 0 skipped |
| verify (tests) | 8577 passed; CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| verify (security) | CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| installer-e2e (ubuntu) | 14 passed, `e2e_install_mode.py ......` |
| installer-e2e (windows) | 14 passed, `e2e_install_mode.py ......` |
| report | CHECK SUMMARY 7 passed, 0 failed, 0 skipped |

## 2. Findings

**V1: REFUTES AC-1.1.** File `test/test_install_mode_texts.py`, symbols `test_rule_6_writes_nothing_until_it_is_answered`
(`ASK_NOTHING`, `WRITE_NOTHING_SENTENCE`) and `test_rule_7_stages_outside_the_target` (`STAGING_SENTENCE`). Three
mutants of `prompts/setup-claude.txt` reverse an AC-1.1 obligation and all 40 rows still pass:
- M2-03: "`not-installed`: never ask the question below" gave 40 passed. The ask check excludes only `ask nothing`.
- M2-28: "write nothing outside the target's working tree or git directory" gave 40 passed.
  `WRITE_NOTHING_SENTENCE` holds no location phrase.
- M2-10: the staging directory moved "inside the target's working tree and git directory" gave 40 passed. The phrase
  `outside` is matched by the same sentence's later clause "given a `dir` outside the target".

**V2: REFUTES AC-1.2.** File `test/test_install_mode_texts.py`, symbol `test_both_questions_go_in_one_message`
(`ONE_MESSAGE`). The phrase is matched with no negation guard:
- M2-05: Rule 7 "both questions never go in one message" gave 40 passed.
- M2-29: both sites negated gave 40 passed.
- Only the rewording to "separate messages" (M2-04) is killed.

**V3 (does not refute).** File `src/payload/test/test_install_mode.py`, symbols `test_a_malformed_marker_line_writes_nothing`
and `MALFORMED_MARKER_LINES`, against `install_mode.py` `COMMIT_SHA_RE`. M1-20 accepts short and uppercase shas and
survives: unit 52 passed, e2e 6 passed. The test's docstring claims a full lowercase sha, but no row holds a short or
uppercase one. This refusal belongs to design D3. AC-4.1's line shape is killed by M1-18 and M1-19.

**V4 (does not refute).** `install_mode.py` `Clone.exclude_path`. M1-27 points it at the per-worktree git directory and
survives: unit 52 passed, e2e 6 passed. No test runs `exclude` from a linked worktree. requirements.md § End-to-end
check limits the linked-worktree assertion to AC-5.3, which M1-01 kills. The linked-worktree install is #178.

**V5 (does not refute), coverage.** `install_mode.py` has 298 statements, 27 missed (91%). The missed lines are 188, 193,
233-234, 250-254, 256-257, 279-280, 291-292, 316, 351-352, 371-372, 427-428, 431-432, 434 and 551-552. CI's
verify (tests) log adds line 67. Every one is a D3 failure branch or `__main__`:
- `_source_bytes`: source missing, not UTF-8, or empty
- `_is_tracked`: git fails
- the write wrapper raises `OSError`
- the record read raises `OSError`, `ValueError` or `RecursionError`
- an entry raises `UnicodeEncodeError`
- the exclude read raises `OSError`
- `record_mode` gets a bad mode

They serve D3's exit-1 contract, which no AC or UB states.

**V6 (does not refute).** In `test_exclude_appends_each_missing_entry_once_and_keeps_every_byte`, the oracle
(`expected_exclude`, `whole_lines`) mirrors the implementation's line rule. The explicit `@example` cases can be
checked by hand, and they killed M1-06 through M1-10.

**V7 (does not refute), red audit.**
- `red-wave-1-unit.txt`: 53 failed, every `E` line an AssertionError. 52 fail on `assert SCRIPT.is_file()` and 1 on the
  layout lacking the RowFacts row.
- `red-wave-1-e2e.txt`: 6 failed with an AssertionError on the absent script.
- `red-wave-2.txt`: 38 failed, each an AssertionError naming a missing phrase or section.

None is a load, import or collection error. The wave-1 red run proves only that the tests need the script; the mutants
below are the evidence that the tests check behaviour.

## 3. Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Suite green on c9aea2d | `wait-run 52495200431`, `get-jobs 52495200431` | FAILED-TO-REFUTE | §1 |
| AC-1.1 | TEXTS under M2-01, 02, 03, 06, 10, 11, 28 | REFUTED (V1) | mutant-wave-2.txt |
| AC-1.2 | TEXTS under M2-01, 04, 05, 06, 29 | REFUTED (V2) | mutant-wave-2.txt |
| AC-2.1 | UNIT/E2E under M1-15, 16, 17, 23, 24, 29 | FAILED-TO-REFUTE | mutant-wave-1.txt |
| AC-2.2 | UNIT/E2E under M1-06 to 14, 24 | FAILED-TO-REFUTE | mutant-wave-1.txt |
| AC-2.3 | TEXTS under M2-12 to 16 | FAILED-TO-REFUTE | mutant-wave-2.txt |
| AC-2.4 | TEXTS under M2-17, 18 | FAILED-TO-REFUTE | mutant-wave-2.txt |
| AC-3.1 | M1-23, 24; M2-19 | FAILED-TO-REFUTE | both |
| AC-3.2 | M1-21, 22 | FAILED-TO-REFUTE | mutant-wave-1.txt |
| AC-4.1 | M1-18, 19; M2-20 | FAILED-TO-REFUTE | both |
| AC-5.1 | M1-05, 25; M2-07 | FAILED-TO-REFUTE | both |
| AC-5.2 | M2-08, 09 | FAILED-TO-REFUTE | mutant-wave-2.txt |
| AC-5.3 | M1-01 to 04, 26 | FAILED-TO-REFUTE | mutant-wave-1.txt |
| UB-1 | M1-28; M2-21 to 25, 27 | FAILED-TO-REFUTE | both |
| UB-2 | M1-02; M2-09, 26 | FAILED-TO-REFUTE | both |
| No vacuous test | Grep `skip`, `xfail`, `importorskip`, `assert True`, `pytest.mark.`, `deselect`, `collect_ignore` over the 3 new test files, `pytest.ini`, conftest | FAILED-TO-REFUTE | §3 note |
| Red for the right reason | Read of the 3 red captures | FAILED-TO-REFUTE | V7 |
| Changed lines exercised | `--cov=src/payload/scripts` unit run | FAILED-TO-REFUTE for ACs | V5 |

Vacuity note: the only marks are `parametrize`. Each `skip` hit is the word "skipped" in Rule 8's own text, not a
pytest skip.

Commands:
- UNIT is `src/payload/test/test_install_mode.py` (52 items).
- E2E is `test/e2e_installer/e2e_install_mode.py` (6 items, `--workers 1 -o addopts=`).
- TEXTS is `test/test_install_mode_texts.py` (40 items).

All run through `python scripts/run_tests.py`.

## 4. Mutants

| Wave | Mutants | Killed | Survived | Wave-level mutant | Capture |
|---|---|---|---|---|---|
| 1: `install_mode.py`, `layout.json` | 29 | 27 | M1-20 (V3), M1-27 (V4) | M1-29 `main` stub: unit 52 failed, e2e 6 failed | mutant-wave-1.txt |
| 2: setup prompt, README, map | 30 | 25 | M2-03, M2-10, M2-28 (V1); M2-05, M2-29 (V2) | M2-30 revert to origin/main: 38 failed, 2 passed | mutant-wave-2.txt |

Green after the restores:
- unit + layout: 53 passed
- `test/e2e_installer` (`--workers 1`): 14 passed
- texts + `test_framework_update_check_texts.py` + `test_release_install_instructions.py`: 134 passed

## 5. Tree restored

Every mutant was undone in the same shell call with `git -C <worktree> checkout -- <file>`. After the last restore,
`git status --porcelain` printed only `?? .claude/specs/issue-177-no-commit-install-question/evidence/ci-verdict.txt`,
a file another agent wrote during this run. The verifier did not touch it. The verifier deleted the `.coverage` file its
coverage run wrote. It made no commit and no staging, and wrote nothing under `.kiro/`.

REFUTED V1 V2
