# Tasks — issue #93: one framework-update issue per release across machines

Tier: M. Inputs: `requirements.md`, `design.md`. A TEST task writes the rows of design § Acceptance Criteria Mapping it
names, with the cases § Correctness Properties gives the same ids; expected strings are the module's own literals,
held in constants (`coding-standards.md` rule 1).

Conventions for every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, `.github/`, `.kiro/`,
  `CLAUDE.md` or `config/toolchain.json`.
- **Red on an assertion.** A new script is loaded by path after asserting the path is a file, and a name the change
  adds is read after an `assert hasattr` naming it (`test_framework_update_check.py` `load_check`); a new wrapper verb
  is red on argparse's exit 2, read as the row's exit-code assertion; a text row asserts its file exists first. Rows
  pinning unchanged behaviour pass in red; earlier waves' rows stay green. No red run fails on collection or import.
- **No skip, no xfail.** Git is asserted on PATH; `mypy src` stays clean. Hypothesis only for AC-1.4, AC-2.1, AC-5.2
  to AC-5.4 (design § Testing Strategy).
- **Captures** through `python scripts/run_tests.py <paths>`, saved as `evidence/red/wave-<n>.txt` and
  `evidence/green/wave-<n>.txt`. One commit per wave.

## Wave 1 — the check's public helpers, the filing gate, the wrapper verbs, the forge harness

Red: `python scripts/run_tests.py src/payload/test/test_framework_update_check.py src/hooks/tests/test_gate_filing.py
src/payload/test/test_github_api_issue_list.py src/payload/test/test_github_api_list_prs.py
src/payload/test/test_github_api_label.py src/payload/test/test_gitlab_api_mr.py
src/payload/test/test_gitlab_api_label.py test/test_forge_support.py test/test_forge_gitlab_support.py`. Green adds
`src/payload/test/test_framework_update_check_e2e.py src/payload/test/test_github_wrapper_compat.py
src/payload/test/test_gitlab_wrapper_compat.py src/payload/test/test_github_api_issues.py
src/payload/test/test_github_api_issue_search.py src/payload/test/test_gitlab_api_issue_search.py
test/test_wrapper_verb_instructions.py test/test_github_wrapper_fork_parity.py test/test_github_wrapper_coverage.py
test/test_gitlab_api_properties.py`.

- [ ] T-1.1 TEST: `test_the_public_helpers_answer_as_their_private_forms` — D3's public names, each after its
  `assert hasattr`. Files: `src/payload/test/test_framework_update_check.py`. Depends: none. Validates: UB-3.
- [ ] T-1.2 TEST: `test_framework_release_body_is_allowed` (D5's body as the test's own text) and
  `test_other_origins_and_rationales_unchanged`. Files: `src/hooks/tests/test_gate_filing.py`. Depends: none.
  Validates: AC-1.6, UB-1, UB-2.
- [ ] T-1.3 TEST: `test_issue_list_prints_every_page_without_pull_requests`; the usage block names the verb (D9).
  Files: `src/payload/test/test_github_api_issue_list.py` (new). Depends: none. Validates: AC-7.1.
- [ ] T-1.4 TEST: `test_list_prs_filters_by_owner_head`; the usage block names the verb. Files:
  `src/payload/test/test_github_api_list_prs.py` (new). Depends: none. Validates: AC-7.2.
- [ ] T-1.5 TEST: `test_label_create_existing_is_success`; the usage block names the verb. Files:
  `src/payload/test/test_github_api_label.py` (new). Depends: none. Validates: AC-7.3.
- [ ] T-1.6 TEST: `test_mr_list_filters_by_source_branch`; the usage block names the verb. Files:
  `src/payload/test/test_gitlab_api_mr.py` (new). Depends: none. Validates: AC-7.2.
- [ ] T-1.7 TEST: `test_label_create_existing_is_success`, and an absent label sending what it sends today (green in
  red, UB-5). Files: `src/payload/test/test_gitlab_api_label.py` (new). Depends: none. Validates: AC-7.3, UB-5.
- [ ] T-1.8 TEST: `_invoke_together` given `directories`, one working directory per argv (the parameter asserted
  through `inspect.signature` first): each process starts in its own, every one before the first is waited for;
  without it one `directory` serves every argv; existing cases unchanged. Files: `test/test_forge_support.py`.
  Depends: none. Validates: AC-10.1.
