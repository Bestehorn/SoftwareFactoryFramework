# Design — issue #84: a backlog search verb on both forge wrappers

Tier: M. Kind: FEATURE. Requirements: `requirements.md` (AC-1.1 to AC-7.4, UB-1 to UB-5). Decisions are D1 to D10.

## User Prompts

1. Operator, quoted in issue #84 `## Ask`: "For various operations, agents need to have 'search' capabilities for
   issues, comments and various other pieces of data on the backlog. A recent instance with the old wrappers is as
   follows: 'The agent found no duplicate. The wrapper has no text search, so it checked by reading the titles of the
   seven open issues and the hundred most recent closed ones (back to issue 879), not by searching issue bodies.' We
   need to have extensive search functionality offered by the wrappers so that we can properly search for issues, CI
   runs etc. Check if such functionality is available for our new wrapper scripts. If not, file issues using the issue
   intake agent." The backlog run derived this spec from the issue body with no interview (`qa_log.md`); the CLASSIFY
   decisions are posted on the issue.

## Overview

Both product wrappers gain `issue search`: one verb over the titles, bodies and comments of issues and PRs/MRs, open
and closed, and with `--kind commit` over the default branch's commit messages. One argument set, one state vocabulary
and one JSON document serve both forges. The forge-neutral half — the parser and its checks, the hit model, the merge
of a forge's searches, the limit and the cut — is one text shipped in each package; each forge adapter turns the
request into its forge searches and the answers into hits. The duplicate checks of the intake agents and of the Kiro
setup prompt's capacity ladder name the verb. No existing verb, record or family module changes behaviour.

## Design

### D1 — Verb name and registration

`issue search QUERY [--kind issue|pr|commit] [--label NAME] [--author LOGIN] [--created-from TIME] [--created-to TIME]
[--limit N]`, spelled the same on both wrappers. `issue` is a noun of the report's vocabulary
(`docs/reports/forge-convenience-layer-2026-11-29.md` §5 principle 2) and both wrappers already have an `issue` group
(GitHub `commands/claim.py` `CMD_ISSUE_GROUP`, GitLab `commands/issue.py` `GROUP`). Commit search is the same verb,
`--kind commit`, as Requirement 4's story asks. The kind `pr` follows the report's "PR means MR".

Rejected:
- `issue list --search` (report §3.2): GitLab's `issue list` is pinned by UB-1, and a text option would change what
  its listing sends and prints.
- `list-issues --search`: a fork-pinned flat verb (`test/test_github_wrapper_fork_parity.py`), and DL-002 names new
  verbs `<noun> <verb>`.
- a `search` group with `items` and `commits` verbs, or a `backlog` noun: neither is a vocabulary noun, and two verbs
  split one contract.
- a separate `commit search`: a second verb for what one `--kind` value says.

Registration. GitHub: `claim.py` `register` makes one more call after its nested claim spellings,
`add_search_verb(subparsers=nested)`, which adds `search` to the existing `issue` subparsers action. The group keeps
exactly one subparsers action and `PARSER_SPELLINGS` is unchanged. `ISSUE_GROUP_HELP` and the `claim.py` docstring
name `search`. GitLab: `issue.py` `_register_reads` calls `add_search_verb(group=group)`, which uses
`_common.add_command`. Both adapters live in `_`-prefixed modules, so neither `github_wrapper._discover_command_modules`
nor `gitlab_wrapper.command_modules` registers them on its own. A discovered module could reach an existing group
only through argparse's internals.

### D2 — Components

| Path | Status | Holds |
|---|---|---|
| `src/payload/scripts/github_api/commands/_search_contract.py` | new | the forge-neutral half, below |
| `src/payload/scripts/gitlab_api/commands/_search_contract.py` | new, byte for byte the same text | the same |
| `src/payload/scripts/github_api/commands/_issue_search.py` | new | `GitHubSearchForge`, the pure `github_item_hits`, the handler `cmd_issue_search`, `add_search_verb`, `ACCEPT_TEXT_MATCH` |
| `src/payload/scripts/gitlab_api/commands/_issue_search.py` | new | `GitLabSearchForge`, `gitlab_note_chunk_hits`, the handler `search_issues`, `add_search_verb` |
| `src/payload/scripts/github_api/commands/claim.py`, `src/payload/scripts/gitlab_api/commands/issue.py` | one import, one call, help and docstring text | D1 |
| `src/payload/scripts/github_api/transport.py` | one new public method | `Transport.page_responses`, below |
| `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/gitlab_wrapper.py` | usage docstring and module-contract text | D9 |
| the callers of D9 | text | D9 |

`_search_contract.py` imports only the standard library and nothing of its own package, so the two copies can be one
text. It holds:
- the option strings, defaults and help texts, and `add_search_arguments(parser=)`;
- the argparse type functions `searchable_query`, `start_instant`, `end_instant` and `positive_count` (D3);
- the `Kind` enum, the vocabulary names of D7 and D8 (states, `matched` values, cut names) and the `KEY_*` constants;
- the exit codes `EXIT_OK` 0, `EXIT_HOST_FAILURE` 1, `EXIT_USAGE` 2 and `EXIT_NO_HIT` 10. There is no exit-5 constant
  (AC-2.7).
