# Tasks — issue #95: `/framework-update` and the update run, ask or automatic

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-7.1, UB-1 to UB-7), `design.md` (D1 to D13, Testing Strategy,
End-to-end check, Correctness Properties, Acceptance Criteria Mapping). A TEST task writes the rows the mapping names
for its ids, with the cases Correctness Properties gives the same ids; expected strings are the test's own literals,
held in constants (`coding-standards.md` rule 1).

Conventions for every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, `.github/`, `.kiro/`,
  `CLAUDE.md` or `config/toolchain.json`, and no wrapper, hook or check source file (design § Files).
- **Red on an assertion.** The script is loaded by path as #93's rows load it; a name this change adds is read after
  an `assert hasattr` naming it; a new verb is red on argparse's exit 2, read as the row's exit-status assertion; a
  text row asserts its file exists first (`test/test_framework_update_issue_texts.py` `_read`). Rows pinning unchanged
  behaviour, and T-1.2's characterization row, pass in red. No red run fails on collection or import.
- **No skip, no xfail.** Git is asserted on PATH; `mypy src` stays clean. Hypothesis only for AC-2.3, AC-2.4 and
  AC-3.5 (design § Testing Strategy).
- **Captures** through `python scripts/run_tests.py <paths>`, saved as `evidence/red/wave-<n>.txt` and
  `evidence/green/wave-<n>.txt` (wave 1's red run is two captures, `wave-1-texts.txt` and `wave-1-script.txt`).
  One commit per wave.

## Wave 1 — the script, the gate row, the texts

Red: `python scripts/run_tests.py src/payload/test/test_framework_update_issue.py src/hooks/tests/test_gate_filing.py
test/test_framework_update_command_texts.py`. Green adds the suites that read an edited text or the script's
neighbours: `test/test_framework_update_issue_texts.py test/test_framework_update_check_texts.py
test/test_framework_follow_texts.py test/test_framework_settings_texts.py test/test_release_install_instructions.py
test/test_session_title.py test/test_layout.py test/test_selection_dependencies.py
test/test_wrapper_verb_instructions.py test/test_post_activity_prompts.py test/test_no_ai_attribution_rule.py
src/payload/test/test_framework_update_check.py src/hooks/tests/test_framework_update_line.py
test/test_setup_prompts_hook_interpreter.py test/test_agent_rule_references.py test/test_toolchain_manifest.py
test/test_setup_prompts_github_wrapper.py test/test_setup_prompts_gitlab_wrapper.py test/test_setup_prompts_gitignore.py
test/test_github_wrapper_contract.py test/test_gitlab_wrapper_contract.py test/test_github_graphql_contract.py
test/test_gitlab_graphql_contract.py`.

- [x] T-1.1 TEST: on #93's fake `UpdateForge` and real git against local bare repositories (design § Testing
  Strategy); `ALL_LABELS` gains `framework-update-needs-operator`, so #93's rows comparing the `label create` names to
  it are red until T-1.4 and otherwise unchanged (UB-3):
  - `test_waiting_issue_body_holds_the_question` (AC-1.1, AC-1.2), `test_body_has_question_exactly_when_waiting`
    (AC-1.3);
  - `test_approve_comments_then_removes_carried_labels` (AC-2.1, AC-2.2),
    `test_approve_without_number_takes_lowest_waiting` (AC-2.3, property);
  - `test_skip_closes_prs_deletes_branch_then_closes` (AC-2.4, the call order),
    `test_skip_without_number_takes_lowest` (AC-2.4, property);
  - `test_operator_steps_refuse_non_update_issue` (AC-2.5, AC-5.3's refusal); `test_busy_lock_does_nothing` extended:
    `approve` and `skip` exit 12 with no call and no write, `fail`, `hold`, `release`, `status` and `mode` run while
    the lock is held (AC-2.6);
  - `test_mode_opens_settings_pr_from_detached_worktree` (AC-3.1, AC-3.2), `test_mode_failure_leaves_no_worktree`
    (AC-3.3: the pre-pushed branch under a patched `utc_stamp`, a failed `set_value`);
  - `test_hold_labels_update_issue_or_creates_hold_issue` (AC-3.4, AC-3.6; the create body equal to the test's own
    hold-body text), `test_release_closes_hold_issues_and_unlabels_others` (AC-3.5, property), `test_status_line`
    (AC-3.7);
  - `test_fail_marks_comments_then_releases` (AC-5.3), `test_take_refuses_needs_operator` (AC-5.4),
    `test_labels_creates_four` (AC-5.5);
  - `test_forge_classes_send_each_operation_argv` gains D2's four rows on both forge classes and asserts
    `hasattr(forge_class, row.method)` before the call (AC-2.1, AC-2.4, AC-3.1, AC-3.5); `test_docstring_states_every_status` extended to every verb (AC-6.5); `test_no_verb_reads_comments`
    (UB-7).

  Files: `src/payload/test/test_framework_update_issue.py`. Depends: none. Validates: AC-1.1 to AC-1.3, AC-2.1 to
  AC-2.6, AC-3.1 to AC-3.7, AC-5.3 to AC-5.5, AC-6.5, UB-3, UB-7. Paired: T-1.4.
- [x] T-1.2 TEST: `test_hold_issue_body_is_allowed`: design D7's hold-issue body, written into the test as text, is
  allowed through `assert_verified_allow`, as `test_framework_release_body_is_allowed` proves #93's body. The gate is
  unchanged, so the row passes in red. Files: `src/hooks/tests/test_gate_filing.py`. Depends: none. Validates:
  AC-3.4. Paired: T-1.4 (T-1.1 compares its create body to the same text).
- [x] T-1.3 TEST: phrase rows in the style of `test/test_framework_update_issue_texts.py`, the phrases design §
  Testing Strategy lists:
  - `test_update_run_asks_nothing` (AC-1.4); `test_select_skips_needs_operator`,
    `test_update_section_applies_the_release` and `test_update_merges_only_after_hold_check_and_issue_read` on both
    orchestrators (AC-4.1 to AC-4.7, AC-5.1, AC-5.2; the first also AC-5.4's SELECT clause, UB-2, UB-6);
  - `test_update_prompt_names_update_run_branch` (AC-4.8), `test_hand_run_keeps_date_branch` (UB-1),
    `test_work_issue_takes_update_issue` (AC-4.9);
  - `test_command_maps_every_subcommand` (AC-6.1, AC-6.2), `test_kiro_prompt_and_install_texts` (AC-6.3),
    `test_setup_claude_installs_command` (AC-6.4), `test_docs_name_the_verbs` (AC-6.5).

  Files: `test/test_framework_update_command_texts.py` (new). Depends: none. Validates: AC-1.4, AC-4.1 to AC-4.9,
  AC-5.1, AC-5.2, AC-5.4, AC-6.1 to AC-6.5, UB-1, UB-2, UB-6. Paired: T-1.5 to T-1.9.
- [x] T-1.4 IMPL: design D1 to D10 and D13's docstring: the seven verbs as `VerbStep` subclasses, `target_issue`,
  `NoUpdateIssueError`, `WorktreeError`, D2's four operations on both forge classes, `render_body`'s question,
  `Taking._refusal`'s needs-operator case, the fourth `LabelSpec`, `utc_stamp`, `HOOKED_GIT_TIMEOUT_SECONDS` and
  `GitRunner.run`'s `timeout`; each new subprocess call carries #93's `nosec B603` justification. Files:
  `src/payload/scripts/framework_update_issue.py`. Depends: T-1.1, T-1.2. Validates: as T-1.1, and AC-3.4 with T-1.2.
- [x] T-1.5 IMPL: design D11 in both orchestrators: SELECT's selection and exit-0 sentences, every phrase
  `test_select_takes_update_issue_first` reads kept; the UPDATE section after SELECT, items 1 to 8, the Kiro text with
  its own paths and tool names. Files: `clients/claude/agents/issue-work-orchestrator.md`,
  `clients/kiro/agents/issue-work-orchestrator.md`. Depends: T-1.3. Validates: AC-1.4, AC-4.1 to AC-4.7, AC-5.1,
  AC-5.2, AC-5.4, UB-2, UB-6.
- [x] T-1.6 IMPL: design D11's `prompts/update.txt` step 3 sentence, the date-named branch and every step phrase the
  existing text tests pin kept; `work-issue.md` Step 1's update-issue bullet. Files: `prompts/update.txt`,
  `clients/claude/commands/work-issue.md`. Depends: T-1.3. Validates: AC-4.8, AC-4.9, UB-1.
- [x] T-1.7 IMPL: design D12's command (the frontmatter as written, the mapping from `$ARGUMENTS`, `mode auto` then
  `approve`, the settings-PR drive, the list-lag limit) and its Kiro prompt. Files:
  `clients/claude/commands/framework-update.md` (new), `clients/kiro/prompts/framework-update.md` (new). Depends:
  T-1.3. Validates: AC-6.1, AC-6.2, AC-6.3.
- [x] T-1.8 IMPL: design D12's install texts: the Kiro README's Contents row, Install copy line and first-section
  restatement, the phrases `test_release_install_instructions.py` reads kept; `setup-kiro.txt` 8A.5, 9.4d, the
  appendix bullet and the report template's list; `setup-claude.txt` Part 6.1 and the APPENDIX, Part 13.1's counts
  kept. Files: `clients/kiro/README.md`, `prompts/setup-kiro.txt`, `prompts/setup-claude.txt`. Depends: T-1.3.
  Validates: AC-6.3, AC-6.4.
- [x] T-1.9 IMPL: design D13's docs: `docs/framework-update-check.md` "Files" rows and "Writers", the phrases
  `test_docs_name_the_script` reads kept; the map's update-steps bullet. Files: `docs/framework-update-check.md`,
  `docs/forLLMConsumption.md`. Depends: T-1.3. Validates: AC-6.5.

## Wave 2 — the end-to-end check

No IMPL: the modules exercise wave 1's script through the live forges, so they are written to pass against it. Their
verdict is CI's `forge` and `forge-gitlab` jobs on the PR head; they are never run locally against a
forge. Locally only the layout suites run, which collect every `forge_*` test and refuse a skip or a reach past the
ephemeral repository: `python scripts/run_tests.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py`,
saved as `evidence/green/wave-2.txt`.

- [x] T-2.1 TEST: design § End-to-end check on GitHub's ephemeral `sff-test-*` repository: the module's setup, then
  in file order `test_ask_mode_files_the_question`, `test_waiting_issue_is_not_taken`,
  `test_approve_from_the_other_machine`, `test_approved_issue_becomes_a_pr`,
  `test_status_names_mode_hold_issue_and_record`, `test_mode_opens_a_settings_pr`,
  `test_hold_and_release_on_the_update_issue`, `test_failed_update_waits_for_the_operator`,
  `test_skip_closes_pr_branch_and_issue`, `test_hold_without_update_issue`, with the bounded re-list before each verb
  the design names, through `test/forge/ephemeral.py` as `forge_framework_update.py` uses it, with the machine setup
  and the bounded re-list written in the new module; `forge_framework_update.py` and the support module are not
  edited. Files:
  `test/forge/forge_framework_update_ask.py` (new). Depends: T-1.4. Validates: AC-7.1; with T-1.1, AC-1.1, AC-2.1,
  AC-2.4, AC-3.1, AC-3.4, AC-3.5, AC-3.7, AC-5.3, AC-5.4.
- [x] T-2.2 TEST: the same steps on GitLab's ephemeral project in its spellings (`mr create`, `gitlab.hostname`,
  `gitlab.project_id`), through its suite's support module. Files: `test/forge_gitlab/forge_framework_update_ask.py`
  (new). Depends: T-1.4. Validates: as T-2.1.

