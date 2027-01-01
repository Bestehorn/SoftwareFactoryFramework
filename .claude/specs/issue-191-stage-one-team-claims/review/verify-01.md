# Verify 01 — issue #191, head 310f6ac, PR #228

Adversarial verification of the change `397ac99..310f6ac`. Captures: `evidence/verify/` (each ends `exit=<code>`).

## 1. Whole-suite verdict

CI run 53117543457: `head_sha` 310f6ac1492e8cc392a33e15e2e1b55849fe6e81 = worktree `HEAD` = `origin/issue-191-stage-one-team-claims`;
`status: completed`, `conclusion: success`; all ten jobs `success`. `verify (tests)`: `11930 passed`, no SKIPPED/XFAIL.
`forge`: `59 passed`, `forge-gitlab`: `52 passed`; `test_team_claimers_race_on_the_claims_place` PASSED in both (AC-7.1).
Capture: `evidence/verify/full-suite.txt`. No local suite run.

## 2. Mutants (product code; every one restored with `git checkout -- <file>`)

| # | Wave / piece | Mutation | Paired tests run | Result | Capture |
|---|---|---|---|---|---|
| M1 | W1 C1 | `install_mode._refuse_claims`: committed-mode refusal disabled | `test_install_mode.py -k claims` | KILLED: 9 failed (`test_committed_with_claims_is_refused_and_writes_nothing`, all 9 rows) | `mutant-wave-1-c1.txt` |
| M2 | W1 C2 | `hooklib.recorded_claims_place`: mode check removed | `test_install_mode_agreement.py -k claims` | KILLED: 2 failed (`..._agrees_with_install_mode`, `..._starts_no_process`) | `mutant-wave-1-c2.txt` |
| M3 | W1 claim_label | `CLAIM_LABEL_RE` `[1-9][0-9]*` -> `[0-9]+`, both copies | `test_github_api_claim_label.py` | KILLED: 4 failed (`issue-0`, `a-leading-zero`, both copies) | `mutant-wave-1-claim-label.txt` |
| M4 | W2 C3 team branch | `_team_start` creates the label on the target | `test_github_wrapper_team_claims.py` | KILLED: 5 failed (`POST /repos/o/r/labels` seen) | `mutant-wave-2-c3-team-start.txt` |
| M5 | W2 C3 target id | `_refuse_the_target_as_claims`: equal ids pass | GitHub team + no-commit | KILLED: 8 failed (`the-target-in-other-case`, `a-former-name-of-the-target`, 4 verbs each) | `mutant-wave-2-c3-target-id.txt` |
| M6 | W2 C4 mixed form | `_refuse_the_target_as_claims`: read skipped | `test_gitlab_wrapper_team_claims.py` | KILLED: 26 failed (`test_a_mixed_form_target_is_refused_after_one_read`) | `mutant-wave-2-c4-mixed-form.txt` |
| M7 | W2 C4 409 | `_acquire`: DL-014 `409` refusal disabled | `test_gitlab_wrapper_team_claims.py` | KILLED: 1 failed (`loses_a_concurrent_create[409-no-label]`) | `mutant-wave-2-c4-409.txt` |
| M8 | W2 C5 | `gate_claim.run`: `recorded_claims_place` condition removed | `test_delivery_gates.py -k "team_mode or no_commit"` | KILLED: 3 failed (`test_team_mode_runs_one_claim_check`) | `mutant-wave-2-c5.txt` |
| M9 | W3 C6 | `work-issue.md` Step 2: "right before" -> "after" its lock is removed | `test_no_commit_work_texts.py` | KILLED: 1 failed (`test_the_team_claim_at_each_site[work-issue ...]`) | `mutant-wave-3-c6.txt` |
| M10 | W3 C7 | Rule 8: `(Recommended)` moved from `alone` to `team` | `test_install_mode_texts.py`, `test_companion_texts.py` | KILLED: 2 failed (`test_rule_8_asks_the_team_question`, `test_rule_8_keeps_its_text`) | `mutant-wave-3-c7.txt` |
| M11 | W2 C3 | `_repository_id`: `except UNANSWERED_REQUEST_ERRORS` disabled | GitHub team + no-commit | SURVIVED: `256 passed` | `mutant-wave-2-c3-unanswered-read.txt` |
| M12 | W2 C4 | `_claim_entry` non-Mapping guard and `project_number` bool guard disabled | GitLab team + no-commit + `test_gitlab_api_properties.py` | SURVIVED: `206 passed` | `mutant-wave-2-c4-guards.txt` |

