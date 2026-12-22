# Test Architect — design review, iteration 04 (delta 78dba56..4fe8de2)

The delta in the spec artefacts is `requirements.md` `## Residuals` only. `design.md` and `tasks.md` have no diff
over the range. The new block is ten bullet lines and restates the old one. No criterion id, test name or oracle
changed:

- The first residual still lists issue, PR and MR descriptions, snippets and `approve-pr` as unmarked. That matches
  UB-1 and its oracles (`issue create --description`, `call plan#create-a-snippet-note -f body=X`, `approve-pr`).
- The quick-action residual dropped the sentence that the comment marker line is not a quick action. No AC or UB
  relies on it, and AC-4.2 posts a plain body.
- The unclosed-fence residual dropped "the forge suites post a plain body". That was a note, not an oracle. AC-4.3's
  oracle is the `HTMLParser` visible text of the rendering, which is unchanged.
- The consumer residual dropped its parenthesised list. The Overview still names claim records, the board and answer
  acceptance as out of scope, so the scope boundary is the same.

Every criterion that passed in iteration 03 still passes.

## Findings

None.

## Coverage

| Criterion | Test (design) | Kind | Verdict |
|---|---|---|---|
| AC-1.1 | both `*_comment_marker.py` unit modules; `test/test_github_api_comment_marker_properties.py` | example + property | COVERED |
| AC-1.2 | `test_github_api_comment_marker.py`: whole match, one `<!--`/`-->`, stripped inner text `software-factory-framework` | example | COVERED |
| AC-1.3 | `test_github_api_comment_marker.py`: three texts equal, copies byte-identical, no package or relative import | example | COVERED |
| AC-2.1 | `_comment_issue_cases`, `issue_create_cases` `issue-comment`, both unit modules (marker counted once); property on non-white-space `T` | example + property | COVERED |
| AC-2.1 white-space branch (Glossary "Marked text of T") | both unit modules: `marked_text` of `""`, `" "`, `"\n\t"`; `comment-issue 1 --body " "` and `issue comment 1 --body " "` send `" "`; property module on both copies and `ms.marked_text` | example + property | COVERED |
| AC-2.2 | both unit modules: `call` of each set id (GitLab without the gated one), other values equal the call's; literal set; completeness scan | example | COVERED |
| AC-2.3 | both unit modules: already-marked `call`; idempotence property | example + property | COVERED |
| AC-3.1 | `test_merge_steward.py`: `__new__` adapters, recording `_call`, all four writers, marker once | example | COVERED |
| AC-3.2 | same, already-marked text | example | COVERED |
| AC-3.3 | `MarkingHost` re-runs (direct `issue.comments` appends marked by the test); `last_landing`/`claim_started` examples; reader property | example + property | COVERED |
| AC-4.1 | `test/forge/forge_subcommands.py` `test_an_issue_round_trip`, `forge_issue_search.py` | forge integration | COVERED |
| AC-4.2 | `test/forge_gitlab/forge_subcommands.py`, `forge_records.py`, `forge_issue_search.py` | forge integration | COVERED |
| AC-4.3 | `call markdown/render`, `call plan#render-markdown-content`; `HTMLParser` data over `feed` and `close` | forge integration | COVERED |
| AC-4.4 | `forge`, `forge-gitlab` jobs of `.github/workflows/ci.yml` on the pull request | CI | COVERED |
| UB-1 | golden cases; `call issues/update -f body=X`; GitLab `call plan#create-a-snippet-note -f body=X`; `issue create --description`; steward payloads | example | COVERED |
| UB-2 | GitLab `-F resolved=true` alone; GitHub `send` with `body=None` | example | COVERED |
| UB-3 | golden tables' standard output | example | COVERED |
| UB-4 | `test_github_api_call*.py`, `test_gitlab_api_call*.py` unchanged; gated note exits 2, no request | example | COVERED |
| UB-5 | `MarkingHost` repeat-tick counts (culprit, verdict, red streak, landing) | example | COVERED |
| UB-6 | comment-hit tests of both `forge_issue_search.py` | forge integration | COVERED |

CLEAN
TEST-READY