## Final checks

Each item's output is captured.

- [x] The affected tests are green: the wave-1 green capture and the wave-2 layout capture.
- [x] `python scripts/run_checks.py --group lint --group types --group security` passes, every failure fixed in one
  pass.
- [x] The toolchain-path diff is empty: `git diff --merge-base origin/main --name-only -- config/toolchain.json
  scripts .claude ':(exclude).claude/specs/issue-95-framework-update-command' .kiro
  docs/codebuild-ci-backup-mechanism.md CLAUDE.md .githooks .github/workflows test/test_instruction_corpus_budget.py`
  prints nothing; so does `git diff --merge-base origin/main --name-only -- src/payload/scripts/github_wrapper.py
  src/payload/scripts/gitlab_wrapper.py src/payload/scripts/github_api src/payload/scripts/gitlab_api
  src/payload/scripts/framework_update_check.py src/hooks ':(exclude)src/hooks/tests'` (UB-4, UB-5).
- [x] `docs/forLLMConsumption.md` names the new verbs, the four labels and the update run (T-1.9), and is under its
  cap: `python scripts/run_tests.py test/test_instruction_corpus_budget.py -k test_llm_map_within_cap` passes.
- [x] The design's Residuals: the findings-ledger rows already in `docs/findings-ledger.md` (subjects
  "update-issue operator verbs", "update-issue approve/skip", "session-start update line", "framework-update mode",
  "update run clone", "update-issue skip", and #93's "update-step list reads" and "update-issue take") are
  committed with the spec commit, referenced from `evidence/REPORT.md` and not re-added.
