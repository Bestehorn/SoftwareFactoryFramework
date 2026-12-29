# Test architect — tasks review, iteration 01 (issue #173, HEAD 4d7d00d)

## Findings

### TK1 — No row puts ill-shaped notes through `publish_release`, so the release step's refusal (AC-3.6) is untested
Severity: B
Location: tasks.md § Wave 2, T4 ("the `check_notes` table, each `details` entry naming its part, and the valid
message (AC-3.2 to AC-3.6)")
Defect: Every T4 row with a broken message calls `check_notes` directly. Every T4 and T5 row that calls
`publish_release` either has a valid message (the success path, the AC-1.3, AC-1.4, AC-2.2 and AC-2.3 rows, the draft
round trip, all four forge tests) or refuses before D6 step 5 (step 1 name, step 2 lightweight tag). So a
`publish_release` that skips step 5 passes every named row. So does one that passes the message's own `Contract:`
line as `contract` instead of `contract_line(...)`. Both reach `repos/create-release` with ill-shaped notes.
Material-because: AC-3.6 ("THEN the release step SHALL fail, naming the part broken, publishing nothing") and its
§ Correctness Properties oracle ("no create call follows") have no test that fails when the release step lets bad
notes through.
Proposed-edit: in T4, replace "the `check_notes` table, each `details` entry naming its part, and the valid message
(AC-3.2 to AC-3.6)" with "the `check_notes` table, each `details` entry naming its part, and the valid message
(AC-3.2 to AC-3.6); the table's wrong-contract-value message, tagged on a `main` commit whose
`src/hooks/CONTRACT_VERSION` differs from the previous tag's and given to `publish_release` with the fake forge
answering as on the success path → `RefusedNotesError` naming `Contract:`, no `repos/create-release` call (AC-3.6,
§ Correctness Properties)". The success-path answers are required: without them a broken `publish_release` stops at
step 7 or 8, and the row passes without testing step 5.

## Checked, no finding

- **Test-first order.** T1 and T2 come before T3, T4 and T5 before T6, T7 before T8. Each IMPL's `Depends:` names its
  TEST's red capture, or the forge module "written".
- **Red on an assertion.**
  - `src/payload/test/test_framework_update_issue.py` `load_script` asserts `SCRIPT.is_file()`, and `require`
    asserts `hasattr` for each name, inside the test body.
  - `assert_update_body` has two callers, the `NOTES_CASES` test and `test_file_retargets_without_update_pr_and_waits_with_one`.
    T1 changes both.
  - `pytest.MonkeyPatch.context()` already serves `recording_processes`.
  - `test/test_framework_install_ci_job.py` `_layout` loads by path inside the body, as T7 will.
  - The forge modules of T2 and T5 load nothing missing at collection.
- **Waves.** Files are disjoint within each wave. Dependencies point only to earlier waves: T7 needs T5's module, T9
  needs wave 2.
- **E2E.**
  - T5 is collected by `test/forge/pytest.ini` and run by the `forge` job's `--workers 1 test/forge`. T2 runs in
    `forge` and `forge-gitlab`. T10 names the four tests and both jobs.
  - Not capturing red locally follows precedent: issue-95 tasks § Wave 2 ("never run locally against a forge"),
    issue-100 § Wave 3, issue-102 T-3.2.
  - Locally the layout tests collect the modules (`test_the_forge_path_collects_every_forge_test`) and check them
    (`module_problems`, `test_nothing_keeps_a_forge_test_from_running`).
- **Names exist.**
  - Every existing file named exists, from the UB-5 tests to the map readers.
  - So does every symbol T1, T2 and T5 cite: `_assert_update_issue`, `test_two_filers_leave_one_open_issue` (both
    forges), `refuse_distributed_run`, `provision`, `credential_helper_arguments`, `_load_steward`,
    `WorldSpec.host`, `GitRunner.run`.
  - Each new file belongs to its own task.
- **Toolchain.** No task edits a `files` key of `config/toolchain.json`. `.claude/hooks/gate_toolchain_paths.py`
  `_manifest` reads only `files`.
- **UB-4.** The paragraph under `## Releases crossed` leaves the line counts of `assert_question_body` and both forge
  `_assert_question` twins unchanged.
- **T2's literal.** Both forge sources tag one empty commit, so `Contract: unchanged since v2026.01.06` (GitHub) and
  `v2020.02.01` (GitLab) can fail against today's body.

## Coverage

| Criterion | Test task(s) | Status |
|---|---|---|
| AC-1.1 | T7 (`on`, permissions, run command and `env` exact) | COVERED |
| AC-1.2 | T4 property and misnamed example; T5 `test_a_misnamed_tag_publishes_nothing` | COVERED |
| AC-1.3 | T4 off the trunk, tip, ancestor; T5 published once | COVERED |
| AC-1.4 | T4 trunk-CI table and call arguments; T5 published once, `test_a_tag_without_trunk_ci_publishes_nothing` | COVERED |
| AC-2.1 | T4 success path, `origin` tags unchanged; T5 published once | COVERED |
| AC-2.2 | T4 published and draft release; T5 `test_a_second_publish_changes_nothing` | COVERED |
| AC-2.3 | T4 tag moved at `list-releases` and before the fetch | COVERED |
| AC-3.1 | T4 lightweight tag | COVERED |
| AC-3.2 | T1 `previous_release_tag` property; T4 table, draft; T5 | COVERED |
| AC-3.3 | T4 table; T5 | COVERED |
| AC-3.4 | T1 `contract_line` table; T4 table; T5 `changed since v2026.01.01` | COVERED |
| AC-3.5 | T4 table, out of order; T5 | COVERED |
| AC-3.6 | T4 table (`check_notes` only) | GAP (TK1) |
| AC-4.1 | T1 `NOTES_CASES`, retarget test | COVERED |
| AC-4.2 | T1 `CONTRACT_CASES` (contradicting notes, GitLab row), `NOTES_CASES`, retarget; T2 both forges | COVERED |
| UB-1 | existing `test_framework_update_check{,_e2e}.py` unedited in wave 1 green; T10 diff | COVERED |
| UB-2 | T1 unshaped `SOURCE_TAGS` rows | COVERED |
| UB-3 | T1 `CONTRACT_CASES` record of the git commands naming the framework URL | COVERED |
| UB-4 | T1 existing ask and question rows unedited, `assert_update_body` placement; forge `_assert_question` in CI | COVERED |
| UB-5 | T7 `ci.yml` permissions and concurrency; the four tests in wave 3 green; T10 diff | COVERED |
| UB-6 | T7 manifest row; `test_toolchain_integrity.py` in wave 3 green; T10 diff | COVERED |

COVERED 20, GAP 1.

Verdict: NOT-READY
A=0 B=1 C=0 D=0