- [ ] T-1.9 TEST: the GitLab suite's processes started in their own directories through `_REUSED._invoke_together`,
  its `directories` asserted through `inspect.signature` first, each answer decoded as its `run_together` decodes;
  existing cases unchanged. Files:
  `test/test_forge_gitlab_support.py`. Depends: none. Validates: AC-10.1.
- [ ] T-1.10 IMPL: design D3's public names, behaviour unchanged (DL-012). Files:
  `src/payload/scripts/framework_update_check.py`. Depends: T-1.1. Validates: UB-3. Green: `python
  scripts/run_tests.py src/payload/test/test_framework_update_check.py
  src/payload/test/test_framework_update_check_e2e.py`.
- [ ] T-1.11 IMPL: design D1 in the gate (`ORIGIN_RE`, the docstring's and block message's `Origin:` lines). Files:
  `src/hooks/gate_filing.py`. Depends: T-1.2. Validates: AC-1.6, UB-1, UB-2. Green: `python scripts/run_tests.py
  src/hooks/tests/test_gate_filing.py`.
- [ ] T-1.12 IMPL: design D9, GitHub, with the entry script's usage lines. Files:
  `src/payload/scripts/github_api/commands/_issue_list.py` (new), `src/payload/scripts/github_api/commands/claim.py`,
  `src/payload/scripts/github_api/commands/list_prs.py` (new), `src/payload/scripts/github_api/commands/label.py`
  (new), `src/payload/scripts/github_wrapper.py`. Depends: T-1.3, T-1.4, T-1.5. Validates: AC-7.1 to AC-7.3, UB-4,
  UB-5. Green: the wave-1 green capture.
- [ ] T-1.13 IMPL: design D9, GitLab, with the entry script's usage lines. Files:
  `src/payload/scripts/gitlab_api/commands/mr.py`, `src/payload/scripts/gitlab_api/commands/label.py`,
  `src/payload/scripts/gitlab_wrapper.py`. Depends: T-1.6, T-1.7. Validates: AC-7.2, AC-7.3, UB-4, UB-5. Green: the
  wave-1 green capture.
- [ ] T-1.14 IMPL: design § Files row of both `ephemeral.py` (DL-019), the parameter `directories`. Files:
  `test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py`. Depends: T-1.8, T-1.9. Validates: AC-10.1. Green:
  `python scripts/run_tests.py test/test_forge_support.py test/test_forge_gitlab_support.py`.

## Wave 2 — the script

Red: `python scripts/run_tests.py src/payload/test/test_framework_update_issue.py`, every row failing on the script's
path assertion or a `hasattr`. Green adds wave 1's red set.

- [ ] T-2.1 TEST: on design § Testing Strategy's fixtures (fake `UpdateForge`; real git with local bare repositories
  as the remote and as `update.source_url`; the working tree's markers and `update.mode` set apart from the trunk's):
  - `test_file_without_available_record_changes_nothing` (AC-1.2), `test_file_exits_landed_when_trunk_carries_tag`
    (AC-1.3), `test_file_records_lowest_open_issue_of_tag_or_newer` (AC-1.4);
  - `test_file_creates_issue_with_notes_of_releases_crossed` (AC-1.5), `test_file_creates_absent_labels_before_issue`
    (AC-1.7), `test_reconcile_keeps_lowest_and_closes_only_own` (AC-2.1, AC-2.2);
  - `test_take_pushes_with_empty_lease` (AC-3.1), `test_take_pushes_nothing_after_live_or_refused_claim` (AC-3.2),
    `test_take_releases_claim_after_refused_push` (AC-3.3), `test_take_over_dead_holder_branch_by_lease` (AC-3.4),
    `test_take_records_in_progress_and_keeps_claim` (AC-3.5),
    `test_take_claims_nothing_when_waiting_off_or_not_update_issue` (AC-3.6);
  - `test_take_records_hold_before_claim` (AC-4.1), `test_hold_check_status` (AC-4.2);
  - `test_file_retargets_without_update_pr_and_waits_with_one` (AC-5.2, AC-5.3),
    `test_file_records_skipped_for_closed_issue_of_tag` (AC-5.4);
  - `test_mode_decides_waiting_label_and_off_calls_nothing` (AC-6.1 to AC-6.3);
  - `test_forge_classes_send_each_operation_argv` (AC-3.3, AC-5.2, AC-5.3, AC-6.1 to AC-6.3), on a recording
    `WrapperRunner`;
  - `test_records_are_check_records` (AC-8.1), `test_busy_lock_does_nothing` (AC-8.2),
    `test_each_outcome_line_and_status` and `test_docstring_states_every_status` (AC-8.3);
  - the D2 forge choice, and the `WrapperRunner` prefix against a `subprocess.run` recorder (DL-020).

  Files: `src/payload/test/test_framework_update_issue.py` (new). Depends: T-1.10. Validates: AC-1.2 to AC-1.5,
  AC-1.7, AC-2.1, AC-2.2, AC-3.1 to AC-3.6, AC-4.1, AC-4.2, AC-5.2 to AC-5.4, AC-6.1 to AC-6.3, AC-8.1 to AC-8.3. Red:
  `python scripts/run_tests.py src/payload/test/test_framework_update_issue.py`.
