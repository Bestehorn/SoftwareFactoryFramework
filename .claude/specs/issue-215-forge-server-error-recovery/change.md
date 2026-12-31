# Change: a GitHub 5xx to a forge fixture's creation or teardown delete no longer fails the run

Tier: S. Kind: BUGFIX. Layer: `test/forge/`, never the shipped transport (DL-001). E2E: the `forge` job.

## User Prompts

> /auto-work

The operator's (`prompts.md`).

> two CI runs of this repository's `ci` workflow red on the `forge` job for one root cause, neither change touching
> `test/forge/` or the wrapper

Issue #215's ask.

## Ask

GitHub answered HTTP 500 to a forge fixture's `create-pr` and `create-issue` POSTs and to the teardown's repository
`DELETE` (runs 52869929623 and 52873764461, attempts 1 to 3); the product transport raises on that first answer (#161
AC-3, AC-4), so the `forge` job went red on changes touching neither `test/forge/` nor the wrapper. A lone 5xx to
one of these calls shall not fail a forge run, and no recovery shall leave a second pull request.

## Acceptance criteria

A "5xx answer" is a product-wrapper exit `WRAPPER_API_FAILURE` whose standard error matches `SERVER_ERROR_ANSWER` (an
`HTTP 5xx` status in the `ERROR:` line the wrapper's `_run_command` writes from `transport._failed`'s message).
`SERVER_ERROR_ATTEMPTS` bounds the creations or deletions one call sends; a pause of `SERVER_ERROR_PAUSE_SECONDS`,
through the module's `time`, precedes every read-back and every resent deletion.

The helpers of `test/forge/ephemeral.py` share one loop: `create_pull_request` sends `create-pr` with its head, base,
title and body, read back by `list-prs --head <head>`; `create_issue` sends `create-issue` and its caller's options,
read back by `issue list --state all` (no pull requests; each item the `issue` `issues/create` answers,
`docs/api-reference/github/rest/issues.md`) kept to its caller's `title` (for `--title-file`, `QUOTED_TITLE`), unique
in its repository (run id, `uuid4` hex, branch or module literal).

- AC-1: WHEN a helper's creation gets a 5xx answer, the helper SHALL send its read-back before anything else.
- AC-2: WHEN that read-back lists exactly one, the helper SHALL answer it and send no further creation; IF it fails or
  lists more than one, THEN the helper SHALL raise `ForgeCommandError`.
- AC-3: WHEN that read-back lists none and fewer than `SERVER_ERROR_ATTEMPTS` creations were sent, the helper SHALL
  resend the same creation and answer what a successful one prints; a `create-pr` resend answered 422 SHALL get one
  more read-back, which SHALL list exactly one or raise `ForgeCommandError`.
- AC-4: WHEN `delete_ephemeral`'s `call repos/delete` gets a 5xx answer and fewer than `SERVER_ERROR_ATTEMPTS` were
  sent, it SHALL resend it.
- AC-5: WHEN any such deletion exits `WRAPPER_API_FAILURE` with `NOT_FOUND_ANSWER` on standard error,
  `delete_ephemeral` SHALL count the repository deleted and raise nothing.
- AC-6: IF `SERVER_ERROR_ATTEMPTS` invocations got a 5xx answer (for a helper, each read-back listing none), THEN the
  call SHALL send no further creation or deletion and SHALL raise `ForgeCommandError` naming the last `ERROR:` line
  (method, URL, status) and that count.
- AC-7: Every `create-pr` and `create-issue` of `test/forge/` SHALL go through its helper with the arguments and title
  its site sends today, its assertions on the answer kept.

## Unchanged behaviour

- UB-1: The transport's resends and rate-limit retries SHALL CONTINUE TO behave as #161 left them: no file under `src/`
  changes.
