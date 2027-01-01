# Test-architect review — tasks, iteration 02 (delta), issue #186

This is a delta pass over DL-019's edits. `tasks.md` is untracked, so `git diff` shows nothing for it. The edits were
checked against the text both iteration-01 lane files quote. The cut regions were checked against the obligations the
criteria and design need. `tasks.md` is 14,977 bytes, under the 15,000 cap.

## Iteration-01 findings

- **test A1: resolved.** 2.2 now has `test_reads_and_pushes_are_unchanged_in_no_commit` accept, for a tracker verb,
  processes that are each `MODE_READ_COMMAND`, and still none for a pull-request verb. The oracle holds against the
  code:
  - `ProcessRecorder` passes every call to the real `subprocess.run`.
  - In a no-commit clone with no root record, C3 step 2 starts only `framework_update_check.common_git_dir`'s
    `REV_PARSE_COMMON_DIR`. `read_mode` and `_recorded_companion` start no process: `_roots` calls
    `framework_settings.framework_roots`, whose docstring says "starts no process".
  - Because the rule is "each", a claims read that also runs `_refuse_no_commit`'s `Clone.at` still passes.
  - The row can still fail: any other process fails it, such as a companion lookup with none bound, or any process
    started by a pull-request verb.
  - Before 2.8 a tracker read starts nothing and the rule still holds, so the row stays in "Passes before", as design
    § Acceptance Criteria Mapping UB-2 says.
  - 2.4's "2.2's first three edits" still means the classification, the UB-1 rows and the marker record. It leaves out
    the new fourth edit, which is what DL-019 intends.
- **DL-019's GitLab judgement: confirmed.** In `test_gitlab_wrapper_no_commit.py`, the `Run` of `Harness.run` records
  no process. `assert_same` compares the exit code, `exchanges`, the steward calls and the log texts naming
  `NO_COMMIT_WORD` or the record, all against a `NO_RECORD` control. C4's steps are C3's, so both runs take step 2
  and then step 1's route, and they send the same requests. The `issue-claim-check` row in `ALLOWED_ARGVS` already goes
  through `Clone.at` and `read_mode` in the no-commit run today, and `assert_same` passes for it, so that import path
  logs nothing the assertion rejects. No GitLab edit is owed.
- **test C1: resolved.** 2.2's red now names the tracker-read rows of
  `test_an_install_without_install_mode_sends_as_before`, on `missing.lookups`. The list is complete:
  `test_a_failing_install_mode_import_refuses_naming_it` has a claims-read branch, and that branch only calls
  `assert_sent_as_the_control` and never counts `failing.raised`. Tracker-read rows written the same way pass before
  2.8. `test_a_committed_record_sends_as_before` asserts only `assert_sent_as_the_control`.
- **test D1 / spec D1: resolved.** 2.7 now reads "C5 turns the row red without it (DL-018)". F.1 step 4 names "only
  design § Files, this spec directory and the ledger files: no toolchain file". No design § Files entry appears in
  `config/toolchain.json` (grep for the test, texts, forge and map entries returned no match).
- **spec C1: resolved.** The wave 1 command gained
  `test/test_{fake_claude,git_hooks,gate_framework_paths_contract,gate_fleet_stop_properties,run_identity_parked}.py`
  and `test/test_framework_settings_readers.py`. The wave 2 command gained
  `test/test_{framework_settings_readers,worktree_install_texts}.py` and `test/test_forge_{support,gitlab_support}.py`.
  All nine files exist (Glob). F.1 step 3 still runs the union of the three wave commands.
- **spec C2: resolved.** The AC-6.1 line in § Every wave carries the restatement word for word.
- **spec D2: resolved.** 2.8's Validates reads "UB-1 to UB-5", which 2.9 copies through "as 2.8". 1.6's Validates reads
  "AC-6.1, AC-7.1, UB-2, UB-6". The Coverage row reads "3.4 (AC-7.1 also 1.6, 3.5)".

## The cuts

- The toolchain-file list: F.1 step 4 keeps its check, which compares the diff with design § Files, and the § Every
  wave bullet still forbids toolchain edits. No obligation was lost.
- The duplicated forge bullet and the E2E line: § Final still names the end-to-end test, through 3.2 and 3.3, which
  name `test_a_companion_session_writes_only_the_companion_and_one_pull_request` and both
  `forge_companion_session.py` modules. It still names the `forge` and `forge-gitlab` jobs, the `sff-test-*`
  create and delete, and "No human step". That matches requirements § E2E and design § E2E. 3.2 and 3.3 still say their
  red is none locally.
- F.1 steps 5 to 7 keep the ledger routing of both § Residuals, Q001's routing, `tmp/` emptied, one push and the
  bounded wait. They still require every job `success`, the E2E test passed and not skipped on both forges, 2.7's row
  in both `installer-e2e` legs, one-push repair, the verifier and the delta review.

## New findings

None. The edits add no criterion, requirement or mechanism.

## Coverage

| Criterion | TEST task(s) | IMPL task(s) | Status |
|---|---|---|---|
| AC-1.1 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-1.2 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-1.3 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-2.1 | 2.1 to 2.4 | 2.8, 2.9 | COVERED |
| AC-3.1 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-3.2 | 1.1 (Hypothesis); 2.1, 2.3 | 1.4, 2.8, 2.9 | COVERED |
| AC-4.1 | 3.1 | 3.6 | COVERED |
| AC-4.2 | 1.2 (Hypothesis); 2.6 | 1.5, 2.11 | COVERED |
| AC-5.1 | 1.2; 2.5; 2.7 (both `installer-e2e` legs, F.1 step 6) | 1.5, 2.10 | COVERED |
| AC-6.1 | 1.3 | 1.6 | COVERED |
| AC-7.1 | 3.1 | 1.6, 3.4, 3.5 | COVERED |
| AC-7.2 | 3.1 | 3.4 | COVERED |
| AC-7.3 | 3.1 | 3.6 | COVERED |
| AC-8.1 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-9.1 | 3.2, 3.3 (CI `forge`, `forge-gitlab`; F.1 step 6) | 3.7, 3.8, 2.8, 2.9 | COVERED |
| UB-1 | 1.1, 2.2, 2.4 | 1.4, 1.5, 2.8 to 2.11 | COVERED |
| UB-2 | 2.2 (the A1 row restated), 2.4 to 2.6, 3.1 | 1.6, 2.8 to 2.11, 3.4, 3.5 | COVERED |
| UB-3 | 2.1, 2.3, 2.6 | 2.8, 2.9, 2.11 | COVERED |
| UB-4 | 2.1, 2.3 (passes before) | 2.8, 2.9 | COVERED |
| UB-5 | 2.2, 2.4 | 2.8, 2.9 | COVERED |
| UB-6 | 3.1 | 1.6, 3.5 | COVERED |

COVERED 21, GAP 0. Iteration-01 findings: 7 of 7 resolved (test A1, C1, D1; spec C1, C2, D1, D2). New findings: 0 A,
0 B, 0 C, 0 D.

Verdict: READY
