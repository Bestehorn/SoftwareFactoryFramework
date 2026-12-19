# Tasks — issue #84: a backlog search verb on both forge wrappers

Tier: M. From `requirements.md` (frozen) and `design.md` (approved, DL-007); nothing is added. Shorthand: under
`src/payload/test/`, CC = `test_github_api_search_contract.py`, GH = `test_github_api_issue_search.py`, GL =
`test_gitlab_api_issue_search.py`, TR = `test_github_api_transport.py`; PR =
`test/test_github_api_issue_search_properties.py`; VI = `test/test_wrapper_verb_instructions.py`; the contract copies
are `_search_contract.py` in `src/payload/scripts/github_api/commands/` and `src/payload/scripts/gitlab_api/commands/`.

Rules for every task:

- A TEST task writes the cases design § Correctness Properties gives its criteria, with their oracles. Names, forge
  values, option strings and expected documents are the test's own literals, never read from the module under test —
  except D9's docstring test, which reads the verb's option strings from its parser.
- Red is an assertion, never a collection or import error. A module this change adds is reached only inside a test
  body: a contract copy by path (`assert path.is_file()`, then `importlib.util.spec_from_file_location`, registered in
  `sys.modules` before `exec_module`, as `test/test_forge_gitlab_layout.py` `_load_by_path` does), `_issue_search` by
  `importlib.import_module` after an `assert` that its file exists; a method this change adds is asserted callable
  before it is called. A case through `main` needs nothing more: the base parser has no `issue search`, so argparse's
  exit 2 fails its exit-code and request assertions. The AC-2.5 refusals (exit 2, no request) pass on the base by
  design.
- Hypothesis only in PR; the `src/payload/test/` modules stay pytest-only (cross-wrapper decision X1). Each PR test
  takes `scripts_on_path` through `usefixtures`, as `test/test_github_api_call_properties.py` does.
- No task edits `github_wrapper_fixtures.py` or `gitlab_wrapper_fixtures.py` (their `CASES` included), `issues.py`,
  `families/search.py` or an existing assertion (UB-1, UB-2).
- IMPL: Python 3.9 standard library only, `mypy src` clean, the names design § D2 gives each file; a name a task of the
  same wave writes is called as that task spells it.
- Per wave: the TEST tasks together (red), then the IMPL tasks together (green), one commit.

## Wave 1 — the contract, the page reader and the caller texts

Red: `python scripts/run_tests.py` on CC, TR, PR and VI. Green: the same, plus
`src/payload/test/test_github_wrapper_compat.py` and `test/test_github_wrapper_fork_parity.py` (`pages` after 1.6), the
suites reading the edited texts (`test/test_setup_prompts_github_wrapper.py`, `test_setup_prompts_gitlab_wrapper.py`,
`test_agent_rule_references.py`, `test_post_activity_prompts.py`, `test_session_title.py`,
`test_release_install_instructions.py`, `test_no_ai_attribution_rule.py`), F.2's two standard-library scans and
`test/test_mypy_baseline.py`.

- [x] 1.1 TEST: CC — the two copies are byte-identical; `EXIT_*` are exactly 0, 1, 2 and 10; on a fresh parser,
  `add_search_arguments` holds D3's option strings, positionals, defaults and `--kind` choices; examples of
  `searchable_query`, `start_instant`, `end_instant` (a date, a date-time with and without an offset, `Z`, a space
  separator, fractions dropped) and `positive_count`, and their refusals (a text that is no date, a month 13, a week
  date, a limit of 0 or below); `refuse_usage` raises `ValueError` naming each filter given with the commit kind. —
  Files: src/payload/test/test_github_api_search_contract.py — Validates: AC-2.1, AC-2.5, AC-2.7
- [x] 1.2 TEST: PR — on both copies: AC-3.1's driver property (generated searches, each a list of pages of hits, and
  any limit, through a recording `SearchForge` subclass, against the reference round merge); AC-2.5's properties of
  `searchable_query`, `start_instant` and `end_instant`; AC-1.4's `Filters.admits` property for both `fold_labels`
  values. — Files: test/test_github_api_issue_search_properties.py — Validates: AC-1.4, AC-2.5, AC-3.1
