# Combined review, iteration 01: issue-161-forge-transient-5xx-retry (tier S)

## Findings

### A1 — A resent DELETE can retire another claimer's GitHub claim label
Severity: A
Location: change.md § Ask; § Acceptance criteria AC-1, AC-3; § Tests AC-1, AC-3
Defect: AC-1 resends a DELETE answered 502/503/504. GitHub `issues/delete-label` (`DELETE /repos/{owner}/{repo}/labels/{name}`, sent by `github_api/commands/claim.py` `_retire_claim_label`) deletes by NAME, and `sff-claim-<N>` is the cross-host claim lock ("A claim is live exactly while its claim label exists", claim.py module docstring). When the first DELETE landed and only its answer was lost (the case `github_wrapper_fixtures.CREATE_ANSWER_LOST` models for creates), another claimer's `issues/create-label` can succeed during the 2/4/8 s wait, and the resend then deletes that live claim. Today's single DELETE cannot reach a successor's label, because the name cannot be created while it exists. The GitLab claim deletes by id to prevent exactly this (`gitlab_api/commands/issue.py` `_retire_claim_label`: "so a label created after that read is not the one deleted").
Material-because: wrong-behaviour. The transport deletes a label its caller never read, which breaks issue #101's claim exclusivity; today the same 502 only fails the release.
Proposed-edit: Take DELETE out of the resent set. Ask: "Make both transports resend a request whose method is GET, HEAD or PUT (idempotent: RFC 9110 sections 9.2.1 and 9.2.2) when it is answered 502, 503 or 504, a bounded number of times, and never resend a POST, PATCH or DELETE". AC-1: "WHEN a GET, HEAD or PUT request is answered ...". AC-3: "WHEN a POST, PATCH or DELETE request, GraphQL's included, ...". Tests AC-1: "each of the three methods (PUT with a body)". Tests AC-3: "a REST POST, a PATCH, a DELETE and a GraphQL query". Residuals, add: "A DELETE answered 5xx still fails the call: GitHub deletes a label by name, so a resent `issues/delete-label` could retire a claim label created after the lost answer." DL-002 records the observed 502s on GET and PUT only, so the ask is still met.

### C1 — AC-5 does not say which URL when the 5xx came from a redirect target
Severity: C
Location: change.md § Acceptance criteria AC-5
Defect: When a GitHub `download` is redirected to a storage host, the `HTTPError` carries the target URL, whose query holds a storage signature (`github_api/transport.py` `Response` docstring). UB-3 checks only for the token, so it would not catch a warning that names that URL.
Proposed-edit: AC-5: "... naming the method, the request's own URL (never a redirect target's) as the transport's messages render it, the status and the retry number."

### C2 — UB-6 leaves the GitLab per-attempt timeout implicit
Severity: C
Location: change.md § Unchanged behaviour UB-6
Defect: A GitLab attempt that runs past `REQUEST_TIMEOUT_SECONDS` raises inside `Transport._attempt` as an `OSError` (`URLError(socket.timeout)`, the `send-timed-out` case of `test_gitlab_api_ci.py` `no_response_params`). A gateway that holds the connection past that limit therefore never reaches the client as a 504 and is not resent. The spec never names the timeout, which leaves an implementer free to start retrying it.
Proposed-edit: UB-6, append: "; a GitLab attempt that exceeds `REQUEST_TIMEOUT_SECONDS` is such a failure."

### C3 — AC-2's "number of attempts" is ambiguous once AC-6 interleaves rate limits
Severity: C
Location: change.md § Acceptance criteria AC-2
Defect: When rate-limited answers come in between, "the number of attempts" can mean every request sent or only the requests answered 502/503/504. The AC-2 rows have no rate limit, so neither reading is pinned.
Proposed-edit: AC-2: "... that status and the number of requests sent."

### C4 — Residual: a resent PUT whose first attempt landed is answered for the new state
Severity: C
Location: change.md § Residuals
Defect: RFC 9110 section 9.2.2 says a repeat has "the same intended effect, even if the original request succeeded, though the response might differ". For example, `pulls/merge` documents 405, 409 and 422 answers (docs/api-reference/github/rest/pulls.md "Merge a pull request"), and each raises under UB-2. Such a call fails as it does today, only with another status.
Proposed-edit: Residuals, add: "A resent PUT whose first attempt landed gets the answer for the new state (RFC 9110 section 9.2.2); it raises under UB-2 when the endpoint refuses the repeat."

### C5 — No row pins the credential on a resend after a cross-origin redirect's 5xx
Severity: C
Location: change.md § Tests UB-3, UB-5
Defect: Both transports build a fresh request on every attempt (GitHub `Transport._build_request`, "A fresh request per attempt"; GitLab `_build_request` inside the `_send` loop), always to the original URL, and the redirect handler strips the credential again on each hop. The resend is therefore safe by construction, but no test row exercises it.
Proposed-edit: Tests UB-5, append: "; a GET redirected to another origin that answers 503, then the success: no request to that origin carries the credential on either attempt (GitHub `FakeGitHub.uncredentialed_route`)."

## Coverage (test-architect lens)

| Id | Row | Fails when | Red before T-3/T-4 |
|---|---|---|---|
| AC-1 | 4 methods: 502, 503, 504, then 200; GET: 503 with Retry-After, then 200 | sleeps not [2,4,8] / [2]; not 4 identical requests; not the 200 | yes |
| AC-2 | GET and PUT, four 5xx | wrong class, status_code, message, sleeps or count | yes |
| AC-3 | POST, PATCH, GraphQL x 502/503/504 | a 2nd request or any sleep | no (guard) |
| AC-4 | GET x 5xx outside 502-504; 5 methods x 500 | a 2nd request or any sleep | no (guard) |
| AC-5 | caplog on the AC-1 rows | WARNING count is not the resend count; a field is missing | yes |
| AC-6 | GET: rate limits and three 502s, interleaved | counters shared; early raise | yes |
| UB-1 | the named rate-limit tests, plus AC-6 | today's waits or bounds change | no |
| UB-2 | GitHub error and non-integer tests (count == 1, no sleep); GitLab error-shape test (no sleep; a 2nd request hits `FakeGitLab.serve`'s AssertionError) | retry or wait on a 4xx | no |
| UB-3 | the token is in no message or record, in every new row | the token leaks | no |
| UB-4 | `details` in the AC-2 rows, plus the existing error rows | `details` change | AC-2 rows yes |
| UB-5 | the existing redirect and 307 tests of both modules | handler behaviour changes | no |
| UB-6 | the open raises (precedents: `_answer_with_no_response` in test_github_api_graphql_only.py, `no_response_params` in test_gitlab_api_ci.py) | a resend or a sleep | no |

Every test, fixture and double that Tests names exists under that name: `FakeGitHub.route`, `FakeGitLab.script`, both `RecordingSleep`, `test_a_rate_limit_is_waited_out_and_retried`, `test_spent_retries_raise_naming_the_limit`, `test_an_error_status_raises_with_the_documented_body` (with `500-not-json`), `test_a_non_integer_rate_limit_header_raises_without_retry`, `test_429_*` (3 tests), `test_a_raw_body_answered_429_is_retried` and `test_error_shape_raises_gitlab_api_error`. No other suite scripts a 502/503/504 on a GET, HEAD, PUT or DELETE: the two `BAD_GATEWAY` cases are GraphQL POSTs and `CREATE_ANSWER_LOST` is a POST. The red expectation in Tasks is correct.

Verdict: NOT-READY (A=1, B=0)
