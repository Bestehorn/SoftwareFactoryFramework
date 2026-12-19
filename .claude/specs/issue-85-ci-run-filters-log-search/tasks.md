# Tasks — issue #85: CI run filters and job-log search on both forge wrappers

Tier: M. Derived from `requirements.md` (frozen) and `design.md` (approved, DL-005); nothing is added. Shorthand in
prose: CC = `src/payload/test/test_github_api_ci_contract.py`, GH = `src/payload/test/test_github_api_ci_group.py`,
GL = `src/payload/test/test_gitlab_api_ci.py`, VI = `test/test_wrapper_verb_instructions.py`, GHP =
`test/test_github_api_ci_properties.py`, GLP = `test/test_gitlab_api_ci_properties.py`; the two contract copies are
`src/payload/scripts/github_api/commands/_ci_contract.py` and `src/payload/scripts/gitlab_api/commands/_ci_contract.py`.

Rules for every task:

- A TEST task writes the cases design § Correctness Properties states for its criteria, with their oracles. Vocabulary
  names, forge values, option strings and expected documents are the test's own literals, never read from the module
  under test.
- Red for the right reason, an assertion, never a collection or import error: a test reaches a module this change adds
  only inside its body — a contract copy loaded by path (`assert path.is_file()`, then
  `importlib.util.spec_from_file_location`, the module registered in `sys.modules` before `exec_module` as
  `test/test_forge_gitlab_layout.py` `_load_by_path` does), `github_api.commands.ci_group` or `gitlab_api.commands.ci`
  imported with `importlib.import_module` after an `assert` that its file exists — never at module level or in a
  `parametrize` argument. A case through `main` needs nothing more: the base parser has no `ci`, so argparse exits 2
  and the case's exit-code and request assertions fail. The cases whose oracle is exit 2 with no request (AC-2.3's
  value outside the vocabulary, AC-2.4's usage refusals) pass on the base by design.
- The Hypothesis properties are in GHP and GLP, the `src/payload/test/` modules pytest-only (cross-wrapper decision
  X1); each of their tests takes a `scripts_on_path` fixture through `usefixtures` and imports or loads its module
  inside its body (the bullet above), as `test/test_github_api_call_properties.py` does.
- No task edits `github_wrapper_fixtures.py` or `gitlab_wrapper_fixtures.py` (their `CASES` included),
  `github_api/commands/ci.py`, `gitlab_api/commands/pipeline.py`, or an existing assertion (UB-1 to UB-3); GH's cases
  stay outside `CASES`.
- IMPL tasks: Python 3.9 standard library only, `mypy src` clean, the names design § D2 gives each file; a name another
  task of the same wave writes is called as that task spells it.
- Per wave: the TEST tasks together (red), then the IMPL tasks together (green), one commit.

## Wave 1 — the forge-neutral contract and the caller texts

Red: `python scripts/run_tests.py src/payload/test/test_github_api_ci_contract.py
test/test_github_api_ci_properties.py test/test_wrapper_verb_instructions.py`. Green: the same, plus
`test/test_setup_prompts_github_wrapper.py test/test_setup_prompts_gitlab_wrapper.py test/test_agent_rule_references.py
test/test_post_activity_prompts.py test/test_session_title.py test/test_release_install_instructions.py
test/test_no_ai_attribution_rule.py`, the two standard-library scans (`test/test_github_wrapper_coverage.py`,
`test/test_gitlab_api_properties.py`) and `test/test_mypy_baseline.py`.

- [x] 1.1 TEST: CC — the two contract copies are byte-identical; the exit codes are the exit table; on a fresh parser
  per verb, `add_runs_arguments` and `add_grep_arguments` hold D4's option strings, positionals and defaults (the four
  bounds included) and `--status` / `--event` choices equal to D3's names; a limit or bound of 0, a `--context` below
  0, a time `fromisoformat` rejects and an uncompilable `PATTERN`, `--job` or `--step` exit 2, and `instant` reads `Z`,
  no offset and a bare date as D4 states; `split_log` and `strip_ansi` examples. — Files:
  src/payload/test/test_github_api_ci_contract.py — Validates: AC-2.1, AC-2.4, AC-3.4, AC-4.1