W4 holds no implementation (T4.1, T4.2 are test tasks); its E2E test ran green in both forge jobs (section 1).

Restored tree re-confirmed green: hooks `385 passed` (`restored-green-hooks.txt`); install-mode, agreement, claim-label,
GitHub/GitLab team and no-commit, text tests `1041 passed` (`restored-green-payload.txt`); the full wave-2 wrapper
commands `1511 passed` (`restored-green-wave-2-wrappers.txt`). The `--coverage` flag's global `fail-under=80` exits 1
on the first two runs (total over all of `src`); no test failed. M11/M12 files were restored after these runs;
`git status --porcelain` shows no tracked change, so the restored bytes are the ones those runs passed on.

## 3. Vacuity scan

No `skip`, `skipif`, `xfail`, `importorskip`, deselect, `collect_ignore` or commented-out test in the 15 new or edited test
files (Grep over each). No `pyproject.toml` or `conftest.py` change. The "passes before" rows
(`test_outside_team_mode_the_claim_verbs_address_the_target`, the record rows of
`test_an_unreadable_record_...`, `test_a_write_call_naming_the_claims_place_is_refused`) each assert exit, output and
requests. Relaxed assertions: `test_reads_and_pushes_are_unchanged_in_no_commit` accepts one `git rev-parse
--git-common-dir` for claims reads (tasks.md T2.1, design § Deviations; DL-016 for GitLab);
`test_rule_8_asks_the_disclosure_question` finds its block among blocks (T3.2). Both are specified; neither weakens the
design.

## 4. Red for the right reason

Red captures: wave-1 62 failed, wave-2-github 105, wave-2-gitlab 89, wave-2-hooks 3, wave-3 9. Every `E` error line
is `AssertionError` (267 of 267, plus the wave-1 Hypothesis group's two `AssertionError`s); no collection error, no
`ImportError`, `AttributeError`, `NameError` or `TypeError`. Each failing test is new or an edited row
(`test_every_subcommand_is_classified`, the claims-read import rows, the `RULE_8_TEXT` pin). A missing verb is red on
argparse's exit 2 asserted by the seam, a missing name on `require`. PASS.

## 5. Coverage of the change

Changed-line hunks (`git diff -U0 397ac99..HEAD`) against `term-missing` of the restored-tree runs: every changed line of
`install_mode.py`, `hooklib.py`, `gate_claim.py`, `claim_label.py` (both), `github_api/commands/claim.py`,
`gitlab_wrapper.py` and `gitlab_api/errors.py` is executed. Three changed lines are executed by no test of the wave-2
commands, and their mutants survive (M11, M12):

- **V1 (AC-2.5, design C3 step 6, DL-015)** `src/payload/scripts/github_wrapper.py` `_repository_id`, the
  `except UNANSWERED_REQUEST_ERRORS` refusal: a `repos/get` read of the place or the target that gets no answer.
  DL-015 says the check refuses "where either read raises"; the test rows cover `404` and answers without an integer
  `id`, never an unanswered read.
- **V2 (AC-3.1, design C4 list verb)** `src/payload/scripts/gitlab_api/commands/issue.py` `_claim_entry`, the
  `return None` for a listed label that is no object.
- **V3 (AC-2.5, design C4 target text check, DL-009)** `src/payload/scripts/gitlab_api/commands/_common.py`
  `project_number`, the `return None` for a `bool`.

## 6. Criteria coverage

Every row has a falsifiable test: AC-1.1..1.3 (`test_install_mode.py`, M1); AC-2.1..2.5, AC-3.1, AC-5.1 (the two
`*_team_claims.py` modules, M4..M7); AC-4.1 (M8); AC-4.2 (M2); AC-6.1 (M9); AC-6.2, AC-6.3 (M10); AC-7.1 (forge
jobs); UB-1..UB-6 (named rows present, green in CI). V1 and V3 leave an arm of AC-2.5 unpinned, V2 one of AC-3.1.

## 7. Toolchain

`git diff --name-only 397ac99..HEAD -- scripts .githooks .github CLAUDE.md config/toolchain.json`: empty. Under `.claude/`
only `.claude/specs/issue-191-stage-one-team-claims/`. PASS.

## Tree

Every mutant restored; `git status --porcelain`: no tracked change. Untracked: `evidence/verify/` (this verifier's
captures) and `evidence/ci-verdict.txt` (not written by this verifier). Known and accepted, not findings: DL-016,
DL-018, DL-019.

REFUTED V1 V2 V3
