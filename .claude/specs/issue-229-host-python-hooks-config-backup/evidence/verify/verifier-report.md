# Verifier report: issue #229, head 085e99c

Subject: branch `issue-229-host-python-hooks-config-backup`, PR #234. Worktree HEAD and the remote branch are both
`085e99c0b5d315dc8b523217089a6d3412d42bf9`. Captures are in `evidence/verify/`. Every mutant was applied to the
product file, run on the paired rows only, and then restored with `git checkout -- <file>`.

## 1. Whole-suite verdict

CI run 53228252448 (`get-run`, `get-jobs`, `get-logs`) ran on head_sha 085e99c and concluded success. All 10 jobs
are success: verify (tests) 12206 passed; `e2e_hook_command.py ..` passed on both installer-e2e legs (62 passed
each); no SKIPPED or XFAIL line. Capture: `full-suite.txt`. The suite was not run locally.

## 2. Kill the mutant, per wave

| Id | Claim (criteria) | Mutant | Paired rows run | Result | Capture |
|---|---|---|---|---|---|
| 1a | AC-4.1 | `_copy_aside` writes no bytes into the copy | copies_the_config_file_first, damaging_write_is_restored | 48 of 48 failed: FAILED-TO-REFUTE | mutant-1a.txt |
| 1b | AC-4.2, AC-5.2 | `_restored_error` skips `_restore` but still says "restored" | damaging_write_is_restored, P1; e2e module | 43 of 43 failed; e2e AC-5.2 row failed: FAILED-TO-REFUTE | mutant-1b.txt, mutant-1b-e2e.txt |
| 1c | AC-4.2 | `changed_settings` returns None | damaging_write_is_restored, P1 | 43 of 43 failed: FAILED-TO-REFUTE | mutant-1c.txt |
| 2a | AC-1.1, AC-1.2 | `select_command` probes in reverse (python3 first), `HOOK_COMMANDS` unchanged | P2, each_form_records, replaces_an_earlier_record, session_start_records, install_fails | 14 of 17 failed: FAILED-TO-REFUTE | mutant-2a.txt |
| 2b | AC-1.1, AC-2.1, AC-2.2, AC-3.2, AC-5.1 | `write_record` returns before writing | recording rows, gate hand-on row; e2e module | 18 of 18 failed; e2e AC-5.1 row failed (`exec: python: not found`): FAILED-TO-REFUTE | mutant-2b.txt, mutant-2b-e2e.txt |
| 2c | AC-3.4 | `_reselect` re-selects a working record | is_silent rows (setup and gate), repairs_and_names | 20 of 20 failed: FAILED-TO-REFUTE | mutant-2c.txt |
| 2d | AC-1.2 | a Python older than 3.9 counts as working | probe_classifies, P2 | 2 failed (older-than-3.9, P2): FAILED-TO-REFUTE | mutant-2d.txt |
| 2e | AC-3.1 | `enable` writes its mode's settings before selecting | no_working_candidate_fails_before_any_write, each_form_records, install_fails | 8 of 8 failed: FAILED-TO-REFUTE | mutant-2e.txt |
| 2f | AC-1.2 | `find_command` searches relative and empty PATH entries | find_command_searches, both_path_lookups_agree | 2 of 2 failed: FAILED-TO-REFUTE | mutant-2f.txt |
| 2g | AC-1.2 | the Store alias check is dropped | probe_classifies, P2 | 2 failed (store-alias, P2): FAILED-TO-REFUTE | mutant-2g.txt |
| 2h | AC-1.3 | `command_lines` never appends `LINE_COMMAND` | prints_its_lines, push_default_line, selecting_and_recording | 11 of 11 failed: FAILED-TO-REFUTE | mutant-2h.txt |
| 2i | AC-3.3 | `_command_part` is silent and exits 0 when nothing works | names_each_candidate_where_none_works | 4 of 4 failed: FAILED-TO-REFUTE | mutant-2i.txt |
| 3a | AC-2.1, AC-5.1 | both headers run `exec "python"` and ignore `framework.gitHookCommand` (still byte-identical) | hooks_start_with_the_recorded_command, header pins; e2e module | the behavioural row and 3 header pins failed; e2e AC-5.1 row failed: FAILED-TO-REFUTE | mutant-3a.txt, mutant-3a-e2e.txt |
| 3b | AC-3.2 via the gate (C5) | the gate passes on only the child's first line | hands_on_both_lines | 2 of 2 failed: FAILED-TO-REFUTE | mutant-3b.txt |