- [x] 1.1b TEST: GHP — on both contract copies, the properties of AC-3.1 (a literal pattern, `re.escape`), AC-3.4 (line
  numbers from one over `split_log`, a final LF opening no line, one trailing CR and the first line's byte-order mark
  removed, `strip_ansi`; `before` / `after` up to `--context`) and AC-3.5 (hits in line order) on `search_lines`. —
  Files: test/test_github_api_ci_properties.py — Validates: AC-3.1, AC-3.4, AC-3.5
- [x] 1.2 TEST: VI — `Section`s for `prompts/setup-kiro.txt` "## Step F: Monitor CI" and its Rung 0, the Rung 0 of
  `docs/ci-capacity-ladder.md`, and the "One CI run per fix batch" bullet of `prompts/setup-claude.txt`; the
  `PRESENT_ROWS` and `ABSENT_ROWS` design § Correctness Properties gives AC-7.1 and UB-6, on those and the existing
  `SUBCOMMANDS_*`, `PR_*` and `MERGE_CLEANUP_*` sections. Red: no site names `ci runs` or `ci grep`, and both Rung 0
  copies say `runner_name=… labels=… steps=N`; the UB-6 rows are green on the base by design. — Files:
  test/test_wrapper_verb_instructions.py — Validates: AC-7.1, UB-6
- [x] 1.3 IMPL: both contract copies, one text, per D2 to D4 and D7's shared half: the option strings, defaults and help
  texts, `add_run_filter_arguments`, `add_runs_arguments`, `add_grep_arguments`; D4's type functions; D3's tables and
  `Forge`; the five exit codes; the abstract `CiForge`; `Job`, `LogRead`, `LogLine`; `split_log`, `strip_ansi`,
  `search_lines`; the `FIELD_*` / `KEY_*` constants. No import of its own package. The drivers are 2.5's. — Files:
  src/payload/scripts/github_api/commands/_ci_contract.py, src/payload/scripts/gitlab_api/commands/_ci_contract.py —
  Validates: AC-2.1, AC-2.4, AC-3.1, AC-3.4, AC-3.5, AC-4.1
- [x] 1.4 IMPL: D9 in `prompts/setup-kiro.txt` (Step F; its Rung 0: `ci runs --sha <sha>` and the `get-jobs` suffixes;
  Part 6.2's minimum list) and in `docs/ci-capacity-ladder.md` (Rung 0: the suffixes only, design § Residuals); every
  UB-6 sentence kept. — Files: prompts/setup-kiro.txt, docs/ci-capacity-ladder.md — Validates: AC-7.1, UB-6
- [x] 1.5 IMPL: D9 in `prompts/setup-claude.txt`: the "One CI run per fix batch" bullet of the `git-push.md`
  instructions and Part 5.3's minimum list; every UB-6 sentence kept. — Files: prompts/setup-claude.txt —
  Validates: AC-7.1, UB-6
- [x] 1.6 IMPL: D9 in both orchestrators: "Subcommands you rely on", "## PR" step 6, "## MERGE_CLEANUP" step 4; every
  UB-6 sentence kept. — Files: clients/claude/agents/issue-work-orchestrator.md,
  clients/kiro/agents/issue-work-orchestrator.md — Validates: AC-7.1, UB-6

## Wave 2 — the drivers and both adapters, through `main`

Red: `python scripts/run_tests.py src/payload/test/test_github_api_ci_group.py src/payload/test/test_gitlab_api_ci.py
src/payload/test/test_github_api_ci_contract.py src/payload/test/test_github_wrapper_marker.py
src/payload/test/test_gitlab_wrapper_marker.py test/test_github_api_ci_properties.py
test/test_gitlab_api_ci_properties.py`. Green: the same, plus F.2's suites, `test/test_mypy_baseline.py`,
`test/test_instruction_corpus_budget.py` and the two wrapper contract tests (`test/test_github_wrapper_contract.py`,
`test/test_gitlab_wrapper_contract.py`, whose `test_the_map_names_*` read the map 2.8 edits).

- [ ] 2.1 TEST: GH — through `main` on `FakeGitHub` (`enter_project`, `load_script`, `list_route`, `list_failure`,
  `job_log_routes`, `uncredentialed_route`, `redirect`), the recorded `GET` URLs asserted exactly and
  `assert_every_request_routed`: the GitHub half of every "both" entry of design § Correctness Properties from AC-1.1
  to AC-4.6; the AC-7.2 usage test (each `ci` usage entry names every option string its parser holds but `-h` and
  `--help`, walked from the parser, and the two name exits 0, 1, 2, 5 and 10). — Files:
  src/payload/test/test_github_api_ci_group.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-2.2, AC-2.3,
  AC-2.4, AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-3.5, AC-4.2, AC-4.3, AC-4.4, AC-4.5, AC-4.6, AC-5.1, AC-7.2
- [ ] 2.1b TEST: GHP — the AC-3.4 step-attribution property on `github_log_lines` against its reference. — Files:
  test/test_github_api_ci_properties.py — Validates: AC-3.4
- [ ] 2.2 TEST: GL — the same through `main` with `FakeGitLab.script` (exact URLs, an unscripted request fails),
  `write_config`, `run_main` and the exact request list; the AC-7.2 usage test. — Files:
  src/payload/test/test_gitlab_api_ci.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-2.2, AC-2.3, AC-2.4,
  AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-3.5, AC-4.2, AC-4.3, AC-4.4, AC-4.5, AC-4.6, AC-5.1, AC-7.2
- [ ] 2.2b TEST: GLP — the AC-3.4 section property on `gitlab_log_lines` (generated nested markers, some carrying
  options with and some without a space after a comma) against a reference stack. — Files:
  test/test_gitlab_api_ci_properties.py — Validates: AC-3.4
- [ ] 2.3 TEST: CC — AC-2.1's parser comparison of both entry scripts for `ci runs` and `ci grep` (option strings,
  positionals, dests, defaults, `nargs`, choices, required flags), holding AC-4.1's bounds; AC-5.2's equivalent fakes
  and argv, each forge inside its own `monkeypatch.context()`, with the oracle design § Correctness Properties gives
  AC-5.2. Red: neither parser has `ci`. — Files: src/payload/test/test_github_api_ci_contract.py — Validates: AC-2.1,
  AC-2.2, AC-4.1, AC-5.2
