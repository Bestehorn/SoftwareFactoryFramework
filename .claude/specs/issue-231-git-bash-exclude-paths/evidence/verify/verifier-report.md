# Verifier report: issue #231, PR 232, head 959d3b65adb2a62c7c346a2740a8e4647f2bd6a4

Tier S, one wave. Diff `origin/main...HEAD`, merge base f8cf4bf (the PR base).

## 1. Whole-suite verdict: CI run 53159427978 (ci, pull_request)

`get-run`: head_sha 959d3b65..., the worktree HEAD. `wait-run`: `"status": "completed", "conclusion": "success"`, exit 0.

| Job | Status | Conclusion |
|---|---|---|
| forge-gitlab 164616386206 | completed | success |
| forge 164616386289 | completed | success |
| verify (security) 164616386299 | completed | success |
| installer-e2e (windows-latest) 164616386312 | completed | success |
| e2e 164616386319 | completed | success |
| verify (types) 164616386411 | completed | success |
| verify (lint) 164616386427 | completed | success |
| installer-e2e (ubuntu-latest) 164616386428 | completed | success |
| verify (tests) 164616386512 | completed | success |
| report 164620389932 | completed | success |

`get-logs`: verify (tests) `12092 passed`. Both installer-e2e jobs `60 passed`, with `e2e_install_mode.py .......` and
`e2e_kiro_no_commit.py ......`. The suite was not run locally.

## 2. Mutants

Each mutant was applied to `src/payload/scripts/install_mode.py`, run with `python scripts/run_tests.py
src/payload/test/test_install_mode.py -k "<expr>"`, then restored with `git checkout`. Baseline (-k `entries_file or
drive_path or refused_entry_writes_no_entry or both_channels_or_neither or unanchored_rule_8`): 42 passed.

| Id | Mutation | Result | Killed by |
|---|---|---|---|
| M1 | BOM strip removed | 2 failed, 4 passed | `test_an_entries_file_appends_its_whole_lines[a-byte-order-mark-relative, -absolute]` (printed `excluded \ufeff/venv`) |
| M2 | drive-path branch disabled | 6 failed, 18 passed | `test_a_refused_entry_writes_no_entry[drive-path-alone, -after-valid-entries]`, `test_a_drive_path_is_refused_naming_the_entries_file[arguments-*, entries-file-*]` |
| M3 | exclusive required group replaced by `add_argument_group()` (both channels, and neither, legal) | 3 failed | `test_both_channels_or_neither_is_a_usage_error_naming_both[an-entry-then-the-file, the-file-then-an-entry, neither]` (exit 0, not 2) |
| M4a | `{path!r}` in the FILE error | 2 failed | `test_a_missing_or_empty_entries_file_exits_1_naming_it[missing, empty]` |
| M4b | `{str(path)!r}` in the FILE error | 2 failed | the same rows (backslashes doubled on win32) |
| M5 | empty-FILE refusal disabled | 1 failed, 1 passed | `test_a_missing_or_empty_entries_file_exits_1_naming_it[empty]` (exit 0, not 1) |
| M6 | split on LF only, CR kept | 3 failed, 4 passed | `test_an_entries_file_appends_its_whole_lines[crlf-lines-relative, -absolute]`, `test_an_entries_file_excludes_what_its_entries_as_arguments_exclude` (refused `'/new\r'`) |
| M7 (extra) | decoding with `replace` instead of `surrogateescape` | 4 failed | `test_an_entries_file_line_that_is_not_utf_8_writes_no_entry[all 4]` |
| M8 (extra) | `DRIVE_PATH_RE` becomes `[A-Z]:/` and the message shrinks to `'<entry>': use --entries-file` | 42 passed: survives | none; see O1, O2 |

On Linux, M4b still names FILE (`'/tmp/...'` contains the path), so it is equivalent to the original there and not a
gap.

## 3. Vacuity scan

I grepped the changed lines of the six test modules for `skip`, `xfail`, `pytest.mark`, `deselect`, `assert True`,
commented-out asserts and `importorskip`. The only hits are `pytest.mark.parametrize` and the comment "never skipped".

- **e2e AC-3 row.** It picks its oracle by `sys.platform`, and both branches assert. On windows-latest the refusal
  branch ran green.
- **Usage row.** `any()` over the filtered error lines fails when no error line is captured.
- **Oracles.** Every oracle is the test module's own: `expected_exclude`, `appended_bytes`, `CONVERTED_ENTRY_RE` and
  literals. `is_drive_path` only filters hypothesis draws.