- the dataclasses `SearchRequest` (query, kind, filters, limit), `Filters` with `admits(labels=, author=,
  created_at=, fold_labels=)` (D5), which the GitHub adapter calls with true and the GitLab adapter with false, and
  `Hit` (D8's keys);
- `refuse_usage(request=)`, which raises `ValueError` naming a filter given with `--kind commit` (D3), as `call.py`'s
  `refuse_*` checks do;
- the abstract `SearchForge`;
- the driver `search_document(forge=, request=)`, which returns D8's document and the exit code (D6).

`SearchForge` is the Strategy each forge implements. It declares:
- `searches(request=)`: the forge's searches in merge order, each a lazy iterator over its pages, one list of hits per
  page (empty when every answer on the page drops; D5 gives GitLab's lists). Each fetches a page only when the previous
  one is used up.
- `complete(hits=)`: the printed hits with the URLs that only a further read gives (D4, D5), read for printed hits
  only.
- `forge_cuts()`: the forge-side cut names seen during the read (D6).

Why two copies: a project installs only its host's package (`prompts/setup-claude.txt` Part 5.3,
`prompts/setup-kiro.txt` Part 6.2), so neither package can import the other. A test asserts the files are identical
(AC-2.1). #85 made the same choice for `_ci_contract.py`. That module is not on this branch and nothing here imports
it.

Imports inside a package: `_issue_search.py` imports nothing from `claim.py`, `issue.py` or any other command module.
It imports `_common.py`'s printers and helpers, each `FIELD_*` and `PATH_*` name it uses that `_common.py` defines,
and the transport's and registry's public names. The record ids it sends, and any key held only by another command
module, are its own constants.

`Transport.page_responses(path=, query=, api_version=, accept=)` is a lazy iterator over each page's `Response`. It
follows each `rel="next"` target as given, and sends every page through `_send` with `allowed_origin=API_ROOT`, so a
target off that origin is refused before the token is sent. It checks the API version before anything is sent.
`_page_items` reads its pages through the same private generator, so `Transport.pages` sends the same requests as on
the base (the transport and wrapper suites pass unedited). The search needs the whole page because `Transport.pages`
yields only the items, which drops `total_count` and `incomplete_results` (AC-3.2).

Rejected:
- importing `transport._next_url` into the adapter: a private helper used outside its module.
- a page-number loop: GitHub's `link` header carries the page (`docs/api-reference/github/conventions.md` "Pagination").
- a second search record with the text-match media type: `registry.lookup` refuses a duplicate id, and UB-2 pins the
  records.
- an `accept` override in `registry.pages`: every caller would gain it.

Handlers keep each package's signature: GitHub `cmd_issue_search(transport=, owner=, repo=, args=)`, GitLab
`search_issues(transport=, project=, in_progress_label=, args=)`. Each:
1. builds the `SearchRequest`;
2. calls `refuse_usage` and catches its `ValueError`: logged, `EXIT_USAGE`;
3. builds its forge;
4. writes the driver's document with its package's `_common.print_json`;
5. returns the driver's code.

An API error propagates to the entry script's existing handling: it is logged and exits 1 with nothing on standard
output (`github_wrapper._run_command`; `gitlab_wrapper` `_report`).

### D3 — Arguments and their checks

The same parser on both wrappers, from `add_search_arguments` (AC-2.1):

```
issue search QUERY [--kind {issue,pr,commit}] [--label NAME] [--author LOGIN]
             [--created-from TIME] [--created-to TIME] [--limit N]
```

| Option | Meaning | Default |
|---|---|---|
| `QUERY` | the query text, outer white space removed, sent as written | required |
| `--kind` | `issue`, `pr` (GitHub pull request, GitLab merge request) or `commit` | none: issues and PRs/MRs |
| `--label` | one label name the item carries | none |
| `--author` | the item's author: a GitHub login as `user.login` spells it, a GitLab username | none |
| `--created-from`, `--created-to` | the ends of the item's created range, both inclusive | none |
| `--limit` | the most hits printed | 30, `list-issues`' default (`issues.py` `LIST_LIMIT_DEFAULT`) |

These checks run while parsing, so a refusal is argparse's exit 2 before the credential is read or any request is
sent. GitHub `main` parses before `_load_token`; GitLab parses before reading its config.
- an unknown option, or a `--kind` outside its choices;
- a `QUERY` shorter than a searchable query once stripped (`searchable_query`);
- a created end outside the grammar Python 3.9's `fromisoformat` documents (docs.python.org/3.9 `datetime`,
  `datetime.fromisoformat`: `YYYY-MM-DD[*HH[:MM[:SS[.fff[fff]]]][+HH:MM[:SS[.ffffff]]]]`), with `T` or a space as the
  separator and a trailing `Z` read as `+00:00`, matched by `_search_contract.py` itself, so every supported
  interpreter refuses the same texts;
- a `--limit` below one (`positive_count`).

How the created ends are read:
- a value without an offset is UTC, and a value with an offset is converted to UTC;
- a date is its first second for `start_instant` and its last second for `end_instant`;
- fractions of a second are dropped.

One check runs in the handler, before any request: a filter given together with `--kind commit` is logged and exits
2 (`refuse_usage`). A refused credential or config is reported first, with its wrapper's code (GitHub 2, GitLab 1).
No option name contains "token" (`test_github_wrapper_compat.py` `test_the_credential_comes_only_from_the_file`).

### D4 — GitHub

The item search is one search per kind searched: `is:issue`, then `is:pull-request` (the two spellings GitHub's Note
names), when no `--kind` is given, and the one search of that kind with `--kind issue|pr`. GitHub answers 422 to a
query that names neither, for a GitHub App user access token (docs.github.com/en/rest/search/search, "Search issues
and pull requests", Note) and for a fine-grained personal access token (github.com/symfony/flex/issues/974, cleared by
appending `is:pull-request`: symfony/flex commit f96b8bf), the forge suite's kind (`docs/forge-suite.md`). Each
search sends `search/issues-and-pull-requests` once per page. The record comes from `registry.lookup`, the path from
`registry.expand`, and the request goes through `Transport.page_responses` with the record's API version and
`Accept: application/vnd.github.text-match+json` (`ACCEPT_TEXT_MATCH`). Sources: `conventions.md` "Headers, media
types and API versions": "Adds text_matches to search results"; docs.github.com/en/rest/search/search "Text match
metadata": "you can get text match metadata for the issue title,
issue body, and issue comment body fields". The record is unchanged, and `call` still sends `ACCEPT_JSON` (UB-2).

The query has two names, both in the record's `query_params`:
- `per_page` at the documented largest page (`conventions.md` "Pagination"). This gives the fewest search requests
  under GitHub's search rate limit (`conventions.md` "Rate limits").
