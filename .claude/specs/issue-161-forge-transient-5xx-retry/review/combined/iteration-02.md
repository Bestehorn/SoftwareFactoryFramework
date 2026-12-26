# Combined review, iteration 02 (delta): issue-161-forge-transient-5xx-retry (tier S)

## Iteration-01 findings

- A1 closed. DELETE is named only in the set that is never resent: Ask, AC-3, Tests AC-3, Tests AC-4 (the 500 row) and
  Residuals. The title, AC-1 and Tests AC-1 name GET, HEAD and PUT. No text resends a DELETE, so GitHub
  `commands/claim.py` `_retire_claim_label` sends its DELETE once, as it does today.
- C1 closed. AC-5 names the request's own URL. That is the `url` parameter of both `Transport._send`. GitHub passes it
  to `render_url`; GitLab names it raw, and "as the transport's messages render it" covers both.
- C2 closed. GitLab `Transport._attempt` opens with `timeout=REQUEST_TIMEOUT_SECONDS` and turns every `OSError` into
  `GitLabAPIError`, which is UB-6's "such a failure".
- C3 closed. AC-2 and Tests AC-2 say "requests sent", and "attempts" appears nowhere in the file. See C2 below for the
  condition in the same sentence.
- C4 closed by the second Residuals item.
- C5 closed by the new Tests UB-5 row. `FakeGitHub.uncredentialed_route` (`github_wrapper_fixtures.py`) leaves a
  credentialed request unrouted, and `FakeGitHub.answer` then calls `pytest.fail`, so the row fails on a leak. The
  row asserts only credential absence. Written to catch the transport's error, it passes before T-3 (one storage
  request) and after (two), which matches the Tasks red statement.

## Findings

### B1 — change.md is over the tier-S byte cap
Severity: B
Location: change.md § Ask (the whole artefact)
Defect: `wc -c change.md` reports 8,061 bytes. The tier-S cap for `change.md` is 8,000 bytes, and proportionality.md
says "The caps are hard". Every line is at most 120 columns (lines are LF, ASCII only), so only the size is out of
bounds.
Material-because: unmaintainable-by-rule proportionality.md — over the cap, the artefact goes back to the author
before an implementation wave is dispatched.
Proposed-edit: In the Ask's last sentence, delete ": no create is sent twice, and no delete by name can retire a
label created after a lost answer", which leaves "... and never resend a POST, PATCH or DELETE (DL-002, DL-003,
DL-004)." Residuals, DL-003 and DL-004 already carry that reason. In the Ask's first sentence, delete " and raises
`GitLabAPIError` on any other non-2xx answer"; UB-2 and UB-4 state that behaviour. The two cuts remove 151 bytes,
which leaves room for C1, C2 and D1 (about 26 bytes net) under the cap.

### C1 — AC-5's "never a redirect target's" clause has no row that can fail
Severity: C
Location: change.md § Tests AC-5
Defect: None of the AC-1 rows is redirected, so the request's URL and the URL of the `HTTPError` are the same. A
WARNING built from the error's URL would therefore pass every AC-5 row. On a redirected GitHub GET, that URL is the
storage target, whose query holds a signature (`github_api/transport.py` `Response` docstring). The new UB-5 row is
the one scenario that tells the two URLs apart, and it asserts nothing about the log.
Proposed-edit: Tests AC-5: "`caplog` on the AC-1 rows and the UB-5 redirect row: one WARNING per resend naming
method, own URL, status and retry number."

### C2 — AC-2's "fourth attempt" is open once AC-6 interleaves rate limits
Severity: C
Location: change.md § Acceptance criteria AC-2
Defect: Take a GET answered 429, 502, 502, 502. Its fourth attempt is answered 502, yet AC-1 and AC-6 still owe it a
resend, because only two 5xx retries have been used. The AC-6 row ends in a success, so no row pins this reading.
Proposed-edit: AC-2: "IF the request is answered 502, 503 or 504 a fourth time, THEN the transport SHALL raise ..."
(the rest unchanged).

### D1 — The UB-5 row is GitHub-only, but Tests says every new row runs on both forges
Severity: D
Location: change.md § Tests (preamble), § Tests UB-5
Defect: The preamble says "every new row runs on both forges", but the UB-5 row reads "a GitHub GET redirected to
another origin". GitLab's `CredentialStrippingRedirectHandler` follows a GET as well. `FakeGitLab.script` serves any
exact URL, and `FakeGitLab` records the sent headers, so the row works on GitLab too.
Proposed-edit: Tests UB-5: delete "GitHub " before "GET redirected".

## Delta checks with no finding

- Correctness. Neither transport recognises 502, 503 or 504 as a rate limit: GitHub `RATE_LIMIT_STATUSES` is
  {403, 429}, and GitLab compares the status with 429 only. AC-6 can therefore count the two kinds apart. Both
  transports build a fresh request with the same `data` on every loop pass (GitHub `_build_request`, GitLab
  `_build_request`), so the PUT body and the credential repeat as AC-1 requires. The origin check runs once, before
  the loop, on a URL that never changes. A DELETE that the same-origin 307 re-send (`RESENT_METHODS`) answers with a
  5xx ends inside one `opener.open` and raises under AC-3, as a PATCH already did in iteration 01.
- Tests. `FakeGitLab.serve` and `FakeGitHub` `Route.reply_to` serve their scripted replies in order, so 502, 503,
  504 and then 200 can be scripted for each method. An unscripted 5xx such as 599 reaches urllib's default
  `HTTPError`, so the exhaustive AC-4 row can be implemented.
- Security. No resend changes the destination, and the redirect handler removes the credential again on every hop of
  every attempt.

## Coverage (changed rows only)

| Id | Row | Fails when | Red before T-3/T-4 |
|---|---|---|---|
| AC-1 | GET, HEAD and PUT (with a body): 502, 503, 504, then 200; GET: 503 with Retry-After, then 200 | sleeps are not [2,4,8] / [2]; 4 requests differ | yes |
| AC-3 | POST, PATCH, DELETE and GraphQL, each with 502/503/504 | a 2nd request or any sleep | no (guard) |
| AC-4 | GET with each 5xx outside 502-504; HEAD, PUT, DELETE, POST, PATCH with 500 | a 2nd request or any sleep | no (guard) |
| AC-5 | caplog on the AC-1 rows (+ the UB-5 row per C1) | WARNING count or a field is wrong; target URL logged | yes |
| UB-5 | GitHub GET, cross-origin redirect, 503 then 200 | a credentialed request reaches the storage origin | no (guard) |

Verdict: NOT-READY (A=0, B=1)
