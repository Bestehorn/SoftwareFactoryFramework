# Verifier report: issue #173, PR 204, head 685d7820a4a3bc7b0547842281a994fc0b828827

Every result was regenerated; no prior `evidence/` file was trusted. The dispatch had the scratch captures deleted,
so the deciding lines are quoted here. Mutants ran with `python scripts/run_tests.py --workers 1 <paired tests>
[-k ...]`, and each was restored with `git checkout -- <file>`. `git status --porcelain -- <file>` was empty after
every restore.

| # | Claim | Command | Result | Output |
|---|---|---|---|---|
| 1 | The whole suite is green on 685d782 | `github_wrapper.py wait-run 52553548777`, `get-jobs`, `get-logs` | PENDING THE RE-RUN | See "CI" |
| 2 | Wave 1 tests detect the contract and crossed-notes behaviour | 11 mutants of `framework_update_issue.py` against `test_framework_update_issue.py` | FAILED-TO-REFUTE | 11 of 11 killed; unmutated `20 passed` |
| 3 | Wave 2 tests detect each refusal, the order, the draft, the token | 33 mutants of `scripts/framework_release.py` against `test/test_framework_release.py` | FAILED-TO-REFUTE | 33 of 33 killed; unmutated `39 passed` |
| 4 | D6 step 3 fetches the previous release tag (AC-3.4) | The previous-tag refspec removed from `_publish_refspecs` | REFUTED F1 | `39 passed` |
| 5 | D6 step 3 fetches the trunk (AC-1.3) | `+refs/heads/main:refs/remotes/origin/main` removed | REFUTED F2 | `39 passed` |
| 6 | A refusal fails the release step with exit 1 (design: "Failure: exit 1") | `sys.exit(main())` changed to `main()`; `test_framework_release.py` and `test_release_workflow.py` run | REFUTED F3 | `47 passed` |
| 7 | Wave 3 tests detect the triggers, permissions, concurrency, no secrets, token on stdin (AC-1.1) | 11 mutants of `release.yml` against `test/test_release_workflow.py` | FAILED-TO-REFUTE | 11 of 11 killed; unmutated `8 passed` |
| 8 | No test in the change is vacuous or dodged | Grep of the changed test files: skip, xfail, skipif, importorskip, commented-out tests | FAILED-TO-REFUTE | none. The owner-only mode check is POSIX-only and runs in `verify` (ubuntu-latest) |
| 9 | Each red capture failed for the right reason | Read `evidence/red/wave-{1,2,3}.txt` | FAILED-TO-REFUTE | See "Red audit" |
| 10 | Every changed line of `framework_update_issue.py` is exercised | CI `verify` coverage, run 52553548777 | FAILED-TO-REFUTE | The missed lines in the changed hunks (1712, 1755-1756, 1760, 1867) are unchanged context |
| 11 | Every line of `framework_release.py` that serves a criterion is exercised | `suite_semaphore.py run -- python -m pytest test/test_framework_release.py --cov=scripts --cov-report=term-missing` | REFUTED F3, F4 | `429 24 94% 333-334, 337-339, 346, 482, 502, 513, 615, 697-698, 703-704, 722, 759-760, 776-777, 783-784, 829, 878-879` |
| 12 | UB-5: the layout test passes unchanged | origin/main's `test/test_forge_suite_layout.py` checked out, run, then restored with `git checkout HEAD --` | FAILED-TO-REFUTE | `13 passed in 11.58s`; clean after the restore |
| 13 | UB-6: no toolchain file changes | `config/toolchain.json` `files` compared with the diff | FAILED-TO-REFUTE | No listed path is in the diff |

## Mutants killed (the deciding assertion)

- **Wave 1:**
  - "since" changed to "after": 7 failed, `contract_line answered 'Contract: changed after v2026.01.06'`.
  - The state inverted: 5 failed.
  - The text not stripped: 6 failed, `contract_text read ('2\n', '  2 \r\n\n')`.
  - No previous tag reads as unchanged: 2 failed.
  - The tag counted as its own previous: `'v2026.01.02' is no listed release tag below v2026.01.02`.
  - The least tag chosen instead of the greatest: 1 failed.
  - The crossed notes reversed: 4 failed, `not in tag order`.
  - The previous tag not fetched: `Not a valid object name refs/tags/v2026.01.06`.
  - The fetch not credential-free: `does not empty the credential helper and askpass first`.
  - The contract read from the message: 1 failed. The paragraph text changed: 1 failed.
