# Change: a GitHub 5xx to `create-pr` or to a forge repository creation no longer fails the run

Tier: S. Kind: BUGFIX. Layer: the product `create-pr` command and `test/forge/ephemeral.py`'s `create_ephemeral`,
never the transport (DL-001). E2E: the `forge` and `e2e` jobs.

## User Prompts

> /auto-work

The operator's (`prompts.md`).

> two CI runs in this session failed because GitHub answered HTTP 500 to a POST. Both times a re-run of the failed
> jobs was needed.

Issue #236's ask.

## Ask

GitHub answered HTTP 500 to three POSTs in three CI runs: the product `create-pr` that `framework_update_issue.py mode
auto` sends (run 53242525812, the settings branch left with no PR), and `create_ephemeral`'s `call
repos/create-in-org` for a run's repository (run 53257777794) and for a claims repository (run 53261110760). The
transport raises a 5xx to a POST on its first answer (#161), and #215 gave only the fixtures' `create_pull_request`
and `create_issue` a read-back. One 5xx to either creation shall fail neither a product command nor a forge setup, and
no recovery shall create a second record.

## Acceptance criteria

For `create-pr` (`github_api/commands/pulls.py` `cmd_create_pr`): a "5xx answer" is a `GitHubAPIError` of its
`pulls/create` whose `status_code` is 500 to 599. `CREATE_ATTEMPTS` bounds the POSTs one `create-pr` sends; a pause
of `CREATE_RECOVERY_PAUSE_SECONDS`, through the module's `time`, precedes every read-back. The read-back is
`pulls/list`, every page, with `state` `open`, `base` the command's base, `per_page` `GITHUB_MAX_PER_PAGE` and `head`
`list_prs.head_filter` of the origin's owner and the head (a head that already holds `:` is sent as given).

- AC-1: WHEN `create-pr`'s POST gets a 5xx answer, the command SHALL send its read-back before any other request.
- AC-2: WHEN that read-back lists exactly one pull request, `create-pr` SHALL print that listed record as it prints a
  created one and exit 0, sending no further request; IF it lists more than one, THEN `create-pr` SHALL raise
  `GitHubAPIError` naming the count.
- AC-3: WHEN that read-back lists none and fewer than `CREATE_ATTEMPTS` POSTs were sent, `create-pr` SHALL resend the
  same POST and print what a successful one answers; a resend answered 422 SHALL get one more read-back, which SHALL
  list exactly one (printed, exit 0) or raise `GitHubAPIError`.
- AC-4: IF `CREATE_ATTEMPTS` POSTs got a 5xx answer, each read-back listing none, THEN `create-pr` SHALL send nothing
  more and raise `GitHubAPIError` holding the transport's failure text of the last answer (method, URL, `HTTP
  <status>`) and that count.
- AC-5: WHEN `create_ephemeral`'s creation gets a 5xx answer (`SERVER_ERROR_ANSWER`), it SHALL recover through #215's
  `_create_recovering`, read back by `call repos/list-for-org --path org=<TEST_ORGANIZATION>` kept to the records
  whose `name` is its name, a resend answered 422 (`VALIDATION_ANSWER`) read back once more; `_created_record` and the
  `private` check SHALL apply to whichever record it answers, so `provision` and `claims_repository` get exactly one
  repository of that name.

## Unchanged behaviour

- UB-1: The transport's resends and rate-limit retries SHALL CONTINUE TO behave as #161 left them: `transport.py`
  unchanged.
- UB-2: A first `create-pr` answer that is 4xx SHALL CONTINUE TO raise at once, with no read-back and no pause; a
  successful first POST SHALL CONTINUE TO be the only request sent.
- UB-3: Every other product POST (`create-issue`, `call` creations, GraphQL) SHALL CONTINUE TO raise on a first 5xx.
- UB-4: #215's `create_pull_request`, `create_issue` and teardown recovery, `sweep_leftovers` and `delete_ephemeral`
  SHALL CONTINUE TO behave as they do; a first creation answered 4xx SHALL CONTINUE TO raise `ForgeCommandError`
  at once; a non-private answer SHALL CONTINUE TO raise `ForgeSetupError` carrying the record.
- UB-5: The GitLab wrapper, `test/forge_gitlab/` and the `forge-gitlab` job SHALL CONTINUE TO run unchanged.

## Files

- `src/payload/scripts/github_api/commands/pulls.py`: `cmd_create_pr`'s recovery, its constants, the docstrings.
- `test/forge/ephemeral.py`: `create_ephemeral` through `_create_recovering`, its read-back arguments and name
  filter, the docstrings of `create_ephemeral`, `provision`, `claims_repository` and the #215 section.
- `src/payload/test/test_github_api_create_pr_recovery.py` (new): the `create-pr` rows.
- `test/test_forge_support.py`: the `create_ephemeral` rows.
- `docs/findings-ledger.md`, by `memory_compile.py ledger add` only: the Residuals rows, and a superseding `forge
  fixtures` row `--status "promoted #236"` where `search` finds none.

## Tests

No network. The `create-pr` rows run the product entry script against the fake GitHub host of
`github_wrapper_fixtures.py`, `time.sleep` of `pulls` replaced by a recorder; each 5xx row runs over 500, 502, 503,
504 and 599.

- AC-1, AC-2: a POST answered 5xx, the read-back listing the pull request: requests POST then GET, one pause, exit 0,
  the listed record printed. A read-back listing two: exit 1 naming 2, no request after it. A failed read-back: exit 1.
- AC-3: POST 5xx, read-back empty, resend created: two equal POSTs, exit 0, the created record printed. POST 5xx,
  read-back empty, resend 422, read-back of one: exit 0, it printed. POST 5xx, read-back empty, resend 422, read-back
  empty: exit 1, two POSTs, two read-backs, no request after the second.
- AC-4: every POST 5xx, every read-back empty: `CREATE_ATTEMPTS` POSTs and read-backs, exit 1, stderr naming `POST`,
  the pulls URL, `HTTP <status>` and the count.
- AC-5 (`test/test_forge_support.py`, through `_recording_runner` and `_NotedPauses`, the script keyed by `call`'s
  operation id): the creation answered 500 and
  the listing holding its repository beside another name: one creation, one read-back, its record answered. The
  creation 500, the listing without it, the resend created: two equal creations. The resend 422, then a listing of
  one: it is answered. A listed record that is not private raises `ForgeSetupError` carrying it.
- UB-1, UB-3, UB-5: `test_github_api_transport.py` and the GitLab suites unedited and green.
- UB-2: the golden rows `create-pr/exit-0/*` and `create-pr/exit-1/validation-failed` unedited and green; a 422 first
  answer in the new module: one POST, no GET, no pause.
- UB-4: #215's rows and the provision and claims rows unedited and green; a first creation answered 422: one
  invocation, no read-back, `ForgeCommandError`.
- E2E: the `forge` job (`forge_framework_update_ask.py` `test_mode_opens_a_settings_pr` drives `mode auto`'s
  `create-pr`; every forge test provisions through `create_ephemeral`) and the `e2e` job on the PR's and the merged
  trunk's `ci` runs; a 5xx cannot be provoked on github.com, so the AC rows prove the recovery.

## Tasks

Wave 1 (red: T-1, T-2; then green: T-3, T-4; one commit).

- [x] T-1 TEST: the `create-pr` rows. Files: `src/payload/test/test_github_api_create_pr_recovery.py`. Validates:
  AC-1 to AC-4, UB-2.
- [x] T-2 TEST: the `create_ephemeral` rows. Files: `test/test_forge_support.py`. Validates: AC-5, UB-4.
- [x] T-3 IMPL: `cmd_create_pr`'s recovery. Files: `src/payload/scripts/github_api/commands/pulls.py`. Validates: AC-1
  to AC-4, UB-2, UB-3.
- [x] T-4 IMPL: `create_ephemeral` through `_create_recovering`. Files: `test/forge/ephemeral.py`. Validates: AC-5,
  UB-4.

## Residuals

- `create-issue`, `comment-issue`, the other `call` creations and GraphQL mutations still fail on a first 5xx; none is
  observed failing.
- The GitLab wrapper and `mr create` take no such recovery; only GitHub answered 500.
- A pull request list lagging behind a 5xx that did create the pull request can leave the resend's 422, read back
  once more; a second lag raises rather than opening a second pull request.
- Routing: findings-ledger rows, no issue.