- **Text pins.** They are the full reviewed texts, and they failed against the base text.

No vacuous test found.

## 4. Red for the right reason (`evidence/red/wave-1.txt`)

- **Command 1:** 836 collected, 27 failed, all `AssertionError`s. The causes were exit 2 `unrecognized arguments:
  --entries-file`, exit 0 on a drive path, and pins that differ at the new sentence.
- **Command 2:** 60 collected, 4 failed, all `AssertionError`s. On Windows, positional `/venv` was written as
  `C:/Program Files/Git/venv`.

There was no ImportError, collection error or fixture error. The positional UB-2 row passed red, as its docstring
says it should.

## 5. Coverage of the change

CI coverage of `install_mode.py` misses lines 199, 715-722, 846, 1082-1089, 1135-2323 (scattered), 2792-2795 and
2980-2981. The diff's new lines are 30-36, 127-132, 183, 275-287, 496-498, 507, 551-554, 920-924, 970-990,
2726-2730 and 2852-2873. The two sets do not overlap, and every branch of `read_entries_file` and `_command_exclude` is
hit.

## 6. Claims

| Claim | Command / evidence | Result |
|---|---|---|
| AC-1 | e2e step 3 `exclude --entries-file` through Git for Windows bash; installer-e2e (windows-latest) green; red exit 2 | FAILED-TO-REFUTE |
| AC-1.1 | M1, M6, M7 killed; property row compares FILE to positional | FAILED-TO-REFUTE |
| AC-1.2 | M3, M4a, M4b, M5 killed; missing-FILE row | FAILED-TO-REFUTE |
| AC-1.3 | `prompts/setup-claude.txt` Rule 8 sentence (lines 321-329) names the list, the "Parts 3, 12.4, 13.1" row, Part 11 item 16, `<staging>`, `--entries-file <file>`, "never as arguments", msys2, wrapper-text § 4 (which states the rewrite), the refusal and the stop; item 16 names `install_mode.py exclude --entries-file <file>`; `RULE_8_TEXT`, `ITEM_16_PHRASES` red then green | FAILED-TO-REFUTE |
| AC-2 | e2e status row green on both OS; red on Windows listed 5 untracked paths | FAILED-TO-REFUTE |
| AC-3 | M2 killed; e2e Windows row (exit 1, drive path, `--entries-file`, bytes unchanged) | FAILED-TO-REFUTE |
| AC-4 | `prompts/setup-kiro.txt` "On Windows ... never from Git Bash." paragraph replaced (lines 379-385) with the list, the "PART 3" row, PART 13 item 14, Git Bash terminal, § 4; Step A names a file under `tmp/` (excluded as `/tmp`); `python scripts/install_mode.py exclude --entries-file <file>` sits unbroken on line 464; Kiro pins and e2e `REMEDY_COMMAND` red then green | FAILED-TO-REFUTE |
| UB-1 | property asserts positional equals `expected_exclude`; e2e ubuntu branch appends `/venv` | FAILED-TO-REFUTE |
| UB-2 | `test_the_unanchored_rule_8_lines_are_appended_on_each_channel[arguments, entries-file]` | FAILED-TO-REFUTE |
| No toolchain file | the diff names only the spec dir, `docs/`, `prompts/`, `src/payload/` and `test/`; `config/toolchain.json` lists none of them | FAILED-TO-REFUTE |

## Observations (non-refuting)

- **O1.** No test checks AC-3's clause that "a drive path is what Git Bash makes of an argument that starts with /".
  M8 cut the message to the entry plus `--entries-file`, and all 42 rows passed. The e2e oracle
  `refused_drive_path_failures` checks only the exit code, `CONVERTED_ENTRY_RE`, `--entries-file`, the empty stdout and
  the bytes. The code does state the clause (`_entry_problem`), and the change.md § Tests plan for AC-3 only promises
  the entry and `--entries-file`.
- **O2.** AC-3's "an ASCII letter" is only exercised with `C`: `[A-Z]:/` passed every row. DL-004's observed Git Bash
  conversion is upper-case.

Neither observation meets a refutation trigger. The whole-behaviour mutants die, and every changed line runs.

## Tree

- **Mutations:** every one was restored with `git checkout -- src/payload/scripts/install_mode.py`. After each,
  `git status --porcelain` was empty.
- **Final state:** the only porcelain entry is this report, untracked.
- **Scratch file:** the CI log scratch file in the main checkout's `tmp/` was deleted.

VERIFIED
