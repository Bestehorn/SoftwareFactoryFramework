# Test architect — design review, iteration 01 (issue #173)

### T1 — The workflow test pins `RELEASE_TAG` as a key, not its value
Severity: B
Location: design.md § Testing Strategy, `test/test_release_workflow.py`
Defect: "with `RELEASE_TAG` its only `env`" fixes the key set, so `RELEASE_TAG: ${{ github.ref }}` (`refs/tags/v…`, refused for every tag) passes; D12 pushes no `release.yml`, so this is the only oracle of which tag the step gets.
Material-because: AC-1.1 ("run the release step for that tag") is not tested.
Proposed-edit: replace "with `RELEASE_TAG` its only `env`" by "whose only `env` is exactly `RELEASE_TAG: ${{ inputs.tag || github.ref_name }}`".

### T2 — No end-to-end check refuses a tag without a trunk CI success
Severity: B
Location: design.md § D12; requirements.md § End-to-end check
Defect: the forge tests reach AC-1.4 only on its passing path; the refusal is proven only against a fake answering canned JSON whatever the query, so a run filter the real API does not apply passes every test. The seed commit has no workflow (`ephemeral.fetch_seed` refuses one), so no run exists for it.
Material-because: AC-1.4 end to end ("no trunk CI success refuses").
Proposed-edit: in D12 Setup, give `v2026.01.01` as message the draft `draft_notes` gives for it at the seed commit; after the misnamed-tag test add "**`test_a_tag_without_trunk_ci_publishes_nothing`** (AC-1.4): `publish_release` for `v2026.01.01`, whose commit no `ci.yml` run built, raises `TrunkCiError` naming that no run is listed; the adapter recorded one `actions/list-workflow-runs` and no `repos/create-release`; the releases are unchanged." In requirements.md § End-to-end check, after "nothing published (AC-1.2)" add "; and runs it for a tag on a commit no trunk CI run built and asserts it fails, nothing published (AC-1.4)".

