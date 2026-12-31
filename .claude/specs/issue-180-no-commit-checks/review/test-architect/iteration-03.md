# Test-architect review — design iteration 03 (delta), issue #180

## Iteration-02 findings

- N1 — RESOLVED: `test_no_commit_coverage_adds_no_coverage_option` makes the `--coverage` argv equal the one without
  it per worker form and `--junit`, and `test_no_commit_command_keeps_reporting_workers_and_junit` writes that argv
  out literally, so a build adding `--no-cov`, `-p no:cov` or `-o addopts=` under `--coverage` fails.
- N2 — RESOLVED: `long_file_list()` spans `LONG_LIST_SPAN` (3) caps, so detect-secrets runs as several commands. With
  batch 1 answering 3 and batch 2 answering 1, mapping 3 to 0 after the loop (`code = code or command_code` keeps 3,
  then 0) gives PASS, and the test asserts FAIL with exit 1.
- N3 — RESOLVED: the committed `detect-secrets` row runs unconditionally (`detect_secrets_argv`). A recorder answering 3
  must give FAIL with exit 3, so a mapping applied in both modes fails. The test is in the UB-2 row.
- N4 — RESOLVED: `addopts` is in the new step's `names`, and `test_rule_8_has_a_row_for_each_diverging_step` checks
  every name against the branch cell (`_missing(text=branch, phrases=diverging.names)`).

Delta checked and falsifiable: AC-2.3 restated (`--extend-exclude=`, `--exclude=`, `-x` per H(P), the literal
`^src/aws_config\.py/?$`, `src/fw` beside `src/fwx`; the mypy import-following is a Residual, so no test is owed). The
empty `.bandit` `exclude =` gives `-x` holding the hidden paths alone, so a leading empty entry fails. The E2E keyword
secret is in the venv's detect-secrets: `VERSION = '1.5.0'`. A `version` of 1.1.0 skips `v1_1`
(`_is_relevant_upgrade_module`: 1.1.0 < 1.1.0 is false), and `should_update_baseline` returns True on `baseline_version
!= VERSION`, so the hook prints `The baseline file was updated.` and `git add <baseline_filename>`, then returns 3.
A wrong run-time hash (`hash_secret` is `hashlib.sha1(...).hexdigest()`) makes the hook return 1, and the `=== FAILED
CHECKS` assertion catches it. A baseline at the installed version prints no update line, and the C1 assertion catches
that.

### N5 — the secret scan's "file below a hidden path" has no oracle
Severity: B
Location: design.md § Test plan, `test_target_halves_exclude_every_hidden_path_under_their_paths`; § D5, `detect-secrets` row
Defect: D5 drops from the detect-secrets list every "hidden path or file below one", but the test checks only "a hidden
path among the stubbed tracked files". A tracked file cannot be a directory, so the below-a-directory branch is never
driven. The E2E's hidden files are untracked. An equality-only filter therefore passes every test and scans a tracked
`.py` file below a hidden directory.
Material-because: AC-2.3 (a framework file is a Python file below a hidden path; the secret scan judges the target's
source) is untested for the detect-secrets check's below-a-directory case.
Proposed-edit: replace "a hidden path among the stubbed tracked files is not in the detect-secrets list" with "neither
a hidden path among the stubbed tracked files nor a stubbed tracked `.py` file below a hidden directory is in the
detect-secrets list".

### C findings (do not gate)
- C1 — run_tests.py's logger line: during a test, pytest's logging plugin attaches handlers to the root logger
  (`_pytest/logging.py` `catching_logs`, `root_logger.addHandler`). `logging.lastResort` then never fires, so a
  capsys-only read of "its line on standard error" fails on a correct build. A caplog read at DEBUG cannot tell
  `warning` from `info`, and `info` is dropped by `lastResort`. In `test_committed_states_print_todays_command` and
  `test_no_commit_coverage_note_goes_to_standard_error`, read the line as
  `test_a_root_record_naming_a_missing_directory_refuses_before_any_check` reads its refusal
  (`streams.err + caplog.text`), and assert the record's level is `WARNING`. In `test_an_unreadable_state_refuses_before_pytest`,
  read the reason from `SystemExit.code`, because an in-process `sys.exit(<str>)` prints nothing.
- C2 — the quoting of `"bandit[toml]"` in the Part 4 row has no guard. Add `"bandit[toml]"` to the Part 4 step's
  `names`. `_plain` strips backticks only, so the double quotes are matched.

## Coverage

| Id | Tests | Oracle | Status |
|---|---|---|---|
| AC-1.1 | no_framework_section, no_coverage_option, E2E | no framework section option; notes | COVERED |
| AC-1.2 | never_write, baseline copy, E2E | `--no-fix --no-fix-only`; update line names the copy; baseline, `mod.py` byte-identical | COVERED |
| AC-2.1 | target_configuration, baseline copy, E2E | exact command per D3 file; exit 3 mapped per command | COVERED |
| AC-2.2 | unconfigured_note, E2E | PASS naming the files looked for | COVERED |
| AC-2.3 | exclude_hidden, hidden_paths property, E2E | per-H(P) tokens, literal mypy pattern; detect-secrets drops only an equal path | GAP (N5) |
| AC-3.1 | framework_halves, batches, E2E | `--isolated` and pairs, F(P); only the seeded file fails | COVERED |
| AC-3.2 | profile_agreement x2 | pairs equal the profile; ignore before select | COVERED |
| AC-4.1 | ignores_hidden, keeps_reporting, E2E | exact literal argv, `os.cpu_count`/`has_xdist` pinned | COVERED |
| AC-4.2 | no_coverage_option, note_to_stderr, E2E | `--coverage` argv equals the argv without it | COVERED |
| AC-4.3 | e2e_keeps_target_options | row exactly `PY <framework>/scripts/run_tests.py test/e2e` | COVERED |
| AC-5.1 | reports_under_reports, baseline copy, E2E | every report under R; porcelain empty | COVERED |
| AC-6.1 | mode_read_once x2 | once, nothing before the call | COVERED |
| AC-6.2 | unreadable_state x2 | exit non-zero, reason, nothing recorded | COVERED (C1) |
| AC-6.3 | committed_states_list, committed_states_print | five states; one line naming the reason | COVERED (C1) |
| AC-7.1 | missing_tool_pip x5, missing_pytest_pip | `-m pip install "<package>"`; `.[dev]`, manifest absent | COVERED |
| AC-7.2 | rule_8 rows, one branch | `untracked only`, `#180`, `bandit finding`, `addopts` | COVERED (C2) |
| UB-1 | committed_states_list/print, committed_command, without_root_record | literal argv, five states | COVERED |
| UB-2 | stops_no_other, fail_fast, keeps_reporting, baseline copy, E2E | committed exit 3 is FAIL exit 3 | COVERED |
| UB-3 | root_record_no_commit, configured_run | paths under the root | COVERED |

Verdict: NOT-READY (0 A, 1 B; 18 COVERED, 1 GAP)
