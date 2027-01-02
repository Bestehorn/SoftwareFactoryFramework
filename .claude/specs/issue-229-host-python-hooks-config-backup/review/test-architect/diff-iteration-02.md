# Test architect — VERIFY, delta review of the implemented diff, iteration 02 (issue #229)

Lane: test-architect. Iteration: 02, delta over the fix batch e528eff (`git show e528eff -- src/`), against design
§ Error handling and § Testing Strategy. Verdict: READY.

## Iteration-01 findings

### B1 — RESOLVED: the unreadable-config damage now has an oracle for git's error
- `src/payload/test/test_setup_hooks.py` `DAMAGE_ROWS` holds `unparseable-line-appended`. It is
  `DamageRow(damage=UnparseableLineDamage(), named=(), unreadable=True)`, and `UnparseableLineDamage.damaged` appends
  `UNCLOSED_REMOTE_HEADER` (`[remote "origin"` with no closing `]`) on a line of its own.
- `DamagingGit.run` keeps as `listed_after` the answer to the first `LIST_LOCAL` call after the damaged write exited 0
  (`damaged_write_ran`). In production that call is the listing in `src/payload/scripts/setup_hooks.py` `_damage`
  (`_answer(git=git, step=STEP_LIST_LOCAL, arguments=LIST_LOCAL)`), and its `_git_error(answer=answer)` fills
  `DAMAGE_UNREADABLE`. So the oracle is git's own answer, not a test constant.
- `assert_gives_gits_error` asserts three things. `listed` exists. It exited non-zero with a non-empty error. The text
  holds `git cannot read {config} after it: <listed.errors>; restored {config} from {copy}` (`names_paths`). That
  template is design § Error handling's `<write> failed: <damage>; restored <config> from <copy>`, with `<damage>` =
  `git cannot read <config> after it: <git's error>`. Braces in git's error are escaped (`braces_doubled`).
- Falsifiable: in `evidence/verify/review-B1-red.txt` the reason is dropped from the message (the logged text reads
  `after it: ; restored`). All 14 selected cases fail, each on the `names_paths` assertion of
  `assert_gives_gits_error`, and each quotes git's `fatal: bad config line <n> in file .git/config`. A `_damage` that
  drops the config path fails the same template, because `{config}` must follow `git cannot read ` directly.
- Covers each `WRITE_CASES` entry: `row` is parametrized across `WRITE_CASES` (`FORM_CASES` x `case.keys`, 2+3+2+3+2+2 =
  14). The 14 red ids cover:
  - the command line, `enable` and `session_start`;
  - committed and no-commit installs;
  - `core.hooksPath`, `push.default` wherever the mode writes it, and `framework.gitHookCommand`.
- Green: `evidence/verify/review-fix-green.txt` shows `328 passed`, exit 0, over `test_setup_hooks.py` and
  `test_framework_installer_commands.py`, with no skip, xfail or error line.

## New findings in the lines e528eff changed

None.

## Checked, no finding

- `DamagingGit.run` only reads the answer it returns. In the planted-lock rows (`answer.returncode != 0`) and in P1
  `listed_after` stays unused, and their assertions are unchanged. The other three `DAMAGE_ROWS` rows keep
  `unreadable=False`.
- The new row runs every assertion the other damage rows run:
  - the bytes are restored, and one copy holds `before`;
  - the write is named, and `RESTORED` appears;
  - `NEVER_NAMED` does not;
  - `assert_kept_copy` for `enable`;
  - mode `0o640` off Windows.

  Its `named=()` is not vacuous, because `assert_gives_gits_error` holds the damage oracle.
- Keyword forms: `os.close(fd=)`, `with_name(name=)` and `glob(pattern=)` appear in:
  - `setup_hooks.py` `_drop_lock` and `_restore`;
  - the test's `FailingFill.fill` and `LockFaultOs.close`;
  - `test_framework_installer_commands.py` `config_copies`.

  `inspect.signature` gives `(fd)`, `(self, name)` and `(self, pattern)` on Python 3.10.20, the CI version in
  `.github/workflows/ci.yml`, and `os.close(fd=...)` ran there and on 3.14.2. No assertion changed.
