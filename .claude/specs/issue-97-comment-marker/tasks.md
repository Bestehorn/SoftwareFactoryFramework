# Tasks — issue #97: mark every comment the framework writes with a hidden marker

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-4.4, UB-1 to UB-6), `design.md` (D1 to D3, Testing Strategy,
Correctness Properties). The marker literal below is `<!-- software-factory-framework -->`; "the literal marked text"
of `T` is the test's own `T + "\n\n" + <marker literal>`, never computed by the code under test.

Red for the right reason: a test reaches what this change adds only inside its body, after an assertion that names it.
A `comment_marker.py` copy, and `merge_steward.py` outside `test_merge_steward.py`, is loaded by path under its own
`sys.modules` key with a helper that first asserts the file exists (the precedent
`test/test_github_api_ci_properties.py` `_load_by_path`); a new attribute of an existing module (`ms.COMMENT_MARKER`,
`ms.marked_text`, `registry.COMMENT_WRITE_OPERATIONS`) is read after an `assert hasattr(...)` that names it. So a
wave's red run fails on assertions, never on collection. An assertion of an unchanged-behaviour clause (UB-n) that
reaches nothing this change adds is green before and after; one that does (UB-2 through `marked_members`, UB-5
through `MarkingHost`) is red on the assertion that names what it reaches.

## Wave 1 — the comment marker and the steward

- [x] 1.1 TEST: on both `comment_marker.py` copies (parametrized over the two): `MARKER` meets design's AC-1.2 oracle;
  `carries_marker` is true for a text holding the marker and false for `""`, for the marker with one character of
  `<!--` changed and for the marker with one character of its name changed; `marked_text` of a plain text is the
  literal marked text with the marker once, and a marked text, `""`, `" "` and `"\n\t"` come back as given;
  `marked_members` marks a `str` `body`, copies an absent or non-`str` `body` and every other member as given; the two
  copies are byte-identical and, by `ast`, import neither `github_api` nor `gitlab_api` nor anything
  relative (as `src/payload/test/test_github_api_ci_contract.py` pins `_ci_contract.py`); both `MARKER`s equal
  `ms.COMMENT_MARKER` — Files: `src/payload/test/test_github_api_comment_marker.py` — Validates: AC-1.1, AC-1.2,
  AC-1.3, AC-2.1, AC-2.3, UB-2
- [x] 1.2 TEST: Hypothesis properties on both copies and on `ms.marked_text`: `carries_marker(body=a + MARKER + b)` is
  true for any `a`, `b` and false for any text drawn without `<`; for any `T` without the marker that holds a character
  other than white space, `marked_text` is `T + "\n\n" + MARKER` with the marker once, and for any `T` of white space
  only it is `T`; `marked_text(marked_text(T)) == marked_text(T)`; over generated comment sequences built from steward
  record lines (`merge-steward: landed <hex> (PR #<n>…`, `queued PR #<n>`, `claim-started <ISO time>`) and arbitrary
  lines, `last_landing`, `claim_started`, `LANDED_PR_RE` and `QUEUED_RE` give the same on the marked as on the
  unmarked sequence, and for a PR that left the queue the excerpt `wait_landed` prints after its `returned:` line is,
  on the marked sequence, the marked text of the comment it selects on the unmarked sequence, cut as `wait_landed`
  cuts it (standard output collected with `contextlib.redirect_stdout`) — Files:
  `test/test_github_api_comment_marker_properties.py` — Validates: AC-1.1, AC-2.1, AC-2.3, AC-3.3
- [x] 1.3 TEST: `GitHubAPI` and `GitLabAPI` built with `__new__`, `_call` replaced on the instance by a recorder (as
  `test_a_failed_deploy_job_allowed_to_fail_is_not_a_failure` replaces `_pages`): `pr_comment` and `issue_comment`
  send the literal marked text as `body` with the marker once, an already-marked text unchanged, and `issue_create` and
  `issue_set_body` the given text; a `MarkingHost(FakeHost)` storing `ms.marked_text(text=…)` for every posted and
  seeded comment, taken by `World`, re-runs the landing, verdict, red-streak, culprit-retry, `wait_landed` and
  `check_handoff` scenarios, each direct append to `issue.comments` marked, each scenario's own assertions holding
  unchanged and writing no second culprit, verdict, red-streak or landing comment on a repeated tick; `last_landing`
  and `claim_started` examples on marked texts, a hand-off note ending in its `claim-started` line among them — Files:
  `src/payload/test/test_merge_steward.py` — Validates: AC-3.1, AC-3.2, AC-3.3, UB-1, UB-5