- [ ] CI: the `.github/workflows/ci.yml` run on the PR head, read through the wrapper, has every job green, the
  `forge` and `forge-gitlab` jobs with both `forge_framework_update_ask.py` modules' tests collected and passed;
  captured under `evidence/`.
- [x] `evidence/REPORT.md` names the red and green captures, the CI run and the ledger rows.
- [ ] `tmp/` holds no file of this issue; `git status --porcelain` prints nothing.

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1, AC-1.2 | T-1.1; T-2.1, T-2.2 (step 1) | T-1.4 |
| AC-1.3, AC-2.2, AC-2.3, AC-2.5, AC-2.6, AC-3.2, AC-3.3, AC-5.5 | T-1.1 | T-1.4 |
| AC-1.4 | T-1.3 | T-1.5 |
| AC-2.1 | T-1.1; T-2.1, T-2.2 (step 3) | T-1.4 |
| AC-2.4 | T-1.1; T-2.1, T-2.2 (step 9) | T-1.4 |
| AC-3.1 | T-1.1; T-2.1, T-2.2 (step 6) | T-1.4 |
| AC-3.4 | T-1.1, T-1.2; T-2.1, T-2.2 (steps 7, 10) | T-1.4 |
| AC-3.5, AC-3.6 | T-1.1; T-2.1, T-2.2 (steps 7, 10) | T-1.4 |
| AC-3.7 | T-1.1; T-2.1, T-2.2 (step 5) | T-1.4 |
| AC-4.1 to AC-4.7, AC-5.1, AC-5.2 | T-1.3 | T-1.5 |
| AC-4.8, AC-4.9 | T-1.3 | T-1.6 |
| AC-5.3 | T-1.1; T-2.1, T-2.2 (step 8) | T-1.4 |
| AC-5.4 | T-1.1, T-1.3; T-2.1, T-2.2 (step 8) | T-1.4, T-1.5 |
| AC-6.1, AC-6.2 | T-1.3 | T-1.7 |
| AC-6.3 | T-1.3 | T-1.7, T-1.8 |
| AC-6.4 | T-1.3 | T-1.8 |
| AC-6.5 | T-1.1, T-1.3 | T-1.4, T-1.9 |
| AC-7.1 | T-2.1, T-2.2 (CI `forge`, `forge-gitlab`) | none: exercises T-1.4 |
| UB-1 | T-1.3; the existing `update.txt` text suites (wave-1 green) | T-1.6 |
| UB-2, UB-6 | T-1.3; `test_select_takes_update_issue_first`, `test_selection_dependencies.py` unchanged (wave-1 green) | T-1.5 |
| UB-3 | T-1.1 (#93's rows, `ALL_LABELS` the one change); `forge_framework_update.py` unchanged (CI) | T-1.4 |
| UB-4 | `test_framework_update_check.py`, `test_framework_update_line.py` unchanged (wave-1 green); the final diff | none |
| UB-5 | the wrappers' existing suites unchanged (CI); the final diff | none |
| UB-7 | T-1.1 | T-1.4 |