- `q`: `<QUERY> repo:<owner>/<repo> is:<kind>`, `<kind>` being the search's `issue` or `pull-request`, then
  whichever of these are given:
  - `label:"<NAME>"`;
  - `author:<LOGIN>`;
  - one `created:` value: `<from>..<to>` for both ends, `>=<from>` for the start only, `<=<to>` for the end only. Each
    instant is written `YYYY-MM-DDTHH:MM:SS+00:00` (docs.github.com "Understanding the search syntax", "Query for
    dates").

Left out of the query:
- `in:`: when omitted, title, body and comments are all searched (AC-1.1);
- `state:`: both states;
- `sort`: best match;
- `advanced_search`: opt-in (GitHub changelog 2025-07-17, "will remain opt-in");
- `search_type`: lexical when omitted.

GitHub's bound on query length counts the text without its qualifiers (docs.github.com/en/rest/search/search). A
longer `QUERY` gets GitHub's 422, which is exit 1.

Each page must be an object holding `items` (a list of objects), `total_count` and `incomplete_results`, the response
schema's required keys. Any other shape is a `GitHubAPIError`. A search's read never asks for a page after the one
holding the item at the per-search result cap that docs.github.com/en/rest/search/search documents
(`SEARCH_RESULT_CAP`).

`github_item_hits(item=)` turns one answered item that `Filters.admits` accepts (D5) into its hits:
1. The kind is `pr` when the item holds `pull_request`, else `issue`.
2. A text match names a comment when its `object_type` is `IssueComment` and its `object_url` ends in
   `/issues/comments/<digits>`. The digits are the comment's id.
3. The item hit (`matched` `title_or_body`) comes first. It is printed when some text match does not name a comment,
   or when no text match names one (an item answered with none included).
4. Then comes one comment hit per distinct comment id, in the order the text matches first name them.

So every admitted item gives at least one hit (AC-1.3). A comment whose item's title and body do not match gives its
comment hit alone.

`complete` reads `issues/get-comment` for each printed comment hit, in order, and takes its `html_url` as
`comment_url`. A text match carries only the comment's API URL (the docs' example `object_url` is
`https://api.github.com/repositories/…/issues/comments/…`), and the form of the web URL is not documented. These reads
count against the core rate limit, not the search limit.

The commit search sends `search/commits` the same way, with the record's own `accept` (`ACCEPT_JSON`) and `q` =
`<QUERY> repo:<owner>/<repo>`, which searches the default branch only (AC-4.1). Each item gives one hit:
- `sha`: its `sha`;
- `title`: the first line of `commit.message`;
- `url`: its `html_url`;
- `matched`: `message`.

Rate limits: `Transport._send` waits out a search request GitHub refuses with 403 or 429 (`retry-after`, or
`x-ratelimit-reset` when `x-ratelimit-remaining` is 0). After that it raises `GitHubRateLimitError`, which is a
`GitHubAPIError` and exits 1. The verb adds no pacing of its own.

`GitHubSearchForge.forge_cuts()` gives:
- `incomplete_results` when any page answered it true;
- `result_cap` when a search's read ran to its end (no next page, or the cap page read) and that search's last
  `total_count` is greater than the number of items it answered.

### D5 — GitLab

