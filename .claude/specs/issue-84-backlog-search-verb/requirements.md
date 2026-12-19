# Requirements — issue #84: a backlog search verb on both forge wrappers

Tier: M. Kind: FEATURE. Scope: `prompt.md`, DL-001 and DL-002 — the issue's AC-1 to AC-5 and UB-1, its work items,
and the CLASSIFY decisions (`<noun> <verb>` names on both wrappers, the report's exit table for the new verb only, its
own spec); not CI run and log search (#85), the convenience layer or the installed toolchain copies.

## User Prompts

1. Operator, quoted in issue #84 `## Ask`: "For various operations, agents need to have 'search' capabilities for
   issues, comments and various other pieces of data on the backlog. A recent instance with the old wrappers is as
   follows: 'The agent found no duplicate. The wrapper has no text search, so it checked by reading the titles of the
   seven open issues and the hundred most recent closed ones (back to issue 879), not by searching issue bodies.' We
   need to have extensive search functionality offered by the wrappers so that we can properly search for issues, CI
   runs etc. Check if such functionality is available for our new wrapper scripts. If not, file issues using the issue
   intake agent." The backlog run derived this spec from the issue body with no interview (`qa_log.md`); the CLASSIFY
   decisions are posted on the issue.

Design review iteration 1 (DL-005) removed the `docs/ci-capacity-ladder.md` site from AC-7.1 and restated AC-1.3 and
AC-1.4's GitLab reason; it brought no new user prompt. Design review iteration 2 (DL-006) restated AC-1.2's GitHub
qualifier and AC-2.5's created-time form; it brought no new user prompt.

## Overview

GitHub `list-issues` (`src/payload/scripts/github_api/commands/issues.py` `cmd_list_issues`) filters by state, labels
and assignee; GitLab `issue list` (`src/payload/scripts/gitlab_api/commands/issue.py` `list_issues`) by state, assignee
and labels. Neither searches text, so a dedupe step reads titles and misses a match in a body or a comment. The forges'
search operations are records of the bare layer (`github_api/families/search.py` `search/issues-and-pull-requests` and
`search/commits`; `gitlab_api/families/analytics.py` `analytics#search-a-project`), reachable only through `call`, with
each forge's output and no matching comment named. This change adds a search verb to both wrappers with one contract
over issues, PRs/MRs, their comments and commit messages, and has the dedupe steps name it.

## Glossary

- **Search verb** — the new verb of `src/payload/scripts/github_wrapper.py` and `src/payload/scripts/gitlab_wrapper.py`,
  named in the `<noun> <verb>` vocabulary (DL-002); design.md fixes the name, and whether the commit search is the same
  verb or a second one ("the search verb" then means both).
- **Item** — an issue, or a PR/MR (GitHub pull request, GitLab merge request). **Kind** — issue, PR/MR or commit.
- **Comment** — a comment on an item: GitHub an issue comment (`IssueComment`); GitLab a user note on an issue or a
  merge request, as its notes search returns them (GitLab source `lib/gitlab/project_search_results.rb` `notes_finder`).
- **Forge search** — GitHub `search/issues-and-pull-requests` and `search/commits`
  (`docs/api-reference/github/rest/search.md` "Search issues and pull requests", "Search commits"); GitLab
  `analytics#search-a-project` with the scopes `issues`, `merge_requests`, `notes` and `commits`
  (`docs/api-reference/gitlab/rest/analytics.md` "Search a project").
- **Hit** — one item whose title or body matched, one comment that matched (a **comment hit**), or one commit whose
  message matched.
- **Filters** — label, author, created-from and created-to. An item matches them when it carries the label, was opened
  by the user named, and was created at or after created-from and at or before created-to (ISO 8601 date or date-time).
- **Searchable query** — query text of two characters or more; GitLab ignores a shorter query
  (docs.gitlab.com/user/search/, "Fewer than two characters").
- **Limit** — the most hits the search verb prints; an option with a default design.md sets.
- **Cut** — the output's statement that the forge holds matches beyond the printed hits, naming its cause: the limit,
  GitHub's result cap, or an incomplete answer.
- **Exit table** — `docs/reports/forge-convenience-layer-2026-11-29.md` §5 principle 4, as the search verb uses it: 0
  ok, 1 host failure, 2 usage, 5 unsupported on this forge, 10 no hit.
- **State vocabulary** — the one set of item states both wrappers print; design.md's table gives each forge state its
  vocabulary value.

## Requirements

### Requirement 1 — Text search over items and their comments (issue AC-1)

As an agent checking for a duplicate before filing, I want one verb that finds query text in the titles, bodies and
comments of open and closed issues and PRs/MRs, so that a match outside a title is not missed.

- AC-1.1 WHEN the search verb is given a searchable query, THE wrapper SHALL send it to the forge search of the
  repository's or project's items, open and closed, in title, body and comments: GitHub `search/issues-and-pull-requests`
  with the query restricted to the repository and with no `in:` qualifier (omitted, "the title, body, and comments are
  all searched": docs.github.com "Searching issues and pull requests"); GitLab `analytics#search-a-project` with the
  scopes `issues`, `merge_requests` and `notes`.
- AC-1.2 WHEN the kind option names issues or PRs/MRs, THE search verb SHALL search only the items of that kind and
  their comments (GitHub `is:issue` or `is:pull-request`; GitLab the scope `issues` or `merge_requests`, and the notes
  on that kind); WHEN it is not given, both.
- AC-1.3 THE search verb SHALL print one hit per item whose title or body matched and one comment hit per comment the
  forge search names as matched (GitHub: a text match on the comment; GitLab: a note of the `notes` scope), a comment
  whose item's title and body do not match included. Every hit SHALL belong to an item of a searched kind that the
  forge search answered.
- AC-1.4 WHEN filters are given, THE search verb SHALL print only the hits whose item matches every given filter, on
  both forges: GitHub as the `label:`, `author:` and `created:` qualifiers; GitLab against the item's record, as basic
  search takes no date, label or author filter (`label_name` and `author_username` are advanced-search filters,
  Premium and Ultimate only: docs.gitlab.com/api/search "Search a project").

### Requirement 2 — One contract on both forges (issue AC-2)

As an agent that works on either forge, I want the verb to take the same flags and print the same keys on both, so that
one instruction serves GitHub and GitLab.

- AC-2.1 THE search verb SHALL take the same option strings, positionals and defaults on both wrappers.
- AC-2.2 THE search verb SHALL print one JSON document holding the hits and the cut, its keys the same on both forges.
  Every hit SHALL carry the same keys: the kind; the number (GitLab: iid) and the state in the state vocabulary, null
  for a commit; the SHA, null for an item; the title (a commit: the first line of its message); the web URL; where it
  matched — the item's title or body, a comment, or the commit's message; and the comment's id and web URL, null unless
  it is a comment hit.
- AC-2.3 WHEN at least one hit is printed and every request was answered, THE search verb SHALL exit 0.
- AC-2.4 WHEN no hit is printed and every request was answered, THE search verb SHALL exit 10.
- AC-2.5 IF an argument is malformed (an unknown option or kind, a query that is not searchable, a created time
  outside the ISO 8601 calendar date or date-time form that design.md D3 fixes, a limit below one, a filter given with a
  commit search), THEN THE search verb SHALL send no request and exit 2.
- AC-2.6 IF a request fails, THEN THE search verb SHALL stop and exit 1.
- AC-2.7 THE search verb SHALL exit with no code outside the exit table. It SHALL offer only kinds and filters both
  forges express (issue AC-1), so no kind or filter leads it to exit 5 on either forge.

### Requirement 3 — Every page, or the cut (issue AC-2)

As an agent running the search in a bounded foreground call, I want it to read every page up to my limit and to say
when the forge holds more, so that an empty or short answer is never mistaken for a complete one.

- AC-3.1 THE search verb SHALL read each forge search it sends page after page until it holds more hits than its limit
  or the forge has no further page, and SHALL print at most the limit's number of hits.
- AC-3.2 WHEN the forge holds a hit beyond the printed ones, THE cut SHALL name the limit. WHEN GitHub ends the read at
  its per-search result cap while its `total_count` names more results, THE cut SHALL name the result cap. WHEN a page
  answers `incomplete_results` true, THE cut SHALL name an incomplete answer (docs.github.com/en/rest/search/search: the
  results each search provides are capped; on a timeout "the response has the `incomplete_results` property set to
  `true`"). WHEN none of these holds, THE output SHALL state no cut.
- AC-3.3 A cut SHALL NOT change the exit code AC-2.3 to AC-2.6 give.

### Requirement 4 — Commit-message search (issue AC-3)

As an agent checking whether a defect was already fixed, I want the same verb to search commit messages, so that one
contract covers the backlog and the history.

- AC-4.1 WHEN asked to search commits with a searchable query, THE wrapper SHALL send it to the forge's commit search
  over the default branch: GitHub `search/commits` with the query restricted to the repository ("Only the default
  branch is considered": docs.github.com/en/rest/search/search); GitLab `analytics#search-a-project` with the scope
  `commits` and no `ref`.
- AC-4.2 THE search verb SHALL print one hit per commit the forge's commit search answers, under Requirements 2 and 3.

### Requirement 5 — Tests on fakes of both forges (issue work item)

As the maintainer, I want every criterion proven against fakes of both forges, so that the contract rests on test
evidence without the network.

- AC-5.1 For every criterion of Requirements 1 to 4 but AC-2.1, a test SHALL run the search verb through the entry
  script's `main` against its forge's fake host (`src/payload/test/github_wrapper_fixtures.py`,
  `src/payload/test/gitlab_wrapper_fixtures.py`) and assert the requests sent, the output and the exit code, on both
  forges.
- AC-5.2 A test SHALL build both entry scripts' parsers and assert AC-2.1; a test SHALL run the search verb with the
  same arguments on both fakes, over items, comments and commits that design.md makes equivalent, and assert AC-2.2's
  keys.

### Requirement 6 — Cases on the forges (issue AC-4)

As the maintainer, I want the verb exercised against github.com and gitlab.com, so that the real search answers a
comment-only match, every kind and every filter.

- AC-6.1 `test/forge/` and `test/forge_gitlab/` SHALL each, on the run's `sff-test-*` repository or project, comment on
  an issue with a term its title and body lack, and assert, after a bounded wait for the forge's search index, that the
  search verb prints a comment hit naming that comment's id and web URL and exits 0.
- AC-6.2 Each SHALL also assert a hit for a closed issue; with the PR/MR kind, a hit for the run's PR or MR; with each
  filter in turn, AC-6.1's comment hit; a commit hit for a term of a default-branch commit message; and exit 10 with no
  hit and no cut for a query nothing matches.

### Requirement 7 — Callers and usage text (issue AC-5)

As an agent following the framework's instructions, I want the dedupe steps to name the verb, so that no duplicate
check rests on reading titles.

- AC-7.1 WHERE one of these callers checks for an existing issue before filing, it SHALL name the search verb, with its
  spelling on each host, and search open and closed issues with it: G.4 "DUPLICATE AND ADJACENCY CHECK" in
  `clients/claude/agents/issue-intake-agent.md` and in the `prompt` of `clients/kiro/agents/issue-intake-agent.json`;
  the copy of `docs/ci-capacity-ladder.md` "## Rung 2" in `prompts/setup-kiro.txt`.
- AC-7.2 "Subcommands you rely on" in `clients/claude/agents/issue-work-orchestrator.md` and
  `clients/kiro/agents/issue-work-orchestrator.md`, and the minimum sets of `prompts/setup-claude.txt` "### Part 5.3"
  and `prompts/setup-kiro.txt` "### Part 6.2", SHALL list the search verb with its spelling on each host.
- AC-7.3 THE usage docstrings of both entry scripts SHALL list the search verb with its options and exit codes, and
  SHALL state that each forge matches by its own rules, naming: GitHub's query syntax (a qualifier in the query text
  applies); GitLab's lookup of the iid a query ending `#<digits>` names (`lib/gitlab/search_results.rb`
  `issuable_params`); GitLab ignoring a query of only a stop word (docs.gitlab.com/user/search/); GitLab's commit
  search also answering the commit a SHA in the query names (`lib/gitlab/project_search_results.rb` `find_commits`).
- AC-7.4 A test SHALL assert that each text of AC-7.1 and AC-7.2 names the search verb on each host
  (`test/test_wrapper_verb_instructions.py`), and a test SHALL assert AC-7.3's docstring content.

## Unchanged behaviour

- UB-1 GitHub `list-issues`, `get-issue` and `get-issue-comments` (`issues.py`), GitLab `issue list` (`issue.py`), and
  `call` on both wrappers with its refusals and its destructive gate SHALL CONTINUE TO take the same arguments, send the
  same requests, print the same output and exit with the same codes as on the base;
  `test/test_github_wrapper_fork_parity.py`, `src/payload/test/test_github_wrapper_compat.py` and
  `src/payload/test/test_gitlab_wrapper_compat.py` SHALL CONTINUE TO pass with no assertion edited (issue UB-1).
- UB-2 Every record of `github_api/families/search.py` SHALL CONTINUE TO send `ACCEPT_JSON`, and
  `src/payload/test/test_github_api_search.py` SHALL CONTINUE TO pass with no assertion edited.
- UB-3 While the test marker is set, both entry scripts' `_refuse_unless_ephemeral` SHALL CONTINUE TO refuse a
  non-ephemeral repository or project before any subcommand runs, the search verb included.
- UB-4 The callers of AC-7.1 SHALL CONTINUE TO check open and closed issues before filing, and to act on an open
  match, a closed match and no match as on the base.
- UB-5 Both entry scripts and their packages SHALL CONTINUE TO import only the Python 3.9 standard library.

E2E: the wrappers are command-line programs and nothing is deployed. The CI jobs `forge` and `forge-gitlab`
(`.github/workflows/ci.yml`: `python scripts/run_tests.py --workers 1 test/forge` and `… test/forge_gitlab`) run
Requirement 6's cases against github.com and gitlab.com on every pull request; their success on the change's pull
request is the end-to-end evidence.

## Residuals

- Issue AC-5 names issue-housekeeping, but neither `clients/claude/agents/issue-housekeeping-agent.md` nor
  `clients/kiro/agents/issue-housekeeping-agent.json` searches the tracker for a duplicate: Phase A A.2 searches local
  history (`git log --all --oneline --grep`) and the codebase. This change edits neither.
- The product-management agents' "DUPLICATE AND ADJACENCY CHECK" (`clients/claude/agents/product-management-agent.md`,
  its Kiro twin) also dedupes with `list-issues`; the issue does not name it.
- Pull-request review comments on the diff, and comments on commits or snippets, as hits.
- Commit search on a branch other than the default; semantic or hybrid search (GitHub `search_type`); GitLab advanced
  search and its server-side filters.
- Moving existing verbs to the exit table or to noun-verb names: the convenience layer. CI search: issue #85.