### T3 — No row shows the computed contract line beating the target's own
Severity: B
Location: design.md § Testing Strategy, `CONTRACT_CASES`
Defect: every row's target message comes from `SOURCE_TAGS` and holds no `Contract:` line, so an implementation that shows the target's `Contract:` line when present (DL-013's rejected "read it, else compute") passes every row.
Material-because: AC-4.2 ("whatever the target's notes hold") is not tested.
Proposed-edit: add to the `CONTRACT_CASES` rows "a target whose message holds `Contract: unchanged since v2026.01.06` while its `src/hooks/CONTRACT_VERSION` differs from `v2026.01.06`'s, asserting `Contract: changed since v2026.01.06`" (`FrameworkSource(tags=...)` already takes the messages).

### T4 — The UB-3 oracle counts step names, not remote git commands
Severity: B
Location: design.md § Testing Strategy, `CONTRACT_CASES` ("one `STEP_LISTING` and one `STEP_NOTES_FETCH`")
Defect: a second fetch under another step name or through `GitRunner.run`, or a fetch that loses `CREDENTIAL_FREE_OPTIONS` or `DEPTH_ONE`, passes; this change edits that fetch's argv, and no test of the module asserts either option (Grep for `credential`, `depth`: no match).
Material-because: UB-3 (credential-free; one listing, one depth-one fetch) is not protected.
Proposed-edit: replace the parenthesis by "among every git command a wrapper around `GitRunner.run` (which `check` calls), monkeypatched, records: exactly one `ls-remote` and one `fetch`, the fetch holding `CREDENTIAL_FREE_OPTIONS` and `DEPTH_ONE` under `framework_update_check.listing_env()` (UB-3)".

### T5 — No named test pins `ci.yml`'s permissions and concurrency
Severity: B
Location: design.md § Acceptance Criteria Mapping, row UB-5
Defect: the four tests named read `ci.yml`'s triggers and jobs; none asserts its `permissions` or `concurrency` (Grep of the four: no such assertion).
Material-because: UB-5 ("holds its triggers, permissions, concurrency and jobs as today") is not protected for two of its parts.
Proposed-edit: append to the `test/test_release_workflow.py` assertions "`ci.yml`, read by the same reader, keeps `permissions` exactly `contents: read` and `concurrency` exactly `group: ci-${{ github.ref }}`, `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`"; add `test/test_release_workflow.py` to row UB-5.

### T6 — The moved-tag case can miss the tag-object half of AC-2.3
Severity: C
Location: design.md § Testing Strategy, AC-2.3 bullet
Defect: a forced new annotated tag on another commit changes object and commit together, so a commit-only check passes.
Proposed-edit: "a new annotated tag on the same commit with another message, pushed with force".

### T7 — One row stands for two rules; "naming that part" has no fixed text
Severity: C
Location: design.md § Testing Strategy, AC-3.2 to AC-3.6 table
Defect: "a marker not followed by a list item" covers D1 rule 5's two lines in one row, so a check of either alone passes; the asserted name is open.
Proposed-edit: split it into "the changes line not followed by a list item" and "the operator line not followed by a list item"; after "naming that part" add "(its `details` entry holds `CHANGES_PREFIX`, `OPERATOR_LINE`, `CONTRACT_PREFIX` or the word order)".

### T8 — A missing tool would be red by collection, not by assertion
Severity: C
Location: design.md § Testing Strategy, `test/test_framework_release.py` ("The tool loaded by path")
Defect: a module-level load of the unwritten tool is a collection error in the red capture.
Proposed-edit: "The tool loaded by path inside each test after an assertion that the file exists, as `test_framework_update_issue.py` `load_script` asserts `MISSING_SCRIPT`; D2's new names asserted as `require` asserts them."

### T9 — D2's unit tests sit outside their module's suite
Severity: C
Location: design.md § Testing Strategy, the `previous_release_tag` property and the `contract_line` table
Defect: both functions live in `src/payload/scripts/framework_update_issue.py` (D3); `testing.md` rule 3 puts a module's tests in its own test module.
Proposed-edit: move both bullets under `src/payload/test/test_framework_update_issue.py`.

### T10 — `assert_ask_body` counts nothing
Severity: D
Location: design.md § D10, third bullet
Defect: it checks only the ask sentence.
Proposed-edit: "`assert_question_body` and the `_assert_question` twins count the question's lines; `assert_update_body` pins the paragraph".

## Coverage

Every fixture the plan extends exists at baf101a; the end-to-end module runs in the `forge` job on its own `sff-test-*` repository and breaks no `module_problems` rule.

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | `test_release_workflow.py` | GAP (T1) |
| AC-1.2 | unit property and example; forge misnamed tag | COVERED |
| AC-1.3 | unit off-trunk, tip, ancestor; forge published once | COVERED |
| AC-1.4 | unit fake-forge cases; forge pass path only | GAP (T2) |
| AC-2.1 | unit success path; forge published once | COVERED |
| AC-2.2 | unit published and draft; forge second publish | COVERED |
| AC-2.3 | unit steps 4 and 9 | COVERED (T6) |
| AC-3.1 | unit lightweight tag | COVERED |
| AC-3.2 | unit table, previous-tag property, draft round trip | COVERED (T7) |
| AC-3.3 | unit table | COVERED (T7) |
| AC-3.4 | `contract_line` table, table rows, `CONTRACT_CASES` | COVERED |
| AC-3.5 | unit table, out of order | COVERED |
| AC-3.6 | unit table | COVERED (T7) |
| AC-4.1 | `NOTES_CASES`; retarget test via `assert_update_body` | COVERED |
| AC-4.2 | `CONTRACT_CASES` with GitLab row; forge update tests, both forges | GAP (T3) |
| UB-1 | `test_one_credential_free_listing`, `test_the_check_fetches_nothing_and_reads_no_credential` | COVERED |
| UB-2 | `NOTES_CASES`, retarget test, unshaped `SOURCE_TAGS` | COVERED |
| UB-3 | `CONTRACT_CASES` step counts | GAP (T4) |
| UB-4 | `assert_update_body`, `assert_question_body`, forge `_assert_question` | COVERED |
| UB-5 | the four tests unedited | GAP (T5) |
| UB-6 | `test_toolchain_integrity.py`; `test_release_workflow.py` manifest check | COVERED |

Verdict: NOT-READY
A=0 B=5 C=4 D=1
