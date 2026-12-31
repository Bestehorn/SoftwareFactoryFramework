# Spec review: issue-215-forge-server-error-recovery, iteration 01 (tier S, combined lenses)

### B1 — A resend answered 422 is undefined, so a lagging read-back turns a lone 500 red
Severity: B
Location: change.md § Acceptance criteria AC-1, AC-3; § Unchanged behaviour UB-3; § Tests AC-3
Defect: The read-back is one immediate `list-prs --head` (AC-1; Tests "no pause"). When the 5xx'd `POST …/pulls` did
open the pull request and that list does not show it yet, AC-3 resends; GitHub refuses a second open pull request of
the same head and base with 422 ("A pull request already exists for <owner>:<head>"); no criterion handles that
answer, and UB-3 makes a `create-pr` answered 4xx raise.
Evidence: the suite already re-lists this very read after a successful `create-pr`
(`forge_framework_update_ask._the_open_update_pull`; its module docstring: "wait the same way for that PR in
`list-prs --head …`"), because github.com's lists left just-written items out (#93 DL-024, CI run 51536975747); a
just-created pull request is not yet resolvable by follow-up calls (peter-evans/create-pull-request#4356); the 422 of
a duplicate head and base (stackoverflow.com/questions/31257557). #215 "Open questions" leaves open whether the 500
left the pull request created.
Material-because: wrong-behaviour — the Ask's "A lone 5xx to one of these calls shall not fail a forge run" fails in
exactly the case the read-back exists for. No second pull request results (GitHub's 422 refuses it), so AC-2's
guarantee holds.
Proposed-edit: AC-3, after "a successful one prints": "; a resend answered 422 SHALL get one more read-back, which
SHALL list exactly one or raise `ForgeCommandError`". UB-3: "a `create-pr` answered 4xx" → "a first `create-pr`
answered 4xx". Tests AC-3, after "the printed pull request": "; a resend answered 422, then a listing of one: it is
answered". change.md is 7,992 of 8,000 B; with D2, Files' second bullet cut to "- The four `test/forge/` modules AC-7
names: their call sites, through `_support().create_pull_request`; `CMD_CREATE_PR` goes." and Residuals' routing cut to
"one findings-ledger row, no issue.", the whole pass (B1, C1, D1, D2) measures 7,961 B.

### C1 — Two rows cannot fail an implementation that keeps sending
Severity: C
Location: change.md § Tests AC-1, AC-2 and AC-5
Defect: "A failed read-back, and one listing two, raise" passes a helper that resends before raising; AC-5's "no
raise" passes a teardown that resends after a 404.
Proposed-edit: "raise `ForgeCommandError`" → "raise `ForgeCommandError`, nothing sent after the `list-prs`"; AC-5's
"no raise" → "no raise, no deletion after the 404".

### D1 — `transport._failed` builds the text; the wrapper writes the `ERROR:` line
Severity: D
Location: change.md § Acceptance criteria (the "5xx answer" definition)
Defect: `_failed` returns the message; `github_wrapper._run_command` logs it under `LOG_FORMAT` (`%(levelname)s: `).
Proposed-edit: "the `ERROR:` line `transport._failed` writes" → "the `ERROR:` line of `transport._failed`'s message".

### D2 — The red statement is inaccurate and longer than needed
Severity: D
Location: change.md § Tasks
Defect: today a 5xx or 404 deletion row fails on the `ForgeCommandError` `delete_ephemeral` raises, not on an
assertion.
Proposed-edit: replace "Red: the helper rows fail … but UB-3's `create-pr` row." with "Red: every T-1 and T-2 row but
UB-3's deletion row."

## Checked, no finding
- Correctness: with GitHub's 422 on a duplicate head and base, no path leaves two pull requests; AC-6's read-back after
  the last 5xx covers a POST that created on its last attempt; AC-5 counts a 404, first or after a 5xx, as deleted, as
  `delete_leftover` does through `NOT_FOUND_ANSWER`.
- Code claims hold in the worktree: `delete_ephemeral` (one deletion, any failure raises), `delete_leftover`,
  `NOT_FOUND_ANSWER`, `remove_tree`'s `time.sleep`; the four `create-pr` sites and each module's `_support()`;
  `list-prs --head` (required, `--state` default `open`) prints one JSON list, `[]` for none, exit 1 on a failure;
  a POST or DELETE 5xx raises on the first answer (`TRANSIENT_RETRIED_METHODS`) as `GitHub API <method> "<url>"
  failed: HTTP <status>`, userinfo redacted by `render_url`. `pulls/list` answers `pull-request-simple`, which holds
  every field the call sites assert (number, title, body, state, `html_url`, head ref and sha, base ref).
- Tests: `_recording_runner` and `_NotedPauses` (the module's `time`) serve every row; UB-3's 403 is
  `DELETION_FAILURE`'s case, which keeps one deletion; UB-1 and UB-2 are pinned by `NEVER_RESENT_CALLS` and
  `TRANSIENT_STATUSES` of `test_github_api_transport.py`; `ci.yml` runs `forge` on `pull_request` and on `push` to
  `main`, so the E2E statement holds.
- Standards and proportionality: tier S fits the ask; the helper follows `push_branch`'s precedent in `ephemeral.py`;
  argument constants and named parameters are stated; the layout guard (only `ephemeral.py` starts the wrapper) is
  kept; no criterion beyond the ask.
- Security: the helper's message carries the wrapper's `ERROR:` line and a count; the wrapper redacts userinfo and
  never prints the token; no argv of the helper holds a credential.

## Coverage (tier S)
| Id | Test | Falsifiable |
|---|---|---|
| AC-1 | T-1: 5xx, then `create-pr`, `list-prs` recorded | yes |
| AC-2 | T-1: one listed answered; failed and two listed raise | yes; C1 tightens |
| AC-3 | T-1: every 5xx, equal argvs, one pause | yes; B1 adds the 422 row |
| AC-4 | T-1: 5xx then success, two deletions, one pause | yes |
| AC-5 | T-1: 404; 5xx then 404 | yes; C1 tightens |
| AC-6 | T-1: all 5xx, the count, the message | yes |
| AC-7 | T-2: `ast` of `test/forge/forge_*.py` | yes |
| UB-1, UB-2 | transport suite unedited and green | protects |
| UB-3 | T-1: 422 create, 403 deletion; provision case | yes |
| UB-4 | teardown, no-creation, sweep, provision tests unedited | protects |
| UB-5 | GitLab support and layout tests; `forge-gitlab` job | protects |
| E2E | the `forge` job of the PR run and the trunk run | yes |

No property test is owed: AC-3 and AC-4 parametrise over the 5xx statuses; the other rows fix single values.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
