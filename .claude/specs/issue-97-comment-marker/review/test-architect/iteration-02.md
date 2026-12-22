# Test Architect — design review, iteration 02 (delta e142ca1..e9b61d1)

Iteration-01 B1, C1, C2 and D1 are applied as proposed; the delta contradicts no criterion that passed.

## Findings

### B1 — No planned test can fail if `marked_text` marks a white-space-only text (DL-004)
Severity: B
Location: design.md § Correctness Properties, row AC-2.1; § Testing Strategy (both unit modules)
Defect: The white-space branch of D1's `marked_text` (requirements.md Glossary "Marked text of T", DL-004) has no
oracle. The AC-2.1 property now ranges only over texts that hold a non-white-space character, the AC-2.3 idempotence
property holds whether `" "` is marked or not, and no wrapper or steward example posts a white-space-only body. So a
`comment_marker.py` (both copies) or an `ms.marked_text` that returns `text + SEPARATOR + MARKER` for `""` or `" "`,
which is the rule iteration 01 specified, passes every planned test.
Material-because: regression — today `cmd_comment_issue` (`resolve_body` gives `None` only when no body is given) and
GitLab `comment_issue` send a white-space-only body as given, DL-004 keeps that behaviour, and no test protects it or
the Glossary's "Every writer produces the same marked text of a given T" for the steward's separate copy on that domain.
Proposed-edit: In the AC-2.1 row, after "`marked_text` gives that" insert "; for any `T` made only of white space
(`str.isspace`), `""` included, both `comment_marker.py` copies' `marked_text` and `ms.marked_text` give `T`, and
`comment-issue --body " "` and `issue comment 1 --body " "` send `" "`". In the `test_github_api_comment_marker.py`
bullet replace "`comment-issue`, and `call` of each id" with "`comment-issue` (with `--body " "` sent as given), and
`call` of each id"; in the `test_gitlab_api_comment_marker.py` bullet replace "`issue comment`;" with "`issue comment`
(with `--body " "` sent as given);".

## Coverage

| Criterion | Test (design) | Kind | Verdict |
|---|---|---|---|
| AC-1.1 | both `*_comment_marker.py` unit modules; `test/test_github_api_comment_marker_properties.py` | example + property | COVERED |
| AC-1.2 | `test_github_api_comment_marker.py`: whole match, one `<!--`/`-->`, stripped inner text `software-factory-framework` | example | COVERED |
| AC-1.3 | `test_github_api_comment_marker.py`: three texts equal, copies byte-identical, no package or relative import | example | COVERED |
| AC-2.1 | `_comment_issue_cases`, `issue_create_cases` `issue-comment`, both unit modules (marker counted once); property on non-white-space `T` | example + property | COVERED |
| AC-2.2 | both unit modules: `call` of each set id (GitLab without the gated one), other values equal the call's; literal set; completeness scan | example | COVERED |
| AC-2.3 | both unit modules: already-marked `call`; idempotence property | example + property | COVERED |
| AC-3.1 | `test_merge_steward.py`: `__new__` adapters, recording `_call`, all four writers, marker once | example | COVERED |
| AC-3.2 | same, already-marked text | example | COVERED |
| AC-3.3 | `MarkingHost` re-runs (direct `issue.comments` appends marked by the test); `last_landing`/`claim_started` examples; reader property | example + property | COVERED |
| AC-4.1 | `test/forge/forge_subcommands.py` `test_an_issue_round_trip`, `forge_issue_search.py` | forge integration | COVERED |
| AC-4.2 | `test/forge_gitlab/forge_subcommands.py`, `forge_records.py`, `forge_issue_search.py` | forge integration | COVERED |
| AC-4.3 | `call markdown/render`, `call plan#render-markdown-content`; `HTMLParser` data over `feed` and `close` | forge integration | COVERED |
| AC-4.4 | `forge`, `forge-gitlab` jobs of `.github/workflows/ci.yml` on the pull request | CI | COVERED |
| UB-1 | golden cases; `call issues/update -f body=X`; GitLab `call plan#create-a-snippet-note -f body=X` (not gated, declares `body`); `issue create --description`; steward payloads | example | COVERED |
| UB-2 | GitLab `-F resolved=true` alone; GitHub `send` with `body=None` | example | COVERED |
| UB-3 | golden tables' standard output | example | COVERED |
| UB-4 | `test_github_api_call*.py`, `test_gitlab_api_call*.py` unchanged; gated note exits 2, no request | example | COVERED |
| UB-5 | `MarkingHost` repeat-tick counts (culprit, verdict, red streak, landing) | example | COVERED |
| UB-6 | comment-hit tests of both `forge_issue_search.py` | forge integration | COVERED |
| Glossary white-space branch (DL-004) | none | — | GAP (B1) |

NOT-CLEAN (0 A, 1 B)
NOT-TEST-READY
