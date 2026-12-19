# Prompt — issue #84: a backlog search verb on both forge wrappers

Tier: M — one new search verb on two product wrappers with one contract, its tests on fakes and on ephemeral forge
repositories, and the dedupe steps that use it; the name, the JSON shape and how a comment hit is named are design
choices (DL-001).

Kind: FEATURE.

## Goal

Neither product wrapper has a search verb, so agents dedupe by listing issues and reading titles, and miss matches in
bodies and comments. The search records exist in the bare layer (`github_api/families/search.py`
`search/issues-and-pull-requests`, `search/commits`; `gitlab_api/families/analytics.py` `analytics#search-a-project`),
reachable only through a raw `call` no instruction mentions, with forge-specific output and no matching comment named.
Wanted: one search verb on both wrappers with one contract, used by the dedupe steps.

## Scope (the ask)

- Query text matched in title, body and comments of issues and PRs/MRs, open and closed, selectable by kind, with
  label, author and date qualifiers where both forges support them (issue AC-1).
- One JSON shape on both forges, the matching comment named for a comment hit, every page read or the cut stated
  (GitHub search caps at 1,000 results), the wrappers' exit codes (AC-2).
- Commit-message search under the same rules (AC-3).
- Forge-suite cases on ephemeral `sff-test-*` repositories on both forges, a comment-only hit included (AC-4).
- The dedupe steps of issue-intake, issue-work-orchestrator, issue-housekeeping and ladder Rung 2, in both clients and
  the setup prompts, use the verb (AC-5).
- Unchanged: `list-issues`, `issue list` and `call` behave as today (UB-1).

## Decided at CLASSIFY (reversible; posted on the issue)

- Names (report decision 5, its recommendation): new verbs only, in the `<noun> <verb>` vocabulary on BOTH wrappers;
  `list-issues`, `get-issue`, `get-issue-comments` and GitLab `issue list` keep their contracts (the GitHub flat names
  are pinned to the fork by `test/test_github_wrapper_fork_parity.py`). The exact names are the design's.
- Exit codes (report decision 4): the new verbs use the report's proposed table (0 ok, 1 host failure, 2 usage, 5
  unsupported on this forge or tier, 10 a no-result verdict if the design wants one); no existing verb's codes change.
  The same table issue #85 uses for `ci runs` and `ci grep`.
- Delivery (report decision 11): this issue is its own tier-M spec.

## Out of scope

- CI run and CI-log search (issue #85).
- Moving existing verbs to the shared exit-code table or to noun-verb names (the convenience layer).
- The installed toolchain copies (release and promotion).

## Tests

Every acceptance criterion and unchanged-behaviour clause is pinned by a test. E2E: the forge suites
(`test/forge/`, `test/forge_gitlab/`) exercise the verb against github.com and gitlab.com on ephemeral repositories;
CI runs them.
