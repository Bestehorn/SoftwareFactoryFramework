# Test-architect review — tasks, iteration 01, issue #186

### A1 — A passes-before UB-2 row cannot stay green once C3 reads the mode for every tracker verb
Severity: A
Location: tasks.md § Wave 2, task 2.2 (and the green of 2.8)
Defect: 2.2 leaves `test_reads_and_pushes_are_unchanged_in_no_commit` under "Passes before: the rest". But that row
asserts `run.commands in ((),)` for `get-issue`, `get-issue-comments`, `list-issues`, `checklist` (count) and
`issue list`, and at most one mode read for the claim checks. C3 step 2 runs `install_mode.Clone.at` for every tracker
verb in every install (design § Deviations flagged). So after 2.8 those rows fail, and no task owns the edit that
would turn wave 2 green.
Evidence: `src/payload/test/test_github_wrapper_no_commit.py` `test_reads_and_pushes_are_unchanged_in_no_commit`
(`accepted = MODE_READ_PROCESSES if resolved.verb in CLAIMS_READ_VERBS else ((),)`); `ProcessRecorder` replaces
`subprocess.run` for the whole run (`run_in_clone`); `install_mode.Clone.at` calls
`framework_update_check.common_git_dir`, which calls `subprocess.run` with `REV_PARSE_COMMON_DIR`.
Material-because: regression: the wave 2 green capture cannot pass as the tasks are written. The only route to green
is for an IMPL task to relax a passes-before test it does not own (`tests-must-not-fail.md`), which leaves UB-2's
guard unowned.
Proposed-edit: in 2.2 replace "`test_the_marker_refusal_comes_first` a companion-mode record;" with
"`test_the_marker_refusal_comes_first` a companion-mode record; `test_reads_and_pushes_are_unchanged_in_no_commit`
accepts for a tracker verb processes that are each `MODE_READ_COMMAND` (C3 step 2's `Clone.at`, design § Deviations
flagged), and still none for a pull-request verb;".

### C1 — 2.2's red leaves out the no-module row's tracker-read cases
Severity: C
Location: tasks.md § Wave 2, task 2.2
Defect: `test_an_install_without_install_mode_sends_as_before` asserts `missing.lookups > 0`, and a tracker read
imports no `install_mode` today (`_refuse_no_commit` returns None for it at once). So the tracker-read rows 2.2 adds to
this UB-1 row are red before 2.8, against "Passes before: the rest". The red is right-reason, but the red audit would
read it as wrong-red.
Proposed-edit: replace "Red: the classification, on asserting `TRACKER_HANDLERS` and `_is_tracker`. Passes before:
the rest." with "Red: the classification, on asserting `TRACKER_HANDLERS` and `_is_tracker`, and the tracker-read
rows of `test_an_install_without_install_mode_sends_as_before`, on `missing.lookups` (today a read imports nothing).
Passes before: the rest."

### D1 — Two sentences predate DL-018
Severity: D
Location: tasks.md § Wave 2, task 2.7; § Final, F.1 step 4
Defect: design § Files now names `test/e2e_installer/e2e_companion.py` and
`src/payload/test/test_github_wrapper_team_claims.py` (DL-018).
Proposed-edit: in 2.7 delete "Not in design § Files; C5 turns the row red without it."; in F.1 step 4 delete
"2.2's `test_github_wrapper_team_claims.py`, 2.7's `e2e_companion.py`,".

## Residuals
None.

## Coverage
| Criterion | TEST task(s) | IMPL task(s) | Status |
|---|---|---|---|
| AC-1.1 | 2.1, 2.3 (both case directions) | 2.8, 2.9 | COVERED |
| AC-1.2 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-1.3 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-2.1 | 2.1, 2.3; 2.2, 2.4 (classification red) | 2.8, 2.9 | COVERED |
| AC-3.1 | 2.1, 2.3 (line pinned: today's no-commit line differs) | 2.8, 2.9 | COVERED |
| AC-3.2 | 1.1 (Hypothesis, URL grammar); 2.1, 2.3 | 1.4, 2.8, 2.9 | COVERED |
| AC-4.1 | 3.1 | 3.6 | COVERED |
| AC-4.2 | 1.2 (Hypothesis, agreement); 2.6 (whole decision vs the control) | 1.5, 2.11 | COVERED |
| AC-5.1 | 1.2; 2.5 (processes recorded); 2.7 (`NO_VERDICT`, exit 2 confirmed in `_load_token`) | 1.5, 2.10 | COVERED |
| AC-6.1 | 1.3 (sentence constant) | 1.6 | COVERED |
| AC-7.1 | 3.1 | 3.4, 3.5 | COVERED |
| AC-7.2 | 3.1 | 3.4 | COVERED |
| AC-7.3 | 3.1 | 3.6 | COVERED |
| AC-8.1 | 2.1, 2.3 | 2.8, 2.9 | COVERED |
| AC-9.1 | 3.2, 3.3 (CI `forge`, `forge-gitlab`; F.1 step 6) | 3.7, 3.8, 2.8, 2.9 | COVERED |
| UB-1 | 1.1, 2.2, 2.4; gate guards in `src/hooks/tests` | 1.4, 1.5, 2.8 to 2.11 | COVERED |
| UB-2 | 2.2, 2.4 to 2.6, 3.1; passes-before wrapper rows | 1.6, 2.8 to 2.11, 3.4, 3.5 | GAP (A1) |
| UB-3 | 2.1, 2.3 (`_start_cases`, `test_issue_start_refusals`), 2.6 | 2.8, 2.9, 2.11 | COVERED |
| UB-4 | 2.1, 2.3 (passes before) | 2.8, 2.9 | COVERED |
| UB-5 | 2.2, 2.4 (marker line names the origin's `owner/repo`) | 2.8, 2.9 | COVERED |
| UB-6 | 3.1 (`test_no_commit_work_texts.py`, `BOUND_BRANCH_ROWS`) | 1.6, 3.5 | COVERED |

Every wave can go red on an assertion: wave 1 (1.1 to 1.3, `require`/`load_script` names); wave 2 (2.1 to 2.7);
wave 3 (3.1). No wave's only tests are forge modules: 3.2 and 3.3 are green-only in CI, and their layout rows parse
ASTs and pass. Property tests are 1.1 and 1.2 only, both over input domains. Every command is a `run_tests.py` run of
named paths; none is a local full suite. Tasks in each wave own disjoint files.

COVERED 20, GAP 1. Findings: 1 A, 0 B, 1 C, 1 D.

Verdict: NOT-READY