- [ ] T-2.2 IMPL: design D2 to D8 and D11's docstring contract. Files: `src/payload/scripts/framework_update_issue.py`
  (new). Depends: T-1.10, T-1.12, T-1.13, T-2.1. Validates: as T-2.1. Green: the wave-2 green capture.

## Wave 3 — the texts and the end-to-end check

Red: `python scripts/run_tests.py test/test_framework_update_issue_texts.py`; its AC rows fail on today's texts, the
UB-6 row passes. Green: `python scripts/run_tests.py test src/payload/test/test_framework_update_check.py`, which holds
every phrase test of the edited texts, `test_framework_update_check_texts.py` and `test_selection_dependencies.py`
among them, the forge layout tests and the map's cap.

- [ ] T-3.1 TEST: phrase rows in the style of `test_framework_update_check_texts.py`:
  `test_every_caller_runs_file_after_the_check` (AC-1.1), `test_filing_texts_name_framework_release` (AC-1.6),
  `test_update_merge_runs_hold_check_first` (AC-4.2), `test_select_takes_update_issue_first` (AC-5.1),
  `test_setup_copies_script_and_runs_labels` (AC-9.1), `test_docs_name_the_script` (AC-9.2),
  `test_intake_never_drafts_framework_release` (UB-6). Files: `test/test_framework_update_issue_texts.py` (new).
  Depends: none. Validates: AC-1.1, AC-1.6, AC-4.2, AC-5.1, AC-9.1, AC-9.2, UB-6. Red: `python scripts/run_tests.py
  test/test_framework_update_issue_texts.py`.
- [ ] T-3.2 TEST: design § End-to-end check on `ephemeral_repository`: its setup, then in file order
  `test_two_filers_leave_one_open_issue`, `test_hold_stops_take`, `test_two_racing_claimers_one_holder`,
  `test_closed_issue_skips_tag`, `test_forge_facts`. Files: `test/forge/forge_framework_update.py` (new). Depends:
  T-1.12, T-1.14, T-2.2. Validates: AC-10.1, AC-10.2, AC-1.5, AC-2.1, AC-4.1, AC-4.2, AC-5.4. Local:
  `python scripts/run_tests.py test/test_forge_suite_layout.py`.
- [ ] T-3.3 TEST: the same tests on `ephemeral_project` in GitLab's spellings. Files:
  `test/forge_gitlab/forge_framework_update.py` (new). Depends: T-1.13, T-1.14, T-2.2. Validates: as T-3.2. Local:
  `python scripts/run_tests.py test/test_forge_gitlab_layout.py`.
- [ ] T-3.4 IMPL: design D10 in both orchestrators: the `file` sentence of Remote Sync 1c, the `SELECT` step before
  step 0 (exits per DL-017). Files: `clients/claude/agents/issue-work-orchestrator.md`,
  `clients/kiro/agents/issue-work-orchestrator.md`. Depends: T-3.1. Validates: AC-1.1, AC-5.1, UB-3, UB-4. Green: the
  wave-3 green capture.
- [ ] T-3.5 IMPL: design D10's `file` sentence in both `continue-work` and both `close-session` texts. Files:
  `clients/claude/commands/continue-work.md`, `clients/kiro/prompts/continue-work.md`,
  `clients/claude/commands/close-session.md`, `clients/kiro/prompts/close-session.md`. Depends: T-3.1. Validates:
  AC-1.1, UB-3. Green: the wave-3 green capture.
