# Test Architect — VERIFY 01 (issue #95, head daaba35)

## Lens checks

- Red: `evidence/red/wave-1-script.txt` (67 failed, 144 passed) and `wave-1-texts.txt` (27 failed, 93 passed) fail on
  assertions only: argparse exit 2 read as the exit-status assertion, `## Ask` still in a waiting body, `hasattr` on a
  D2/D9 name, `take` exit 0 against 17, a missing section or file. The rows designed to pass in red do pass (UB-1,
  UB-3's waiting-line rows, Part 13.1, `test_hold_issue_body_is_allowed`, the `auto` create and unlabelled retarget).
- Green: `evidence/green/wave-1.txt` 1395 passed, exit 0, taken in commit cd731a2 with the implementation;
  `wave-2.txt` 22 passed. daaba35 adds only the two forge modules, the wave-2 capture and ticks.
- No skip, xfail, skipif or importorskip in the five test files of the diff. #93 rows in
  `test_framework_update_issue.py` are extended, never relaxed: `ALL_LABELS` gains the fourth label (UB-3, as the
  design sanctions), `BUSY_STEPS` keeps `file`/`take` with `arrange_take` and the same assertions, `FrameworkSource`
  keeps its defaults and its listing assert, and `normalized_argv` now routes any `call` argv to `call_form`, whose
  only #93 row (the GitLab retitle) was already routed there.
- The E2E modules carry design § End-to-end check steps 1 to 10 in file order, with the bounded re-lists at the places
  the design names. They are collected by `forge_*.py` (`test/forge/pytest.ini`) and run by CI's `forge` and
  `forge-gitlab` jobs (`python scripts/run_tests.py --workers 1 test/forge`, `test/forge_gitlab`).

## Findings

### C-1 — C — `src/payload/test/test_framework_update_issue.py` § `STATUS_CASES` (AC-3.7)
Defect: `StatusStep._issue_text` names both operator labels joined by `STATUS_LABEL_JOINER` (" and "; its comment
cites AC-3.7), but no `STATUS_CASES` row arranges an issue carrying both. A version that names only the first label
passes every row. The docstring's OUTPUT grammar (`<waiting for approval | needs the operator | ready>`) does not
show the joined form either.
Material-because: none at A/B. The approved oracle (design § Correctness Properties, AC-3.7: one waiting, one
needing the operator, one ready) is met. Recorded as a test gap of one clause ("each of the ... labels it carries").
Proposed-edit: add `pytest.param(StatusCase(mode=MODE_AUTO, arrange=arrange_take_both_labels,
issue=status_issue(number=TAKE_NUMBER, tag=TARGET_TAG, labels=f"{STATUS_WAITING} and {STATUS_NEEDS_OPERATOR}",
claimed=False)), id="both-operator-labels")` to `STATUS_CASES`. In the docstring's `status` OUTPUT line, write
`<waiting for approval[ and needs the operator] | needs the operator | ready>`.

### D-1 — D — `tasks.md` § Conventions, "Captures"
Defect: it names `evidence/red/wave-<n>.txt`, but wave 1's red run is captured as two files, `wave-1-script.txt` and
`wave-1-texts.txt`. Each file's header names its tasks, and together they cover the three red paths.
Proposed-edit: "saved as `evidence/red/wave-<n>[-<part>].txt`".

## Coverage

| Id | Test (u = unit file, t = command texts, e2e = both forge modules) | Status |
|---|---|---|
| AC-1.1, AC-1.2 | u::test_waiting_issue_body_holds_the_question (4 messages); e2e step 1 | COVERED |
| AC-1.3 | u::test_body_has_question_exactly_when_waiting (5 shapes) | COVERED |
| AC-1.4 | t::test_update_run_asks_nothing (both twins); test_framework_update_line.py unchanged | COVERED |
| AC-2.1, AC-2.2 | u::test_approve_comments_then_removes_carried_labels (timeline, record bytes); e2e step 3 | COVERED |
| AC-2.3 | u::test_approve_without_number_takes_lowest_waiting (property) | COVERED |
| AC-2.4 | u::test_skip_closes_prs_deletes_branch_then_closes (order), ::test_skip_without_number_takes_lowest; e2e 9 | COVERED |
| AC-2.5 | u::test_operator_steps_refuse_non_update_issue (11 cases) | COVERED |
| AC-2.6 | u::test_busy_lock_does_nothing (`BUSY_STEPS`, `LOCK_FREE_STEPS`) | COVERED |
| AC-3.1, AC-3.2 | u::test_mode_opens_settings_pr_from_detached_worktree (5); e2e step 6 | COVERED |
| AC-3.3 | u::test_mode_failure_leaves_no_worktree (lease refusal, `set_value` refusal) | COVERED |
| AC-3.4 | u::test_hold_labels_update_issue_or_creates_hold_issue; test_gate_filing.py::test_hold_issue_body_is_allowed; e2e 7, 10 | COVERED |
| AC-3.5 | u::test_release_closes_hold_issues_and_unlabels_others (property); e2e 7, 10 | COVERED |
| AC-3.6 | hold and release rows: result bytes unchanged | COVERED |
| AC-3.7 | u::test_status_line (8 cases); e2e step 5 | COVERED (C-1) |
| AC-4.1 | t::test_select_skips_needs_operator, ::test_update_section_applies_the_release | COVERED |
| AC-4.2, AC-4.3 | t::test_update_section_applies_the_release (worktree, clone, pin, `Refs #<N>`, one pass) | COVERED |
| AC-4.4 to AC-4.6 | t::test_update_merges_only_after_hold_check_and_issue_read (four outcomes) | COVERED |
| AC-4.7 | t::test_update_section_applies_the_release (`delivery.verification`, re-take, step-2 returned work) | COVERED |
| AC-4.8 | t::test_update_prompt_names_update_run_branch | COVERED |
| AC-4.9 | t::test_work_issue_takes_update_issue | COVERED |
| AC-5.1, AC-5.2 | t::test_update_section_applies_the_release (push before `fail`, red CI not this case) | COVERED |
| AC-5.3 | u::test_fail_marks_comments_then_releases, refusal rows; e2e step 8 | COVERED |
| AC-5.4 | u::test_take_refuses_needs_operator; t::test_select_skips_needs_operator; e2e step 8 | COVERED |
| AC-5.5 | u::test_labels_creates_four | COVERED |
| AC-6.1, AC-6.2 | t::test_command_maps_every_subcommand (frontmatter exact, mapping, settings-PR drive) | COVERED |
| AC-6.3 | t::test_kiro_prompt_and_install_texts (9 sites) | COVERED |
| AC-6.4 | t::test_setup_claude_installs_command | COVERED |
| AC-6.5 | t::test_docs_name_the_verbs; u::test_docstring_states_every_status | COVERED |
| AC-7.1 | test/forge/ and test/forge_gitlab/ forge_framework_update_ask.py, steps 1 to 10; CI `forge`, `forge-gitlab` | COVERED (CI verdict: final check) |
| UB-1 | t::test_hand_run_keeps_date_branch (pass in red); update.txt suites in wave-1 green | COVERED |
| UB-2, UB-6 | t::test_select_skips_needs_operator; test_select_takes_update_issue_first, test_selection_dependencies.py | COVERED |
| UB-3 | #93 rows unchanged but `ALL_LABELS`; waiting rows of test_take_refuses_needs_operator; forge_framework_update.py unedited | COVERED |
| UB-4 | test_framework_update_check.py, test_framework_update_line.py in wave-1 green; check script not in diff | COVERED |
| UB-5 | no wrapper source in diff; wrapper contract suites in wave-1 green | COVERED |
| UB-7 | u::test_no_verb_reads_comments | COVERED |

COVERED 44 of 44 ids (37 AC, 7 UB); GAP 0. Counts: 0 A, 0 B, 1 C, 1 D.

Verdict: READY
