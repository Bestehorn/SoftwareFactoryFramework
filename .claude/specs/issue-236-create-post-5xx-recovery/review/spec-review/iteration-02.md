# Spec review — issue 236 `change.md` — iteration 02 (tier S, combined, delta)

Delta scope: the fix sites of iteration 01's B1, C1 to C6 and D1 (DL-003), and whether those edits introduced an A/B
defect. Text iteration 01 passed is not re-opened.

## Iteration 01 items

- B1 — resolved. § Tests AC-3 now carries "POST 5xx, read-back empty, resend 422, read-back empty: exit 1, two POSTs,
  two read-backs, no request after the second", the raise branch of AC-3's "list exactly one (printed, exit 0) or
  raise `GitHubAPIError`". A third POST or an exit 0 after the empty second read-back fails that row.
- C1 — resolved. AC-4 reads "holding the transport's failure text of the last answer (method, URL, `HTTP
  <status>`)". That is `transport.py` `_failed` ("GitHub API {method} {render_url(url)} failed: HTTP {code}"), the
  message `_http_failure` gives the `GitHubAPIError` the command catches. It carries the URL through `render_url`, and
  `ephemeral.py` `SERVER_ERROR_ANSWER` still matches it.
- C2 — resolved. The § Tests preamble reads "each 5xx row runs over 500, 502, 503, 504 and 599", the same set as
  `test_forge_support.py` `SERVER_ERROR_STATUSES`.
- C3 — resolved. The AC preamble states "`per_page` `GITHUB_MAX_PER_PAGE`". `pulls.py` defines its own
  `GITHUB_MAX_PER_PAGE = 100`, equal to `list_prs.py`'s, so the unqualified name is exact.
- C4 — resolved. The AC-5 row reads "through `_recording_runner` and `_NotedPauses`, the script keyed by `call`'s
  operation id". Both helpers exist in `test_forge_support.py`.
- C5 — resolved, by a different restatement. AC-2 reads "print that listed record as it prints a created one and exit
  0, sending no further request". That bars the extra `pulls/get` C5 named. The row "requests POST then GET" catches
  one.
- C6 — resolved. § Files reads "by `memory_compile.py ledger add` only: ... a superseding `forge fixtures` row
  `--status "promoted #236"` where `search` finds none". `memory_compile.py` accepts `promoted #N` (its `--status`
  check) and has a `search` verb. The row it supersedes is the 2026-12-31 `forge fixtures` row, status `open`.
- D1 — resolved. "(3)" is gone. The AC-4 row reads "`CREATE_ATTEMPTS` POSTs and read-backs". No figure the constant
  owns is left in the spec.

## New findings

No A or B finding. The edits add no acceptance criterion and no requirement: AC-1 to AC-5 and UB-1 to UB-5 keep their
ids. AC-2's "sending no further request" and AC-4's message restate behaviour that iteration 01 already required.

### C1 — the AC-4 row does not pin the `HTTP <status>` form that AC-4 now states
Severity: C
Location: change.md § Tests, AC-4
Defect: the row checks only that stderr is "naming `POST`, the pulls URL, the status and the count". An implementation
that writes "500" without "HTTP " passes that row. It breaks AC-4, and it breaks #215's `create_pull_request`, which
recognises a 5xx only through `SERVER_ERROR_ANSWER` (`\bHTTP 5[0-9]{2}\b`). #215's rows use a scripted runner, not
the product, so they do not catch it.
Proposed-edit: in the AC-4 row, replace "the status" with "`HTTP <status>`". This adds 5 B, and the spec stays under
the 8,000 B cap.

## Coverage (delta)

| Criterion | Row | Can fail | Gap |
|---|---|---|---|
| AC-3 | resend created; resend 422 then one; resend 422 then none | yes | — (B1 closed) |
| AC-4 | every POST 5xx, every read-back empty: the bound, exit 1, the message | yes | the message form (C1) |
| AC-1 | POST 5xx, then GET first, one pause, over 500/502/503/504/599 | yes | — (C2 closed) |

Verdict: READY
CLEAN
