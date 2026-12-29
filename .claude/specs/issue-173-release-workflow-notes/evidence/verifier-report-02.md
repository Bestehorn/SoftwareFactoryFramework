# Verifier report 02: issue #173, PR 204, head df5045c2fad821c7b43c9666ea0da60a268d5db5

This re-checks findings F1 to F4 of `verifier-report.md` against acc64cf, which makes the forge fixture re-read the
release listing, and df5045c, which adds four rows to `test/test_framework_release.py`. The implementation is
unchanged since 685d782: `git diff 685d782 HEAD --stat` touches only tests and spec files.

Every result here was regenerated; `evidence/red/rework-1.txt` was read but not trusted. Each mutant replaced exactly
one text occurrence in `scripts/framework_release.py` and ran `python scripts/run_tests.py
test/test_framework_release.py`, the whole file, all 44 rows. The file was then restored with `git checkout --`.
`git status --porcelain -- scripts/framework_release.py` was empty after every restore.

## Claims

| # | Claim | Mutant or command | Result | Deciding output |
|---|---|---|---|---|
| 1 | F1: the forced fetch of the previous tag is pinned (AC-3.4) | `refspecs.append(_forced(ref=_tag_ref(tag=previous)))` changed to `pass` | FAILED-TO-REFUTE | `1 failed, 43 passed`; `test_publish_reads_the_contract_against_origins_previous_tag_not_a_stale_local_copy`: `the line 'Contract: unchanged since v2026.01.01' is not 'Contract: changed since v2026.01.01'` |
| 2 | F1 variant: the previous tag fetched without `+` | `refs/tags/v2026.01.01:refs/tags/v2026.01.01` | FAILED-TO-REFUTE | `1 failed, 43 passed`, same row: `GitStepError: git fetch ... exited 1` |
| 3 | F1 variant: the previous tag fetched to a side ref, leaving the stale local tag | destination `refs/remotes/origin/previous-tag` | FAILED-TO-REFUTE | `1 failed, 43 passed`, same row, the same contract-line refusal |
| 4 | F2: the forced trunk fetch is pinned (AC-1.3) | `+refs/heads/main:refs/remotes/origin/main` changed to `pass` | FAILED-TO-REFUTE | `1 failed, 43 passed`; `test_publish_checks_ancestry_against_origins_trunk_not_a_stale_tracking_ref`: `RefusedNotOnTrunkError` |
| 5 | F2 variant: ancestry checked against the clone's local `refs/heads/main` | in `check_on_trunk`, `TRUNK_REMOTE_REF` changed to `TRUNK_HEAD_REF` | FAILED-TO-REFUTE | `1 failed, 43 passed`, same row, `RefusedNotOnTrunkError` |
| 6 | F3: the command's exit status is pinned (AC-1.2, "the release step SHALL fail") | `sys.exit(main())` changed to `main()` | FAILED-TO-REFUTE | `1 failed, 43 passed`; `[a-refused-publish-exits-1]`: `publish --tag=v2026.1.3 exited 0, not 1` |
| 7 | F3 variant: the refusal no longer on standard error | `logger.error("%s", reason)` changed to `logger.debug(...)` | FAILED-TO-REFUTE | `1 failed, 43 passed`; `[a-refused-publish-exits-1]`: `standard error does not name 'v2026.1.3'` |
| 8 | F4: the missing-tag refusal is pinned (AC-2.1) | `raise RefusedTagMissingError(...)` changed to `pass` | FAILED-TO-REFUTE | `1 failed, 43 passed`; `test_publish_refuses_a_tag_origin_does_not_list`: `refused with RefusedNotesError, not RefusedTagMissingError` |
| 9 | F4 variant: the listing read from the clone rather than from origin | `ls-remote --tags origin` changed to `ls-remote --tags .` | FAILED-TO-REFUTE | `4 failed, 40 passed`, the F4 row among them: `refused with GitStepError, not RefusedTagMissingError` |
| 10 | Unmutated baseline | the same command | FAILED-TO-REFUTE | `44 passed` |
| 11 | The new rows are not vacuous | Read of the df5045c diff; Grep of the file for skip, xfail, importorskip, deselect, non-parametrize marks, commented-out tests | FAILED-TO-REFUTE | None found. Every new row asserts its precondition (a stale tracking ref; clone and origin contracts differ; origin does not list the tag) and its outcome (`assert_published_once` or the refusal class), and rows 1 to 9 each fail when their behaviour is removed |
| 12 | The F3 row reaches no network and needs no credential | Read of `run_tool`, `_command_publish`, `WrapperRunner.__init__` and `check_tag_name`; Grep of the three modules for module-level process or network calls | FAILED-TO-REFUTE | See "The command-line row" |
| 13 | CI on df5045c is green, with the named tests passing | `github_wrapper.py wait-run 52568642797` (exit 11 three times, then 0), `get-run`, `get-jobs`, `get-logs` | FAILED-TO-REFUTE | See "CI" |

