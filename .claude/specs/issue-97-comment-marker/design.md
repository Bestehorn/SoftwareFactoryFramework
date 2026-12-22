# Design — issue #97: mark every comment the framework writes with a hidden marker

Tier: M. Kind: FEATURE. Requirements: `requirements.md` (AC-1.1 to AC-4.4, UB-1 to UB-6).

## User Prompts

1. Operator, 2026-12-22: "/auto-work"
   The run selected issue #97; the issue body is the ask (`prompt.md`), and no question was put to the operator.

## Overview

One forge-neutral module per wrapper package defines the comment marker, its reader and the marking; each wrapper's
registry marks a comment write in the one function every request of a REST record passes through, keyed by the
record's operation ID; the steward carries its own copy of the constant and the marking. The marker is the text's last
line, after a blank line, so no `^`-anchored steward reader and no inline Markdown sees it.

## Design

### D1 — `comment_marker.py`, one text in both packages

`src/payload/scripts/github_api/comment_marker.py` and `src/payload/scripts/gitlab_api/comment_marker.py`,
byte-identical, standard library only, importing nothing from either package (the precedent is
`commands/_ci_contract.py`, pinned by `src/payload/test/test_github_api_ci_contract.py`):

- `MARKER = "<!-- software-factory-framework -->"` (the name follows `github_api/transport.py` `USER_AGENT`);
- `SEPARATOR = "\n\n"`; `FIELD_BODY = "body"`, the body member of every comment write on both forges;
- `carries_marker(*, body: str) -> bool` — `MARKER in body`; the reader of AC-1.1, whose docstring says the comment
  marker is no proof of authorship (§ Security Considerations);
- `marked_text(*, text: str) -> str` — `text` when `carries_marker(body=text)` or `not text.strip()`, else
  `text + SEPARATOR + MARKER`; this is the marked text of `requirements.md`'s glossary;
- `marked_members(*, members: Mapping[str, Any]) -> Dict[str, Any]` — a copy of `members` whose `FIELD_BODY` value, when
  it is a `str`, is `marked_text` of it; an absent or non-`str` value is copied as given (UB-2, the `-F` residual).

### D2 — The wrappers mark in the registry's send path

- **GitHub.** `github_api/registry.py` gains `COMMENT_WRITE_OPERATIONS`, the frozenset `issues/create-comment`,
  `issues/update-comment`, `pulls/create-review-comment`, `pulls/update-review-comment`,
  `pulls/create-reply-for-review-comment`. `send`, after `_check_names` and before the transport, replaces a non-`None`
  `body` with `marked_members(members=body)` when `operation_id` is in the set. `call` (which `cmd_comment_issue`
  uses) goes through `send`, and so does `cmd_call` for every `Paging.NONE` record, which each comment write is.
- **GitLab.** `gitlab_api/registry.py` gains `COMMENT_WRITE_OPERATIONS`: `plan#create-an-issue-note`,
  `plan#update-an-issue-note`, `plan#create-a-merge-request-note`, `plan#update-a-merge-request-note`,
  `create#create-an-issue-thread`, `create#add-a-note-to-an-issue-thread`, `create#update-an-issue-thread-note`,
  `create#create-a-merge-request-thread`, `create#add-note-to-a-merge-request-thread`,
  `create#update-a-merge-request-thread-note`. `send`, before `encode`, replaces `values` with
  `marked_members(members=given)` when `operation_id` is in the set. `call` (which `comment_issue` uses) and
  `commands/call.py` `send_call` both reach `send`. `prepare_call`'s `registry.encode` check reads the unmarked values;
  a `str` stays a `str`, so its verdict is the same. `plan#create-a-merge-request-note` stays in `GATED_OPERATIONS`, so
  `call` refuses it before `send` (UB-4); it is in the set so that any later sender of it is marked.
- Neither package's `graphql_only.py` declares an issue, PR or MR comment write, so the GraphQL paths are untouched.
- The set lives in each package's `registry.py`, beside the `send` that reads it; the forge-neutral behaviour lives in
  `comment_marker.py`.
- Rejected: marking in `Transport` by path — the paths there are already expanded, and the operation ID is the declared
  identity; marking per subcommand — `call` would bypass it.
