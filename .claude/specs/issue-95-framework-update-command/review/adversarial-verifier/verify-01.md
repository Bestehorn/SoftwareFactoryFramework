# Adversarial verification 01: issue #95, head daaba3568712260419eb49bcf6feb90eb1ec2f38 (PR 156)

Captures: `evidence/verify/`. Every mutant was applied to the worktree, run with
`python scripts/run_tests.py <file> -k <expr>`, then restored with `git checkout -- <file>`; `git diff --stat` printed
nothing after each restore.

## 1. Whole-suite verdict

CI run 51597492559 (`pull_request`, head_sha daaba35..., PR 156): `status completed`, `conclusion success`. Jobs:
forge, verify (types), verify (lint), verify (security), verify (tests), forge-gitlab, report, all `completed success`.
verify (tests): `7115 passed in 196.67s`, coverage 94.75%, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`.
forge: the ten `test/forge/forge_framework_update_ask.py` tests each PASSED (log lines 501-562), `49 passed in 288.10s`.
forge-gitlab: the ten `test/forge_gitlab/forge_framework_update_ask.py` tests each PASSED (lines 445-457),
`49 passed in 280.88s`. Capture: `evidence/verify/full-suite.txt`.

## 2. Mutants (wave 1)

| Claim | Mutation | Rows run (-k) | Result | Capture |
|---|---|---|---|---|
| AC-2.1 approve removes carried labels | `ApproveStep.run` drops the `remove_label` loop | approve_comments..., approve_without_number... | 5 failed, 1 passed (neither-label, unaffected): KILLED | mutant-approve-keeps-labels.txt |
| AC-5.4 take refuses needs-operator | `Taking._refusal` drops the needs-operator check | take_refuses_needs_operator | 1 failed (exit 0, expected 17): KILLED | mutant-take-ignores-needs-operator.txt |
| AC-2.4 skip deletes `framework-update-<tag>` | `SkipStep.run` deletes `delivery.trunk` | skip_closes_prs_deletes_branch_then_closes | 2 failed (`main` != `framework-update-v2026.01.07`), 1 passed (no branch): KILLED | mutant-skip-deletes-wrong-branch.txt |
| AC-5.3 fail adds needs-operator | `FailStep.run` drops `add_label` | fail_marks_comments_then_releases | 2 failed: KILLED | mutant-fail-no-needs-operator-label.txt |
| AC-1.2 span longer than backtick runs | `code_span` fences with one backtick | waiting_issue_body_holds_the_question | 1 failed (`a fence of 1 around a run of 3`): KILLED | mutant-question-span-one-backtick.txt |
| AC-3.5 release closes hold issues | `ReleaseStep.run` unlabels the hold issue | release_closes_hold_issues_and_unlabels_others | 1 failed (hypothesis example): KILLED | mutant-release-unlabels-hold-issue.txt |
| AC-2.6 skip under the lock | `_command_skip` skips `under_lock` | busy_lock_does_nothing | 1 failed (exit 0, expected 12): KILLED | mutant-skip-ignores-lock.txt |
| AC-3.2 mode already set writes nothing | `ModeStep.run` drops the already check | mode_opens_settings_pr_from_detached_worktree | 2 failed, 3 passed: KILLED | mutant-mode-ignores-already-set.txt |
| AC-5.4/UB-2 SELECT skips needs-operator (T-1.3 text) | claude orchestrator SELECT drops `` and `framework-update-needs-operator` `` | 4 orchestrator rows of test_framework_update_command_texts.py | 1 failed, 7 passed: KILLED | mutant-text-select-takes-needs-operator.txt |

Wave 2 (CI only, by reading). Both modules: no skip, xfail or importorskip; every step asserts the script's exit
status and exact printed line (`_assert_step`), plus labels, comments (exact text or the fenced reason), the result
record, the remote tips and the trunk unchanged. `finally` blocks close the settings PR and delete its branch
(`test_mode_opens_a_settings_pr`), and close the hold issue (`test_hold_without_update_issue`, GitHub). Both are a
`finally` on GitLab too, plus the default-branch checkout. Result: FAILED-TO-REFUTE.

## 3. Vacuity scan (`git diff origin/main...HEAD`)

- No `skip`, `xfail`, `skipif`, `importorskip`, `deselect` or `collect_ignore` in the Python diff; only `pytest.mark.parametrize`.
- One assertion was rewritten: `FrameworkSource`'s listing check went from `TARGET_TAG` to `self.listed`, whose
  default is `TARGET_TAG`. That generalizes it and weakens nothing. `normalized_argv` now normalizes every `call` argv.
  On main only one row uses `VERB_CALL` (the GitLab retitle), so no pre-existing row is weakened.
- Every new text row ends in `assert not gaps`; every new unit row asserts outcomes or writes.
- Result: FAILED-TO-REFUTE.

## 4. Red for the right reason

`python .claude/hooks/red_for_right_reason.py` printed
`OK: failure is a genuine assertion/property falsification` for both `evidence/red/wave-1-script.txt` (67 failed:
AssertionErrors on exit status, `hasattr`, call lists) and `evidence/red/wave-1-texts.txt` (27 failed: phrase and
existence assertions). No collection or import error. Result: FAILED-TO-REFUTE.

## 5. Coverage of the change

CI's verify (tests) table for `src/payload/scripts/framework_update_issue.py` lists 54 lines that no test runs.
Intersected with the diff's added ranges, these are new:

- 684-685 `utc_stamp`: the unit rows replace it. The forge E2E runs the real one: CI printed
  `settings-update-mode-auto-20261224T134838Z`, which `LINE_MODE_PR` fullmatches with `[0-9]{8}T[0-9]{6}Z`.
  Exercised. FAILED-TO-REFUTE.
- 1482, 1492 `remote_branch_tip`: these lines were moved unchanged from `Taking._read_branch`, and main's run
  51549436514 already lists them as uncovered (main lines 1405, 1415). They are not new behaviour. FAILED-TO-REFUTE.
- **V-1 (AC-3.3), REFUTED.** None of the `ModeStep` failure paths below is run by any test:
  - 2090-2091: the temporary directory cannot be created.
  - 2122-2124: `create_pull_request` fails after the push. This path logs the branch left on the remote (the design's
    Operability item) and re-raises.
  - 2155-2156: `git worktree remove` fails, and the failure is logged.
  - 2163-2164: the temporary directory cannot be removed, and the failure is logged.
  - 2171-2172: `git worktree prune` fails, and the failure is logged.

  `test_mode_failure_leaves_no_worktree` fails only the push (pre-pushed branch) and `set_value`. AC-3.3 ("IF a step
  of AC-3.1 fails, THEN mode SHALL remove the worktree, open no PR, and exit with the error status") therefore has no
  test for a failed PR create or a failed temporary directory. Evidence: CI run 51597492559, verify (tests) log line
  558.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Suite green on head | wrapper wait-run / get-jobs / ci grep | FAILED-TO-REFUTE | full-suite.txt |
| AC-1.2, AC-2.1, AC-2.4, AC-2.6, AC-3.2, AC-3.5, AC-5.3, AC-5.4 (script) | mutants 1-8 | FAILED-TO-REFUTE | mutant-*.txt |
| AC-5.4/UB-2 (text) | mutant 9 | FAILED-TO-REFUTE | mutant-text-select-takes-needs-operator.txt |
| AC-7.1 (both forges) | CI forge, forge-gitlab | FAILED-TO-REFUTE | full-suite.txt |
| No vacuous or dodged test | diff scan | FAILED-TO-REFUTE | this file §3 |
| Red for the right reason | red_for_right_reason.py | FAILED-TO-REFUTE | this file §4 |
| AC-3.3 lines exercised | CI coverage ∩ diff | REFUTED (V-1) | full-suite.txt |

Tree: every mutant restored. `git status --porcelain` lists only untracked review and evidence files: this
verifier's, and those other lanes wrote. Tracked files are unchanged (`git diff --stat` empty).

Verdict: REFUTED V-1