## The command-line row

`run_tool` runs `[sys.executable, "-X", "sff_test_marker", <worktree>/scripts/framework_release.py, ...]`, with its
working directory under `tmp_path`, `GIT_` variables removed, standard input closed and a 120 s bound. The two cases
stop before any I/O:

- **`publish --tag=v2026.1.3`** is given no `--token-stdin`, so no token file is written. `_command_publish` builds a
  `WrapperRunner`, whose `__init__` only stores two paths, and calls `publish_release`. Its first statement,
  `check_tag_name`, raises `RefusedTagNameError` before any `GitRunner` exists.
  `test_publish_of_a_misnamed_tag_runs_no_git_and_no_forge_call` asserts that this input starts no child process
  (`processes.argvs == []`).
- **`publish` with no `--tag`** exits 2 inside argparse, before any handler runs.

No module-level code in `framework_release.py`, `framework_update_issue.py` or `framework_update_check.py` calls a
process or the network. The only network-related name is `socket.gethostname()`, used inside a function of
`framework_update_check.py`. The `-X sff_test_marker` option adds a second guard: a wrapper started under it refuses
any origin that is not an `sff-test-*` repository.

## CI

Run 52568642797 has head_sha `df5045c2fad821c7b43c9666ea0da60a268d5db5`, event `pull_request` and PR 204. It
concluded `success`, and all nine jobs succeeded: forge-gitlab, the four verify jobs (tests, security, lint,
types), both installer-e2e jobs, forge and report.

- **`forge`:** `collected 57 items` and `57 passed in 701.98s`.
  - `forge_framework_release.py` passed all four tests: `test_a_checked_tag_is_published_once`,
    `test_a_second_publish_changes_nothing`, `test_a_misnamed_tag_publishes_nothing` and
    `test_a_tag_without_trunk_ci_publishes_nothing`.
  - `forge_framework_update.py` passed all five: `test_two_filers_leave_one_open_issue`, `test_hold_stops_take`,
    `test_two_racing_claimers_one_holder`, `test_closed_issue_skips_tag` and `test_forge_facts`.
  - The new wait was exercised: the log shows `Not the releases listing the release of v2026.01.02 yet; the last
    read: []; reading again`, followed by `PASSED`.
  - The second publish was refused with `release 502717935 of v2026.01.02 exists already (draft: false)`.
- **`forge-gitlab`:** `50 passed in 286.21s`. All five tests in `forge_gitlab/forge_framework_update.py` passed.
- **`verify (tests)`:** `testpaths: src/hooks/tests, src/payload/test, test`, `4 workers [8551 items]` and
  `8551 passed in 271.50s`. The `-ra` summary lists no SKIPPED, xfail or deselected test.
  - The 8551 items include `test_framework_release.py`, `test_release_workflow.py` and
    `test_framework_update_issue.py`.
  - 8551 is the 8546 of run 52553548777 plus the five new rows.

## Recorded, not graded

The forge log shows that `repos/list-releases` still lags the create call. The release step's own
`check_no_release` (AC-2.2) reads that same listing, and no test publishes a second time inside the lag window.
`release.yml` runs one publish per tag at a time (a per-tag concurrency group, cancel-in-progress false). There is no
observed duplicate.

## Tree

All nine mutations are restored. The worktree was clean at df5045c before this report was written. This report is
its only untracked file, and nothing was committed.

VERIFIED
