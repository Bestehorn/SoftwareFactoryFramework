# Verifier report: issue #196 (PR #233)

Scope: `git diff origin/main...HEAD`. Whole-suite verdicts are CI runs read through the wrapper; no local suite run.
Each mutant edits one file, runs the paired tests only, and is restored with `git checkout -- <file>`; each capture
ends with an empty `git diff --stat` of that file.

## Cycle 1, head e85d84f

| Id | Claim | Result | Capture |
|---|---|---|---|
| S1 | Whole suite green | FAILED-TO-REFUTE: run 53227733905, head_sha matches, 10/10 jobs success, 12174 passed | `full-suite.txt` |
| W1-M1 to M4 | AC-1.1, AC-2.4; AC-1.2; AC-1.3; AC-1.5, UB-3 (`install_mode.py`) | FAILED-TO-REFUTE: 9, 10, 3 and 1 failed (KU1 to KU7, KE2) | `mutant-W1-M1..M4.txt` |
| W2-M1 to M8 | AC-2.1, AC-2.2; AC-3.6; AC-6.5; AC-6.3; UB-1; AC-5.8; UB-1, DL-005; AC-2.7 | FAILED-TO-REFUTE: each killed by its own row (KT5, KT1, TXT-9/18, KT10, KT14, KT11, KT12, KT6) | `mutant-W2-M1..M8.txt` |
| W2-M9 | AC-5.2: PR step 3's `required` and `not-required` outcomes swapped | **REFUTED (F1)**: 753 passed, 8 modules | `mutant-W2-M9.txt` |
| W2-M10 | AC-5.5: PR step 6's two blocked rows swapped | **REFUTED (F2)**: 753 passed, 8 modules | `mutant-W2-M10.txt` |
| V1 | No vacuous or dodged test | FAILED-TO-REFUTE: only `parametrize` and one `settings(max_examples=25)`; DL-015's removal per requirements § Superseded | this file |
| R1 | Red for the right reason | FAILED-TO-REFUTE: wave 1's 28 and wave 2's 53 failures are `AssertionError`, no load error | this file |
| C1 | Changed lines exercised | FAILED-TO-REFUTE: no changed line of `install_mode.py` in CI's missing list | `full-suite.txt` |
| D1 | Diff inside design § Files | FAILED-TO-REFUTE: no toolchain path, nothing under `src/hooks/` or `clients/claude/` | this file |
| G1 | Restored tree green | FAILED-TO-REFUTE: 27, 4 and 133 passed | `restored-green.txt` |

Observation, not a finding: `prompts/setup-kiro.txt` 8A.5 item (5) and 9.4a still say "with full teardown" with no
no-commit key; recorded as a design § Residuals line and a findings-ledger row.

## Cycle 2

Head 6218dd5. The commit changes `test/test_kiro_no_commit_work_texts.py` only (KT8 and KT9 gain `ConditionSite`
cases), plus the spec. Every mutant edits `clients/kiro/agents/issue-work-orchestrator.md`. A killed mutant runs
`python scripts/run_tests.py test/test_kiro_no_commit_work_texts.py`; a survivor also runs cycle 1's other 7 modules
that read the Kiro orchestrator.

| Id | Claim | Mutant | Result | Capture |
|---|---|---|---|---|
| S1 | Whole suite green | wrapper `get-run`, `get-jobs 53232790862` | FAILED-TO-REFUTE: head_sha 6218dd5 = HEAD, conclusion success, 10/10 jobs success | `cycle2-S1.txt` |
| W2-M9 | AC-5.2 (F1) | cycle 1's swap, re-applied | FAILED-TO-REFUTE: 2 failed, KT8 `'not-required:'` and `'required:'`, each an `AssertionError` | `cycle2-W2-M9.txt` |
| W2-M10 | AC-5.5 (F2) | cycle 1's swap, re-applied | FAILED-TO-REFUTE: 2 failed, KT9 `'Any other run that does not conclude with success'` and `'Only a second empty listing'`, each an `AssertionError` | `cycle2-W2-M10.txt` |
| C2-N1 | AC-5.2 | the `AWAITING_USER` clause moved from `required` to `not-required` | FAILED-TO-REFUTE: 2 failed, KT8 `not-required` holds it, `required` lacks its outcome | `cycle2-C2-N1.txt` |
| C2-N2 | AC-5.5 | a wait exiting 10 with a failed job gives `blocked: CI run <id> did not pass` | FAILED-TO-REFUTE: 1 failed, KT9 `'A run whose wait exits 10'` | `cycle2-C2-N2.txt` |
| C2-N3 | AC-5.3 | GitHub given `mr checks <iid>`, GitLab `ci runs --sha <full SHA>` | FAILED-TO-REFUTE: 2 failed, KT9 `'GitHub:'` and `'GitLab:'` | `cycle2-C2-N3.txt` |
| C2-V1 | AC-5.2; a case holds none of the others' outcomes | `required`'s sentence intact, then a second sentence in its bullet: "Once that line is written, the push, then `create-pr` / `mr create`." | **REFUTED (F3)**: 766 passed, 0 failed, 8 modules | `cycle2-C2-V1.txt` |
| C2-V2 | A missing opener fails | the `unasked` bullet opens "When `unasked`:", outcome unchanged | FAILED-TO-REFUTE: 1 failed, "0 sentences open with 'unasked:', expected exactly one" | `cycle2-C2-V2.txt` |
| C2-V3 | An absent condition fails | the "Each blocked row ..." bullet deleted | FAILED-TO-REFUTE: 1 failed, "0 sentences open with 'Each blocked row', expected exactly one" | `cycle2-C2-V3.txt` |
| C2-V4 | AC-5.3: each listed run awaited | GitHub's "each run awaited with `wait-run`" made "the newest run awaited with `wait-run`" | **REFUTED (F4)**: 766 passed, 0 failed, 8 modules | `cycle2-C2-V4.txt` |
| G1 | Restored tree green | none | FAILED-TO-REFUTE: 65 passed; `git diff --stat HEAD` empty | `cycle2-G1.txt` |

F1 and F2 are closed: each mutant now fails on an `AssertionError` of its own KT row.

### Findings

- **F3, AC-5.2.** `_pieces` returns the units of `work._units`, which `SENTENCE_END_RE` splits at every `.`, `!` or
  `?`. `ConditionSite.gaps` therefore checks `outcome` and `others` in the one sentence that opens with the lead,
  and no case reads the rest of that condition's bullet. In C2-V1 the `required` bullet tells the session to push to a
  target that requires a disclosure and to open the pull request, and all 766 tests pass. The same holds for every
  `ConditionSite` case of KT8 and KT9: after one period, a bullet can carry another condition's outcome.
- **F4, AC-5.3.** The `'GitHub:'` case's outcome is `ci runs --sha <full SHA>` and
  `wait-run <id> --timeout-seconds 540`. No test pins AC-5.3's "waits for each listed run": a Grep of `test/` for
  "each run" and "each listed run" hits none of the 8 modules. With "the newest run awaited", all 766 tests pass.
  GitLab's counterpart, "newest pipeline of each ref", is pinned (`GITLAB_WAIT`).

## Tree

At the start, `git status --porcelain` held one entry: `?? evidence/regress/ci-53232790862-6218dd5.txt`. At the end it
holds that entry, the 11 `evidence/verify/cycle2-*.txt` captures, and this report, which is modified. The orchestrator
is byte-identical to HEAD (`git diff --stat HEAD` is empty in `cycle2-G1.txt`). HEAD is still 6218dd5, the stash list
is empty, nothing was committed or pushed, and the worktree's `tmp/` is empty.

REFUTED F3 F4