- [ ] T-3.6 IMPL: design D1's filing rule and template texts. Files: `clients/claude/rules/issue-filing-discipline.md`,
  `clients/claude/docs/issue-draft-template.md`, `clients/kiro/agents/issue-intake-agent.json`. Depends: T-3.1.
  Validates: AC-1.6, UB-6. Green: the wave-3 green capture.
- [ ] T-3.7 IMPL: design D11's setup rows, D1's Kiro filing-rule twin in `setup-kiro.txt`, D7's `update.txt` step 8
  sentence. Files: `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`. Depends: T-3.1.
  Validates: AC-1.6, AC-4.2, AC-9.1. Green: the wave-3 green capture.
- [ ] T-3.8 IMPL: design D11's docs: the Writers sentence in the doc and the check's docstring, the phrases
  `test_the_call_contract_is_stated` reads kept; the map's bullet. Files: `docs/framework-update-check.md`,
  `docs/forLLMConsumption.md`, `src/payload/scripts/framework_update_check.py` (docstring only). Depends: T-3.1.
  Validates: AC-9.2, UB-3. Green: the wave-3 green capture.

T-3.2 and T-3.3 have no IMPL here: they exercise waves 1 and 2 and are written green; locally only the layout tests
run, and their verdict is CI's (Final checks).

## Final checks

Each item's output is captured.

- [ ] `python scripts/run_checks.py --group lint --group types --group security` passes, every failure fixed in one
  pass.
- [ ] The toolchain-path diff is empty: `git diff --merge-base origin/main --name-only -- config/toolchain.json
  scripts .claude ':(exclude).claude/specs/issue-93-one-update-issue-per-release' .kiro docs/codebuild-ci-backup-mechanism.md
  CLAUDE.md .githooks .github/workflows test/test_instruction_corpus_budget.py` prints nothing.
- [ ] Docs and implementation agree (deviations flagged); the map is under its cap: `python scripts/run_tests.py
  test/test_instruction_corpus_budget.py -k test_llm_map_within_cap` passes.
- [ ] E2E: the `.github/workflows/ci.yml` run on the pushed SHA, read through the wrapper: the `forge` and
  `forge-gitlab` jobs green with both `forge_framework_update.py` modules' tests passed, `verify` green; captured under
  `evidence/`.
- [ ] `tmp/` holds no file of this issue; `git status --porcelain` prints nothing.

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1 | T-3.1 | T-3.4, T-3.5 |
| AC-1.2 to AC-1.4, AC-1.7, AC-2.2, AC-3.1 to AC-3.6, AC-5.2, AC-5.3, AC-6.1 to AC-6.3, AC-8.1 to AC-8.3 | T-2.1 | T-2.2 |
| AC-1.5, AC-2.1, AC-4.1, AC-5.4 | T-2.1; T-3.2, T-3.3 | T-2.2 |
| AC-1.6 | T-1.2, T-3.1 | T-1.11, T-3.6, T-3.7 |
| AC-4.2 | T-2.1, T-3.1; T-3.2, T-3.3 | T-2.2, T-3.7 |
| AC-5.1 | T-3.1 | T-3.4 |
| AC-7.1 | T-1.3 | T-1.12 |
| AC-7.2, AC-7.3 | T-1.4, T-1.6 (AC-7.2); T-1.5, T-1.7 (AC-7.3) | T-1.12, T-1.13 |
| AC-9.1, AC-9.2 | T-3.1 | T-3.7, T-3.8 |
| AC-10.1 | T-1.8, T-1.9; T-3.2, T-3.3 | T-1.14 |
| AC-10.2 | T-3.2, T-3.3 | none: forge facts |
| UB-1, UB-2 | T-1.2 and the existing gate rows | T-1.11 |
| UB-3 | T-1.1; existing check rows, `test_framework_update_check_texts.py` (wave 3 green) | T-1.10, T-3.4, T-3.5, T-3.8 |
| UB-4 | existing claim rows of both compat suites (wave 1 green), `test_selection_dependencies.py` (wave 3 green), `forge_claim_race.py` (CI) | T-1.12, T-1.13, T-3.4 |
| UB-5 | T-1.7; `test_github_wrapper_fork_parity.py`, `test_github_api_issues.py`, `test_gitlab_wrapper_compat.py` | T-1.12, T-1.13 |
| UB-6 | T-3.1 | T-3.6 |
