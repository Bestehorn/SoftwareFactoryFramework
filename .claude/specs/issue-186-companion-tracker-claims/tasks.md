# Tasks — issue #186: point issue claims and the backlog at the companion's tracker

Tier: M. Inputs: `requirements.md` (frozen), the approved `design.md` (DL-016). A TEST task writes the rows the design's
test sections name; an IMPL task builds the sections and symbols it names. Wave split: DL-017.

## Every wave

- Product files only: no task edits a toolchain file (`project-specific.md`).
- TEST tasks together, then the wave's commands once (red); IMPL tasks together, then once (green); one commit per
  wave; captures `evidence/red/wave-<n>.txt`, `evidence/green/wave-<n>.txt` (`spec-phase-implement.md`).
- Red on an assertion, never on import or collection: a new name is read after an assertion that it exists
  (`load_script`'s `names`, `require`, `assert hasattr`); a text pin fails an assertion naming a missing place.
  "Passes before" marks a guard, as does every module no TEST task of the wave edits.
- An IMPL task restates the docstrings C9 names in its files; shipped code stays Python 3.9 standard library.
- AC-6.1 is provisional (Q001): the other answer rewrites 1.6's sentence and 1.3's constant, and no other task; the
  rewritten sentence keeps its `companion show` key and the words `companion issue`, which 3.1 finds at
  `close-session.md` only in that sentence.

## Wave 1 — C1, C2 and the AC-6.1 sentence

```
python scripts/run_tests.py src/hooks/tests src/payload/test/test_install_mode*.py \
  src/payload/test/test_{framework_settings,instruction_corpus_budget,framework_installer_*}.py \
  test/test_{install_mode,framework_root}_agreement.py test/test_*_texts.py test/test_{layout,toolchain_manifest}.py \
  test/test_{wrapper_verb_instructions,release_install_instructions,session_title,selection_dependencies}.py \
  test/test_{no_ai_attribution_rule,agent_rule_references,instruction_corpus_budget}.py \
  test/test_{fake_claude,git_hooks,gate_framework_paths_contract,gate_fleet_stop_properties,run_identity_parked}.py \
  test/test_framework_settings_readers.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 1.1 TEST: `test_remote_location_reads_the_url_grammar` (Hypothesis),
  `test_companion_location_refuses_a_checkout_without_origin` (C1's three problems, no URL in a message),
  `test_bound_companion_is_none_outside_no_commit`. Red: each, on `load_script`'s `names` (C1's five names). Passes
  before: the #174 rows. — Files: `src/payload/test/test_install_mode_companion.py` — Validates: AC-3.2, UB-1
  — Pair: 1.4
- [x] 1.2 TEST: `test_the_companion_mode_reader_agrees_with_install_mode` (Hypothesis),
  `test_the_companion_mode_reader_starts_no_process`. Red: both, on `require` of `hooklib.companion_mode` and
  `install_mode.bound_companion`. Passes before: the other rows. — Files: `test/test_install_mode_agreement.py`
  — Validates: AC-4.2, AC-5.1 — Pair: 1.4, 1.5
- [x] 1.3 TEST: `test_the_companion_issue_closes_at_the_end_state`: C7's AC-6.1 sentence, one constant with the
  site's letter (X at `work-issue.md`, else N), in the Companion bound text (its lead to the end of its sentence or
  bullet, cut by a function 3.1 reuses) of the No-commit install block, "# The no-commit install", the definition of
  done and the no-commit Step 7, one case each. Red: every case. Passes before: the other rows. — Files:
  `test/test_companion_texts.py` — Validates: AC-6.1 — Pair: 1.6
- [x] 1.4 IMPL: C1 (`bound_companion`, `RemoteLocation`, `remote_location` on § Data, `companion_location`,
  `CompanionOriginError`) and C9's `framework-root.json` entry. — Files: `src/payload/scripts/install_mode.py`
  — Validates: AC-3.2, UB-1 — Pair: 1.1, 1.2
- [x] 1.5 IMPL: C2 (`_recorded_root` under `framework_root`; `companion_mode`, its comment naming its twin). — Files:
  `src/hooks/hooklib.py` — Validates: AC-4.2, AC-5.1, UB-1 — Pair: 1.2
- [x] 1.6 IMPL: C7's AC-6.1 sentence as a Companion bound sentence keyed on `companion show` exiting 0, at 1.3's four
  places (in `work-issue.md` and the orchestrator inside the one Companion bound bullet 3.4 completes); every sentence
  a site holds is kept. — Files: `clients/claude/commands/{work-issue,continue-work,close-session}.md`,
  `clients/claude/agents/issue-work-orchestrator.md` — Validates: AC-6.1, AC-7.1, UB-2, UB-6 — Pair: 1.3

## Wave 2 — the wrappers' routing and the gates (C3 to C6)

```
python scripts/run_tests.py src/hooks/tests src/payload/test/test_git{hub,lab}_*.py \
  src/payload/test/test_install_mode*.py test/test_git{hub,lab}_*.py test/test_wrapper_verb_instructions.py \
  test/test_install_mode_agreement.py test/test_{framework_settings_readers,worktree_install_texts}.py \
  test/test_forge_{support,gitlab_support}.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 2.1 TEST: § Testing Strategy's world and fake host (routed as `test_github_wrapper_team_claims.py` routes its
  place) and the module's rows of § Acceptance Criteria Mapping, with § Correctness Properties' examples (UB-3 over
  `_start_cases`). Red: every row but two, on exit, line or requests (today a tracker read goes to the target, a
  write gets the no-commit line). Passes before: `test_pull_request_verbs_address_the_target`,
  `test_refused_pull_request_verbs_stay_refused_in_companion_mode`. — Files:
  `src/payload/test/test_github_wrapper_companion.py` (new) — Validates: AC-1.1 to AC-3.2, AC-8.1, UB-3, UB-4
  — Pair: 2.8