Each search is one `registry.pages` of `analytics#search-a-project` with four values: the project (as `issue.py`
passes it), `scope`, `search` = `QUERY`, and `search_type` = `basic` (`docs/api-reference/gitlab/rest/analytics.md`
"Search a project"; docs.gitlab.com/user/search "Specify a search type"). Nothing else is sent: no `state` (all
states), no `ref` (the default branch, AC-4.1), no `order_by` or `sort` (GitLab's order). `Transport.pages` adds the
largest `per_page` (`MAX_PER_PAGE`). `registry.pages` yields items, not pages (`gitlab_api/transport.py`
`Transport.pages`), so each GitLab search yields one list per answered item, and a notes list is one chunk (Notes,
below). On gitlab.com Free, project-level basic search answers all four scopes (GitLab
source `lib/search/scopes.rb`), and D10's GitLab case proves it on the forge.

| `--kind` | scopes, in merge order |
|---|---|
| none | `issues`, `merge_requests`, `notes` |
| `issue` | `issues`, `notes` |
| `pr` | `merge_requests`, `notes` |
| `commit` | `commits` |

Item scopes: each answered item that `Filters.admits` accepts gives an item hit (`matched` `title_or_body`):
- `number`: its `iid`;
- `state`: by D7;
- `title`: its `title`;
- `url`: its `web_url`.

`Filters.admits` is one check on both forges, given an item's label names, its author and its `created_at`:
- the label equals one of the label names: casefolded on GitHub, whose `label:` qualifier is not case sensitive;
  exactly on GitLab, whose label titles are case-sensitive (GitLab source `app/models/label.rb` `with_title`), as
  `issue.py` `_verify_claim` compares labels;
- the author equals the item's author, both casefolded (as `issue.py` `_named_user_id` compares usernames);
- `created_at`, read by `start_instant`'s rules, lies within the given ends.

Casefolding agrees with GitHub's qualifiers, so the check drops no item GitHub's `label:` or `author:<login>` answered:
"Search is not case sensitive", and `label:"in progress"` finds the label "In progress" (docs.github.com "Searching
issues and pull requests"). GitLab gives the check `labels`, `author.username` and `created_at`. Basic search takes
no date, label or author filter (`label_name` and `author_username` are advanced-search filters, Premium and
Ultimate: docs.gitlab.com/api/search), so all three filters run locally on GitLab. On GitHub the qualifiers narrow the
forge's answer, and `Filters.admits` then runs on every answered item as well, against its `labels[].name`,
`user.login` (a null `user` names no author) and `created_at` (required keys of the search item:
docs.github.com/en/rest/search/search). So an item outside a filter is dropped even when GitHub read the filter's
value as further terms, as on GitLab.

Notes. The answered notes, taken `MAX_PER_PAGE` at a time in answer order, are the chunks, and these drops apply
within each:
- a note whose `noteable_type` is neither `Issue` nor `MergeRequest` (the glossary's Comment; commit and snippet
  comments are a requirements residual);
- a note on an item kind not searched;
- a note whose `system` is true.

`gitlab_note_chunk_hits` reads each chunk's parents:
- one `plan#list-all-project-issues` and/or one `ai-coding#list-project-merge-requests`, with `iids` set to the
  distinct `noteable_iid` values of that kind among the chunk's notes the drops above keep, and no list for a kind
  with none;
- every page, with the default `state` and `scope` of `all` (`docs/api-reference/gitlab/rest/plan.md` "List all
  project issues"; `ai-coding.md` "List project merge requests").

A note whose parent the filters refuse is dropped. A note whose parent no list answers is dropped with a warning on
standard error. Each remaining note gives a comment hit:
- the parent's `iid`, state, `title` and `web_url`;
- `comment_id`: the note's `id`;
- `comment_url`: `<parent web_url>#note_<id>`, the form GitLab gives a note's web address
  (docs.gitlab.com/user/project/integrations/webhook_events "Comment events": note `1241` on `…/issues/17` has the
  `url` `…/issues/17#note_1241`). The search's notes result carries no URL (docs.gitlab.com/api/search).

Rejected:
- a cache of the items the item scopes answered: the requests would depend on how the merge interleaves.
- reading each parent alone with `plan#retrieve-a-project-issue`: one request per note.
- reading a note's URL: no note record returns one.

Commits: each answered commit gives a hit:
- `sha`: its `id`;
- `title`: the first line of `message`;
- `matched`: `message`;
- `url`: the `web_url` of `create#retrieve-a-commit`, which `complete` reads for each printed commit hit. A search
  result carries none (docs.gitlab.com/api/search, commits scope; docs.gitlab.com/api/commits "Get a single commit").

An answered item that is not an object, or that lacks a field a hit reads, is a `GitLabAPIError`.
`GitLabSearchForge.forge_cuts()` is always empty: GitLab's basic search documents no result cap and no partial
answer. Rate limits: `Transport` waits out a 429 (`Retry-After`, else backoff), then raises `GitLabRateLimitError`,
exit 1.

### D6 — The driver: merge order, laziness, cut

`search_document(forge=, request=)`:
1. **Merge.** The driver takes the forge's searches in rounds. Each round takes the next hit of every search that
   still holds one, in the forge's order (D5's table; on GitHub, D4's order). Round one sends every search (AC-1.1).
   A search asks for a page beyond its first only while the driver holds fewer than `limit + 1` hits. Every later
   round stops the moment the driver holds `limit + 1` hits.
2. **Laziness.** Hits are taken only until `limit + 1` are held or every search is used up. A search fetches its next
   page only when its previous page is used up, so, every search's first page aside, no page is asked for past the
   one holding the extra hit (AC-3.1).
3. **Print.** The first `limit` hits, completed by `forge.complete`.
4. **Cut**, in this order: `"--limit"` when more than `limit` hits are held, then `forge.forge_cuts()`
   (`"result_cap"`, `"incomplete_results"`, D4). Empty when none holds (AC-3.2).
5. **Exit.** `EXIT_OK` when at least one hit is printed, else `EXIT_NO_HIT`; the cut never changes it (AC-3.3). An
   API error from a search or from `complete` propagates (D2): exit 1, nothing printed (AC-2.6).

Rejected: concatenating the searches. A large first search would hide the others, and later searches would never be
sent.

### D7 — The state vocabulary

| Vocabulary | GitHub | GitLab |
|---|---|---|
| `open` | `state` `open` | `opened`; a merge request's `locked` |
| `closed` | `closed` (a PR only when `pull_request.merged_at` is null) | `closed` |
| `merged` | a PR whose `state` is `closed` and whose `pull_request.merged_at` is set | `merged` |

Sources:
- GitHub: the search item's `state` and `pull_request.merged_at` (docs.github.com/en/rest/search/search, "Search issues
  and pull requests" response schema).
- GitLab: issue and MR states (docs.gitlab.com/api/search; docs.gitlab.com/api/merge_requests). `locked` is "short-lived
  and transitional", a merge in progress, so the item is still open.

A commit's state is null. A state outside the table is printed as the forge spells it (Residuals).

### D8 — The document

`{"hits": [ … ], "cut": [ … ]}`, written by the package's `_common.print_json`. Each hit has these keys, in this order:

| Key | Item hit | Comment hit | Commit hit |
|---|---|---|---|
| `kind` | `issue` or `pr` | its item's | `commit` |
| `number` | GitHub number, GitLab iid | its item's | null |
| `state` | D7 | its item's | null |
| `sha` | null | null | the commit's SHA |
| `title` | the item's title | its item's | the first line of the message |
| `url` | the item's web URL | its item's | the commit's web URL |
| `matched` | `title_or_body` | `comment` | `message` |
| `comment_id` | null | the comment's id, an integer | null |
| `comment_url` | null | the comment's web URL | null |

`cut` lists the names from D6 step 4, and is empty when there is none. An answer with no hit prints
`{"hits": [], "cut": [...]}`, the cut holding any forge cut, and exits 10 (AC-3.3). Diagnostics are `logging` lines on
standard error.

### D9 — Callers, usage text and their tests

Callers (AC-7.1, UB-4). The rest of each text stays as it is.
- G.4 in `clients/claude/agents/issue-intake-agent.md` and in the `prompt` of
  `clients/kiro/agents/issue-intake-agent.json`. This sentence:
  - old: "Retrieve open AND recently closed issues via the detected ISSUE_MECHANISM (`list-issues`, including a
    closed-state query) and search them for the same defect or an adjacent one."
  - new: "Search open AND closed issues for the same defect or an adjacent one via the detected ISSUE_MECHANISM:
    `issue search "<terms>" --kind issue`, the same spelling on the GitHub and the GitLab wrapper, matches titles,
    bodies and comments and prints each hit's `state`; exit 10 is no hit, and a non-empty `cut` means narrow the terms
    or raise `--limit`."

  Its three branches (open match, closed match, no match) are unchanged.
- The copy of `docs/ci-capacity-ladder.md` "## Rung 2" in `prompts/setup-kiro.txt`. This parenthesis:
  - old: "(`list-issues`, including a closed-state query, plus a title/body search on the mechanism's terms)"
  - new: "(`issue search "<the mechanism's terms>" --kind issue`, the same spelling on both wrappers, which matches
    titles, bodies and comments of open and closed issues; exit 10 is no match)"

  The closed-as-done, closed-as-rejected and open-issue sentences are unchanged.

Lists (AC-7.2):
- "Subcommands you rely on": Claude adds issue search (`issue search`) after the `list-issues` entry, in that file's
  "GitHub verb (GitLab spelling)" form; Kiro adds issue search / `issue search`.
- `prompts/setup-claude.txt` Part 5.3: the GitHub list reads `` `list-issues`, `issue search` ``, and the GitLab list
  `` `issue list/show/create/comment/close/reopen`, `issue search` ``.
- `prompts/setup-kiro.txt` Part 6.2: the GitHub list reads `` `list-issues`, `issue search` ``, and the GitLab list
  `` `issue list`, `issue search` ``.

Usage docstrings (AC-7.3). Each entry script gets one entry beside its issue verbs:
`python scripts/<wrapper>.py issue search "<terms>" [--kind issue|pr|commit] [--label NAME] [--author LOGIN]
[--created-from TIME] [--created-to TIME] [--limit N]`, with the exit codes "0 hits printed, 1 host failure, 2 usage, 10
no hit". Comment lines follow, saying that each forge matches by its own rules:
- GitHub's query syntax applies, so a qualifier in the query text applies;
- GitLab looks up the iid that a query ending in `#<digits>` names;
- GitLab ignores a query of only a stop word;
- GitLab's commit search also answers the commit that a SHA in the query names.

Both docstrings carry the same four statements. In `gitlab_wrapper.py`'s Exit codes paragraph, 10 also names
`issue search` with no hit. The GitHub "Layout:" paragraph and the comment above `gitlab_wrapper.COMMAND_DEST` each
gain one sentence: a verb of an existing group is added by that group's module, as `claim.py` and `issue.py` add
`issue search` from `_issue_search.py`. `docs/forLLMConsumption.md`: no edit; it names no wrapper subcommand but
`call`.

Tests (AC-7.4), in `test/test_wrapper_verb_instructions.py`:
- **Path constants** for the two intake files.
- **Sections:**
  - `G4_INTAKE_CLAUDE` (`Section`) and `G4_INTAKE_KIRO` (`KiroAgentPromptSection`): start "G.4 DUPLICATE AND
    ADJACENCY CHECK", end `PARAGRAPH_END_RE`;
  - `RUNG_2_SETUP_KIRO`: start "## Rung 2 —", end `H2_END_RE`, as the Rung 1 Sections.
- **`PRESENT_ROWS`:**
  - "issue search", "the same spelling on" and "open AND closed" at the three new Sections;
  - one row per host list or entry: "`list-issues`, `issue search`" and "`issue list/show/create/comment/close/reopen`,
    `issue search`" at `PART_5_3`; "`list-issues`, `issue search`" and "`issue list`, `issue search`" at `PART_6_2`;
    "issue search (`issue search`)" at `SUBCOMMANDS_CLAUDE`; "issue search / `issue search`" at `SUBCOMMANDS_KIRO`;
  - UB-4's branch phrases: "An open issue already covers it", "A recently closed issue covers it" and "Nothing covers
    it" at both G.4 Sections; "closed-as-done", "closed-as-rejected" and "If an open issue exists" at
    `RUNG_2_SETUP_KIRO`.
- **`ABSENT_ROWS`:** "plus a title/body search on the mechanism's terms" at `RUNG_2_SETUP_KIRO`, and "`list-issues`,
  including a closed-state query" at all three.

The docstring test sits in each forge's new `main` test module. It walks the entry from the line naming `issue search`
to the next usage line, and checks that the entry names:
- every option string of the verb's parser except `-h` and `--help`;
- the exit-code text `0 hits printed, 1 host failure, 2 usage, 10 no hit`, a constant of the test;
- the four statements, which are constants of the test.

The base docstring has no such entry, so the test fails on the base.

### D10 — The forge cases

`test/forge/forge_issue_search.py` and `test/forge_gitlab/forge_issue_search.py` run on the session's
`ephemeral_repository` / `ephemeral_project`. Everything goes through the wrapper except the branch push.

A module-scoped fixture creates, as `forge_subcommands.py` does:
- a label `forge-search-label`, distinct from `forge-label`;
- issue A, its title holding the title word, carrying the label;
- a comment on A holding the comment word, which A's title and body lack. Its `id` and web URL are recorded: on GitHub
  the created comment's `html_url`, on GitLab `<A's web_url>#note_<id>`.
- issue B holding the closed word, then closed;
- a PR/MR titled with the PR word, from a branch `forge-search-pull-request` (distinct from `forge-pull-request`) with
  one commit off the seed. Each suite pushes it with its `ephemeral.py` `push_branch(*, git=, default_branch=,
  branch=)`: GitLab's as it is; on GitHub, the steps of `forge_subcommands.py` `_push_branch` move into
  `test/forge/ephemeral.py` `push_branch`, with the branch as a parameter, the file and the commit message named from
  the branch as GitLab's `_branch_file` and `BRANCH_COMMIT_MESSAGE` name them, and `git checkout <default branch>` in a
  `finally`, and `_push_branch` calls it with `forge-pull-request`. It is not merged.

Each role has a fixed letter-only word that is absent from the seed. The search is confined to the run's repository
or project.

Each assertion runs through a bounded wait: a `time.monotonic` deadline and a pause between tries, as
`test/forge_gitlab/ephemeral.py` `fetch_seed` and `wait_until_checked` poll.
- Exit 10, or exit 0 without the awaited hit, waits for the index (`docs/api-reference/github/conventions.md`
  "Asynchronous and eventually consistent behaviour").
- Any other exit fails at once.
- At the deadline, the case fails and shows the last document.
- The pause keeps the module's GitHub search requests (two per try without `--kind`) within GitHub's search rate
  limit.

The cases:
- `issue search <comment word>`: a hit with `matched` `comment`, `number` A, and the recorded `comment_id` and
  `comment_url`; exit 0 (AC-6.1).
- `issue search <closed word>`: a hit for B with `state` `closed`.
- `issue search <PR word> --kind pr`: a hit with `kind` `pr` and the PR/MR's number.
- `issue search <comment word>` with each filter alone gives AC-6.1's comment hit, exit 0:
  - `--label forge-search-label`;
  - `--author` with the token's own login or username (`call users/get-authenticated`; GitLab `call
    software-supply-chain-security#as-a-regular-user-1`);
  - `--created-from` and `--created-to`, each set to A's own `created_at`. The ends are inclusive, so no clock is
    compared.
- `issue search "<seed subject>" --kind commit`, the subject being the first line of the seed commit's message (`call
  repos/get-commit`; GitLab `call create#retrieve-a-commit`, on `seed_sha`): a hit whose `sha` is `seed_sha`.
- Last, with no wait: `issue search <absent word>` gives exit 10 and exactly `{"hits": [], "cut": []}`.

Nothing is pushed to the default branch, and the pushed branch carries no workflow or CI file. So
`test/forge_gitlab/forge_subcommands.py` `test_no_pipeline_has_run`, collected after this module, still holds. On
GitHub the branch is cut from the seed, which `test/forge/forge_fixture.py` asserts holds nothing under
`.github/workflows/`, so no workflow can run, as for `forge_subcommands.py`'s own branch.

### Patterns followed and deviations

Followed:
- discovered command modules;
- nested groups (`claim.py` `register`, `_common.add_command`);
- records by id through the registry and the transport, with no hand-built API URL (report §5 principle 1);
- a Strategy whose hierarchy shows in the names (`SearchForge`, `GitHubSearchForge`, `GitLabSearchForge`);
- field constants;
- fake-host tests through `main`;
- #85's contract copy, cut and exit-table patterns.

Deviations, flagged:
- the two identical `_search_contract.py` copies (D2);
- `_`-prefixed adapter modules imported by `claim.py` and `issue.py` (D1);
- the item search's text-match media type sent past its record's `accept` (D2, D4);
- `_page_items` rewritten on top of `Transport.page_responses` (D2);
- the GitHub searches, sent through `Transport.page_responses`, skip `registry.pages`' query-name check; they send
  only `q` and `per_page`, both in their records' `query_params` (D4);
- a constructed GitLab note URL (D5);
- one read per printed hit for GitHub comment URLs and GitLab commit URLs (D4, D5).

## Testing Strategy

| Layer | Where | What |
|---|---|---|
| contract | `src/payload/test/test_github_api_search_contract.py` | the two copies are one text; examples of the type functions; AC-2.1's parsers; AC-5.2 on both fakes |
| GitHub through `main` | `src/payload/test/test_github_api_issue_search.py` | `FakeGitHub` (`route`, `list_failure`), recorded URLs and `RecordedRequest.header(name=)` asserted exactly, `assert_every_request_routed`; the docstring test |
| GitLab through `main` | `src/payload/test/test_gitlab_api_issue_search.py` | `FakeGitLab.script` (exact URLs in order; an unscripted request fails), exact request list, stdout JSON, exit code; the docstring test |
| transport | `src/payload/test/test_github_api_transport.py`, new cases | `page_responses` follows `link` as given and fetches lazily; `pages`' existing cases unedited |
| properties | `test/test_github_api_issue_search_properties.py` | Hypothesis: the driver on both contract copies, `searchable_query`, `start_instant`/`end_instant`, `Filters.admits`, `github_item_hits` |
| marker | `src/payload/test/test_github_wrapper_marker.py`, `src/payload/test/test_gitlab_wrapper_marker.py` | an `issue search xx` row in `REFUSED_ARGV` |
| instructions | `test/test_wrapper_verb_instructions.py` | D9's Sections and rows |
| forge | `test/forge/forge_issue_search.py`, `test/forge_gitlab/forge_issue_search.py`; `test/forge/ephemeral.py` `push_branch` and `test/forge/forge_subcommands.py` `_push_branch` (D10) | D10 |
| regressions | the existing suites, unedited | UB-1, UB-2, UB-5 |

- The new `src/payload/test/` module names match the `config/toolchain.json` `not_installed` patterns
  (`test_github_api_*.py`, `test_gitlab_api_*.py`).
- The GitHub cases live outside `github_wrapper_fixtures.CASES`, so the fork parity test runs none of them.
- The contract test runs each forge inside its own `monkeypatch.context()`, because both fakes patch urllib.
- The Hypothesis properties live in `test/` only, and the `src/payload/test/` suites stay pytest-only (cross-wrapper
  decision X1, `.claude/specs/issue-17-github-wrapper-foundation/review/review-latest.md`). Each property test takes the
  `scripts_on_path` fixture through `usefixtures` (as `test/test_github_api_call_properties.py`) and loads the module
  it tests inside its body: both contract copies by path, and `_issue_search.py` by import.

E2E: nothing is deployed. The CI jobs `forge` and `forge-gitlab` (`.github/workflows/ci.yml`, `python
scripts/run_tests.py --workers 1 test/forge` and `… test/forge_gitlab`) run D10 against github.com and gitlab.com on
the change's pull request, and their success is the end-to-end evidence.

## Correctness Properties

Each entry gives the test kind, then its oracle. "Both" means one case per forge, through `main` on its fake.

- AC-1.1 — example, both, with no `--kind`.
  - GitHub: two searches, with `q` `QUERY repo:o/r is:issue` and `QUERY repo:o/r is:pull-request`. Both are sent
    even with `--limit 1` while the first holds more hits. Each sends the text-match `Accept` and `per_page`.
  - GitLab: searches with `scope` `issues`, `merge_requests` and `notes`, each with `search` = `QUERY`, `search_type`
    = `basic` and no `state`. All three are sent even with `--limit 1` while the first scope holds more hits.
- AC-1.2 — example, both, per kind.
  - GitHub: only the kind's search, `is:issue` or `is:pull-request` in `q`.
  - GitLab: the scopes of D5's table. A note on the other kind in the notes answer prints no hit, and no parent list
    is sent for it.
- AC-1.3 — property: for any item with any list of text matches (comment matches with ids, other matches, none),
  `github_item_hits` equals a reference. The reference has the item hit unless the matches are non-empty and all name
  comments, then one comment hit per distinct id in first-appearance order. Every item gives at least one hit.
  - Example, both: a comment-only match prints its comment hit alone, with its item's number, state, title and URL.
  - Example, GitLab: a system note, a commit note and a snippet note print nothing; a note whose parent no list
    answers prints nothing and logs a warning.
  - Example, both: every printed number is an answered item of a searched kind.
- AC-1.4 — example, both: each filter alone, then all four together. On both, an author in another case is admitted;
  a label in another case is admitted on GitHub and prints no hit on GitLab.
  - GitHub: `q` holds `label:"x"`, `author:y`, and each of the three `created:` forms. An `--author` holding a space
    and a `--label` holding `"`, for each of which the fake answers an item whose `user.login` or `labels[].name` is
    not that value, print no hit, as on GitLab.
  - GitLab: no filter is sent. Items and note parents outside a filter print no hit.
  - Property: `Filters.admits` equals a reference, for both `fold_labels` values, over generated label lists,
    usernames and instants.
- AC-2.1 — example: both parsers are built through the entry scripts. For `issue search`, the option strings,
  positionals, dests, defaults, `nargs`, choices and required flags are equal. The two `_search_contract.py` files are
  byte-identical.
- AC-2.2 — example: AC-5.2's case. Also an example, both: each hit type has D8's keys in order, with the null rules.
  Every row of D7's table is covered, parametrised:
  - GitHub: an open issue, a closed issue, an open PR, a closed unmerged PR, a merged PR;
  - GitLab: `opened`, `closed`, `merged`, `locked`.
- AC-2.3 — example, both: one hit, every request answered, exit 0.
- AC-2.4 — example, both: no hit, exit 10, `{"hits": [], "cut": []}`.
- AC-2.5 — example, both, parametrised: an unknown option; an unknown kind; an empty query; a one-character query in
  white space; created ends outside D3's grammar on every supported Python (a text that is no date; a month 13; a
  week date); `--limit` 0 and a negative limit; each filter with `--kind commit`. Each records no request and exits 2.
  - Property: `searchable_query` accepts exactly the texts whose stripped length makes a searchable query, and returns
    the stripped text.
  - Property: for any datetime, with or without an offset and with the `Z` spelling, `start_instant` and
    `end_instant` of its `isoformat()` give that instant in UTC without fractions. For any date, they give its first
    and its last second.
