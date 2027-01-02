# Spec review — issue 236 `change.md` — iteration 01 (tier S, combined: all lenses)

### B1 — AC-3's raise branch has no test row
Severity: B
Location: change.md § Tests, AC-3
Defect: AC-3 makes the read-back after a resend answered 422 "list exactly one (printed, exit 0) or raise `GitHubAPIError`", but the AC-3 rows cover only the "lists one" outcome. An implementation that sends a third POST, or exits 0, after a 422 and an empty read-back passes every row. This is new product code in `pulls.py` `cmd_create_pr`, not #215's already-tested `ephemeral.py` `_create_recovering` / `_the_one`.
Material-because: AC-3 is not fully tested, which is contract class B (an acceptance criterion not tested).
Proposed-edit: append to § Tests AC-3: "POST 5xx, read-back empty, resend 422, read-back empty: exit 1, two POSTs, two read-backs, no POST after the second."

### C1 — AC-4's message should be the transport's own failure text
Severity: C
Location: change.md § Acceptance criteria, AC-4
Defect: AC-4 says what the message names but not its form. #215's `create_pull_request` recognises a 5xx only through `SERVER_ERROR_ANSWER` (`\bHTTP 5[0-9]{2}\b`, `ephemeral.py` `_server_error`), and only `transport.render_url` (called by `_failed`) redacts a URL's userinfo. A message that rebuilds the URL, or writes "500" without "HTTP", changes #215's exhaustion path (UB-4) and goes around `render_url`.
Proposed-edit: AC-4 "... raise `GitHubAPIError` whose message is the last answer's (`transport._failed`: method, URL, `HTTP <status>`) followed by that count."

### C2 — the 5xx rows do not reach the edges of AC-1's range
Severity: C
Location: change.md § Tests (preamble)
Defect: AC-1 defines a 5xx as 500 to 599, but the rows run only over 500, 502 and 503, so a check of `status_code in {500, 502, 503}` passes them. #215's `test_forge_support.py` `SERVER_ERROR_STATUSES` is (500, 502, 503, 504, 599).
Proposed-edit: "each 5xx row runs over 500, 502, 503, 504 and 599."

### C3 — the read-back's `per_page` is not stated, and the 422 row needs it
Severity: C
Location: change.md § Acceptance criteria (preamble: the read-back)
Defect: `github_wrapper_fixtures.py` `ListRoute` gives every request the same fixed list. The AC-3 row "read-back empty, resend 422, read-back of one" therefore needs a static `GET` route with its replies in order (`Route.reply_to`). `Route.matches` compares the exact query, `per_page` included, and the spec does not state that query. The harness can serve a POST 500 followed by a GET listing (`StaticRouteSpec` plus `ListRouteSpec`); only this ordered sequence needs the exact query.
Proposed-edit: "The read-back is `pulls/list`, every page, with `per_page` `list_prs.GITHUB_MAX_PER_PAGE`, `state` `open`, ..."

### C4 — the AC-5 rows cannot use `_ServerErrorScript` as it stands
Severity: C
Location: change.md § Tests, AC-5
Defect: `test_forge_support.py` `_ServerErrorScript.answer` and `_helper_answers` look answers up by the first argument alone. `create_ephemeral`'s creation and its read-back both start with `call`, so one list of answers would serve both.
Proposed-edit: AC-5 row: "... through `_recording_runner` and `_NotedPauses`, answered by `call`'s operation id (the creation and the read-back share `call`)".

### C5 — a recovered `create-pr` prints a `pull-request-simple`
Severity: C
Location: change.md § Acceptance criteria, AC-2
Defect: in `pulls.md`, "List pull requests" answers `pull-request-simple` while "Create a pull request" answers `pull-request`. The in-repo consumer, `framework_update_issue.py` `create_pull_request` (`_number_of`), reads only `number`. Without this stated, an implementer can add a `pulls/get` to print the full record, and "POST then GET" would not catch it.
Proposed-edit: AC-2 "print the listed record (`pull-request-simple`) as it prints a created one".

