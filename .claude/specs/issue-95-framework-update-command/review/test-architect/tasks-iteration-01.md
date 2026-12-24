# Test architect - tasks iteration 01, issue #95

U = `src/payload/test/test_framework_update_issue.py`, X = `test/test_framework_update_command_texts.py`, G =
`src/hooks/tests/test_gate_filing.py`, E = both `forge_framework_update_ask.py` modules (CI `forge`, `forge-gitlab`).

## Coverage

| Id | TEST task (rows) | Status |
|---|---|---|
| AC-1.1 | T-1.1 U `test_waiting_issue_body_holds_the_question`; T-2.1, T-2.2 E step 1 | COVERED |
| AC-1.2 | T-1.1 U `test_waiting_issue_body_holds_the_question` | COVERED |
| AC-1.3 | T-1.1 U `test_body_has_question_exactly_when_waiting` | COVERED |
| AC-1.4 | T-1.3 X `test_update_run_asks_nothing` | COVERED |
| AC-2.1 | T-1.1 U `test_approve_comments_then_removes_carried_labels`, D2 rows; E step 3 | COVERED |
| AC-2.2 | T-1.1 U `test_approve_comments_then_removes_carried_labels` | COVERED |
| AC-2.3 | T-1.1 U `test_approve_without_number_takes_lowest_waiting` (property) | COVERED |
| AC-2.4 | T-1.1 U `test_skip_closes_prs_deletes_branch_then_closes`, `test_skip_without_number_takes_lowest` (property), D2 rows; E step 9 | COVERED |
| AC-2.5 | T-1.1 U `test_operator_steps_refuse_non_update_issue` | COVERED |
| AC-2.6 | T-1.1 U `test_busy_lock_does_nothing` extended | COVERED |
| AC-3.1 | T-1.1 U `test_mode_opens_settings_pr_from_detached_worktree`, D2 rows; E step 6 | COVERED |
| AC-3.2 | T-1.1 U `test_mode_opens_settings_pr_from_detached_worktree` | COVERED |
| AC-3.3 | T-1.1 U `test_mode_failure_leaves_no_worktree` | COVERED |
| AC-3.4 | T-1.1 U `test_hold_labels_update_issue_or_creates_hold_issue`; T-1.2 G `test_hold_issue_body_is_allowed`; E steps 7, 10 | COVERED |
| AC-3.5 | T-1.1 U `test_release_closes_hold_issues_and_unlabels_others` (property); E steps 7, 10 | COVERED |
| AC-3.6 | T-1.1 U `test_hold_labels_update_issue_or_creates_hold_issue` | COVERED |
| AC-3.7 | T-1.1 U `test_status_line`; E step 5 | COVERED |
| AC-4.1 to AC-4.7 (7 rows) | T-1.3 X `test_select_skips_needs_operator`, `test_update_section_applies_the_release`, `test_update_merges_only_after_hold_check_and_issue_read`, both orchestrators | COVERED |
| AC-4.8 | T-1.3 X `test_update_prompt_names_update_run_branch` | COVERED |
| AC-4.9 | T-1.3 X `test_work_issue_takes_update_issue` | COVERED |
| AC-5.1, AC-5.2 | T-1.3 X, the three D11 rows | COVERED |
| AC-5.3 | T-1.1 U `test_fail_marks_comments_then_releases`, refusal in `test_operator_steps_refuse_non_update_issue`, D2 rows; E step 8 | COVERED |
| AC-5.4 | T-1.1 U `test_take_refuses_needs_operator`; T-1.3 X `test_select_skips_needs_operator`; E step 8 | COVERED |
| AC-5.5 | T-1.1 U `test_labels_creates_four`, #93's `ALL_LABELS` rows | COVERED |
| AC-6.1, AC-6.2 | T-1.3 X `test_command_maps_every_subcommand` | COVERED |
| AC-6.3 | T-1.3 X `test_kiro_prompt_and_install_texts` | COVERED |
| AC-6.4 | T-1.3 X `test_setup_claude_installs_command` | COVERED |
| AC-6.5 | T-1.3 X `test_docs_name_the_verbs`; T-1.1 U `test_docstring_states_every_status` | COVERED |
| AC-7.1 | T-2.1, T-2.2 E (CI jobs; Final checks CI item) | COVERED |
| UB-1 | T-1.3 X `test_hand_run_keeps_date_branch`; existing update.txt text suites (wave-1 green) | COVERED |
| UB-2, UB-6 | T-1.3 X `test_select_skips_needs_operator`; `test_select_takes_update_issue_first`, `test_selection_dependencies.py` (wave-1 green) | COVERED |
| UB-3 | T-1.1 (#93's rows, `ALL_LABELS` the one change); `forge_framework_update.py` (CI) | COVERED |
| UB-4 | `test_framework_update_check.py`, `test_framework_update_line.py` (wave-1 green); Final checks diff | COVERED |
| UB-5 | the wrappers' existing suites (CI); Final checks diff | COVERED |
| UB-7 | T-1.1 U `test_no_verb_reads_comments` | COVERED |

Checked and clean: every row name, oracle and property domain matches design § Testing Strategy, § Correctness
Properties and § Acceptance Criteria Mapping, hypothesis only for AC-2.3, AC-2.4 and AC-3.5. Order: T-1.4 depends on
T-1.1 and T-1.2, T-1.5 to T-1.9 on T-1.3, wave 2 on T-1.4 with no IMPL; each wave's files are disjoint. Red on an
assertion holds for U (`load_script` asserts `SCRIPT.is_file()`, `require` asserts each new name, and `Harness.run`
catches `SystemExit`, so argparse's exit 2 for an unknown verb is the code `assert_outcome` reads) and for X (`_read`
asserts `path.is_file()`), except C1. The red command names the three files the TEST tasks write. E's proof is CI's:
`ci.yml` runs `forge` and `forge-gitlab` on `pull_request`, and `test/forge/pytest.ini` collects `forge_*.py`; locally
only the layout suites run. No skip or xfail is allowed anywhere.

## Findings

### B1 — B — tasks.md § Wave 1, the green capture command
Defect: The command claims to add "the suites that read an edited text" but leaves out ten suites that read files
T-1.5, T-1.6, T-1.8 or T-1.9 edits, so the wave-1 green capture (the Final checks "affected tests" item) skips affected
tests.
Evidence: `test/test_setup_prompts_hook_interpreter.py`: `test_no_text_says_python_resolves_everywhere` reads every
file under `prompts/` (`_stale_texts`, `rglob`), and other rows read setup-claude Part 6.2, setup-kiro 8A.1 and
update.txt step 9. `test/test_agent_rule_references.py`: `_bodies` scans every `clients/<client>/agents/*.md` whole,
both orchestrators included, and it reads both setup prompts. `test/test_toolchain_manifest.py`:
`test_update_step_7_names_the_toolchain_manifest_step` finds update.txt step 7 by its number, and
`test_the_map_names_the_manifest_command_of_the_promotion` reads the map. `test/test_setup_prompts_github_wrapper.py`,
`test_setup_prompts_gitlab_wrapper.py` and `test_setup_prompts_gitignore.py` read both setup prompts.
`test/test_github_wrapper_contract.py`, `test_gitlab_wrapper_contract.py`, `test_github_graphql_contract.py` and
`test_gitlab_graphql_contract.py` read `docs/forLLMConsumption.md` (`LLM_MAP`).
Material-because: unmaintainable-by-rule `post-activity.md` (rule 1: run the affected tests): a wave-1 edit that breaks
one of these suites would not show until CI, which costs the pipeline run the capture is there to save.
Proposed-edit: append to the wave-1 green command `test/test_setup_prompts_hook_interpreter.py
test/test_agent_rule_references.py test/test_toolchain_manifest.py test/test_setup_prompts_github_wrapper.py
test/test_setup_prompts_gitlab_wrapper.py test/test_setup_prompts_gitignore.py test/test_github_wrapper_contract.py
test/test_gitlab_wrapper_contract.py test/test_github_graphql_contract.py test/test_gitlab_graphql_contract.py`.

### C1 — C — tasks.md § T-1.1, `test_forge_classes_send_each_operation_argv`
Defect: The row body calls `getattr(forge_class(runner=runner), row.method)(**row.arguments)` and checks only the
classes (`load_script(names=CLASS_NAMES)`). If D2's four rows are added as rows only, they go red on `AttributeError`,
not on the assertion the Conventions require.
Proposed-edit: replace "`test_forge_classes_send_each_operation_argv` gains D2's four rows on both forge classes"
with "`test_forge_classes_send_each_operation_argv` gains D2's four rows on both forge classes and asserts
`hasattr(forge_class, row.method)` before the call".

### D1 — D — tasks.md § Wave 2, first paragraph
"Their red and green verdict is CI's" names a red that wave 2 has no use for, since no IMPL follows it. Proposed-edit:
"Their verdict is CI's".

Verdict: NOT-READY (0 A, 1 B); 1 C, 1 D; 44 COVERED, 0 GAP of 44 criteria.
