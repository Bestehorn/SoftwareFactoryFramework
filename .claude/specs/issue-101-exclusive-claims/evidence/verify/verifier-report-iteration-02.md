# Verifier report, iteration 2: issue #101 rework (9b0d08a..75d72e8)

Verdict: VERIFIED

No refutation remains. The rework kills R-1, R-2 and C-1 to C-5. The head under test is
`75d72e802fb445244a4e51f161a4f446412636d6` (commits 69df61a and 75d72e8 on top of 9b0d08a).

## Mutants re-applied

Each mutant was applied with `tmp/issue-101-mutate.py`, which replaces exactly one occurrence and keeps CRLF. Then
`python scripts/run_tests.py <suite>` ran, and the file was restored with `git checkout --`. `git status --porcelain`
was empty before and after every run, outside the new `evidence/verify/iteration-02-*` captures.

| Id | Mutant | Suite | Result | Killing tests | Capture |
|---|---|---|---|---|---|
| R-1 | `_refuse_held_claim_label`, start site only: `label.holder != claimer and not (args.force and label.holder is not None)` | test_github_wrapper_compat.py | KILLED: `4 failed, 357 passed`, exit=1 | `force-leaves-another-claimers-label-on-an-unclaimed-issue` and `...-on-another-logins-issue`, flat and nested | iteration-02-R-1.txt |
| R-2 | `_verify_claim_label` returns when `label is None` (GitLab) | test_gitlab_wrapper_compat.py | KILLED: `2 failed, 128 passed`, exit=1 | `issue-start-claim-label-not-on-re-read`, `issue-start-reclaim-claim-label-not-on-re-read` | iteration-02-R-2.txt |
| C-1 | `resolve_claimer` takes a given run id unchecked (`checked_run = run_id`) | test_github_wrapper_compat.py | KILLED: `2 failed, 359 passed`, exit=1 | `test_the_claimer_refuses_a_given_run_id_no_claim_can_record[outside-the-pattern]`, `[past-the-cap]` | iteration-02-C-1.txt |
| C-2 | `_read_claim_label` reads a non-object payload as no label (`return None`) | test_github_wrapper_compat.py | KILLED: `2 failed, 359 passed`, exit=1 | `claim-check/exit-1/claim-label-payload-not-an-object`, flat and nested | iteration-02-C-2.txt |
| C-3 | GitHub `_retire_claim_label` takes any retire error for "already retired" (`return False`) | test_github_wrapper_compat.py | KILLED: `2 failed, 359 passed`, exit=1 | `release-issue/exit-1/retire-refused-leaves-the-issue`, flat and nested | iteration-02-C-3.txt |
| C-4 | GitLab `_retire_claim_label`, the same (`return False`) | test_gitlab_wrapper_compat.py | KILLED: `2 failed, 128 passed`, exit=1 | `issue-release-retire-forbidden`, `issue-release-retire-server-error` | iteration-02-C-4.txt |
| C-5 | `_integer_id` answers `0` for a record without an integer id | test_gitlab_wrapper_compat.py | KILLED: `3 failed, 127 passed`, exit=1 | `issue-start-label-without-an-id-refused`, `issue-release-label-without-an-id`, `issue-release-label-id-not-an-integer` | iteration-02-C-5.txt |
| W3 | the reworked work-issue.md: the ambiguous-issue release loses `--run-id` | test_wrapper_verb_instructions.py | KILLED: `2 failed, 188 passed`, exit=1 | `test_a_site_names_the_forge_spelling[...ambiguous-issue path...]`, `test_every_start_and_release_in_a_work_text_names_the_run` | iteration-02-W3.txt |

## Coverage of the claim verbs at 75d72e8

`python scripts/run_tests.py --coverage` was run over test_github_wrapper_compat.py, test_gitlab_wrapper_compat.py,
test_github_api_claim_label.py, test_github_wrapper_fork_parity.py and test_wrapper_verb_instructions.py. It gave
`1218 passed`. Its exit=1 comes only from the `--cov-fail-under=80` gate over all of `src` (`TOTAL 72%`). The capture is
coverage-iteration-02.txt.

- `github_api/claim_label.py` and `gitlab_api/claim_label.py`: 100%.
- `github_api/commands/claim.py`: 99%. The lines left uncovered are the raises in `_fetch_issue` (an issue payload that
  is not an object) and `_authenticated_login` (no login).
- `gitlab_api/commands/issue.py`: 99%. The line left uncovered is the raise in `_json_object`.
- All three remaining raises exist at the base commit 9e52239: `git show 9e52239:<file> | grep -c` counts 1 for
  issue.py and 2 for claim.py. So they are outside the change. Every line the change and the rework added is run by a
  test, including the rework's `_retire_hint` in issue.py and `json.dumps(obj=...)` in claim.py.

## Vacuity and weakening in the rework

`git diff 9b0d08a..HEAD -- src/payload/test test` adds no skip, xfail, importorskip, deselect or collect_ignore. It
removes no `assert`, no `GoldenCase` and no `form(` case (grep exit=1). The new cases are all additions, and each of
them makes at least one mutant above fail. That shows each can fail. The rework's text changes (eight `clients/`
files) stay guarded, as W3 shows.

## Earlier evidence carried forward (iteration 1, head 9b0d08a)

- Whole suite: CI run 51222660857 on `9b0d08ac7379d260929abeb01223ff5f17a1c2f8`, conclusion `success`, all 7 jobs
  success, `6151 passed` and `1055 passed` (full-suite.txt). The forge race tests passed 4 and 4 (ci-forge-jobs.txt).
- Mutants W1a, W1b, W1c, W2a, W2c and W3 were killed (mutant-wave-*.txt). `red_for_right_reason.py` printed OK for
  evidence/red/wave-1, wave-2 and wave-3.
- The whole-suite CI verdict for 75d72e8 comes after the next push. This report does not claim it.

## Tree

After the last run, `git status --porcelain` lists only this report and the new captures under `evidence/verify/`:
iteration-02-R-1, R-2, C-1 to C-5 and W3, plus coverage-iteration-02.txt. No source file differs from 75d72e8.

VERIFIED