- [x] 2.2 TEST: `test_every_subcommand_is_classified` gains the tracker class; its three UB-1 rows gain tracker-read
  rows, `test_the_marker_refusal_comes_first` a companion-mode record; `test_reads_and_pushes_are_unchanged_in_no_commit`
  accepts for a tracker verb processes that are each `MODE_READ_COMMAND` (C3 step 2), and still none for a
  pull-request verb;
  `test_a_claims_place_answering_another_name_runs_the_claims_verbs`. Red: the classification, on asserting
  `TRACKER_HANDLERS` and `_is_tracker`, and the tracker-read rows of `test_an_install_without_install_mode_sends_as_before`,
  on `missing.lookups` (today a read imports nothing). Passes before: the rest. — Files:
  `src/payload/test/test_github_wrapper_{no_commit,team_claims}.py` — Validates: AC-2.1, UB-1, UB-2, UB-5 — Pair: 2.8
- [x] 2.3 TEST: 2.1 on GitLab (`gitlab_wrapper_fixtures.py`, the settings naming the target), plus
  `test_a_companion_on_the_target_origin_host_is_named`; UB-3 over `test_gitlab_wrapper_compat.py`
  `test_issue_start_refusals`'s cases. Red, passes before: as 2.1. — Files:
  `src/payload/test/test_gitlab_wrapper_companion.py` (new) — Validates: as 2.1 — Pair: 2.9
- [x] 2.4 TEST: 2.2's first three edits on GitLab, red on asserting `_tracker_handlers`. — Files:
  `src/payload/test/test_gitlab_wrapper_no_commit.py` — Validates: AC-2.1, UB-1, UB-2, UB-5 — Pair: 2.9