- No added line adds skip, xfail, skipif, importorskip, deselect or `collect_ignore`.
- Host-load attempts: `review-fix-green-run1-timeout.txt` fails only `test_with_bases_reads_each_base`, which passes
  alone (`review-fix-with-bases-rerun.txt`, 1 passed). `review-fix-green-run2-memoryerror.txt` stops on a pytest
  `MemoryError` while formatting a report and does not name its failed test. Both are superseded by the complete run
  of the same two files, 328 passed.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_the_command_line_replaces_an_earlier_record`; P2 `test_each_form_records_the_first_working_candidate`; AC-5.1 | COVERED |
| AC-1.2 | P2 `test_select_command_takes_the_first_working_candidate`; `test_probe_classifies_each_case_of_the_table`; `test_find_command_searches_absolute_path_entries_only`; `test_both_path_lookups_agree` | COVERED |
| AC-1.3 | `COMMAND_CASES` (last line `LINE_COMMAND`); no-commit command-line rows; `e2e_no_commit_git_hooks.py` setup row | COVERED |
| AC-2.1 | `test_the_hooks_start_with_the_recorded_command` + control; `test_the_first_two_lines_are_the_header`; AC-5.1 row | COVERED |
| AC-2.2 | `test_selecting_and_recording_change_no_tracked_file` | COVERED |
| AC-3.1 | `test_no_working_candidate_fails_before_any_write`; `test_install_fails_where_no_candidate_works`; P2 | COVERED |
| AC-3.2 | `test_session_start_records_the_first_working_candidate`; `test_session_start_reports_a_record_read_that_fails` | COVERED |
| AC-3.3 | `test_session_start_names_each_candidate_where_none_works` | COVERED |
| AC-3.4 | `test_session_start_is_silent_where_the_recorded_command_works`; exact-output rows | COVERED |
| AC-4.1 | `test_each_write_copies_the_config_file_first`; `test_a_config_that_cannot_be_copied_aside_writes_nothing` | COVERED |
| AC-4.2 | `test_a_damaging_write_is_restored_and_fails` (prior-setting rows `remote-section-removed`, `remote-url-changed`; git's-error row `unparseable-line-appended` over all 14 `WRITE_CASES`); `test_a_planted_config_lock_fails_the_write_with_gits_error`; `test_a_failed_restore_names_the_copy`; `test_a_restore_failure_of_each_kind_names_the_copy`; P1 | COVERED |
| AC-5.1 | `e2e_hook_command.py` `test_install_records_the_one_working_command_and_the_hooks_run_under_it`, both legs | COVERED |
| AC-5.2 | `e2e_hook_command.py` `test_a_damaging_write_leaves_the_config_file_as_it_was`, both legs | COVERED |
| UB-1 | `test_the_command_line_sets_the_local_value_and_prints_its_lines`; `test_session_start_is_silent_where_the_value_resolves` | COVERED |
| UB-2 | AC-5.1 row (`stage_failures`, `marker_failures`); `e2e_git_hooks.py` foreign-hook rows | COVERED |
| UB-3 | `test_git_hooks.py` chain rows; `e2e_no_commit_git_hooks.py` rows | COVERED |
| UB-4 | `test_both_templates_are_byte_identical`; parse and standard-library rows; `test_the_row_ships_in_the_shared_tree` | COVERED |
| UB-5 | `test_plan_and_plan_only_write_no_git_config` | COVERED |
| UB-6 | `test_the_setup_childs_probes_fit_within_its_bound`; gate rows asserting `ALLOWED_EXIT` | COVERED |

0 A, 0 B, 0 C, 0 D. 19 criteria: 19 COVERED, 0 GAP. CLEAN

Verdict: READY
