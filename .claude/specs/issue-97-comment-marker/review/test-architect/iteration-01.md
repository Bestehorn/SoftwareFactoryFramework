# Test Architect — design review, iteration 01

## Findings

### B1 — No GitLab test can fail if `send` marks the `body` of a record outside the set
Severity: B
Location: design.md § Testing Strategy (`test_gitlab_api_comment_marker.py`) and § Correctness Properties, row UB-1
Defect: The only GitLab UB-1 negative is `issue create --description`, which sends no `body` member, and no GitLab
suite in `src/payload/test/` sends a `body` member through any record but `plan#create-an-issue-note` (the
`issue-comment` case), so a GitLab `send` that marks every record's `body` (the residual records
`plan#create-a-snippet-note`, `plan#create-an-epic-note` and `create#create-a-commit-thread` declare one) passes every
planned test. The GitHub side has `call issues/update -f body=…` for exactly this defect.
Material-because: UB-1 ("every other record `call` sends — SHALL CONTINUE TO carry its text exactly as given") has no
test on GitLab that can fail.
Proposed-edit: In the `test_gitlab_api_comment_marker.py` bullet replace "`issue create --description` unchanged (UB-1)"
with "`issue create --description` and `call plan#create-a-snippet-note -f body=x` (a record outside the set that
declares `body`) send their text unchanged (UB-1)"; in the UB-1 row, after "`call issues/update -f body=X`," insert
"GitLab `call plan#create-a-snippet-note -f body=X`,".

### C1 — `MarkingHost` leaves comments a scenario appends directly unmarked
Severity: C
Location: design.md § Testing Strategy (`test_merge_steward.py`, `MarkingHost`)
Defect: `test_check_handoff_needs_the_landing_and_only_post_deploy_items` appends its `merge-steward: queued PR #n`
lines straight to `issue.comments`, bypassing `issue_comment` and `add_issue`, so on `MarkingHost` those lines stay
unmarked and the re-run does not read `QUEUED_RE` on marked text (the property module still does).
Material-because: clarification; AC-3.3 stays covered by `test/test_comment_marker_properties.py`.
Proposed-edit: After "for every posted and seeded comment" insert ", and each re-run scenario appends
`ms.marked_text(text=…)` where it appends to `issue.comments` directly".

### C2 — AC-1.2's "names the framework" has no literal oracle
Severity: C
Location: design.md § Correctness Properties, row AC-1.2
Defect: "its inner text names the framework" does not say what the assertion compares.
Material-because: clarification of the oracle of AC-1.2.
Proposed-edit: Replace "and its inner text names the framework" with "and its text between `<!--` and `-->`, stripped,
is `software-factory-framework`".

### D1 — AC-2.2 oracle names no baseline
Severity: D
Location: design.md § Correctness Properties, row AC-2.2
Defect: "equals the unmarked call's" names a request the test does not have.
Proposed-edit: Replace "equals the unmarked call's" with "equals the value the call gave".

## Coverage

| Criterion | Test (design) | Kind | Verdict |
|---|---|---|---|
| AC-1.1 | both `*_comment_marker.py` unit modules; `test/test_comment_marker_properties.py` | example + property | COVERED |
| AC-1.2 | `test_github_api_comment_marker.py` marker shape | example | COVERED |
| AC-1.3 | `test_github_api_comment_marker.py`: three texts equal, two copies byte-identical | example | COVERED |
| AC-2.1 | `_comment_issue_cases`, `issue_create_cases` `issue-comment`, both unit modules; property | example + property | COVERED |
| AC-2.2 | both unit modules: `call` of each set id (GitLab without the gated one); literal set; completeness scan | example | COVERED |
| AC-2.3 | both unit modules: already-marked `call`; idempotence property | example + property | COVERED |
| AC-3.1 | `test_merge_steward.py`: `__new__` adapters with a recording `_call`, all four writers | example | COVERED |
| AC-3.2 | same, already-marked text | example | COVERED |
| AC-3.3 | `MarkingHost` re-runs; `last_landing`/`claim_started` examples; reader property over sequences | example + property | COVERED |
| AC-4.1 | `test/forge/forge_subcommands.py` `test_an_issue_round_trip`, `forge_issue_search.py` | forge integration | COVERED |
| AC-4.2 | `test/forge_gitlab/forge_subcommands.py`, `forge_records.py`, `forge_issue_search.py` | forge integration | COVERED |
| AC-4.3 | forge suites: `call markdown/render`, `call plan#render-markdown-content`, `HTMLParser` visible text | forge integration | COVERED |
| AC-4.4 | `forge`, `forge-gitlab` jobs of `.github/workflows/ci.yml` on the pull request | CI | COVERED |
| UB-1 | golden cases; `call issues/update -f body=X`; `issue create --description`; steward payloads | example | GAP (B1, GitLab `call`) |
| UB-2 | GitLab `-F resolved=true` alone; GitHub `send` with `body=None` | example | COVERED |
| UB-3 | golden tables' standard output | example | COVERED |
| UB-4 | `test_github_api_call*.py`, `test_gitlab_api_call*.py` unchanged; gated note exits 2, no request | example | COVERED |
| UB-5 | `MarkingHost` repeat-tick counts (culprit, verdict, red streak, landing) | example | COVERED |
| UB-6 | comment-hit tests of both `forge_issue_search.py` | forge integration | COVERED |

NOT-CLEAN (0 A, 1 B)
NOT-TEST-READY
