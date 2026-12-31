# Test-architect review — design iteration 04 (delta), issue #180

## Iteration-03 findings

- N5 — RESOLVED: `test_target_halves_exclude_every_hidden_path_under_their_paths` now asserts that, among the stubbed
  tracked files, a hidden `.py` and a `.py` below a hidden directory are out of the detect-secrets list and a hidden
  `.env` is in it. Two wrong filters fail it. A filter that drops only a path equal to a hidden path keeps the `.py`
  below the directory. A filter that drops every hidden path or file below one, of any kind, drops the `.env`. This
  matches the restated Glossary "Target's source" for the secret scan (tracked files not named `.secrets.baseline`
  that are no framework file) and D5's `detect-secrets` row. `isolate` stubs `run_checks.tracked_files`, so the
  fixture can put each of these paths in the list.
- C1 — APPLIED, falsifiable: `test_no_commit_coverage_note_goes_to_standard_error` and
  `test_committed_states_print_todays_command` read the line from `streams.err + caplog.text`, the way
  `test_run_checks.py` `test_a_root_record_naming_a_missing_directory_refuses_before_any_check` reads its refusal.
  They also assert the record's level is `WARNING`, so a `print` to standard output or an `info` record fails.
  `test_an_unreadable_state_refuses_before_pytest` reads the reason from `SystemExit.code`. This matches § Error
  handling: `run_tests.main` passes its message and `details` to `sys.exit`, so a build that exits with a bare integer
  fails.
- C2 — APPLIED, falsifiable: the Part 4 step names `"bandit[toml]"` with its quotes. `_plain` strips only `CODE_MARK`,
  and `_phrase_re` adds no word boundary at a `"`. So a Rule 8 row with an unquoted `bandit[toml]` does not match
  `"bandit\[toml\]"`, and `test_rule_8_has_a_row_for_each_diverging_step` fails.

The rest of the delta changes no oracle. The D2 paragraph, the Security considerations bullet and the Residuals line
restate the same filter. Requirement 3's new story wording and D4's `follow_imports` condition sit in a user story and
a Residual. Neither is a criterion, so no test is owed.

### C3 — the detect-secrets list has no oracle for a target file it must keep
Severity: C
Location: design.md § Test plan, `test_target_halves_exclude_every_hidden_path_under_their_paths`
Defect: the test asserts three paths, not the whole list. Two wrong filters therefore pass it.
- A prefix match without the `/` separator drops a target `src/fwx/<name>.py` beside a hidden `src/fw`.
- A filter that reuses `F(LINT_PATHS)` keeps a hidden tracked `.py` outside every name of `LINT_PATHS`. The Glossary
  "Framework file" is not limited to a check's paths.

The E2E's secret is in `config/app.ini`. The baseline's `version` is older than the installed one, so the hook prints
`The baseline file was updated` and exits 3 whether or not that file was scanned. The E2E therefore does not check the
list either. This is graded C, not B. The case needs an operator's own anchored entry for a tracked file, and the edit
only tightens the oracle N5 asked for.
Proposed-edit: replace "among the stubbed tracked files, a hidden `.py` file and a `.py` file below a hidden directory
are not in the detect-secrets list and a hidden `.env` is" with "the detect-secrets list equals the stubbed tracked
files without `.secrets.baseline` and the framework files, over stubbed tracked files holding: a hidden `.py` under a
name of `LINT_PATHS`; a hidden `.py` outside every name of `LINT_PATHS`; a `.py` below a hidden directory; a hidden
`.env`; and a `.py` below the target `src/fwx`".

## Coverage

| Id | Tests | Oracle | Status |
|---|---|---|---|
| AC-1.1 | no_framework_section, no_coverage_option, E2E | no framework section option; notes | COVERED |
| AC-1.2 | never_write, baseline copy, E2E | `--no-fix --no-fix-only`; update line names the copy; byte-identical files | COVERED |
| AC-2.1 | target_configuration, baseline copy, E2E | exact command per D3 file; exit 3 mapped per command | COVERED |
| AC-2.2 | unconfigured_note, E2E | PASS naming the files looked for | COVERED |
| AC-2.3 | exclude_hidden, hidden_paths property, E2E | per-H(P) tokens; literal mypy pattern; `src/fwx`; detect-secrets: hidden `.py` and `.py` below a hidden directory out, hidden `.env` in | COVERED (C3) |
| AC-3.1 | framework_halves, batches, E2E | `--isolated` and pairs, F(P); only the seeded file fails | COVERED |
| AC-3.2 | profile_agreement x2 | pairs equal the profile; ignore before select | COVERED |
| AC-4.1 | ignores_hidden, keeps_reporting, E2E | exact literal argv, `os.cpu_count`/`has_xdist` pinned | COVERED |
| AC-4.2 | no_coverage_option, note_to_stderr, E2E | `--coverage` argv equals the argv without it; `WARNING` record | COVERED |
| AC-4.3 | e2e_keeps_target_options | row exactly `PY <framework>/scripts/run_tests.py test/e2e` | COVERED |
| AC-5.1 | reports_under_reports, baseline copy, E2E | every report under R; porcelain empty | COVERED |
| AC-6.1 | mode_read_once x2 | once, nothing before the call | COVERED |
| AC-6.2 | unreadable_state x2 | exit non-zero; reason on stderr / in `SystemExit.code`; nothing recorded | COVERED |
| AC-6.3 | committed_states_list, committed_states_print | five states; one `WARNING` line naming the reason | COVERED |
| AC-7.1 | missing_tool_pip x5, missing_pytest_pip | `-m pip install "<package>"`; `.[dev]`, manifest absent | COVERED |
| AC-7.2 | rule_8 rows, one branch | `untracked only`, `#180`, `"bandit[toml]"`, `bandit finding`, `addopts` | COVERED |
| UB-1 | committed_states_list/print, committed_command, without_root_record | literal argv, five states | COVERED |
| UB-2 | stops_no_other, fail_fast, keeps_reporting, baseline copy, E2E | committed exit 3 is FAIL exit 3 | COVERED |
| UB-3 | root_record_no_commit, configured_run | paths under the root | COVERED |

Verdict: READY (0 A, 0 B; 19 COVERED, 0 GAP)
