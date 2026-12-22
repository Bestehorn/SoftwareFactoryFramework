# Test Architect — design review, iteration 03 (delta e9b61d1..78dba56)

Iteration-02 B1 is applied as proposed. The AC-2.1 row of Correctness Properties now gives the white-space-only branch
an oracle: `""`, `" "` and `"\n\t"`, on both `comment_marker.py` copies and on `ms.marked_text`. Both unit-module
bullets now post `--body " "` through `comment-issue` and `issue comment` and expect it sent as given. That oracle can
fail. `cmd_comment_issue` refuses only a `None` body (`resolve_body`), GitLab `comment_issue` passes `args.body` as
given, and neither `registry.py` strips a value. So `" "` reaches `send` today, and a `marked_text` without the
`not text.strip()` branch would send `" " + SEPARATOR + MARKER`, which fails both wrapper examples and the three
function examples.

The rest of the delta is a restatement: the requirements Overview, the design Operability, the Security
citations, the D2 docstring bullet, the quick-action residual, and the reflowed D3 and Property text, which keeps
every word. It matches the Glossary "Marked text of T", AC-2.1 to AC-3.2 and the AC-2.3 idempotence oracle, and it
adds no criterion and changes no oracle. Every criterion passed in iteration 02 stays passed.

## Findings

None.

## Coverage

| Criterion | Test (design) | Kind | Verdict |
|---|---|---|---|
| AC-1.1 | both `*_comment_marker.py` unit modules; `test/test_github_api_comment_marker_properties.py` | example + property | COVERED |
| AC-1.2 | `test_github_api_comment_marker.py`: whole match, one `<!--`/`-->`, stripped inner text `software-factory-framework` | example | COVERED |
| AC-1.3 | `test_github_api_comment_marker.py`: three texts equal, copies byte-identical, no package or relative import | example | COVERED |
| AC-2.1 | `_comment_issue_cases`, `issue_create_cases` `issue-comment`, both unit modules (marker counted once); property on non-white-space `T` | example + property | COVERED |
| AC-2.1 white-space branch (Glossary "Marked text of T", DL-004) | both unit modules: `marked_text` examples `""`, `" "`, `"\n\t"`; `comment-issue 1 --body " "` and `issue comment 1 --body " "` send `" "`; property module on both copies and `ms.marked_text` | example + property | COVERED |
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