- [x] 1.4 IMPL: `comment_marker.py` per D1 (`MARKER`, `SEPARATOR`, `FIELD_BODY`, `carries_marker`, `marked_text`,
  `marked_members`; `carries_marker`'s docstring says the comment marker is no proof of authorship), one text written to
  both packages — Files: `src/payload/scripts/github_api/comment_marker.py`,
  `src/payload/scripts/gitlab_api/comment_marker.py` — Validates: AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-2.3, UB-2
- [x] 1.5 IMPL: `merge_steward.py` per D3: `COMMENT_MARKER`, `COMMENT_SEPARATOR` and `COMMENT_FIELD_BODY` beside
  `STREAK_MARK`, `marked_text`, and `GitHubAPI.pr_comment`, `GitLabAPI.pr_comment` and `GitLabAPI.issue_comment` sending
  `{COMMENT_FIELD_BODY: marked_text(text=text)}`; no reader changes — Files: `src/payload/scripts/merge_steward.py` —
  Validates: AC-1.3, AC-3.1, AC-3.2, AC-3.3, UB-1, UB-5

## Wave 2 — the wrappers mark in `registry.send`

The wave's red and green runs add the suites that run 2.3's tables (`src/payload/test/test_github_wrapper_compat.py`,
`test/test_github_wrapper_fork_parity.py`) and the unchanged refusal suites `src/payload/test/test_github_api_call*.py`
and `src/payload/test/test_gitlab_api_call*.py` (UB-4).

- [x] 2.1 TEST: appended to wave 1's module, the GitHub wrapper: `registry.COMMENT_WRITE_OPERATIONS` equals the test's
  literal list of the five ids of D2, each a record `registry.lookup` finds with `body` in its `body_params`, and every
  `issues` or `pulls` record whose method is `POST` or `PATCH`, whose path holds a `comments` segment and whose
  `body_params` hold `body` is in the set; through `github_wrapper.main` with `github_wrapper_fixtures.FakeGitHub`:
  `comment-issue` sends the literal marked text and `comment-issue 1 --body " "` sends `" "`; `call` of each id sends
  the literal marked text and every other path, query and body value as given, unmarked and already marked
  (`call issues/update-comment` with a marked body byte for byte); `call issues/update -f body=X`, `create-pr` and
  `approve-pr` send their text as given; `send` with `body=None` sends no body; standard output is the fake forge's
  reply — Files: `src/payload/test/test_github_api_comment_marker.py` — Validates: AC-2.1, AC-2.2, AC-2.3, UB-1, UB-2,
  UB-3
- [x] 2.2 TEST: the GitLab wrapper through `gitlab_wrapper.main` with `gitlab_wrapper_fixtures.FakeGitLab`:
  `registry.COMMENT_WRITE_OPERATIONS` equals the test's literal list of the ten ids of D2, and every `POST` or `PUT`
  record of any family whose path has a `notes` or `discussions` segment after an `issues` or `merge_requests` one and
  that declares a `body` body parameter is in the set; `issue comment` sends the literal marked text and
  `issue comment 1 --body " "` sends `" "`; `call` of each id but `plan#create-a-merge-request-note`, unmarked and
  already marked, sends the literal marked text and every other value as given; `call
  create#update-a-merge-request-thread-note -F resolved=true` sends a body without `body`; `call
  plan#create-a-merge-request-note -f body=x` exits 2 with no request; `issue create --description` and `call
  plan#create-a-snippet-note -f body=x` send their text as given; standard output is the fake forge's reply — Files:
  `src/payload/test/test_gitlab_api_comment_marker.py` — Validates: AC-2.1, AC-2.2, AC-2.3, UB-1, UB-2, UB-3, UB-4
- [x] 2.3 TEST: the golden tables: in `_comment_issue_cases` each `writes` body is the literal marked text and each
  case that sends a body is `c_only=True` (the deliberate deviation from the fork that
  `test/test_github_wrapper_fork_parity.py` honours); in `issue_create_cases` the `issue-comment` case's `sent` body is
  the literal marked text; every other golden case stays as it is — Files:
  `src/payload/test/github_wrapper_fixtures.py`, `src/payload/test/test_gitlab_wrapper_compat.py` — Validates: AC-2.1,
  UB-1, UB-3
- [x] 2.4 IMPL: GitHub per D2: `COMMENT_WRITE_OPERATIONS` in `registry.py`, and `send` replacing a non-`None` `body`
  with `marked_members(members=body)` after `_check_names` and before the transport for an id in the set; the
  docstrings of `registry.py`, `comment-issue` and `cmd_call` name the marking as the comment marker — Files:
  `src/payload/scripts/github_api/registry.py`, `src/payload/scripts/github_api/commands/issues.py`,
  `src/payload/scripts/github_api/commands/call.py` — Validates: AC-2.1, AC-2.2, AC-2.3, UB-1, UB-2, UB-3
- [x] 2.5 IMPL: GitLab per D2: `COMMENT_WRITE_OPERATIONS` in `registry.py`, and `send` replacing `values` with
  `marked_members(members=given)` before `encode` for an id in the set, `plan#create-a-merge-request-note` staying in
  `GATED_OPERATIONS`; the docstrings of `registry.py`, `issue comment` and `commands/call.py` name the marking as the
  comment marker — Files: `src/payload/scripts/gitlab_api/registry.py`,
  `src/payload/scripts/gitlab_api/commands/issue.py`, `src/payload/scripts/gitlab_api/commands/call.py` — Validates:
  AC-2.1, AC-2.2, AC-2.3, UB-1, UB-2, UB-3, UB-4

## Wave 3 — the forge suites (the end-to-end check)

No IMPL: these tests exercise waves 1 and 2 through the live forges, so they are written green; the pre-change wrapper
they would fail against no longer exists here, and the `forge` and `forge-gitlab` runs of F.1 are their capture. Each
module is already collected by its job; the rendering and its visible text are design § Testing Strategy's.

- [ ] 3.1 TEST: on the run's ephemeral `sff-test-*` repository, `test_an_issue_round_trip`: the `comment-issue` answer
  and `get-issue-comments` carry the literal marked text, the reader of
  `src/payload/scripts/github_api/comment_marker.py` (loaded by path) returns true for it, and the visible text of its
  `call markdown/render` rendering lacks `software-factory-framework` and holds the comment's own word;
  `_commented_issue` expects the literal marked text and the comment-hit tests still find the comment by a word of its
  given body — Files: `test/forge/forge_subcommands.py`, `test/forge/forge_issue_search.py` — Validates: AC-4.1,
  AC-4.3, AC-4.4, UB-6
- [ ] 3.2 TEST: on the run's ephemeral `sff-test-*` project, `test_an_issue_and_label_round_trip`: the `issue comment`
  answer and `call plan#retrieve-an-issue-note` carry the literal marked text, the reader of
  `src/payload/scripts/gitlab_api/comment_marker.py` (loaded by path) returns true for it, and the visible text of its
  `call plan#render-markdown-content` rendering lacks `software-factory-framework` and holds the note's own word;
  `test_the_issue_and_note_records` and `search_backlog` expect the literal marked text where they pin a posted note
  body, and the comment-hit tests still find the note by a word of its given body — Files:
  `test/forge_gitlab/forge_subcommands.py`, `test/forge_gitlab/forge_records.py`,
  `test/forge_gitlab/forge_issue_search.py` — Validates: AC-4.2, AC-4.3, AC-4.4, UB-6

## Final

- [ ] F.1 E2E: the forge suites of wave 3, run by `python scripts/run_tests.py --workers 1 test/forge` in the `forge`
  job and `python scripts/run_tests.py --workers 1 test/forge_gitlab` in the `forge-gitlab` job of
  `.github/workflows/ci.yml`, green on the pull request's head with the wave 3 tests collected; the workflow does not
  change — Files: `.github/workflows/ci.yml` (unchanged), `test/forge/`, `test/forge_gitlab/` — Validates: AC-4.4
- [x] F.2 DOCS: one line under the wrappers in `docs/forLLMConsumption.md` naming `comment_marker.py` in both packages,
  its reader `carries_marker`, and the marking of every comment write in each `registry.send` and in the steward; the
  map stays under its cap — Files: `docs/forLLMConsumption.md` — Documents: design D2 (AC-1.1, AC-2.1)
