# Test architect - design iteration 01, issue #95

U = `src/payload/test/test_framework_update_issue.py`, X = `test/test_framework_update_command_texts.py`, E = `forge_framework_update_ask.py` (both forges), G = `src/hooks/tests/test_gate_filing.py`.

### B1 - B - design.md § Acceptance Criteria Mapping (UB-3), § Testing Strategy
Defect: #93's rows are called unchanged, but two assert the `label create` names equal the three-label set; AC-5.5's fourth `LabelSpec` makes `file` and `labels` send four.
Evidence: U `ALL_LABELS` in `test_file_creates_absent_labels_before_issue`, `test_busy_lock_does_nothing`; script `ensure_labels` iterates `LABELS`.
Material-because: AC-5.5, UB-3; tests-must-not-fail.md bars an assertion edit with no spec basis.
Proposed-edit: U bullet add "U's `ALL_LABELS` gains `framework-update-needs-operator`, so those two #93 rows expect four names"; UB-3 row: "#93's rows unchanged but for `ALL_LABELS`".

### B2 - B - design.md § Testing Strategy (`mode`), § End-to-end check (setup)
Defect: `mode` commits through the script's own git; neither U's `World` project clone nor E's machine A has a commit identity, and a CI runner has none.
Evidence: `test/forge/ephemeral.py` `COMMIT_IDENTITY` ("a runner has no global one"), sent only as `-c` by `SubprocessGitRunner`; U `identity_options` serves `fixture_git` only, `World` writes only `core.hooksPath`; `.github/workflows/ci.yml` sets none.
Material-because: AC-3.1, AC-3.3, AC-7.1: the `mode` rows and E step 6 fail in CI on "Author identity unknown".
Proposed-edit: `mode` clause add "the project clone's config gains `user.name`, `user.email`, `commit.gpgSign false`"; E setup add "A's config gains the `COMMIT_IDENTITY` entries".

### B3 - B - design.md § Correctness Properties (AC-2.3, AC-2.4)
Defect: The domain is "any set of open update issues", so a `target_issue` that skips the `TITLE_RE`/label filter without N passes.
Evidence: #93's properties draw decoys (U `DECOY_TITLES`, `older_sets`); AC-2.3/AC-2.4 say "update issue".
Material-because: AC-2.3, AC-2.4: `skip` could close a non-update issue and delete a branch, and the test would still pass it.
Proposed-edit: Replace with "over any set of open issues (update issues, decoy titles, the hold issue, a waiting-labelled issue without `framework-update`), never touching a non-update issue".

### B4 - B - design.md § Correctness Properties (AC-1.1, AC-1.3)
Defect: No case checks where `## Question` stands, or an `auto` retarget of an unlabelled issue; `question=True` on every retarget passes.
Evidence: U `assert_update_body` reads neither heading; `MODE_CASES` `retarget-in-auto` leaves the body unchecked.
Material-because: AC-1.1, AC-1.3.
Proposed-edit: AC-1.1 add "between the provenance lines and `## Releases crossed`"; AC-1.3 add "`auto` retarget of an unlabelled issue: `## Ask`, no `## Question`".

### B5 - B - design.md § Testing Strategy (X phrase list)
Defect: The list has no phrase for: AC-4.1 SELECT exit 0 goes to UPDATE (today "this step applies no release"); AC-4.2 the clone of `update.source_url`; AC-4.3/AC-5.1 one-pass red fix, "A red CI run is not this case"; AC-4.7 the close under `delivery.verification`; AC-5.2 push before `fail`; AC-6.2 bounded wait, `delivery.merge`.
Evidence: `clients/claude/agents/issue-work-orchestrator.md` "The framework update first."; D11 items 3, 7, 8; D12.
Material-because: AC-4.1, AC-4.2, AC-4.3, AC-4.7, AC-5.1, AC-5.2, AC-6.2.
Proposed-edit: Append "SELECT exit 0 names UPDATE and `CURRENT_ISSUE`, not `applies no release`; UPDATE names `update.source_url --trunk`, the one-pass fix, `A red CI run is not this case`, the push before `fail`, `delivery.verification`; the command names the bounded wait and `delivery.merge`".

### C1 - C - § End-to-end check, steps 7, 10
Place the DL-024 re-list: N in the open hold list before `hold-check`/`release`, out of it before the last; before step 10, N out of the open `framework-update` list (else `hold` labels the closed N); the same for the hold issue.

### C2 - C - § End-to-end check, "whichever runs first"
False: the skipped N stays closed with `framework-update`; `forge_framework_update.py` `_assert_duplicates_closed` counts it if run second. Restate: "name order runs that module first".

