# Test architect — tasks review, iteration 01 (issue #191)

Scope: `tasks.md` against the approved `requirements.md` and `design.md` § Testing Strategy.

## Findings

### A1 — `test_reads_and_pushes_are_unchanged_in_no_commit` cannot stay unchanged: C3 starts a git process for the claim check
Severity: A
Location: tasks.md § Wave 2, T2.1 (no-commit module)
Defect: T2.1 keeps the GitHub test unchanged, but its `claim-check` and `issue-claim-check` rows (`UNREFUSED_INVOCATIONS`) assert `run.commands == ()`. C3 steps 1 to 3 make `CLAIMS_READ` read the record through `install_mode.Clone.at`, whose `framework_update_check.common_git_dir` calls `subprocess.run(args=["git", "rev-parse", "--git-common-dir"])`, and the module's `ProcessRecorder` records that call. T2.2 may edit only its two product files, so wave 2's green run fails on those two rows.
Material-because: regression. An existing test goes red on behaviour that design § Deviations flagged changes on purpose ("one `git rev-parse` process, in every install"), and no task owns the edit (UB-2).
Proposed-edit: in T2.1, replace "`test_every_refused_verb_exits_2_and_sends_nothing` and `test_reads_and_pushes_are_unchanged_in_no_commit` unchanged" with "`test_every_refused_verb_exits_2_and_sends_nothing` unchanged; `test_reads_and_pushes_are_unchanged_in_no_commit` keeps its control comparison for every row, and for the `claim-check` and `issue-claim-check` rows the only command it accepts is `git rev-parse --git-common-dir` (design § Deviations flagged)". The GitLab twin asserts nothing about processes (`assert_same`), so it stays unchanged.

### B1 — the GitHub import test's list-verb row passes on trunk
Severity: B
Location: tasks.md § Wave 2, T2.1 (`test_a_failing_install_mode_import_refuses_naming_it`); § Green before implementation
Defect: with `assert_sent_as_the_control` as its only check, the row cannot be red. On trunk `list-claims` is a usage error in both runs: `_parse` raises `SystemExit(2)`, `run_main` returns 2, nothing goes to stdout and no request is sent. The helper compares the exit code, stdout, requests and steward calls, and never checks that the control succeeded. The list still says the row is red. The test's current rows also call `assert_the_control_writes`, which a read row fails. GitLab's `assert_same` does assert "the control sent something", so its row is red.
Material-because: UB-1. Design § Testing Strategy runs this row red before C3 exists, and the row as worded passes even with no list verb at all.
Proposed-edit: "(the claim-check and list-verb rows: the control, with no record, exits 3 for the open unclaimed issue or 0 for the list verb and has sent a `GET`, in place of `assert_the_control_writes`; then `assert_sent_as_the_control`)".

### B2 — wave 2's commands omit four suites that load the files T2.2 and T2.4 edit
Severity: B
Location: tasks.md § Wave 2, the commands
Defect: none of the three commands matches these four suites:
- `test/test_github_wrapper_coverage.py`: `test_the_wrapper_imports_only_the_standard_library` scans `github_wrapper.py` and `github_api/`.
- `test/test_gitlab_api_properties.py`: `test_standard_library_only` scans `gitlab_wrapper.py` and `gitlab_api/`, and the module imports `gitlab_api.errors`.
- `src/payload/test/test_github_api_label.py` and `src/payload/test/test_gitlab_api_label.py`: their usage-block tests read the entry scripts' docstrings, which C9 rewrites.
Material-because: unmaintainable-by-rule post-activity.md (rule 1, run the affected tests). The wave's green capture is that run, so a break in these suites would first show up in CI.
Proposed-edit: append `src/payload/test/test_github_api_label.py test/test_github_wrapper_coverage.py` to the first command, and `src/payload/test/test_gitlab_api_label.py test/test_gitlab_api_properties.py` to the second.

### C1 — the "Green before implementation" list omits rows that pass on trunk
Severity: C
Location: tasks.md § Green before implementation
Defect: the oracles of these rows already hold on trunk, so the red captures would show them green where the list says red:
- The start and release rows of `test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone` in both wrappers. Trunk refuses both verbs as refused verbs, exit 2, before any request, with a message that names the record: GitHub `UNREADABLE_RECORD_REFUSAL` / `NO_COMMIT_REFUSAL`, GitLab `UNREADABLE_LINE` / `NO_COMMIT_LINE`. This is how design-review iteration 03 C5 read the "passes before" mark.
- `test_set_without_claims_writes_no_claims_member`: trunk `record_mode` writes `mode` and `disclosure` only, so it replaces a record that holds `claims`.
- `test_rule_8_asks_the_disclosure_question` as T3.2 edits it: trunk Rule 8 holds the one disclosure block.
Proposed-edit: replace "AC-2.5's claim-check row of `test_an_unreadable_record_…`;" with "AC-2.5's start, release and claim-check rows of `test_an_unreadable_record_…`; AC-1.1's `test_set_without_claims_writes_no_claims_member`; AC-6.2's `test_rule_8_asks_the_disclosure_question`;".

## Checked, no finding

- Every criterion has a TEST task, and each task names the design's tests.
- Every TEST task comes before its IMPL task, and the tasks of each wave own disjoint files.
- The listed green rows pass on trunk. This was checked for UB-3's write `call`, UB-5, UB-6's team record and UB-1's claim-check import rows.
- The mode records are raw bytes: `record_bytes` / `write_record`, `record_install_mode`, `write_bytes`.
- `run_main` returns the `SystemExit` code in both fixtures.
- The wave-4 layout tests run `collect_only` and `ast` over both directories.
- The E2E line names both jobs.

## Coverage

| Criterion | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | T1.1 | COVERED |
| AC-1.2 | T1.1 (property, `=` form) | COVERED |
| AC-1.3 | T1.1 | COVERED |
| AC-2.1 | T2.1, T2.3 | COVERED |
| AC-2.2 | T2.1, T2.3 | COVERED |
| AC-2.3 | T2.1, T2.3 | COVERED |
| AC-2.4 | T2.1, T2.3 | COVERED |
| AC-2.5 | T2.1, T2.3 (C1) | COVERED |
| AC-3.1 | T2.1, T2.3 | COVERED |
| AC-4.1 | T2.5 | COVERED |
| AC-4.2 | T1.3 (property) | COVERED |
| AC-5.1 | T2.1, T2.3 | COVERED |
| AC-6.1 | T3.1; `test_every_start_and_release_in_a_work_text_names_the_run` | COVERED |
| AC-6.2 | T3.2 | COVERED |
| AC-6.3 | T3.2 | COVERED |
| AC-7.1 | T4.1 (`forge`), T4.2 (`forge-gitlab`) | COVERED |
| UB-1 | T2.1, T2.3, T2.5 (B1) | COVERED |
| UB-2 | T2.1, T2.3, T2.5, T3.1 (A1) | COVERED |
| UB-3 | T2.1, T2.3 | COVERED |
| UB-4 | T1.5, T2.1 | COVERED |
| UB-5 | T1.3 | COVERED |
| UB-6 | T2.1, T2.3 | COVERED |

COVERED: 22. GAP: 0. The end-to-end check is automated and runs in the `forge` and `forge-gitlab` jobs.

Verdict: NOT-READY
A: 1 B: 2 C: 1 D: 0