- [x] 1.3 TEST: TR, new cases — `Transport.page_responses` yields each page's whole `Response`, follows each
  `rel="next"` target as given, and sends a page only when the previous one is used up; `pages`' cases unedited. —
  Files: src/payload/test/test_github_api_transport.py — Validates: AC-3.1, UB-1
- [x] 1.4 TEST: VI — the two intake path constants; the Sections `G4_INTAKE_CLAUDE`, `G4_INTAKE_KIRO`
  (`KiroAgentPromptSection`) and `RUNG_2_SETUP_KIRO`; D9's `PRESENT_ROWS` and `ABSENT_ROWS`. Red: no site names
  `issue search` and the old phrases are present; the UB-4 rows and the "open AND closed" row at `RUNG_2_SETUP_KIRO`
  are green on the base by design. — Files:
  test/test_wrapper_verb_instructions.py — Validates: AC-7.1, AC-7.2, AC-7.4, UB-4
- [x] 1.5 IMPL: both contract copies, one text, per D2, D3 and D6 to D8: every name D2 lists for them, the driver
  `search_document` included; D3's created-end grammar matched by the module itself; no import of its own package. —
  Files: src/payload/scripts/github_api/commands/_search_contract.py,
  src/payload/scripts/gitlab_api/commands/_search_contract.py — Validates: AC-1.4, AC-2.1, AC-2.5, AC-2.7, AC-3.1,
  AC-3.2, AC-3.3
- [x] 1.6 IMPL: `Transport.page_responses(path=, query=, api_version=, accept=)` per D2: the API version checked before
  anything is sent, every page through `_send` with `allowed_origin=API_ROOT`; `_page_items` on the same private
  generator, so `pages` sends the base's requests. — Files: src/payload/scripts/github_api/transport.py — Validates:
  AC-3.1, UB-1