Every mutant failure is an `AssertionError`. A grep of each capture for other error classes found 0.

The surviving rows are not vacuous. In 2a, the rows that passed test a path where order does not change the
result: the recorded-first session rows, and install_fails, which checks the set of reasons. The ordered message is
checked by test_no_working_candidate_fails_before_any_write. In 3a, byte_identical passes because both files were
mutated the same way.

Restored-tree green: after all restores `git diff --quiet HEAD` held. The 108 rows the mutants turned red passed
(`restored-unit.txt`), the 14 rows of 2h and 2i passed (`restored-unit-2.txt`), and the e2e module passed 2 of 2
(`restored-e2e.txt`).

## 3. Vacuity scan

The added test lines of `git diff origin/main...HEAD` contain no `skip`, `xfail`, `importorskip`, deselect, commented
test or constant assertion; the only marks are `parametrize`. P1 runs 20 examples plus 4 explicit ones. Five tests
were removed: `test_the_gate_looks_up_the_hook_interpreter_name`, the two gate interpreter rows,
`test_the_first_line_starts_the_hook_interpreter` and `test_no_githooks_template_starts_a_shell`. Each one is named in
design § Pins as removed or restated, and each restated row exists. FAILED-TO-REFUTE.

## 4. Red for the right reason

- `red/wave-1.txt`: 33 failed, every one on `AssertionError`, including the `require_keyword` assertion for
  `_write_config`'s `common`.
- `red/wave-2.txt`: 240 + 1 failed, with 241 `E   AssertionError` lines and no other error class. Most are "defines
  no select_command", which is the `load_script` names assertion.
- `red/wave-3.txt`: 6 + 1 failed, all on assertions (old header, the interpreter line, `/usr/bin/env: 'python'`).

No capture shows a collection or import error. FAILED-TO-REFUTE.

## 5. Coverage of the change

The source is CI's `verify (tests)` term-missing report for `setup_hooks.py`, with each missing range checked by
blame. No test names the messages these lines produce (`coverage.txt`).

| Id | Criterion | New lines that no test runs | Result |
|---|---|---|---|
| R1 | AC-4.1 | `_copy_aside` failure branches: a config file that cannot be read or copied gives `MESSAGE_NOT_COPIED` and "nothing is written" (design § Error handling) | REFUTED |
| R2 | AC-4.2 | `_listed` before-write failure (`MESSAGE_LIST_FAILED`); `_answer` runner-raises (`RUNNER_RAISED`); `_written_key` no-key raise; restore failures other than the lock being held or the rename refused: `_take_lock` other OSError, `_drop_lock` close and chmod, `_restore` unreadable copy and BaseException | REFUTED |
| R3 | AC-3.2 (the session start's record read; the code's docstring cites AC-4.2) | `read_record` exit other than 0 or 1 (`MESSAGE_RECORD_READ`, then `SESSION_FAILED`) | REFUTED |

The gate's uncovered line 90 and every other missing range date from before this branch.

Scope: `git diff --name-only origin/main...HEAD` lists the 20 paths of design § Files, this spec directory and
`docs/findings-ledger.md`. No `layout.json` (UB-4) and no path that `config/toolchain.json` installs. The two
templates are byte-identical, mode 100644 as on main. FAILED-TO-REFUTE.

## Claims

AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-2.2, AC-3.1, AC-3.3, AC-3.4, AC-5.1, AC-5.2, UB-1 to UB-6: FAILED-TO-REFUTE.
AC-3.2, AC-4.1, AC-4.2: the main behaviour held against mutants 1a, 1b, 1c, 2b and 3b. They are refuted only on
the coverage clause (R1 to R3).

Tree restored: each mutant was reverted with `git checkout -- <file>`. `git status --porcelain` shows only the
untracked `evidence/regress/` (the caller's) and this `evidence/verify/`. `git diff --quiet HEAD` holds and there is
no stash. The worktree's `tmp/` was already there and is empty. The CI-log scratch directory in the main checkout's
`tmp/` was removed.

REFUTED R1 R2 R3