- **Wave 2:**
  - The name check removed or moved after git: `DID NOT RAISE RefusedTagNameError`.
  - A lightweight or off-trunk tag; an in-progress run; any-run changed to all-runs; no branch query; a draft
    ignored: all killed.
  - The release-exists check, the re-read or the fetched check removed: all killed.
  - The re-read after create: `a moved tag went on to [...create-release]`.
  - The forge called before ancestry: `a tag off the trunk reached the forge`.
  - The notes rules, the contract inputs, the draft's parts, `draft` true, `target_commitish`, the body: all killed.
  - The token file kept, overwritten or not stripped; the token logged (`the token appears in the log`); publish
    outside the token file; notes through the text layer; installed copies imported: all killed.
- **Wave 3:** tags `'*'`, a `pull_request` trigger, an extra or job-level permission, cancel-in-progress true, one
  concurrency group, a secret in env, the token on argv, `secrets.GITHUB_TOKEN` on stdin, no dispatch, an optional
  input: all killed.

## Findings

- **F1 (AC-3.4).** No test makes the clone's previous release tag differ from the remote's. Without the forced
  fetch, the contract line is computed against a stale local tag, and all 39 tests pass.
- **F2 (AC-1.3).** No test gives the clone a stale trunk. Without the forced fetch, ancestry is checked against a
  stale `origin/main`, and all 39 tests pass.
- **F3 (AC-1.2 to AC-3.6, "the release step SHALL fail").** Every test calls `main()` in process, and none runs
  `python scripts/framework_release.py`, which is the workflow's command. Lines 878-879 never run. With the exit
  status dropped, a refusal leaves the step green, and 47 of 47 tests pass.
- **F4 (AC-2.1, "for the existing tag ... create and move no tag").** `RefusedTagMissingError` (D6 step 2, line 482)
  never runs, because no test publishes a name that origin does not list. Line 485 refuses that input too, but no
  test pins either refusal.
- **Recorded, not graded.** Lines 333-339, 346, 502, 513, 615, 697-704, 722, 759-760 and 776-784 handle forge, git
  and filesystem failures. Line 829 is `publish` without `--token-stdin`. No criterion names these conditions.

## Red audit

- **wave-1:** 20 failed, each an `AssertionError` (the paragraph check or the `require` hasattr check); 233 passed.
- **wave-2:** 39 failed, each `AssertionError: ...framework_release.py is not a file`. This is the in-body assertion
  tasks.md designs, not a load error. Rows 3 to 6 show that the tests detect behaviour.
- **wave-3:** 5 failed, `the release workflow .github/workflows/release.yml does not exist`. The 3
  unchanged-behaviour guard rows passed.

## CI (pending the re-run)

The coordinator ruled 52553548777 not final. On 685d782 it concluded `failure`:

- `verify (tests)`: `8546 passed in 210.66s`, no skips. This covers `test_framework_release.py`,
  `test_release_workflow.py` and `test_framework_update_issue.py`. Types, security and lint passed.
- `forge-gitlab`: `50 passed`, including `forge_framework_update`.
- `installer-e2e` (ubuntu and windows): passed.
- `forge`: `3 failed, 54 passed`. The failures were `test_a_checked_tag_is_published_once` (`lists 0 releases, not
  one: []`), `test_a_second_publish_changes_nothing` and `test_a_misnamed_tag_publishes_nothing`.
  `test_a_tag_without_trunk_ci_publishes_nothing` and the 5 `forge_framework_update` tests passed.
- `report`: failed only because `forge` failed.

The three failures share one cause. The create ran at 15:36:07.7; `repos/list-releases` was still empty at 08.1 and
08.8 and listed the release at 09.6. `check_no_release` (AC-2.2) reads that same listing. Row 1 waits for the
re-run's `forge` job.

## Tree

All 58 mutations (11 + 33 + 3 probes + 11) and the UB-5 checkout are restored. The coverage data file is deleted.
Besides this report, the tree holds only the coordinator's uncommitted edits to `decisions/decision-log.md` and
`test/forge/forge_framework_release.py`, which this verifier did not touch.

REFUTED F1 F2 F3 F4
