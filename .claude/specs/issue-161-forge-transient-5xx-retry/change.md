# Change: the forge transports resend a GET, HEAD or PUT answered 502, 503 or 504

Tier: S. Kind: BUGFIX. E2E: the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml`, on the PR and the
merged trunk run, drive every changed request path through the product wrappers against `sff-test-*` repositories; a
5xx cannot be provoked on a real forge, so the unit rows of Tests prove the retry path.

## User Prompts

> The product forge wrappers fail a request on the first HTTP 5xx from the forge.

Issue #161, its ask.

> /auto-work

Operator, 2026-12-26: the instruction that started this run (`prompts.md`).

## Ask

`Transport._send` in `src/payload/scripts/github_api/transport.py` retries only what `_rate_limit_of` recognises (a 403
or 429 with rate headers); the one in `src/payload/scripts/gitlab_api/transport.py` retries only a 429. Sporadic 502s
from api.github.com and gitlab.com have failed the `forge` and `forge-gitlab` CI jobs (runs 51616354579, 51937037639,
51939646843, 51941613638). Make both transports resend a GET, HEAD or PUT (idempotent: RFC 9110 sections 9.2.1 and
9.2.2) answered 502, 503 or 504, a bounded number of times, and never resend a POST, PATCH or DELETE (DL-002, DL-003,
DL-004).

## Acceptance criteria

Each criterion binds both forges' `Transport` and every request it sends through `_send`.

- AC-1: WHEN a GET, HEAD or PUT request is answered 502, 503 or 504, the transport SHALL send the same request
  again (method, URL, body, headers, credential), at most 3 times, waiting 2, 4 and 8 seconds before the first, second
  and third resend through its injected `sleep`, whatever `Retry-After` the answer carries, and SHALL return the first
  success answer.
- AC-2: IF the request is answered 502, 503 or 504 a fourth time, THEN the transport SHALL raise its forge's API error
  (`GitHubAPIError`, `GitLabAPIError`; not the rate-limit subclass) with `status_code` the last answer's status and a
  message naming the method, the URL, that status and the number of requests sent.
- AC-3: WHEN a POST, PATCH or DELETE request, GraphQL's included, is answered with any 5xx, the transport SHALL raise on
  that first answer, having sent the request once and waited for nothing.
- AC-4: WHEN a request of any method is answered a 5xx other than 502, 503 and 504, a 500 included, the transport SHALL
  raise on that first answer, having sent the request once and waited for nothing.
- AC-5: WHEN the transport resends after a 502, 503 or 504, it SHALL log exactly one WARNING record for that resend,
  naming the method, the request's own URL (never a redirect target's) as the transport's messages render it, the
  status and the retry number.
- AC-6: WHEN one request receives both rate-limited answers and 502, 503 or 504 answers, the transport SHALL count the
  two kinds apart: a rate-limited answer uses no 5xx retry, and a 5xx answer uses no rate-limit retry.

## Unchanged behaviour

- UB-1: Rate limits SHALL CONTINUE TO be recognised, waited, bounded and raised exactly as today: GitHub
  `_rate_limit_of`, `RATE_LIMIT_MAX_RETRIES`, `GitHubRateLimitError`; GitLab a 429, `RATE_LIMIT_MAX_RETRIES`,
  `retry_seconds` with `BACKOFF_BASE_SECONDS`, `GitLabRateLimitError`.
- UB-2: A 4xx answer that is not a rate limit SHALL CONTINUE TO raise on the first answer, sent once, with no wait.
- UB-3: Exception messages and log records SHALL CONTINUE TO carry no token and no credential header value, on a
  resend and once the retries are spent.
- UB-4: The transports SHALL CONTINUE TO raise only the existing error classes, with `status_code` the answer's status
  and `details` as today (GitHub the parsed JSON error body, else `None`; GitLab the raw body).
- UB-5: The GitHub same-origin 307 re-send (`RESENT_METHODS`, `ResentRequest`) and both forges'
  `CredentialStrippingRedirectHandler` SHALL CONTINUE TO behave as today.
- UB-6: A request that gets no HTTP answer (GitHub `URLError`; GitLab `OSError`, `http.client.HTTPException`) SHALL
  CONTINUE TO raise on the first failure, without a resend; a GitLab attempt that exceeds `REQUEST_TIMEOUT_SECONDS` is
  such a failure.

## Files

The two transports (`Transport._send`, its constants, the docstrings) and their two test modules, named in Tasks.

## Tests

Example tests on each module's fake host (`FakeGitHub.route`, `FakeGitLab.script`) and `RecordingSleep`; every new row
runs on both forges.

- AC-1: each of the three methods (PUT with a body) answered 502, 503 and 504 in turn, then a success: the success is
  returned, the sleeps are 2, 4, 8, the four requests repeat method, URL, body and credential; a GET answered one
  503 carrying `Retry-After`, then a success: one sleep of 2.
- AC-2: a GET and a PUT answered four 5xx: the exact error class, `status_code` the last status, the message naming
  method, URL, status and 4 requests sent; sleeps 2, 4, 8; four requests.
- AC-3: a REST POST, a PATCH, a DELETE and a GraphQL query, each answered 502, 503 and 504: one request, no sleep,
  the error.
- AC-4: a GET answered each status from 500 to 599 outside 502, 503, 504 (exhaustive over the domain), and HEAD, PUT,
  DELETE, POST and PATCH answered 500: one request, no sleep, the error; GitHub's `500-not-json` row stays.
- AC-5: `caplog` on the AC-1 rows and the UB-5 redirect row: one WARNING per resend naming method, own URL, status
  and retry number.
- AC-6: a GET answered `RATE_LIMIT_MAX_RETRIES` rate-limited answers and three 502s, interleaved, then a success: the
  success is returned, the rate-limit waits are today's, the 5xx waits 2, 4, 8.
- UB-1: the existing rate-limit tests, unedited (GitHub `test_a_rate_limit_is_waited_out_and_retried`,
  `test_spent_retries_raise_naming_the_limit`; GitLab `test_429_*`, `test_a_raw_body_answered_429_is_retried`), and
  the AC-6 row.
- UB-2: GitHub `test_an_error_status_raises_with_the_documented_body` and
  `test_a_non_integer_rate_limit_header_raises_without_retry`; GitLab `test_error_shape_raises_gitlab_api_error`;
  all unedited.
- UB-3: every new row asserts the token is in no raised message and no captured log record.
- UB-4: the AC-2 rows assert `details`; the existing error rows, unedited.
- UB-5: the existing redirect and 307 tests of both modules, unedited; a GET redirected to another origin that
  answers 503, then the success: no request to that origin carries the credential (`FakeGitHub.uncredentialed_route`).
- UB-6: a GET whose open raises a connection failure: one request, no sleep, the forge's API error.

## Tasks

Wave 1 (red: T-1, T-2; then green: T-3, T-4; one commit). Red: the AC-1, AC-2, AC-5 and AC-6 rows fail on an
assertion (today one request, no sleep, the 5xx raised; a row catches the transport's error, so the red is an assertion,
not an exception); the AC-3, AC-4 and UB rows pass before and after.

Every task validates AC-1 to AC-6 and UB-1 to UB-6.

- [ ] T-1 TEST: the GitHub rows of Tests. Files: `src/payload/test/test_github_api_transport.py`.
- [ ] T-2 TEST: the GitLab rows of Tests. Files: `src/payload/test/test_gitlab_api_transport.py`.
- [ ] T-3 IMPL: the 5xx retry of the GitHub `Transport._send`. Files: `src/payload/scripts/github_api/transport.py`.
- [ ] T-4 IMPL: the 5xx retry of the GitLab `Transport._send`. Files: `src/payload/scripts/gitlab_api/transport.py`.

## Residuals

- A POST (GraphQL queries included) or a DELETE answered 5xx still fails the call, as the `forge-gitlab` POST issues
  and POST merge_requests 502s did. A create needs a per-endpoint read-back (DL-001); a resent GitHub
  `issues/delete-label` could retire a claim label created after the lost answer (DL-004).
- A resent PUT whose first attempt landed gets the answer for the new state (RFC 9110 section 9.2.2); it raises under
  UB-2 when the endpoint refuses the repeat (`pulls/merge` 405, 409, 422).
