# Test architect — tasks review, iteration 02 (issue #173, HEAD 6521140, delta from 4d7d00d)

## Iteration 01 findings

### TK1 — RESOLVED
T4 now carries the proposed edit verbatim, after "and the valid message (AC-3.2 to AC-3.6)": "the table's
wrong-contract-value message, tagged on a `main` commit whose `src/hooks/CONTRACT_VERSION` differs from the previous
tag's and given to `publish_release` with the fake forge answering as on the success path → `RefusedNotesError` naming
`Contract:`, no `repos/create-release` call (AC-3.6, § Correctness Properties)".

The row can fail against both broken implementations TK1 named:
- Design § D6 runs step 5 (notes) before steps 6 to 9. A `publish_release` that skips step 5 passes step 6, because
  the tag is on `main`. It passes step 7 on the success-path `list-workflow-runs` answer, and steps 8 and 9. Step 10
  then calls `repos/create-release`, and the row fails.
- An implementation that passes the message's own `Contract:` line as `contract` passes `check_notes`. It reaches the
  same create call, and the row fails.
- The commit's `CONTRACT_VERSION` differs from the previous tag's, so `contract_line` gives a "changed since" line.
  The expected refusal therefore depends on step 5 using `contract_line(...)`. This is design § D6 step 5 and the
  § Correctness Properties AC-3.6 oracle "no create call follows".

## New findings in the delta

None at A or B. I checked each edit:
- **T1 and UB-1.** T1's `Validates:` now names UB-1. Its oracle is the two existing `framework_update_check` modules,
  unedited and run in wave 1's green. Those modules fail if the check stops using one credential-free listing. T1's
  `Files:` is still only `src/payload/test/test_framework_update_issue.py`, so wave 1's files stay disjoint. The
  Coverage row for UB-1 and the wave 1 "Green adds" sentence say the same thing.
- **T10 diff scope.** "The files of T1 to T10" now admits `docs/findings-ledger.md`, the file T10's own ledger rows
  write. Before, T10's own step would have been a deviation from its check. UB-1, UB-5 and UB-6 are still excluded by
  name.
- **T9.** "No criterion (§ D11)" still holds. The requirements' Scope does name "the release procedure", and the
  checking readers are unchanged.
- **No scope added.** The delta adds no AC or UB id. The new T4 row tests AC-3.6 against the oracle § Correctness
  Properties already gives, so it is not a new requirement.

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
| AC-3.4 | T1 `contract_line` table; T4 table and the `publish_release` wrong-contract row; T5 | COVERED |
| AC-3.5 | T4 table, out of order; T5 | COVERED |
| AC-3.6 | T4 table (every part named); T4 `publish_release` wrong-contract row, no create call | COVERED |
| AC-4.1 | T1 `NOTES_CASES`, retarget test | COVERED |
| AC-4.2 | T1 `CONTRACT_CASES` (contradicting notes, GitLab row), `NOTES_CASES`, retarget; T2 both forges | COVERED |
| UB-1 | T1: existing `test_framework_update_check{,_e2e}.py` unedited in wave 1 green; T10 diff | COVERED |
| UB-2 | T1 unshaped `SOURCE_TAGS` rows | COVERED |
| UB-3 | T1 `CONTRACT_CASES` record of the git commands naming the framework URL | COVERED |
| UB-4 | T1 existing ask and question rows unedited, `assert_update_body` placement; forge `_assert_question` in CI | COVERED |
| UB-5 | T7 `ci.yml` permissions and concurrency; the four tests in wave 3 green; T10 diff | COVERED |
| UB-6 | T7 manifest row; `test_toolchain_integrity.py` in wave 3 green; T10 diff | COVERED |

COVERED 21, GAP 0.

Verdict: READY
A=0 B=0 C=0 D=0
