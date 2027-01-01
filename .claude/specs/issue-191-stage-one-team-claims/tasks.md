# Tasks — issue #191: a team claims issues of a no-commit target before a companion exists

Tier: M. Inputs: `requirements.md` and the approved `design.md` (C1 to C9). A test named here is the design's row of
that name, with its oracle.

E2E: `test_team_claimers_race_on_the_claims_place` in `test/forge/forge_claim_race.py` (job `forge`) and in
`test/forge_gitlab/forge_claim_race.py` (job `forge-gitlab`); their verdict on the pushed head is the E2E evidence.

## Every wave

- Product files only: nothing under `scripts/`, `.claude/` (but this spec), `.githooks/`, `.github/` or `CLAUDE.md`;
  a task edits only its `Files:`.
- TEST tasks together, then the wave's commands once, captured to `evidence/red/wave-<w>*.txt`; IMPL tasks together,
  then the same commands once, captured to `evidence/green/wave-<w>*.txt`; one commit per wave. Tests run only as
  `python scripts/run_tests.py <paths>`.
- Red on an assertion, never at import or collection: a new name is asserted to exist before it is read (the
  agreement test's `require`); a command row asserts its seam's exit status (`run_main`, `Harness.run`), so a verb or
  option not yet built is red on argparse's usage status; a mode record is seeded as bytes.
- An IMPL task updates the docstring of each product file it changes.

## Green before implementation

The red captures expect these green: every UB row but UB-3's `test_every_subcommand_is_classified`, UB-4's
`test_issue_of_label_reads_only_claim_label_names` and the list-verb rows UB-1 adds to the two import tests; AC-2.5's
start, release and claim-check rows of `test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone`;
AC-1.1's `test_set_without_claims_writes_no_claims_member`; the edited `test_rule_8_asks_the_disclosure_question`;
AC-6.1's `test_every_start_and_release_in_a_work_text_names_the_run`; and every existing test the commands run that no
TEST task edits, `test_selftest_is_the_last_definition`, `test_rules_6_and_7_keep_their_reviewed_text`, the
`_start_cases` of `github_wrapper_fixtures.py` and the teardown tests of `test/test_forge_support.py` among them.

## Wave 1 — the claims member (C1), the hooks' reader (C2), `issue_of_label`

```
python scripts/run_tests.py src/payload/test/test_install_mode.py src/payload/test/test_install_mode_companion.py \
  src/payload/test/test_setup_hooks.py src/payload/test/test_run_tests.py src/payload/test/test_run_checks.py \
  test/test_install_mode_agreement.py test/test_framework_root_agreement.py src/hooks/tests/test_hook_state_lib.py \
  src/hooks/tests/test_dispatcher.py test/test_git_hooks.py src/payload/test/test_github_api_claim_label.py \
  test/test_github_api_claim_label_properties.py
```

- [ ] **T1.1 TEST — the claims member of the mode record**
  Files: `src/payload/test/test_install_mode.py`
  Covers: AC-1.1 to AC-1.3. Depends on: none.
  Tests: `test_set_records_the_claims_place`, `test_set_without_claims_writes_no_claims_member` (judges the bytes
  written from a record holding a `claims` member),
  `test_set_accepts_exactly_the_claims_places` (property), `test_committed_with_claims_is_refused_and_writes_nothing`,
  `test_get_claims_prints_the_place_or_none`, `test_a_bad_claims_member_exits_1_naming_the_record`.
- [ ] **T1.2 IMPL — `install_mode.py` records and reads the claims place**
  Files: `src/payload/scripts/install_mode.py`
  Covers: AC-1.1 to AC-1.3, UB-5. Depends on: T1.1. Implements: C1.
  Do: C1's constants, `record_mode(..., claims=None)`, `read_claims(*, clone)`, `set --claims`, `get --claims`
  exclusive with `--disclosure`, USAGE, FILES and REFUSALS; `read_mode` and `read_disclosure` unchanged.
- [ ] **T1.3 TEST — the hooks' claims reader agrees with `install_mode`**
  Files: `test/test_install_mode_agreement.py`
  Covers: AC-4.2, UB-5. Depends on: none.
  Tests: `test_the_claims_reader_agrees_with_install_mode` (property, on `agreement_layout`),
  `test_the_reader_copies_are_equal` (extended), `test_the_claims_reader_starts_no_process`,
  `test_a_claims_member_changes_no_mode`.
- [ ] **T1.4 IMPL — `hooklib.recorded_claims_place`**
  Files: `src/hooks/hooklib.py`
  Covers: AC-4.2. Depends on: T1.3. Implements: C2.
  Do: after `no_commit_install`, the copied constants with their twin comments and the reader; `selftest` stays last.
- [ ] **T1.5 TEST — the claim-label name reader**
  Files: `src/payload/test/test_github_api_claim_label.py`
  Covers: UB-4. Depends on: none.
  Tests: `test_issue_of_label_reads_only_claim_label_names`, over both copies (`label_copy`).
- [ ] **T1.6 IMPL — `claim_label.py`, both copies**
  Files: `src/payload/scripts/github_api/claim_label.py`, `src/payload/scripts/gitlab_api/claim_label.py`
  Covers: UB-4. Depends on: T1.5. Implements: C3's `claim_label.py` paragraph.
  Do: `CLAIM_LABEL_RE` and `issue_of_label(*, name)`, one text in both files.

## Wave 2 — the wrappers (C3, C4) and the claim gate (C5)

```
python scripts/run_tests.py src/payload/test/test_github_wrapper_*.py src/payload/test/test_wrapper_delivery.py \
  test/test_github_wrapper_contract.py test/test_github_wrapper_fork_parity.py test/test_github_wrapper_coverage.py \
  src/payload/test/test_github_api_label.py
python scripts/run_tests.py src/payload/test/test_gitlab_wrapper_*.py test/test_gitlab_wrapper_contract.py \
  test/test_gitlab_api_properties.py src/payload/test/test_gitlab_api_label.py
python scripts/run_tests.py src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_hook_state_lib.py
```

- [ ] **T2.1 TEST — the GitHub wrapper in team mode**
  Files: `src/payload/test/test_github_wrapper_team_claims.py` (new),
  `src/payload/test/test_github_wrapper_no_commit.py`
  Covers: AC-2.1 to AC-2.5, AC-3.1, AC-5.1, UB-1 to UB-4, UB-6. Depends on: none.
  Tests, new module (§ Testing Strategy's `main(argv)` and fake host), by criterion:
  AC-2.1 `test_team_start_claims_on_the_place_and_only_reads_the_target`,
  `test_team_start_refuses_an_issue_that_is_not_open`;
  AC-2.2 `test_team_start_refuses_another_holder_or_none`, `test_team_start_reclaims_its_own_label`,
  `test_team_start_loses_a_concurrent_create`, `test_team_start_fails_when_the_fresh_read_shows_no_label`;
  AC-2.3 `test_team_release_retires_its_own_label_on_the_place`, `test_team_release_refuses_another_or_no_claimer`,
  `test_team_release_of_no_label_writes_nothing`, `test_team_release_by_claim_host`,
  `test_team_release_counts_a_404_retired`;
  AC-2.4 `test_team_claim_check_exits_3_only_when_open_and_the_place_holds_no_label`;
  AC-2.5 `test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone`,
  `test_a_bad_claims_place_refuses_every_claims_verb_with_exit_2`;
  AC-3.1 `test_the_list_verb_prints_every_claim_label_of_the_place`,
  `test_the_list_verb_reads_the_target_outside_team_mode`;
  AC-5.1 `test_the_marker_refuses_a_claims_place_that_is_not_a_test_one`;
  UB-1 `test_outside_team_mode_the_claim_verbs_address_the_target`.
  No-commit module: `test_every_subcommand_is_classified` (the claims rows),
  `test_a_write_call_naming_the_claims_place_is_refused`, `test_the_marker_refusal_comes_first` (a team record),
  `test_a_failing_install_mode_import_refuses_naming_it` (the claim-check and list-verb rows, in a parametrisation of
  their own, `assert_sent_as_the_control`, and the control run exits 0 having sent a `GET`: the claim check's case is
  `claim-check/exit-0/claimed-by-the-in-progress-label`); `test_reads_and_pushes_are_unchanged_in_no_commit`'s
  `claim-check` and `issue claim-check` rows accept no process but the one `git rev-parse --git-common-dir` the mode
  read starts (design § Deviations), so they pass before, and compare against the no-record run;
  `test_every_refused_verb_exits_2_and_sends_nothing` unchanged.
- [ ] **T2.2 IMPL — `github_wrapper.py` and `claim.py` in team mode**
  Files: `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/github_api/commands/claim.py`
  Covers: as T2.1. Depends on: T1.2, T1.6, T2.1. Implements: C3, and C9's docstrings of both files.
  Do: C3's classification, `_refuse_no_commit` steps 1 to 7 (its answer on `args` as `DEST_CLAIMS_PLACE`), the team
  branch of the three claim handlers, and `list-claims` / `issue claims`.
- [ ] **T2.3 TEST — the GitLab wrapper in team mode**
  Files: `src/payload/test/test_gitlab_wrapper_team_claims.py` (new),
  `src/payload/test/test_gitlab_wrapper_no_commit.py`
  Covers: as T2.1. Depends on: none.
  Tests: T2.1's, in GitLab's rows (no `--force` or `--strict` case) on the fake host of `gitlab_wrapper_fixtures.py`,
  and `test_a_mixed_form_target_is_refused_after_one_read`; in the no-commit module the import test is
  `test_an_import_of_install_mode_that_raises_refuses_naming_it` (`assert_same`).
- [ ] **T2.4 IMPL — `gitlab_wrapper.py` and `issue.py` in team mode**
  Files: `src/payload/scripts/gitlab_wrapper.py`, `src/payload/scripts/gitlab_api/commands/issue.py`,
  `src/payload/scripts/gitlab_api/commands/_common.py`, `src/payload/scripts/gitlab_api/errors.py`
  Covers: as T2.1. Depends on: T1.2, T1.6, T2.3. Implements: C4, and C9's docstrings of these files.
  Do: C4's classification, `_refuse_no_commit` in both branches of `_run` (`DEST_CLAIMS_PROJECT`),
  `_refuse_the_target_as_claims`, the team branch (DL-014's `409`), and `issue claims`.
- [ ] **T2.5 TEST — the claim gate in team mode**
  Files: `src/hooks/tests/test_delivery_gates.py`
  Covers: AC-4.1, UB-1, UB-2. Depends on: none.
  Tests: `test_team_mode_runs_one_claim_check` (the `install_wrapper` stub, `recorded_calls`);
  `test_no_commit_allows_the_worktree_without_running_the_wrapper` unchanged.
- [ ] **T2.6 IMPL — `gate_claim.run`**
  Files: `src/hooks/gate_claim.py`
  Covers: as T2.5. Depends on: T1.4, T2.5. Implements: C5.
  Do: the allow without the wrapper only where `recorded_claims_place` is None, else today's one claim check; the
  docstring's team rule in place of its "Issue #191" sentence.

## Wave 3 — the work texts (C6) and Rule 8 (C7)

```
python scripts/run_tests.py test/test_*_texts.py test/test_wrapper_verb_instructions.py \
  test/test_selection_dependencies.py test/test_no_ai_attribution_rule.py test/test_toolchain_manifest.py \
  test/test_layout.py test/test_run_identity_parked.py test/test_session_title.py test/test_git_hooks.py \
  test/test_setup_prompts_*.py test/test_release_install_instructions.py test/test_post_activity_prompts.py \
  test/test_framework_entries.py
```

Each IMPL task writes its C6 row, or C7, every start and release span naming `--run-id`, and keeps the commands' pins
green.

- [ ] **T3.1 TEST — the team claim at each site**
  Files: `test/test_no_commit_work_texts.py`
  Covers: AC-6.1, UB-2. Depends on: none.
  Tests: `test_the_team_claim_at_each_site`, one case per C6 row, failing when its section is not found;
  `test_a_no_commit_text_claims_locally_and_keeps_the_notes` unchanged.
- [ ] **T3.2 TEST — Rule 8's team question**
  Files: `test/test_install_mode_texts.py`, `test/test_companion_texts.py`
  Covers: AC-6.2, AC-6.3. Depends on: none.
  Tests: `test_rule_8_asks_the_team_question`; `test_rule_8_asks_the_disclosure_question` finds its block among the
  blocks; `RULE_8_TEXT` becomes C7's Rule 8.
- [ ] **T3.3 IMPL — `work-issue.md`**
  Files: `clients/claude/commands/work-issue.md`
  Covers: AC-6.1. Depends on: T3.1. Implements: C6's `work-issue.md` row.
- [ ] **T3.4 IMPL — the orchestrator**
  Files: `clients/claude/agents/issue-work-orchestrator.md`
  Covers: AC-6.1. Depends on: T3.1. Implements: C6's orchestrator row.
- [ ] **T3.5 IMPL — `auto-work.md`, `continue-work.md` and `close-session.md`**
  Files: `clients/claude/commands/auto-work.md`, `clients/claude/commands/continue-work.md`,
  `clients/claude/commands/close-session.md`
  Covers: AC-6.1. Depends on: T3.1. Implements: C6's rows of these three files.
- [ ] **T3.6 IMPL — `issue-tracking.md`**
  Files: `clients/claude/rules/issue-tracking.md`
  Covers: AC-6.1. Depends on: T3.1. Implements: C6's "Trackers differ" row.
- [ ] **T3.7 IMPL — Rule 8 of the setup prompt**
  Files: `prompts/setup-claude.txt`
  Covers: AC-6.2, AC-6.3. Depends on: T3.2. Implements: C7.
  Do: `RULE_8_TEXT`'s paragraph and block after the disclosure question's block; Rules 6 and 7 unchanged.

## Wave 4 — the end-to-end check (C8)

```
python scripts/run_tests.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py \
  test/test_forge_support.py test/test_forge_gitlab_support.py test/test_forge_claim_race_judge.py test/test_layout.py
```

Only the `forge` and `forge-gitlab` jobs run these; that run on the pushed head is their verdict. Their red is T2.1's
and T2.3's. The command collects and parses both directories: W4's green capture, no red one; F.3 lints them.

- [ ] **T4.1 TEST — the GitHub race on a claims place**
  Files: `test/forge/ephemeral.py`, `test/forge/forge_claim_race.py`
  Covers: AC-7.1. Depends on: T1.2, T2.2.
  Tests: `test_team_claimers_race_on_the_claims_place`, C8's steps 1 to 8, with C8's support functions.
- [ ] **T4.2 TEST — the GitLab race on a claims place**
  Files: `test/forge_gitlab/ephemeral.py`, `test/forge_gitlab/forge_claim_race.py`
  Covers: AC-7.1. Depends on: T1.2, T2.4.
  Tests: the same test and steps, with C8's support functions.

## Final — the map, the ledger, the checks

```
python scripts/run_tests.py test/test_*_texts.py test/test_*_contract.py test/test_forge_suite_layout.py \
  test/test_forge_gitlab_layout.py test/test_toolchain_manifest.py test/test_instruction_corpus_budget.py \
  test/test_layout.py
```

- [ ] **F.1 DOC — `docs/forLLMConsumption.md`**
  Files: `docs/forLLMConsumption.md`
  Covers: none (its reader tests are pins). Depends on: W1 to W4. Implements: C9's map bullets.
  Do: C9's map bullets; this spec's `design.md` among the Designs; the map under its cap.
- [ ] **F.2 LEDGER — the residuals routed to the ledger**
  Files: `docs/findings-ledger.md` and the archive file the tool rolls rows into (written by the tool only)
  Covers: none. Depends on: W1 to W4.
  Do: per ledger entry of the two § Residuals, `memory_compile.py search <terms>`, then, where nothing is found,
  `memory_compile.py ledger add --subject "team claims" --finding F --evidence "#191 <file> Residuals" --why "outside
  the frozen scope"`; #186 and #196 get no row.
- [ ] **F.3 CHECKS — lint, types, security**
  Files: none. Depends on: F.1, F.2.
  Do: `python scripts/run_checks.py --group lint --group types --group security`; every failure it lists fixed in one
  pass.

## Criterion coverage

| Criterion | TEST task |
|---|---|
| AC-1.1 to AC-1.3 | T1.1 |
| AC-2.1 to AC-2.5, AC-3.1, AC-5.1 | T2.1, T2.3 |
| AC-4.1 | T2.5 |
| AC-4.2 | T1.3 |
| AC-6.1 | T3.1 |
| AC-6.2, AC-6.3 | T3.2 |
| AC-7.1 | T4.1, T4.2 |
| UB-1 | T2.1, T2.3, T2.5 |
| UB-2 | T2.1, T2.3, T2.5, T3.1 |
| UB-3, UB-6 | T2.1, T2.3 |
| UB-4 | T1.5, T2.1 |
| UB-5 | T1.3 |

Operator prompts: `requirements.md` § User Prompts.