- AC-2.6 — example, both: an error answer from each of these, each giving exit 1, empty standard output and no later
  request:
  - a search page, the first one and a later one;
  - a parent list (GitLab);
  - a `complete` read (GitHub `issues/get-comment`, GitLab `create#retrieve-a-commit`).
- AC-2.7 — example: each kind (the AC-1.2 and AC-4.1 cases) and each filter (the AC-1.4 cases) exits 0 on both fakes,
  and the contract's `EXIT_*` values are exactly 0, 1, 2 and 10. AC-2.1's test shows the same kinds and filters on
  both parsers.
- AC-3.1 — property, on both contract copies: for any searches (each a list of pages of hits) and any limit,
  `search_document` prints the first `limit` hits of a reference round merge. It sends every search, and asks for no
  page beyond a search's first once it holds `limit + 1` hits.
  - Example, both: hits spread over pages, with the limit met on a later page (on GitLab, every notes page but the
    last holds `MAX_PER_PAGE` notes, the chunk D5 counts). The recorded requests hold each search's first page and no
    page after the one holding the extra hit. On GitLab with no `--kind` and `--limit 1`, `issues` and
    `merge_requests` answer one hit each, and the `notes` first page is full (`MAX_PER_PAGE` notes), names a next
    page and holds only system notes. The recorded requests are exactly those three pages.