- Docstrings name the marking and say "comment marker", never a bare "marker": both `registry.py` modules,
  `github_api/commands/issues.py` (`comment-issue`), `gitlab_api/commands/issue.py` (`issue comment`) and both
  `commands/call.py`, whose docstrings already name the test marker of `marker_exception`. `docs/forLLMConsumption.md`
  gains one line under the wrappers.

### D3 — The steward

`merge_steward.py` stays a standalone standard-library script: beside `STREAK_MARK` it defines `COMMENT_MARKER`,
`COMMENT_SEPARATOR` and `COMMENT_FIELD_BODY` with the values of D1's `MARKER`, `SEPARATOR` and `FIELD_BODY`, and
`marked_text(*, text: str) -> str` with D1's rule. `GitHubAPI.pr_comment` (and so `issue_comment`, its alias) and
`GitLabAPI.pr_comment` and `GitLabAPI.issue_comment` send `{COMMENT_FIELD_BODY: marked_text(text=text)}`. No reader
changes: `last_landing`, `claim_started`, `landing_of`, `check_handoff`, `_prs_in_flight` and `wait_landed` read the
marked texts as they are, because the marker is a line of its own at the end (the `^`-anchored `re.MULTILINE` patterns
see no new line start inside a record line, `CLAIM_STARTED_RE`'s `(\S+)` stops at the line end, and a steward comment
still starts with `merge-steward:`). `wait_landed` prints the start of the selected comment as stored after its
`returned:` line, so that excerpt can end with the comment marker line. `issue_create` and `issue_set_body` are not
comment writes and stay unmarked (UB-1).

### Data flow

A body given to `comment-issue`, `issue comment` or `call` reaches `registry.send` unchanged, is marked there once, and
the transport sends it; the forge's answer is printed as it is (UB-3). Readers of comments are unchanged.

## Testing Strategy

- **Unit, `src/payload/test/` (pytest only, shipped).**
  - `test_github_api_comment_marker.py`: the marker's shape; the three marker texts equal (`ms.COMMENT_MARKER`) and the
    two `comment_marker.py` copies byte-identical and importing neither wrapper package nor anything relative, as
    `test_github_api_ci_contract.py` pins `_ci_contract.py`; examples of `carries_marker`, `marked_text` (a text of
    only white space returned as it is among them), `marked_members`; `COMMENT_WRITE_OPERATIONS` equal to the test's
    literal list, each a record `registry.lookup` finds with `body` in its `body_params`, and every record of the
    `issues` and `pulls` families whose method is `POST` or `PATCH`, whose path holds a `comments` segment and whose
    `body_params` hold `body` in the set; through `github_wrapper.main` with `github_wrapper_fixtures.FakeGitHub`:
    `comment-issue` (with `--body " "` sent as given), and `call` of each id of the set, unmarked and already marked;
    the UB-1 negatives `call issues/update -f body=…`, `create-pr`, `approve-pr`.
  - `test_gitlab_api_comment_marker.py`: the same for GitLab with `gitlab_wrapper_fixtures.FakeGitLab` and
    `gitlab_wrapper.main`; completeness over every family: each `POST` or `PUT` record whose path has a `notes` or
    `discussions` segment after an `issues` or `merge_requests` one and that declares a `body` body parameter is in
    the set; `issue comment` (with `--body " "` sent as given); `call` of each id except the gated one; `call
    create#update-a-merge-request-thread-note -F resolved=true` (UB-2); `call plan#create-a-merge-request-note -f
    body=x` refused (UB-4); `issue create --description` and `call plan#create-a-snippet-note -f body=x` (a record
    outside the set that declares `body`) send their text unchanged (UB-1).
  - Golden tables: `github_wrapper_fixtures.py` `_comment_issue_cases` — each `writes` body the test's literal marked
    text, and each case that sends a body `c_only=True`, a deliberate deviation from the fork for
    `test/test_github_wrapper_fork_parity.py`; `test_gitlab_wrapper_compat.py` `issue_create_cases` case
    `issue-comment` — its `sent` body the literal marked text.
  - `test_merge_steward.py`: each adapter built with `__new__` and a recording `_call` (the precedent
    `test_a_failed_deploy_job_allowed_to_fail_is_not_a_failure`), its `pr_comment`/`issue_comment` payload asserted;
    `issue_create` and `issue_set_body` payloads unchanged; a `MarkingHost(FakeHost)` that stores
    `ms.marked_text(text=…)` for every posted and seeded comment, which `World` takes, re-running the landing, verdict,
    red-streak, culprit-retry, `wait_landed` and `check_handoff` scenarios, each of which appends
    `ms.marked_text(text=…)` where it appends to `issue.comments` directly; `last_landing` and `claim_started` examples
    on marked texts, a hand-off note ending in its `claim-started` line among them.
  - The transport suites `prompt.md` names (`test_github_api_transport.py`, `test_gitlab_api_transport.py`) stay
    unchanged: no marking is in `Transport`.