### C3 - C - § End-to-end check, setup
State own directory names (`prepare_clone`/`_framework_source` `mkdir` without `exist_ok` in the shared workspace), and the GitLab settings keys `gitlab.hostname`/`gitlab.project_id`.

### C4 - C - § End-to-end check, step 4
AC-7.1 "records": assert B's record.

### C5 - C - § Testing Strategy, G
G passes before any IMPL (the gate is unchanged): call it a characterization row; U compares the create body to the same literal.

### C6 - C - § Testing Strategy "Unchanged and passing", UB-6
Add `test/test_selection_dependencies.py`, `test/test_wrapper_verb_instructions.py`: they pin the edited SELECT, `/work-issue` Step 1, release verbs.

### C7 - C - requirements.md § Glossary vs D7
A hold issue is "labelled `framework-update-hold` alone"; D7 and the AC-3.5 property close by title only. Restate one.

### C8 - C - § Correctness Properties AC-3.1/AC-3.3
The stamp is wall-clock: name how the lease and "a refused push" are observed (the recorded push argv, or a replaced stamp).

## Coverage

Red first: U via `assert hasattr` (new verbs exit 2), X via `_read`'s existence assertion.

| Criterion | Test | Red | Status |
|---|---|---|---|
| AC-1.1 | U waiting_issue_body_holds_the_question; E1 | Y | GAP B4 |
| AC-1.2 | U same | Y | COVERED |
| AC-1.3 | U body_has_question_exactly_when_waiting | Y | GAP B4 |
| AC-1.4 | X update_run_asks_nothing | Y | COVERED |
| AC-2.1, 2.2 | U approve_comments_then_removes_carried_labels; E3 | Y | COVERED |
| AC-2.3 | U approve_without_number_takes_lowest_waiting | Y | GAP B3 |
| AC-2.4 | U skip_closes_prs_deletes_branch_then_closes, skip_without_number_takes_lowest | Y | GAP B3 |
| AC-2.5 | U operator_steps_refuse_non_update_issue | Y | COVERED |
| AC-2.6 | U busy_lock_does_nothing | Y | COVERED |
| AC-3.1 | U mode_opens_settings_pr_from_detached_worktree; E6 | Y | GAP B2 |
| AC-3.2 | U same; E6 | Y | COVERED |
| AC-3.3 | U mode_failure_leaves_no_worktree | Y | GAP B2 |
| AC-3.4 | U hold_labels_update_issue_or_creates_hold_issue; G; E10 | U Y, G no | COVERED |
| AC-3.5 | U release_closes_hold_issues_and_unlabels_others; E7, E10 | Y | COVERED |
| AC-3.6 | U hold/release rows | Y | COVERED |
| AC-3.7 | U status_line; E5 | Y | COVERED |
| AC-4.1, 4.2, 4.3 | X select_skips_needs_operator, update_section_applies_the_release | Y | GAP B5 |
| AC-4.4, 4.5, 4.6 | X update_merges_only_after_hold_check_and_issue_read | Y | COVERED |
| AC-4.7 | X same | Y | GAP B5 |
| AC-4.8 | X update_prompt_names_update_run_branch | Y | COVERED |
| AC-4.9 | X work_issue_takes_update_issue | Y | COVERED |
| AC-5.1, 5.2 | X update_section_applies_the_release | Y | GAP B5 |
| AC-5.3 | U fail_marks_comments_then_releases; E8 | Y | COVERED |
| AC-5.4 | U take_refuses_needs_operator; X select_skips_needs_operator; E8 | Y | COVERED |
| AC-5.5 | U labels_creates_four | Y | COVERED |
| AC-6.1 | X command_maps_every_subcommand | Y | COVERED |
| AC-6.2 | X same | Y | GAP B5 |
| AC-6.3, 6.4 | X kiro_prompt_and_install_texts, setup_claude_installs_command | Y | COVERED |
| AC-6.5 | X docs_name_the_verbs; U docstring_states_every_status | Y | COVERED |
| AC-7.1 | E steps 1-10 in CI `forge`, `forge-gitlab` | Y | GAP B2 |
| UB-1 | X hand_run_keeps_date_branch | Y | COVERED |
| UB-2 | X UPDATE rows | Y | COVERED |
| UB-3 | #93 rows of U, forge_framework_update.py | existing | GAP B1 |
| UB-4 | test_framework_update_check.py, test_framework_update_line.py | existing | COVERED |
| UB-5 | wrapper suites | existing | COVERED |
| UB-6 | test_selection_dependencies.py (C6) | existing | COVERED |
| UB-7 | U no_verb_reads_comments | Y | COVERED |

Verdict: NOT-READY - NOT-CLEAN (0 A, 5 B); 8 C, 0 D; 29 COVERED, 15 GAP of 44 criteria.