- AC-3.2 — example, both:
  - more hits than the limit gives `["--limit"]`;
  - exactly the limit and no further page gives `[]`.

  GitHub only:
  - with no `--kind`, the `is:issue` search answered in full, and the `is:pull-request` search's `total_count` above
    the items it answered but not above the items both searches answered, with no next page, gives `["result_cap"]`;
  - a read up to the cap page, which links a next page and whose `total_count` names more items than were answered,
    requests no further page and gives `["result_cap"]`;
  - a page answering `incomplete_results` true gives `["incomplete_results"]`;
  - the limit and an incomplete page together give `["--limit", "incomplete_results"]`.
- AC-3.3 — example: a cut leaves the exit unchanged.
  - both: one hit and `--limit`'s cut, exit 0;
  - GitHub: no hit with `["incomplete_results"]`, exit 10;
  - both: an error after a page that set a cut, exit 1.
- AC-4.1 — example, both, with `--kind commit`.
  - GitHub: `search/commits` with `q` `QUERY repo:o/r` and `Accept` `application/vnd.github+json`.
  - GitLab: one search with `scope` `commits`, `search_type` `basic` and no `ref`.
- AC-4.2 — example, both: commits over two pages give one hit each, with `sha`, a first-line `title` and `matched`
  `message`. GitHub takes `url` from `html_url`; GitLab from one `create#retrieve-a-commit` per printed hit, and none
  for an unprinted one. Limit and cut behave as in AC-3.