- UB-2: A label `DELETE` SHALL CONTINUE TO be sent once (#161 DL-004).
- UB-3: A 4xx that is not a rate limit SHALL CONTINUE TO raise on the first answer: a first creation answered 4xx, or a
  deletion answered a 4xx other than 404, raises `ForgeCommandError` after one invocation, with no read-back and no
  pause.
- UB-4: `delete_ephemeral` SHALL CONTINUE TO send nothing for `created=None`, to refuse another target unsent, and to
  send one deletion that succeeds; `delete_leftover`, `sweep_leftovers` and `create_ephemeral` SHALL NOT change.
- UB-5: `test/forge_gitlab/`, its offline tests and the `forge-gitlab` job SHALL CONTINUE TO run unchanged.

## Files

- `test/forge/ephemeral.py`: the three constants, the four commands' argument constants, the two helpers,
  `delete_ephemeral`'s resend and 404, the docstrings.
- The AC-7 sites, through `_support()` (new in `forge_claim_race` and `forge_collaboration`): `forge_issue_search`
  `_pull_request`, `_create_issue`, `_quote_bearing_issue`; `forge_merge_steward` `_create_change`, `_create_issue`;
  `forge_subcommands`' pull-request and issue round trips; `forge_framework_update_ask._create_update_pull`;
  `forge_claim_race._fresh_issue`; `forge_collaboration.test_issue_and_reaction_records`;
  `forge_framework_update._create_issue`.
- `test/test_forge_support.py`: the rows of Tests, and its docstring.
- `test/test_forge_suite_layout.py`: the AC-7 row.

## Tests

Example tests, no network, in `test/test_forge_support.py`, through `_recording_runner` and `_NotedPauses`. The helper
rows run for both helpers; the AC-3 and AC-4 rows run over every 5xx status, the others answer 500.

- AC-1, AC-2: a creation answered 5xx, the read-back listing it: recorded creation, read-back; one pause; it is
  answered (for `create_issue`, beside an issue of another title). A failed read-back, and one listing two, raise
  `ForgeCommandError`, nothing sent after it.
- AC-3: a creation answered 5xx, the read-back empty, the resend succeeds: recorded creation, read-back, creation, the
  creations equal; one pause; the printed answer. A `create-pr` resend answered 422, then a listing of one: it is
  answered.
- AC-4: a deletion answered 5xx, then success: two equal deletions, one pause, no raise.
- AC-5: a deletion answered 404, and one answered 5xx then 404: no raise, no deletion after the 404.
- AC-6: every creation answered 5xx with every read-back empty, and every deletion answered 5xx:
  `SERVER_ERROR_ATTEMPTS` 5xx answers; `ForgeCommandError` holding `POST` or `DELETE`, the URL, status and count.
- AC-7: the layout test parses each `test/forge/forge_*.py` with `ast`: none holds `create-pr` or `create-issue`
  outside a docstring, and each Files site calls its helper.
- UB-1, UB-2: `src/payload/test/test_github_api_transport.py` unedited and green; the PR's diff names no `src/` file.
- UB-3: each helper's creation answered 422, and a deletion answered 403: one invocation, no read-back, no pause,
  `ForgeCommandError`; the `DELETION_FAILURE` provision case unedited.
- UB-4: the existing teardown, `created=None` and sweep tests, unedited.
- UB-5: `test/test_forge_gitlab_support.py` and `test/test_forge_gitlab_layout.py` unedited; `forge-gitlab` green.
- E2E: the `forge` job of the PR's and the merged trunk's `ci` runs drives both helpers and the teardown on
  `sff-test-*` repositories; a 5xx cannot be provoked on github.com, so the AC rows prove the recovery.

## Tasks

Wave 1 (red: T-1, T-2; then green: T-3, T-4; one commit). Red: every T-1 and T-2 row but UB-3's deletion row.

- [ ] T-1 TEST: the AC-1 to AC-6 and UB-3 rows. Files: `test/test_forge_support.py`. Validates: AC-1 to AC-6, UB-3.
- [ ] T-2 TEST: the AC-7 row. Files: `test/test_forge_suite_layout.py`. Validates: AC-7.
- [ ] T-3 IMPL: the two helpers and the teardown's resend. Files: `test/forge/ephemeral.py`. Validates: AC-1 to AC-6,
  UB-3, UB-4.
- [ ] T-4 IMPL: the call sites. Files: `test/forge/forge_{issue_search, merge_steward, subcommands,
  framework_update_ask, claim_race, collaboration, framework_update}.py`. Validates: AC-7.

## Residuals

- Other POSTs of the suite (`comment-issue`, `call` creations, GraphQL mutations) still fail on a 5xx; none is
  observed failing.
- A lagging issue listing after a 5xx that did create the issue can still leave a second issue.
- The GitLab forge suite takes no such recovery; only GitHub answered 500.
- The shipped transport still raises on a 5xx to a POST or DELETE; its create commands read nothing back (DL-001).
- Routing: one findings-ledger row, no issue.