- [ ] 2.4 TEST: the `REFUSED_ARGV` rows `ci runs` and `ci grep x` in both marker modules, with answers in each file's
  served routes where it scripts them. Red: each wrapper parses before its guard, so the base exits 2 from argparse
  with no log record naming the marker (GitLab's no-config case: 2, not 1). — Files:
  src/payload/test/test_github_wrapper_marker.py, src/payload/test/test_gitlab_wrapper_marker.py — Validates: UB-4
- [ ] 2.5 IMPL: both contract copies, one text: `runs_document(*, forge, args)` per D5's first paragraph and
  `search_document(*, forge, args)` per D6, each returning D8's document and the exit code. — Files:
  src/payload/scripts/github_api/commands/_ci_contract.py, src/payload/scripts/gitlab_api/commands/_ci_contract.py —
  Validates: AC-1.2, AC-1.3, AC-1.5, AC-3.1, AC-3.2, AC-3.5, AC-4.2, AC-4.3, AC-4.4, AC-4.5, AC-4.6
- [ ] 2.6 IMPL: `ci_group.py` per D2, D3 and D5 to D7: `register` (the `ci` group, as `claim.py` `register`),
  `GitHubCiForge` (the workflow resolution, `runs`, `jobs`, `read_log`, `log_lines`), `github_log_lines`,
  `cmd_ci_runs` and `cmd_ci_grep` with D4's handler checks; D2's imports from `ci.py` and `_common.py`, nothing
  redefined. — Files: src/payload/scripts/github_api/commands/ci_group.py — Validates: AC-1.1, AC-1.4, AC-1.5, AC-2.2,
  AC-2.3, AC-2.4, AC-3.2, AC-3.3, AC-3.4, AC-4.5, AC-5.2
- [ ] 2.7 IMPL: GitLab `ci.py` per D2, D3 and D5 to D7: `GROUP`, `register` (`_common.add_group`, `add_command`),
  `GitLabCiForge`, `gitlab_log_lines`, `ci_runs` and `ci_grep` with D4's handler checks; D2's imports from
  `pipeline.py` and `_common.py`, nothing redefined. — Files: src/payload/scripts/gitlab_api/commands/ci.py —
  Validates: AC-1.1, AC-1.4, AC-1.5, AC-2.2, AC-2.3, AC-2.4, AC-3.2, AC-3.3, AC-3.4, AC-4.5, AC-5.2
- [ ] 2.8 IMPL: D9's usage lines in both entry scripts' docstrings, every existing line kept (`USAGE_CI_LINES`); the
  map's two wrapper-package bullets name the `ci` group, its verbs and the two contract copies (no criterion of its
  own; `test_llm_map_within_cap` holds the cap). — Files: src/payload/scripts/github_wrapper.py,
  src/payload/scripts/gitlab_wrapper.py, docs/forLLMConsumption.md — Validates: AC-7.2