- AC-5.1 — the mapping table below: every criterion of Requirements 1 to 4 except AC-2.1 has a `main` case on both
  fakes.
- AC-5.2 — example: equivalent fakes on both forges: an open issue whose title matches, a closed issue matched only by
  a comment, an open PR/MR whose title matches, and one commit. The same argv runs on both, with no `--kind` and with
  `--kind commit`. The documents' keys are equal at every level, the `kind`, `state` and `matched` values are equal,
  and so are the exit codes.
- AC-6.1, AC-6.2 — integration, both forges: D10.
- AC-7.1, AC-7.2 — example: D9's `PRESENT_ROWS` and `ABSENT_ROWS`. Each row ties the spelling to one host's list or
  entry, because the same spelling cannot show which list holds it.
- AC-7.3 — example, both: D9's docstring test.
- AC-7.4 — the two tests above.
- UB-1 — regression: the fork parity test and both compat suites pass unedited, as do the existing `list-issues`,
  `get-issue`, `get-issue-comments`, `issue list` and `call` cases. `issues.py` has no diff; `claim.py` and `issue.py`
  carry only D1's diff.
- UB-2 — regression: `test_github_api_search.py` passes unedited and `families/search.py` has no diff. AC-1.1's case
  shows the text-match `Accept` comes from the adapter.