- **Property, `test/test_github_api_comment_marker_properties.py`** (Hypothesis is a dev dependency, so the module
  lives in `test/`, as `test/test_github_api_ci_properties.py` does; each copy loaded by path): over arbitrary text, on
  both `comment_marker.py` copies and on `merge_steward.py`'s `marked_text`; over generated sequences of comments built
  from steward record lines (`merge-steward: landed <hex> (PR #<n>…`, `queued PR #<n>`, `claim-started <ISO time>`) and
  arbitrary lines, each reader of AC-3.3 on the marked and the unmarked sequence.
- **Forge, the end-to-end check, `test/forge/` and `test/forge_gitlab/`** on the run's ephemeral `sff-test-*`
  repository and project: the equality updates `requirements.md` lists, each to the test's literal marked text; the
  reader of the product's `comment_marker.py`, loaded by path; the rendering — GitHub `call markdown/render -f
  text=<stored body> -f mode=gfm -f context=<the repository's full name>` (answers `text/html`,
  `docs/api-reference/github/rest/markdown.md`), GitLab `call plan#render-markdown-content -f text=<stored body> -F
  gfm=true -f project=<the project's path>` (answers `{"html": …}`, https://docs.gitlab.com/api/markdown/); its visible
  text is the data an `html.parser.HTMLParser` with `convert_charrefs=True` collects over `feed` and `close`, comments
  (the default `handle_comment`) and tags dropped (https://docs.python.org/3.9/library/html.parser.html). The
  render endpoints are used because `call` sends a record's declared `accept`, so `body_html` would need an in-process
  transport, while every forge step runs the wrapper as a subprocess. The GitLab note is read back with `call
  plan#retrieve-an-issue-note`. The suites run in the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml` on
  every pull request; no workflow changes.

## Correctness Properties

| Id | Kind | Oracle |
|---|---|---|
| AC-1.1 | property + example | For any `a`, `b`: `carries_marker(body=a + MARKER + b)` is true; for any text drawn without `<`, false; `""` and the marker with one character changed are false. |
| AC-1.2 | example | `MARKER` matches `<!--[^\n]*-->` whole, holds `<!--` and `-->` once each, and its text between `<!--` and `-->`, stripped, is `software-factory-framework`. |
| AC-1.3 | example | `github_api` `MARKER`, `gitlab_api` `MARKER` and `ms.COMMENT_MARKER` are equal; the two copies' bytes are equal. |
| AC-2.1 | example + property | The sent body equals the test's literal `T + "\n\n" + marker`, the marker counted exactly once; for any `T` without the marker that holds a character other than white space, `marked_text` gives that; for any `T` made only of white space (`""`, `" "` and `"\n\t"` among the examples), both `comment_marker.py` copies' `marked_text` and `ms.marked_text` give `T`, and `comment-issue 1 --body " "` and `issue comment 1 --body " "` send `" "`. |
| AC-2.2 | example | For each id of the set through `call`, the sent body is the marked text and every other path, query and body value equals the value the call gave; the set equals the literal list and the completeness scan finds none missing. |
| AC-2.3 | property + example | For any `T`, `marked_text(marked_text(T)) == marked_text(T)`, and `T` carrying the marker is returned as it is; `call issues/update-comment` with a marked body sends it byte for byte. |
| AC-3.1 | example | The recorded adapter payload's `body` is the literal marked text, the marker once. |
| AC-3.2 | example | An already-marked text reaches the recorded payload unchanged. |
| AC-3.3 | property + example | For any generated sequence, each reader returns or selects the same on the marked as on the unmarked texts; the `MarkingHost` scenarios end as on `FakeHost`. |
| AC-4.1 | forge integration | The post's answer and `get-issue-comments` both carry the literal marked text; the loaded reader returns true. |
| AC-4.2 | forge integration | The `issue comment` answer and `plan#retrieve-an-issue-note` carry the literal marked text; the loaded reader returns true. |
| AC-4.3 | forge integration | The rendering's visible text lacks `software-factory-framework` and holds the comment's own word. |
| AC-4.4 | CI job | The `forge` and `forge-gitlab` runs on the pull request's head are green with the tests above collected. |
| UB-1 | example | The golden cases of `create-issue`, `update-issue`, `checklist`, `create-pr` and `approve-pr`, `call issues/update -f body=X`, GitLab `call plan#create-a-snippet-note -f body=X`, `issue create --description` and the steward's `issue_create`/`issue_set_body` payloads send the given text. |
| UB-2 | example | `-F resolved=true` alone sends a JSON body without `body`; GitHub `send` with `body=None` sends none. |
| UB-3 | example | Standard output equals the fake forge's reply (the golden tables). |
| UB-4 | example | The refusal suites (`test_github_api_call*.py`, `test_gitlab_api_call*.py`) pass unchanged; the gated note record exits 2 with no request. |
| UB-5 | example | On `MarkingHost`, a repeated tick writes no second culprit, verdict, red-streak or landing comment. |
| UB-6 | forge integration | The comment-hit tests of both `forge_issue_search.py` modules pass on the marked comments. |

## Security Considerations

The comment marker is not an identity: anyone can type it, so no consumer may treat it as proof of authorship; the
author login stays the only identity (design Decision 3). No credential, token, scope or IAM grant changes. The user's
text is passed unchanged apart from the appended constant, and every `call` refusal is decided before `send` (UB-4).
Nor is the author login together with the comment marker proof of who wrote the text there now: a person who may edit
others' comments can edit a marked comment, which keeps its author and, unless the edit removes it, its comment
marker (GitHub Docs, "Managing disruptive comments",
https://docs.github.com/en/communities/moderating-comments-and-conversations/managing-disruptive-comments; GitLab
Docs, "Comments and threads": a Maintainer or Owner can edit a comment made by someone else,
https://docs.gitlab.com/user/discussions/), and a person's comment edited through an update record of
`COMMENT_WRITE_OPERATIONS` gains the marker. How a consumer treats both is that consumer's spec (`requirements.md`
`## Residuals`).

## Operability

It deploys by a release and its promotion (`prompts/update.txt`). Every comment either wrapper or the steward posts or
edits that holds a character other than white space and does not carry the comment marker gains it exactly once, as a
hidden last line; a text that carries it is sent as it is; nothing new is logged or configured. A forge that refuses a
marked body is reported as every refusal is today: the wrapper logs its error line naming the HTTP status and exits 1
(`GitHubAPIError`, `GitLabAPIError`), and the steward's `http_json` raises `HostError`. The steward's readers do not
change (D3), so a steward of the previous release reads marked comments as it reads unmarked ones, and neither the
promotion nor a rollback needs its steps in any order. Rollback is a revert and a release; comments already posted
keep their hidden line.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.2 | `comment_marker.py` (both) | `test_github_api_comment_marker.py`, `test_gitlab_api_comment_marker.py`, `test/test_github_api_comment_marker_properties.py` |
| AC-1.3 | `comment_marker.py`, `merge_steward.py` | `test_github_api_comment_marker.py` |
| AC-2.1 | `registry.send` (both) | both new unit modules, `_comment_issue_cases`, `issue_create_cases`, properties |
| AC-2.2, AC-2.3 | `registry.send`, `COMMENT_WRITE_OPERATIONS` (both) | both new unit modules, properties |
| AC-3.1, AC-3.2 | `GitHubAPI`, `GitLabAPI` | `test_merge_steward.py` |
| AC-3.3 | steward readers | `test_merge_steward.py`, properties |
| AC-4.1, AC-4.3 | GitHub wrapper | `test/forge/forge_subcommands.py`, `forge_issue_search.py` |
| AC-4.2, AC-4.3 | GitLab wrapper | `test/forge_gitlab/forge_subcommands.py`, `forge_records.py`, `forge_issue_search.py` |
| AC-4.4 | CI | `forge`, `forge-gitlab` jobs |
| UB-1 to UB-4 | both wrappers, steward | both new unit modules, golden tables, call suites, `test_merge_steward.py` |
| UB-5 | `Steward` | `test_merge_steward.py` (`MarkingHost`) |
| UB-6 | `issue search` | both `forge_issue_search.py` |

## Residuals

- As `requirements.md` `## Residuals`.