- [x] 2.5 TEST: `test_companion_mode_runs_one_claim_check`. Red: the cases without a claims place (the gate starts no
  process today). Passes before: those with one (#191),
  `test_no_commit_allows_the_worktree_without_running_the_wrapper`. — Files: `src/hooks/tests/test_delivery_gates.py`
  — Validates: AC-5.1, UB-2 — Pair: 2.10
- [x] 2.6 TEST: `test_companion_mode_judges_a_create_by_its_provenance`. Red: the wrapper samples and the `Target:`
  create (`_no_commit_refusal` answers each today). Passes before: the `gh`/`glab` and unsplittable samples,
  `test_committed_install_judges_provenance_as_before`, `test_no_commit_blocks_every_create_call`. — Files:
  `src/hooks/tests/test_gate_filing.py` — Validates: AC-4.2, UB-2, UB-3 — Pair: 2.11
- [x] 2.7 TEST: `test_a_gate_started_from_the_target_logs_under_the_companion` and the docstring's step 5, restated
  for AC-5.1: the gate runs the companion's wrapper, which refuses the placeholder credential with exit 2
  (`github_wrapper._load_token`), so the companion's log holds the gate's `NO_VERDICT` line for `issue=7`, the
  target's none. Red: that row (today the no-commit `ALLOW`). Passes before: the rest. C5 turns the row red without
  it (DL-018). — Files: `test/e2e_installer/e2e_companion.py` — Validates: AC-5.1 — Pair: 2.10
- [x] 2.8 IMPL: C3 (`Route`, `TRACKER_HANDLERS`, `_is_tracker`, `_route` steps 1 to 7, `_compare_with_target`, the
  refusals of § Error handling, `main`) and C9's docstrings. — Files: `src/payload/scripts/github_wrapper.py`,
  `src/payload/scripts/github_api/commands/claim.py` — Validates: AC-1.1 to AC-3.2, AC-8.1, UB-1 to UB-5
  — Pair: 2.1, 2.2
- [x] 2.9 IMPL: C4 (`Route`, `_tracker_handlers`, `_is_tracker`, `_route` with C4's steps, § Error handling's lines
  as `GitLabNoCommitRefusedError`, `_run`) and C9's docstrings. — Files: `src/payload/scripts/gitlab_wrapper.py`,
  `src/payload/scripts/gitlab_api/{errors,commands/issue}.py` — Validates: as 2.8 — Pair: 2.3, 2.4
- [x] 2.10 IMPL: C5 (`run` runs the claim check in `lib.companion_mode`) and C9's docstrings. — Files:
  `src/hooks/gate_claim.py` — Validates: AC-5.1, UB-1, UB-2 — Pair: 2.5, 2.7
- [x] 2.11 IMPL: C6 (`CreateCall` records a wrapper program, whose create reaches `_judge_call` in companion mode) and
  C9's docstring. — Files: `src/hooks/gate_filing.py` — Validates: AC-4.2, UB-1 to UB-3 — Pair: 2.6

## Wave 3 — the texts, the forge session, the map (C7 to C9)

```
python scripts/run_tests.py test/test_*_texts.py test/test_forge_*.py test/test_{layout,toolchain_manifest}.py \
  test/test_{wrapper_verb_instructions,release_install_instructions,session_title,selection_dependencies}.py \
  test/test_{no_ai_attribution_rule,intake_tier_twins,agent_rule_references,instruction_corpus_budget}.py \
  test/test_git{hub,lab}_{wrapper,graphql}_contract.py src/hooks/tests/test_{gate_filing,delivery_gates}.py \
  src/payload/test/test_{instruction_corpus_budget,framework_installer_*,merge_steward,memory_compile_root}.py \
  src/payload/test/test_{install_mode_companion,framework_settings}.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 3.1 TEST: § Correctness Properties AC-4.1, AC-7.1 (`test_the_companion_tracker_at_each_site`: per AC-7.1 site,
  each place of its C7 row cut with 1.3's function, C7's phrases searched there only, the unbound sentences
  unchanged), AC-7.2 and AC-7.3. Red: every new row, on a missing place or phrase. Passes before: 1.3's row,
  `BOUND_BRANCH_ROWS`, `test_no_commit_work_texts.py`. — Files: `test/test_companion_texts.py` — Validates: AC-4.1,
  AC-7.1 to AC-7.3, UB-2, UB-6 — Pair: 3.4 to 3.6
- [x] 3.2 TEST: `test_a_companion_session_writes_only_the_companion_and_one_pull_request` (C8's steps 1 to 9);
  `CREATION_SITES` gains `_target_issue`, `_companion_issue`, `_second_companion_issue` (`create_issue`) and
  `_open_pull` (`create_pull_request`). Red: none locally; the layout rows pass. — Files:
  `test/forge/forge_companion_session.py` (new), `test/test_forge_suite_layout.py` — Validates: AC-9.1 — Pair: 3.7,
  2.8 (in CI)
- [x] 3.3 TEST: 3.2's test on GitLab, in `companion_project`, the notes whose `system` is false. Red: none locally;
  `gitlab_module_problems` passes. — Files: `test/forge_gitlab/forge_companion_session.py` (new) — Validates: AC-9.1
  — Pair: 3.8, 2.9 (in CI)
- [x] 3.4 IMPL: C7's `work-issue.md` and orchestrator rows, one Companion bound bullet each around 1.6's sentence.
  — Files: `clients/claude/commands/work-issue.md`, `clients/claude/agents/issue-work-orchestrator.md` — Validates:
  AC-7.1, AC-7.2, UB-2 — Pair: 3.1
- [x] 3.5 IMPL: C7's rows for `auto-work.md`, `continue-work.md` (Step 5) and `close-session.md` (Step 2). — Files:
  `clients/claude/commands/{auto-work,continue-work,close-session}.md` — Validates: AC-7.1, UB-2, UB-6 — Pair: 3.1
- [x] 3.6 IMPL: C7's rows for both rules and the intake, the rules under the corpus budget. — Files:
  `clients/claude/rules/{issue-tracking,issue-filing-discipline}.md`, `clients/claude/agents/issue-intake-agent.md`
  — Validates: AC-4.1, AC-7.3 — Pair: 3.1
- [x] 3.7 IMPL: C8's GitHub support (`companion_name`, `_run_repository`, `companion_repository`,
  `prepare_companion_checkout`, `target_path_arguments`). — Files: `test/forge/ephemeral.py` — Validates: AC-9.1
  — Pair: 3.2
- [x] 3.8 IMPL: C8's GitLab support (`companion_path`, `_run_project`, `companion_project`,
  `prepare_companion_checkout`, `target_path_arguments`). — Files: `test/forge_gitlab/ephemeral.py` — Validates:
  AC-9.1 — Pair: 3.3
- [x] 3.9 IMPL: C9's map bullets, the map under its cap. — Files: `docs/forLLMConsumption.md` — Validates: C9 (no
  criterion) — Pair: none; its readers are in the command

## Final

E2E: 3.2's and 3.3's test in CI's `forge` and `forge-gitlab` jobs, on `sff-test-*` repositories it creates and
deletes; its verdict on the pushed head is the evidence. No human step.

- [x] F.1 VERIFY: the conductor, after wave 3's commit:
  1. `git fetch origin --prune --no-auto-gc`; `git merge origin/main`, conflicts resolved line by line.
  2. `python scripts/run_checks.py --group lint --group types --group security`; every failure fixed in one pass.
  3. On the merged head, in `evidence/green/final.txt` (first line `# tasks: F.1`), green with no skip or xfail: the
     modules of the three waves' first commands in one `run_tests.py` call, then the installer end-to-end suite.
  4. `git diff --name-only origin/main...HEAD` names only design § Files, this spec directory and the ledger files:
     no toolchain file.
  5. Each § Residuals line of both documents: one `memory_compile.py ledger add` where its `search` finds none;
     Q001's line as its answer routes it; the rows committed before the push; `tmp/` emptied.
  6. One push; `create-pr`; the PR's `ci` run awaited in the foreground, bounded: every job `success`, the E2E test
     passed, not skipped, in `forge` and `forge-gitlab`, 2.7's row in both `installer-e2e` legs; a red run read whole
     and fixed in one push.
  7. `adversarial-verifier`, then one delta review of the diff (`spec-phase-implement.md` § VERIFY).
  8. `evidence/REPORT.md`, citing step 6's verdict in `evidence/regress/ci-<run id>-<sha>.txt`.

  — Files: `evidence/`, `docs/findings-ledger.md` (by the tool) — Validates: AC-9.1 on both forges; AC-5.1 (2.7) on
  both `installer-e2e` legs — Pair: 1.1 to 3.9

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1 to AC-1.3, AC-3.1, AC-8.1, UB-3, UB-4 | 2.1, 2.3 (UB-3 also 2.6) | 2.8, 2.9 (UB-3 also 2.11) |
| AC-2.1, UB-5 | 2.2, 2.4 (AC-2.1 also 2.1, 2.3) | 2.8, 2.9 |
| AC-3.2 | 1.1, 2.1, 2.3 | 1.4, 2.8, 2.9 |
| AC-4.1, AC-7.3 | 3.1 | 3.6 |
| AC-4.2 | 1.2, 2.6 | 1.5, 2.11 |
| AC-5.1 | 1.2, 2.5, 2.7 | 1.5, 2.10 |
| AC-6.1 | 1.3 | 1.6 |
| AC-7.1, AC-7.2 | 3.1 | 3.4 (AC-7.1 also 1.6, 3.5) |
| AC-9.1 | 3.2, 3.3, F.1 step 6 | 3.7, 3.8, 2.8, 2.9 |
| UB-1 | 1.1, 2.2, 2.4 | 1.4, 1.5, 2.8 to 2.11 |
| UB-2 | 2.2, 2.4 to 2.6, 3.1 | 1.6, 2.8 to 2.11, 3.4, 3.5 |
| UB-6 | 3.1 | 1.6, 3.5 |