- UB-3 — example: the `REFUSED_ARGV` rows `issue search xx` are refused before any request, as each file's other rows
  are, on both wrappers.
- UB-4 — example: D9's branch-phrase rows.
- UB-5 — regression: `test_the_wrapper_imports_only_the_standard_library` and `test_standard_library_only` walk the
  package directories, the new modules included.

## Security Considerations

- **Credential.** No new credential path. `complete`'s reads go through records to the configured API origin, and no
  option takes a token (D3). `Transport.page_responses` holds every page, each `link` target included, to
  `API_ROOT`'s origin.
- **Ephemeral guard.** Both entry scripts' `_refuse_unless_ephemeral` runs before the handler (UB-3).
- **External input.** Titles come from anyone who can open an item. They are printed only inside the JSON document,
  where `json.dumps` escapes control characters, and are read as data. No body, comment text or text-match fragment is
  printed.
- **The query.** `QUERY` is sent as one query-parameter value, encoded by the transport, and never goes into a path.
  A qualifier in it acts as GitHub reads it (Residuals). A GitHub filter value is checked again by `Filters.admits`
  (D5), so a value GitHub reads as further qualifiers prints no item outside the filter.
- **Requests.** Read-only records only; nothing is written to either forge.

## Operability

Not applicable: a command-line verb shipped with the wrappers, with nothing deployed. Diagnostics are the entry
scripts' existing `logging` lines on standard error, and the verb reaches a project only through a release.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.2 | `GitHubSearchForge.searches`, `GitLabSearchForge.searches` | the request cases of `test_github_api_issue_search.py` and `test_gitlab_api_issue_search.py` |
| AC-1.3 | `github_item_hits`, `gitlab_note_chunk_hits` | `test/test_github_api_issue_search_properties.py`; both modules' hit cases |
| AC-1.4 | the GitHub `q`, `Filters.admits` | both modules' filter cases; the property |
| AC-2.1 | `add_search_arguments` | `test_github_api_search_contract.py` parser and identity tests |
| AC-2.2 | D7, D8 | `test_github_api_search_contract.py` cross-forge test; both modules' state and key cases |
| AC-2.3, AC-2.4 | `search_document` | both modules' exit cases |
| AC-2.5 | D3 type functions, `refuse_usage` | both modules' refusal cases; the properties |
| AC-2.6 | D2 handlers | both modules' failure cases |
| AC-2.7 | the contract's exit codes | every case above |
| AC-3.1 to AC-3.3 | `search_document`, `forge_cuts` | the driver property; both modules' paging and cut cases |
| AC-4.1, AC-4.2 | the commit searches | both modules' commit cases |
| AC-5.1 | the cases above | both modules |
| AC-5.2 | both adapters | `test_github_api_search_contract.py` cross-forge test |
| AC-6.1, AC-6.2 | the verb on the forges | `test/forge/forge_issue_search.py`, `test/forge_gitlab/forge_issue_search.py`; CI jobs `forge`, `forge-gitlab` |
| AC-7.1, AC-7.2 | D9 caller texts | `test/test_wrapper_verb_instructions.py` rows |
| AC-7.3, AC-7.4 | entry docstrings | both modules' docstring tests; the rows |
| UB-1, UB-2, UB-5 | unchanged modules, new modules | the existing suites and scans, unedited |
| UB-3 | entry guards | both marker tests' `REFUSED_ARGV` rows |
| UB-4 | D9 caller texts | the branch-phrase rows |

## Residuals

- Requirements' residuals (housekeeping, product-management dedupe, review and commit/snippet comments, other branches, semantic/advanced search, existing verbs, CI search #85): `requirements.md` `## Residuals`.
- Until a release with the verb is promoted, the installed wrapper and the toolchain copies of the intake agent and the orchestrator keep today's verbs and texts.
- `docs/ci-capacity-ladder.md` Rung 2, read here on the installed wrapper, gains `issue search` when the release holding the verb is promoted; one findings-ledger row records it.
- GitHub documents neither that `text_matches` names every matching comment nor how many fragments it returns: a comment it omits is not printed, and its item prints as `title_or_body` (D4).
- A comment deleted between indexing and `issues/get-comment` makes that read fail: exit 1.
- A forge state outside D7's table is printed as the forge spells it.
- A GitLab token without read access to a scope gets an empty answer for it, not an error: that kind exits 10, not 1.
- A qualifier in `QUERY`, a `repo:` one included, applies as GitHub reads it (AC-7.3), so it can widen the search past the repository. Such a hit's `number` and `comment_id` belong to the other repository, which no hit key names, and `complete` reads that comment under this repository's path.
- GitLab's basic-search matching (word-prefix for issues, substring for notes and merge requests) decides a GitLab hit; one query can answer differently on the two forges.
- An item opened by a GitHub App: GitHub documents `author:app/<slug>` (docs.github.com "Searching issues and pull requests", "Search by author"), which `Filters.admits` drops against `user.login` `<slug>[bot]` (`dependabot[bot]` in docs.github.com "Automating Dependabot with GitHub Actions"), and `author:<slug>[bot]` is undocumented.
