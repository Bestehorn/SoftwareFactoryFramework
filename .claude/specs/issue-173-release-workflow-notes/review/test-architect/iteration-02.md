# Test architect — design review, iteration 02 (issue #173, delta baf101a..7f81659)

## Iteration-01 findings

- **T1 RESOLVED.** design.md § Testing Strategy, `test/test_release_workflow.py`: "whose only `env` is exactly
  `RELEASE_TAG: ${{ inputs.tag || github.ref_name }}`". `WorkflowReader` keeps a plain `${{ }}` scalar as a string,
  so `${{ github.ref }}` fails the test.
- **T2 RESOLVED.** D12 Setup: "`v2026.01.01` on the seed commit, its message the draft `draft_notes` gives for it
  there", plus `test_a_tag_without_trunk_ci_publishes_nothing`. requirements.md § End-to-end check: "runs it for a tag
  on a commit no trunk CI run built". Steps 2 to 6 pass for that tag: P is None both when it is drafted and when it is
  published, and the seed is an ancestor of the trunk. `ephemeral.fetch_seed` refuses a seed that holds a workflow,
  and the literal `ci.yml` filters `branches` only, so the real API lists no run for `head_sha=<seed>`. A dropped
  `head_sha` filter would publish the tag and fail the test.
- **T3 RESOLVED.** The `CONTRACT_CASES` row "a target whose message holds `Contract: unchanged since v2026.01.06` while
  its `src/hooks/CONTRACT_VERSION` differs … (asserting `Contract: changed since v2026.01.06`)". `SOURCE_TAGS` makes
  `v2026.01.06` the target's previous tag, so an implementation that reads the notes renders `unchanged` and fails.
- **T4 RESOLVED (corrected form, DL-019).** "among every git command a monkeypatched wrapper around `GitRunner.run`
  (which `check` calls) records, … those naming the framework URL are exactly one `ls-remote` and one `fetch`, each
  holding `CREDENTIAL_FREE_OPTIONS` under `framework_update_check.listing_env()`, the fetch also `DEPTH_ONE`". The
  code backs it:
  - `GitRunner.check` calls `self.run`.
  - Only `crossed_tags` and `release_notes` pass `url` to the runner; `read_trunk`, `remote_branch_tip` and the
    branch steps name the project's remote, which the harness `World` keeps apart from the source path.
  - `LISTING_ARGUMENTS` opens with `CREDENTIAL_FREE_OPTIONS`.
  - `listing_env()` is a pure function of `os.environ`, so an equality oracle is stable.
  - A second framework fetch, or one that loses either option or the env, fails.
- **T5 RESOLVED.** "`ci.yml`, read by the same reader, keeps `permissions` exactly `contents: read` and `concurrency`
  exactly `group: ci-${{ github.ref }}`, `cancel-in-progress: ${{ github.event_name == 'pull_request' }}` (UB-5)",
  and the UB-5 row names `test/test_release_workflow.py`. `.github/workflows/ci.yml` holds exactly those values. The
  comment inside `concurrency` is not significant to the reader, and `ci.yml` already parses in the existing layout
  tests.
- **T6 RESOLVED.** "a new annotated tag on the same commit with another message, pushed with force".
- **T7 RESOLVED.** The changes and operator rows are split, and the `details` entry holds `CHANGES_PREFIX`,
  `OPERATOR_LINE`, `CONTRACT_PREFIX` or the word `order`.
- **T8 RESOLVED.** "loaded by path inside each test after an assertion that the file exists, as
  `test_framework_update_issue.py` `load_script` asserts `MISSING_SCRIPT`". Both names exist in
  `src/payload/test/test_framework_update_issue.py`.
- **T9 RESOLVED.** The `previous_release_tag` property and the `contract_line` table now sit under
  `src/payload/test/test_framework_update_issue.py`, which already imports Hypothesis. The AC-3.2 to AC-3.6 mapping
  row matches.
- **T10 RESOLVED.** D10: "`assert_question_body` and the forge `_assert_question` twins count the question's lines;
  `assert_update_body` pins the paragraph".

## New findings

### T11 — The token tests no longer reach `publish --token-stdin`
Severity: C
Location: design.md § Testing Strategy, `test/test_framework_release.py`, the token bullet
Defect: The restated bullet tests `token_file` alone. No test reaches D8's command-line half: the empty-line
refusal, and `main` running D6 inside `token_file(root=root, token=token)`. The iteration-01 bullet ("removes it after
a publish and after a refusal") did reach it. D12 never calls `main`, and the static test pins only the YAML. So a
`main` that skips `token_file`, or writes its own file, passes every test.
Proposed-edit: append to the bullet "; `main` with `publish --token-stdin` and an empty standard input exits 1 before
any git call, and with a token runs `publish_release` inside `token_file` given its `root` and that token (both
monkeypatched and recording, so no file is written)".

The restated token cases are falsifiable. A `finally` around the exclusive create deletes an existing file, and
"its bytes are unchanged" then fails. Every case runs under `tmp_path`, and the permission bits are asserted in CI's
`verify` job (`ubuntu-latest`). The `v**` oracle is read by `parse_flow` as `['v**']`. The new forge test runs in the
`forge` job (`test/forge/pytest.ini` `forge_*.py`), on its own `sff-test-*` repository. The test token's existing
Actions write (`docs/forge-suite.md`) covers its runs listing.

## Coverage

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | `test_release_workflow.py`: `v**`, dispatch input, permissions, exact `RELEASE_TAG` env | COVERED |
| AC-1.2 | unit property and example; forge misnamed tag | COVERED |
| AC-1.3 | unit off-trunk, tip, ancestor; forge published once | COVERED |
| AC-1.4 | unit fake-forge cases; forge published once; forge `test_a_tag_without_trunk_ci_publishes_nothing` | COVERED |
| AC-2.1 | unit success path; forge published once | COVERED |
| AC-2.2 | unit published and draft; forge second publish | COVERED |
| AC-2.3 | unit steps 4 and 9, same-commit re-tag | COVERED |
| AC-3.1 | unit lightweight tag | COVERED |
| AC-3.2 | unit table (changes rows split); `previous_release_tag` property; draft round trip | COVERED |
| AC-3.3 | unit table (operator rows split) | COVERED |
| AC-3.4 | `contract_line` table; `check_notes` contract rows; `CONTRACT_CASES` | COVERED |
| AC-3.5 | unit table, out of order | COVERED |
| AC-3.6 | unit table, `details` entry names the part | COVERED |
| AC-4.1 | `NOTES_CASES`; retarget test via `assert_update_body` | COVERED |
| AC-4.2 | `CONTRACT_CASES` with contradicting-notes and GitLab rows; forge update tests, both forges | COVERED |
| UB-1 | `framework_update_check.py` unedited; its existing suite | COVERED |
| UB-2 | `NOTES_CASES`, retarget test, unshaped `SOURCE_TAGS` | COVERED |
| UB-3 | `CONTRACT_CASES` record of the git commands naming the framework URL | COVERED |
| UB-4 | `assert_question_body`, forge `_assert_question` twins, `assert_ask_body` unedited; `assert_update_body` | COVERED |
| UB-5 | the four tests unedited; `test_release_workflow.py` `ci.yml` permissions and concurrency | COVERED |
| UB-6 | `test_toolchain_integrity.py`; `test_release_workflow.py` manifest check | COVERED |

COVERED 21, GAP 0.

Verdict: READY
A=0 B=0 C=1 D=0