- [x] 1.7 IMPL: D9 in `prompts/setup-kiro.txt` (the Rung 2 copy's parenthesis; Part 6.2's two lists) and in
  `prompts/setup-claude.txt` (Part 5.3's two lists); the closed-as-done, closed-as-rejected and open-issue sentences
  kept. — Files: prompts/setup-kiro.txt, prompts/setup-claude.txt — Validates: AC-7.1, AC-7.2, UB-4
- [x] 1.8 IMPL: D9's G.4 sentence in both intake agents (the Kiro text inside its `prompt` string), the three branches
  kept. — Files: clients/claude/agents/issue-intake-agent.md, clients/kiro/agents/issue-intake-agent.json —
  Validates: AC-7.1, UB-4
- [x] 1.9 IMPL: D9's "Subcommands you rely on" entries, each in its file's form. — Files:
  clients/claude/agents/issue-work-orchestrator.md, clients/kiro/agents/issue-work-orchestrator.md — Validates: AC-7.2

## Wave 2 — both adapters, their registration and the usage text, through `main`

Red: `python scripts/run_tests.py` on GH, GL, CC, PR and both marker modules. Green: the same, plus VI (it reads
`gitlab_wrapper.py` whole, which 2.8 edits), F.2's suites, the
suites reading the entry docstrings (`src/payload/test/test_github_api_call_destructive.py`,
`test_github_api_graphql_only.py`, `test_gitlab_api_call_destructive.py`, `test_gitlab_api_graphql_only.py`),
`test/test_gitlab_wrapper_coverage.py` and `test/test_mypy_baseline.py`.

- [x] 2.1 TEST: GH — through `main` on `FakeGitHub` (`enter_project`, `load_script`, `route`, `list_failure`), the
  URLs and `RecordedRequest.header(name=)` asserted exactly, `assert_every_request_routed`: the GitHub half of each
  "both" entry and each "GitHub" entry of design § Correctness Properties from AC-1.1 to AC-4.2; D9's docstring test
  (first asserting that the parser holds the verb and a usage line names `issue search`; then the entry names every
  option string of the verb's parser but `-h` and `--help`, the exit-code text
  and the four statements, each a constant of the test). — Files: src/payload/test/test_github_api_issue_search.py —
  Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.2, AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-2.7, AC-3.1, AC-3.2, AC-3.3,
  AC-4.1, AC-4.2, AC-5.1, AC-7.3, AC-7.4
- [x] 2.2 TEST: GL — the same with `FakeGitLab.script` (exact URLs in order; an unscripted request fails),
  `write_config` and `run_main`: the GitLab half and each "GitLab" entry, AC-3.1's all-system full `notes` page
  (exactly three requests) included; D9's docstring test, with 2.1's first assertions. — Files:
  src/payload/test/test_gitlab_api_issue_search.py —
  Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.2, AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-2.7, AC-3.1, AC-3.2, AC-3.3,
  AC-4.1, AC-4.2, AC-5.1, AC-7.3, AC-7.4
- [x] 2.3 TEST: PR — AC-1.3's property: for any item with any list of text matches, `github_item_hits` equals the
  reference design § Correctness Properties gives. — Files: test/test_github_api_issue_search_properties.py —
  Validates: AC-1.3
- [x] 2.4 TEST: CC — AC-2.1's comparison of both entry scripts' `issue search` parsers (option strings, positionals,
  dests, defaults, `nargs`, choices, required flags), each first asserted to hold the verb; AC-5.2's equivalent fakes
  and argv, with no `--kind` and with `--kind commit`, each forge inside its own `monkeypatch.context()`. — Files:
  src/payload/test/test_github_api_search_contract.py — Validates: AC-2.1, AC-2.2, AC-2.7, AC-5.2
- [x] 2.5 TEST: the `REFUSED_ARGV` row `issue search xx` in both marker modules. Red: each wrapper parses before its
  guard, so the base exits 2 from argparse with no log record naming the marker (GitLab's no-config case: 2, not 1).
  Each module's sentence that its fake answers every `REFUSED_ARGV` request is restated to except this row. — Files: src/payload/test/test_github_wrapper_marker.py, src/payload/test/test_gitlab_wrapper_marker.py —
  Validates: UB-3
- [x] 2.6 IMPL: GitHub `_issue_search.py` per D2, D4, D7 and D8 (`GitHubSearchForge`, `github_item_hits`,
  `cmd_issue_search`, `add_search_verb`, `ACCEPT_TEXT_MATCH`, `SEARCH_RESULT_CAP`; `Filters.admits` with `fold_labels`
  true); `claim.py` per D1 only. — Files: src/payload/scripts/github_api/commands/_issue_search.py,
  src/payload/scripts/github_api/commands/claim.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.2, AC-2.6,
  AC-3.2, AC-4.1, AC-4.2, AC-5.2
- [x] 2.7 IMPL: GitLab `_issue_search.py` per D2, D5, D7 and D8 (`GitLabSearchForge` with `search_type` `basic`,
  `gitlab_note_chunk_hits`, `search_issues`, `add_search_verb`; `Filters.admits` with `fold_labels` false); `issue.py`
  per D1 only. — Files: src/payload/scripts/gitlab_api/commands/_issue_search.py,
  src/payload/scripts/gitlab_api/commands/issue.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.2, AC-2.6,
  AC-4.1, AC-4.2, AC-5.2
- [x] 2.8 IMPL: D9's usage entry in both entry scripts' docstrings, `gitlab_wrapper.py`'s Exit codes paragraph naming
  10 for `issue search`, and the one sentence in the GitHub "Layout:" paragraph and above
  `gitlab_wrapper.COMMAND_DEST`; every existing line kept. — Files: src/payload/scripts/github_wrapper.py,
  src/payload/scripts/gitlab_wrapper.py — Validates: AC-7.3

## Wave 3 — the forge cases and the docs

Run: `python scripts/run_tests.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py
test/test_forge_support.py test/test_forge_gitlab_support.py` (each forge module collected, nothing skipped, the
ephemeral repository or project only). No red capture: the verb lands in wave 2, so 3.2 cannot be red, and 3.1 stops
in its fixture on the missing `push_branch` until 3.3. F.1's jobs are the cases' verdict; a local run against the
forges is possible with the test credentials `docs/forge-suite.md` names. One green capture declares 3.1 to 3.4.

- [ ] 3.1 TEST: `test/forge/forge_issue_search.py` on `ephemeral_repository`, everything through the wrapper but the
  branch push: D10's module-scoped fixture (the PR from `forge-search-pull-request`, pushed with the support module's
  `push_branch`, not merged) and D10's cases, each through its bounded wait, the absent-word case last with no wait. —
  Files: test/forge/forge_issue_search.py — Validates: AC-6.1, AC-6.2
- [ ] 3.2 TEST: the same on `ephemeral_project` with D10's GitLab values, GitLab's `push_branch` as it is. — Files:
  test/forge_gitlab/forge_issue_search.py — Validates: AC-6.1, AC-6.2
- [ ] 3.3 IMPL: D10's GitHub helper: `test/forge/ephemeral.py` `push_branch(*, git=, default_branch=, branch=)` takes
  `forge_subcommands.py` `_push_branch`'s steps, the file and the commit message named from the branch as GitLab's
  `_branch_file` and `BRANCH_COMMIT_MESSAGE` name them, `git checkout <default branch>` in a `finally`; `_push_branch`
  calls it with `forge-pull-request`, its assertions kept. — Files: test/forge/ephemeral.py,
  test/forge/forge_subcommands.py — Validates: AC-6.2
- [ ] 3.4 IMPL (through the tool, never a hand edit): the two findings-ledger rows the change owes, each run from this
  worktree as `python scripts/memory_compile.py ledger add --subject S --finding F --evidence E --why W` within the
  tool's row cap and committed with wave 3: `docs/ci-capacity-ladder.md` Rung 2 gains `issue search` when the release
  holding the verb is promoted (design § Residuals); once #85 lands, each package's `commands/` holds two contract
  modules that both define a positive count and an ISO-instant reader (`review/standards-reviewer/iteration-01.md`
  C7). — Files: docs/findings-ledger.md — Validates: none by criterion (`issue-filing-discipline.md` § The findings
  ledger; design § Residuals)

## Final

- [ ] F.1 E2E: nothing is deployed. The CI jobs `forge` and `forge-gitlab` of `.github/workflows/ci.yml` (`python
  scripts/run_tests.py --workers 1 test/forge`, `… test/forge_gitlab`) run 3.1's and 3.2's cases against github.com
  and gitlab.com on the change's pull request; their success is the end-to-end evidence (design § Testing Strategy,
  "E2E"). — Files: test/forge/forge_issue_search.py, test/forge_gitlab/forge_issue_search.py — Validates: AC-6.1,
  AC-6.2
- [ ] F.2 TEST (regression, writes nothing): the affected-test runs, unedited, green on wave 2's green run and in CI's
  `tests` leg — UB-1 `test/test_github_wrapper_fork_parity.py`, `src/payload/test/test_github_wrapper_compat.py`,
  `test_gitlab_wrapper_compat.py`, `test_github_api_call.py`, `test_gitlab_api_call.py`, TR's existing cases; UB-2
  `src/payload/test/test_github_api_search.py`; UB-5 `test/test_github_wrapper_coverage.py`
  `test_the_wrapper_imports_only_the_standard_library`, `test/test_gitlab_api_properties.py`
  `test_standard_library_only`. `git diff --name-only origin/main...HEAD` names neither `github_api/commands/issues.py`
  nor `github_api/families/search.py`, and `claim.py` and `issue.py` carry only D1's diff. — Files: none (read-only) —
  Validates: UB-1, UB-2, UB-5
- [ ] F.3 CHECKS: `python scripts/run_checks.py --group lint --group types --group security`, every failure it lists
  fixed in one pass before the push. — Files: none (read-only) — Validates: none by criterion (`post-activity.md`)