### C6 — a ledger row can be promoted only by appending a new row
Severity: C
Location: change.md § Files, `docs/findings-ledger.md`
Defect: `issue-filing-discipline.md` "The findings ledger" allows rows to be written only with `memory_compile.py ledger add`, never by editing the file. `scripts/memory_compile.py` has no way to change a row's status (`ledger add`, `ledger compact` only). The precedent rows (2026-12-26 `github wrapper 5xx`, 2026-12-30 `update paths gate`) promote by appending a superseding row.
Proposed-edit: "`docs/findings-ledger.md`: a row appended with `memory_compile.py ledger add --status "promoted #236"` superseding the `forge fixtures` row of 2026-12-31."

### D1 — the spec carries the constant's value
Severity: D
Location: change.md § Acceptance criteria (preamble); § Tests AC-4
Defect: "`CREATE_ATTEMPTS` (3)" and "three POSTs, three read-backs ... and 3" put into the spec a figure the constant owns (`proportionality.md` "Specs state behaviour, not measurements"). #215 named `SERVER_ERROR_ATTEMPTS` alone.
Proposed-edit: delete "(3)". AC-4 row: "`CREATE_ATTEMPTS` POSTs and as many read-backs, exit 1, stderr naming `POST`, the pulls URL, the status and that count."

## Checked, no finding

- Best practice: `pulls.md` "List pull requests" documents `state`, `head` and `base`, and the registry's `pulls/list` `query_params` include `base`. `list_prs.py` `head_filter` produces GitHub's documented `user:ref-name`. "Create an organization repository" answers 422 on validation (`repos.md`, docs.github.com). `repos/list-for-org` answers `minimal-repository`, which carries `owner.login`, `name`, `private` and `default_branch` (docs.github.com schema), so `_created_record` and the `private` check can read a listed record. `call` reads every page of a link-paged record (`commands/call.py`).
- Security: the read-backs use the command's own `owner`/`repo`, or the constant `TEST_ORGANIZATION`. `_delete_owned`'s guard is unchanged. No new message carries the token (`transport.py` `_build_request` sends it only in a header).
- Standards: `pulls.py` importing `list_prs.head_filter` follows `ci_group.py` importing `ci`. `time` is standard library. `cmd_create_pr` stays the handler that `OPENS_PULL_HANDLERS` names.
- UB-2: an unrouted GET after a golden `create-pr` row fails that row (`FakeGitHub.answer`, `pytest.fail`). `CREATION_FAILURE` is a 422, so `test_no_creation_no_deletion` stays green (UB-4).

## Coverage (test-architect lens)

| Criterion | Row | Can fail | Gap |
|---|---|---|---|
| AC-1 | POST 5xx, then GET first, one pause | yes | range edges (C2) |
| AC-2 | one listed: exit 0, record printed; two: exit 1 naming 2 | yes | — |
| AC-3 | empty, then resend created; resend 422, then one listed | partly | raise branch (B1) |
| AC-4 | every POST 5xx, every read-back empty: bound, exit 1, message | yes | — |
| AC-5 | sibling in the listing; resend; 422 then one; not private | yes | script key (C4) |
| UB-1, UB-3, UB-5 | transport and GitLab suites unedited | yes | — |
| UB-2 | golden `create-pr` rows; new 422 row: one POST, no GET, no pause | yes | — |
| UB-4 | #215 rows, provision and claims rows, new 422 row | yes | — |
| E2E | `forge` and `e2e` jobs, PR run and trunk run | job verdict | a 5xx cannot be provoked (stated) |

No property-based test is owed. AC-1's range is a fixed set of statuses, so an example sweep covers it (C2).

Verdict: NOT-READY
NOT-CLEAN (0 A, 1 B)
