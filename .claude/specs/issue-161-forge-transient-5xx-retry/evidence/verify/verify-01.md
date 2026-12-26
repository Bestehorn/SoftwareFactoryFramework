# Verify 01: issue #161 (tier S), HEAD 19013e9 on origin/main 5ec976d

Worktree `.claude/worktrees/issue-161`. `git status --porcelain` printed nothing before the work, and `git diff --exit-code -- src/` exited 0 after it.

## Procedure

| Step | Command | Result |
|---|---|---|
| 1 Suite | `github_wrapper.py ci runs --sha 19013e9b3c5ef71863bd56969a243f9a2bc87372` | `{"runs": [], "cut": null}`: no CI run yet, so the suite verdict is PENDING (the PR's run) |
| 1 Paired | `run_tests.py` on both transport test modules | `487 passed` before mutation, `487 passed` after restore |
| 2 Mutants | `tmp/mutants.py` under `suite_semaphore.py run`, one mutant at a time, `run_tests.py <paired module>` | 54 applied, 52 killed, 2 survived (V1-1, V1-3) |
| 3 Vacuity | Grep for skip, xfail, deselect, `assert True`, commented-out tests or asserts; `git diff 5ec976d..19013e9 -- src/payload/test/` for removed lines | No hit. Three lines removed: two `typing` imports and one rewrapped line of the GitLab module docstring. No removed line inside a test. Every UB test that change.md names is present and unedited |
| 4 Red | `python .claude/hooks/red_for_right_reason.py evidence/red-wave-1.txt` | `OK: failure is a genuine assertion/property falsification.` (`70 failed, 417 passed`, each failure an `AssertionError`) |
| 5 Coverage | `run_tests.py --coverage --cov-branch` on both modules | No line inside a diff hunk is missed. GitHub misses 723 and GitLab 945-948, both the unchanged `ValueError` handlers |

## Mutants

Each failure in a killed mutant is an assertion. The count of `E   AssertionError` lines equals the failed count, except the 6 legacy UB-2 rows `test_error_shape_raises_gitlab_api_error`, which fail on `Failed: DID NOT RAISE GitLabAPIError`. Row keys:
- R1: resent until the success (AC-1, AC-5)
- RA: the GitLab `Retry-After` row
- R2: the fourth answer raises (AC-2)
- R3: POST/PATCH/DELETE/GraphQL (AC-3)
- R4: other 5xx (AC-4)
- R5: redirect answered 503 (AC-5)
- U5: GitLab redirect credential row
- R6: counted apart (AC-6)
- R7: no answer (UB-6)
- U3: GitLab no-secret row
- E: legacy error rows

GitHub, 211 rows:

| Mutant | Failed | Rows |
|---|---|---|
| POST / PATCH / DELETE added to resent methods | 6 / 3 / 3 | R3 |
| PUT dropped / HEAD dropped | 5 / 5 | R1, R2 |
| 500 added / any 500-599 | 4 / 100 | R4, E `500-not-json` |
| 504 dropped | 8 | R1, R2 |
| backoff (2,4,8,16) four retries | 3 | R2 |
| backoff (2,4) two retries | 19 | R1, R2, R6 |
| waits (1,2,4) / constant 2 | 24 / 19 | R1, R2, R6 (R5) |
| integer `Retry-After` honoured | 2 | R1 retry-after seconds, zero |
| one shared counter | 4 | R6 |
| a limit also counts a 5xx / a 5xx also counts a limit | 3 / 3 | R6 |
| a limit resets the 5xx count | 2 | R6 |
| **a 5xx resets the limit count** | **0, survived** | V1-1 |
| WARNING names `error.url` (redirect target) | 2 | R5 |
| **spent error names `error.url`** | **0, survived** | V1-3 |
| spent raises `GitHubRateLimitError` | 3 | R2 |
| spent `status_code=503` / `details=None` | 2 / 2 | R2 |
| spent message says 3 requests | 3 | R2 |
| WARNING demoted to DEBUG | 17 | R1, R5 |
| `URLError` resent | 3 | R7 |
| `Authorization` logged at DEBUG on resend | 24 | UB-3 asserts of R1, R2, R5, R6 |

GitLab, 276 rows:

| Mutant | Failed | Rows |
|---|---|---|
| POST / PATCH / DELETE added | 6 / 3 / 3 | R3 |
| PUT dropped / HEAD dropped | 15 / 12 | R1, R2 / R1 |
| 500 added / any 500-599 | 3 / 99 | R4 |
| 504 dropped | 24 | R1, R2 |
| four retries / two retries | 15 / 44 | R2, U3 / R1, R2, R6 |
| waits (1,2,4) / constant 2 | 46 / 44 | R1, R2, RA, R5, R6 / R1, R2, R6 |
| `retry_seconds` (reads `Retry-After`) | 1 | RA |
| shared counter; each kind counts the other; each kind resets the other | 2 each | R6 |
| WARNING names `HTTPError.url` | 1 | R5 |
| spent raises `GitLabRateLimitError` / message says 3 requests / `details=None` | 6 / 6 / 6 | R2 |
| spent `status_code=502` | 4 | R2 (the 2 rows ending on 502 cannot tell) |
| WARNING demoted to DEBUG | 38 | R1, RA, R5 |
| `OSError`/`HTTPException` turned into a 503 answer | 5 | R7 |
| `_checked` lets error statuses through | 117 | R3, R4, E |
| credential logged at DEBUG on resend | 58 | R1, R2, RA, R5, U5, R6, U3 |

## Findings

- V1-1 REFUTED (AC-6 and the UB-1 bound, GitHub rows):
  - The mutant adds `retries.rate_limit = 0` after each 5xx resend in `_transient_wait`, and all 211 rows still pass.
  - `test_rate_limits_and_502s_are_counted_apart` scripts exactly `RATE_LIMIT_MAX_RETRIES` limits with a constant 7-second wait. Neither the waits nor the bound can show a reset. Under the mutant a GET waits out up to 12 limits, against today's 3.
  - The product code resets nothing (`_Retries`, `_rate_limit_wait`, `_transient_wait`). What is refuted is the claim that a row pins AC-6 on GitHub.
  - GitLab's equivalent mutant is killed, because its 429 waits depend on the count.
  - Missing: a GitHub row where limits with a 5xx between them exceed `RATE_LIMIT_MAX_RETRIES` and must raise `GitHubRateLimitError`.
- V1-2 REFUTED (AC-2, GitHub):
  - `_transient_failure` names the constant `TRANSIENT_MAX_RETRIES + 1`, not the number of requests sent.
  - The probe `tmp/test_probe_161.py` (discarded after the run) sends a GET answered by one rate limit and then four 502s. It was sent 5 times and raised the plain `GitHubAPIError` (both assertions passed), but the message reads `... failed: HTTP 502; still a transient server error after 4 requests`.
  - The same probe on GitLab passes: its message names `sent`, which is 5.
  - No AC-2 row mixes in rate limits.
- V1-3 not refuted (a coverage note): the spent-error mutant that names `error.url` survives, because no AC-2 row reaches the spent error through a redirect. The code passes the request's own `url` (`_transient_wait` calls `_transient_failure(url=url)`), and AC-2 does not name a redirect.
- V1-4 not refuted (security note):
  - GitLab's new WARNING prints the request URL as given, as the 429 `_wait` and every `GitLabAPIError` message already do.
  - Five `verify` job-artifact operations declare a `job_token` QUERY parameter. No shipped command fills it: Grep finds `job_token` only under `families/`.
  - So the WARNING adds no new kind of exposure. UB-3 covers the configured token and the credential header, and no new message or log contains a header value.

## Security lens

A resend opens no path for the token to leave its origin:
- **Origin check.** Both `_send` loops check the origin of `url` against `allowed_origin` / `destination` before the loop. Every resend rebuilds the request from that same `url` and credential (`_build_request(url=url, ...)`), never from `HTTPError.url` or a `Location`.
- **Redirects.** Each attempt passes through the unchanged `CredentialStrippingRedirectHandler`:
  - GitHub strips the credential on a cross-origin hop. Its same-origin 307 re-send covers PATCH/DELETE only, and those are never resent. urllib refuses a PUT redirect.
  - GitLab follows GET/HEAD only and strips the credential on a cross-origin hop. A PUT redirect raises a 3xx error, which is not transient.
- **Rows.**
  - The GitHub storage-redirect row routes storage with `uncredentialed_route`, where a credentialed request is a `pytest.fail`, and asserts `[BEARER, None] * 2`.
  - The GitLab row `test_a_redirect_answered_503_never_carries_the_credential_to_the_other_origin` covers the same case.
  - Both credential-logging mutants are killed.

Tree restored: `git diff --exit-code -- src/` exited 0, and `git status --porcelain` printed nothing. Nothing committed or pushed.

Verdict: REFUTED V1-1 V1-2
