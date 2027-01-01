# Test architect — tasks review, iteration 02 (delta, issue #191)

Scope: the fix sites of both lanes' iteration-01 findings in `tasks.md`, and the changed text only.

## Iteration-01 findings

| Finding | Status | Evidence |
|---|---|---|
| TA A1 | RESOLVED | T2.1 no longer keeps `test_reads_and_pushes_are_unchanged_in_no_commit` unchanged. Its `claim-check` and `issue claim-check` rows take the `git rev-parse --git-common-dir` process (`framework_update_check.REV_PARSE_COMMON_DIR`, run by `common_git_dir`) and still compare with the no-record run (`assert_sent_as_the_control`). `ProcessRecorder` hands the call to the real `subprocess.run` in a `git init` directory, so the record is still found. |
| TA B1 | RESOLVED | The read rows now require "the control run exits 0 having sent a `GET`". On trunk, `list-claims` is a usage error (exit 2, no request), so the list-verb row is red, as the Green-before list says. |
| TA B2 | RESOLVED | Wave 2's first command now names `test/test_github_wrapper_coverage.py` and `src/payload/test/test_github_api_label.py`; the second names `test/test_gitlab_api_properties.py` and `src/payload/test/test_gitlab_api_label.py`. All four files exist. |
| TA C1 | RESOLVED | The Green-before list now names the start, release and claim-check rows of `test_an_unreadable_record_…`, `test_set_without_claims_writes_no_claims_member` and the edited `test_rule_8_asks_the_disclosure_question`. |
| SR A1 | RESOLVED | The same fix site as TA A1. |
| SR B1 | RESOLVED | The same fix site as TA C1. |
| SR C1 | RESOLVED | T2.1 puts the claim-check and list-verb rows "in a parametrisation of their own". The shared `MODE_READING_INVOCATIONS` and `test_an_install_without_install_mode_sends_as_before`'s `assert_the_control_writes` are untouched. |
| SR C2 | RESOLVED | T1.1 says the test "judges the bytes written from a record holding a `claims` member", and the test is in the Green-before list. This agrees with trunk's `record_mode`, which writes `{mode[, disclosure]}` without reading the old record. |
| SR D1 | RESOLVED | F.2's Files now names the archive file the tool rolls rows into. |

## New findings in the changed text

### C1 — "accept exactly the one process" can be read as "require one", which makes a passes-before row red
Severity: C
Location: tasks.md § Wave 2, T2.1 (`test_reads_and_pushes_are_unchanged_in_no_commit`)
Defect: on trunk these two rows start no process: `run.commands == ()` holds today. If "accept exactly the one" is
written as `run.commands == (rev-parse,)`, both rows are red on trunk. But design § Testing Strategy UB-2 marks them
"(all pass before)", and the Green-before list ("every UB row but …") expects them green. The design's oracle settles
the reading, and tasks.md's opening line binds the test to it, so this is a clarification.
Proposed-edit: replace "accept exactly the one `git rev-parse --git-common-dir` process the mode read starts" with
"accept no process but the one `git rev-parse --git-common-dir` the mode read starts, so they pass before".

### C2 — the GitHub import test's claim-check row needs a golden whose control exits 0
Severity: C
Location: tasks.md § Wave 2, T2.1 (`test_a_failing_install_mode_import_refuses_naming_it`)
Defect: the new oracle asks the control to exit 0. The `claim-check` golden of `UNREFUSED_INVOCATIONS`,
`claim-check/exit-3/open-and-unclaimed`, exits 3 (`EXIT_OPEN_AND_UNCLAIMED`). A row that reuses it fails both before and
after implementation. `github_wrapper_fixtures._claim_check_cases` has exit-0 goldens, so the oracle can be met.
Proposed-edit: after "the claim-check and list-verb rows", add "(the claim check on
`claim-check/exit-0/claimed-by-the-in-progress-label`)".

## Checked, no finding

- The Green-before list agrees with the design's "passes before" marks for every row it names, and leaves out every row
  whose name or verb does not exist yet: the list-verb rows, UB-3's classification, UB-4's reader, and AC-2.5's
  list-verb read.
- Wave 2's commands run both standard-library scans (`test_the_wrapper_imports_only_the_standard_library`,
  `test_standard_library_only`) over `github_api/` and `gitlab_api/`, and so also over wave 1's `claim_label.py` copies.
- The GitLab import test is unchanged (`assert_same` asserts the control sent something), and its list-verb row stays
  red on trunk.
- F.1 and F.2 add no criterion and no test. F.3 follows them.
- tasks.md's User Prompts section has become a pointer. `document-user-prompts.md` requires the section only in
  `requirements.md` and `design.md` (or `change.md` at tier S).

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
| AC-2.5 | T2.1, T2.3 | COVERED |
| AC-3.1 | T2.1, T2.3 | COVERED |
| AC-4.1 | T2.5 | COVERED |
| AC-4.2 | T1.3 (property) | COVERED |
| AC-5.1 | T2.1, T2.3 | COVERED |
| AC-6.1 | T3.1 | COVERED |
| AC-6.2 | T3.2 | COVERED |
| AC-6.3 | T3.2 | COVERED |
| AC-7.1 | T4.1 (`forge`), T4.2 (`forge-gitlab`) | COVERED |
| UB-1 | T2.1, T2.3, T2.5 | COVERED |
| UB-2 | T2.1, T2.3, T2.5, T3.1 | COVERED |
| UB-3 | T2.1, T2.3 | COVERED |
| UB-4 | T1.5, T2.1 | COVERED |
| UB-5 | T1.3 | COVERED |
| UB-6 | T2.1, T2.3 | COVERED |

COVERED: 22. GAP: 0. The end-to-end check runs in the `forge` and `forge-gitlab` jobs.

CLEAN

Verdict: READY
A: 0 B: 0 C: 2 D: 0