## Wave 3 — the forge cases and the ledger row

Run: `python scripts/run_tests.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py` (each forge module
collected, nothing skipped, the ephemeral repository or project only); the cases themselves run in F.1's jobs, their
verdict. No red capture: 3.1 and 3.2 are green by design after wave 2 and no IMPL of this wave pairs with them; one
green capture declares 3.1, 3.2 and 3.3.

- [ ] 3.1 TEST: `test/forge/forge_ci_search.py` on `ephemeral_repository`, wrapper runs only: the GitHub forge cases of
  design § Testing Strategy; nothing pushed. — Files: test/forge/forge_ci_search.py — Validates: AC-6.1, UB-5
- [ ] 3.2 TEST: the same on `ephemeral_project`, the GitLab values of design § Testing Strategy. — Files:
  test/forge_gitlab/forge_ci_search.py — Validates: AC-6.1, UB-5
- [ ] 3.3 IMPL (the conductor's step, never a hand edit): the one findings-ledger row design § Residuals names
  (git-push.md's interim route), written in this worktree with `python scripts/memory_compile.py ledger add` and
  committed with wave 3, before the push. — Files: docs/findings-ledger.md — Validates: none by criterion (design §
  Residuals)

## Final

- [ ] F.1 E2E: nothing is deployed. The CI jobs `forge` and `forge-gitlab` of `.github/workflows/ci.yml` (`python
  scripts/run_tests.py --workers 1 test/forge`, `… test/forge_gitlab`) run 3.1's and 3.2's cases against github.com
  and gitlab.com on the change's pull request; their success is the end-to-end evidence (the log download is proven
  on the fakes only, `requirements.md` § Residuals). — Files: test/forge/forge_ci_search.py,
  test/forge_gitlab/forge_ci_search.py — Validates: AC-6.1, UB-5
- [ ] F.2 TEST (regression, writes nothing): unedited, green on wave 2's green run and in CI's `tests` leg — UB-1
  `test/test_github_wrapper_fork_parity.py`, `src/payload/test/test_github_wrapper_compat.py`,
  `src/payload/test/test_gitlab_wrapper_compat.py`; UB-2 the `wait-run` golden cases and
  `test_gitlab_wrapper_compat.py` `test_pipeline_wait_exit_codes`; UB-3 `src/payload/test/test_github_api_call.py`,
  `test_github_api_call_destructive.py`, `test_gitlab_api_call.py`, `test_gitlab_api_call_destructive.py`; UB-5
  `test/test_forge_support.py` and `test/test_forge_gitlab_support.py` (the `fetch_seed` refusals),
  `forge_ci_security.py` `test_no_workflow_has_run` and `forge_subcommands.py` `test_no_pipeline_has_run` in F.1's
  jobs; UB-7 `test/test_github_wrapper_coverage.py` `test_the_wrapper_imports_only_the_standard_library`,
  `test/test_gitlab_api_properties.py` `test_standard_library_only`. `git diff --name-only origin/main...HEAD` names
  neither `github_api/commands/ci.py` nor `gitlab_api/commands/pipeline.py`. — Files: none (read-only) — Validates:
  UB-1, UB-2, UB-3, UB-5, UB-7

## Coverage

| Criterion | TEST tasks |
|---|---|
| AC-1.1 to AC-1.5, AC-2.3, AC-3.2, AC-3.3, AC-4.2 to AC-4.6, AC-5.1, AC-7.2 | 2.1, 2.2 |
| AC-2.1, AC-4.1 | 1.1, 2.3 |
| AC-2.2 | 2.1, 2.2, 2.3 |
| AC-2.4 | 1.1, 2.1, 2.2 |
| AC-3.1, AC-3.5 | 1.1b, 2.1, 2.2 |
| AC-3.4 | 1.1, 1.1b, 2.1, 2.1b, 2.2, 2.2b |
| AC-5.2 | 2.3 |
| AC-6.1 | 3.1, 3.2 (F.1 runs them) |
| AC-7.1, UB-6 | 1.2 |
| UB-1, UB-2, UB-3, UB-7 | F.2 |
| UB-4 | 2.4 |
| UB-5 | 3.1, 3.2, F.2 |
