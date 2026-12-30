# Combined review: issue-188 `change.md`, iteration 02 (delta 281c890..c742cd1)

"Today" is the committed `src/hooks/gate_filing.py` in the worktree (unmodified); probes ran against it.

## Iteration-01 findings

- B1 RESOLVED: the Terms find the wrapper wherever it stands, by last path component as `script_call` does. They admit reserved words and compare `gh`/`glab` by last path component with `.exe` removed. `timeout`/`uv run`/`xargs` are gone from the Residuals. Tests UB-1 names all six launch forms, and `BLOCK_TEMPLATES` holds them (`venv-interpreter-exe` … `inside-a-brace-group`).
- B2 RESOLVED: Tests AC-2 names `<create> --body-file good.md && <create> --body-file bad.md`. Row `second-create-call-provenance-free` is a verified allow today (first call only), so it can fail.
- B3 RESOLVED: the `cd "$WT"` row names `good.md` at the project top. It is a verified allow today, so the not-readable assertion can fail (`relative-body-file-after-a-cd-whose-directory-expands`).
- B4 RESOLVED: the E2E block half and the `(cd <dir>)` row are now on the pass side, and the `issue search` half and the `bash -c` allow row on the red side. All four hold against today's gate. One more row of the same kind remains (C10).
- C1 RESOLVED: the Terms now cover the comment rule, the redirection `&`, substitutions and the heredoc end, and UB-4 covers an unclosed heredoc. The added "and are no argument" is C9.
- C2 RESOLVED: `<<` is gone from the AC-4 expansion list.
- C3 RESOLVED: UB-3 sends a deeper string to the UB-4 judgement (row `nested-past-the-depth-limit`).
- C4 RESOLVED: the Residuals name what becomes RULE-only (`python -c`/`-m` code, `gh`/`glab` behind a launcher), and DL-004 records it. `eval`, `powershell -Command` and `cmd /c` stay judged under UB-3 with rows, so today's refusal holds instead of loosening.
- C5 RESOLVED: "a body file the command writes before it exists".
- C6 RESOLVED: "a flag that is the call's last word names none".
- C7 RESOLVED: the ledger row names #188 and the archived 2026-11-11 `hooks gate_filing` row, which exists in `docs/archive/findings-ledger-2026-11.md`. Tests UB-5 names `test/test_toolchain_integrity.py`.
- D1 RESOLVED: the `APOSTROPHE_COMMENT` rows are renamed `comment-with-apostrophe-*` and test the comment rule.

## New A or B findings

None. The revised Terms, AC-4, UB-3, UB-4, Files, Tests and Tasks were checked against today's gate, `gate_merge_steward.script_call`/`_basename` and the T-1 rows in the working tree. That found the three mismatches below. In each, a protected row already fixes the behaviour, so none can ship wrong behaviour or a regression.

## C on the revised text (no gate; all three edits together leave the spec at 7,998 B)

### C8: the Terms make an unquoted backslash wrapper path no create call
Severity: C
Location: change.md § Acceptance criteria, Terms (*create call*); § Tests UB-1 ("a backslash path")
Defect: words are "as the shell passes them", and bash and `shlex.split` both turn `python scripts\github_wrapper.py` into `python`, `scriptsgithub_wrapper.py` (measured). By the Terms that command is no create call, so AC-1 allows it. The UB-1 row `windows-separator-in-the-script-path` requires the block that today's gate gives.
Proposed-edit: replace "finds it; with whitespace" with "finds it, an unquoted `\` read as `/`; with whitespace".

### C9: "and are no argument" drops the process-substitution value
Severity: C
Location: change.md § Acceptance criteria, Terms (words)
Defect: if `<(…)` is no argument, `--body-file <(python render.py)` names no file. Its body then lacks the lines, so AC-2 blocks. The existing UB-2 row `process-substitution-is-read-as-a-file-name` requires the not-readable note (today `_bodyfile_argument` returns `(True, '<(python')`).
Proposed-edit: replace "a redirection with its `&`, and `$(…)`, `<(…)`, `>(…)`, separate nothing and are no argument" with "a redirection with its `&` is no argument; it and `$(…)`, `<(…)`, `>(…)` separate nothing".

### C10: one UB-2 row the Tasks call passing is red today
Severity: C
Location: change.md § Tasks, Wave 1
Defect: the restated `no-create-call-reads-nothing` case expects `(False, "")`, but today `_bodyfile_argument("x -F a.md")` returns `(True, 'a.md')` (measured). The line still counts it among "the other UB rows" that pass before and after.
Proposed-edit: replace "the `bash -c` allow row and the E2E test (its `issue search` half) fail on an assertion against today's gate; the other UB rows, the `(cd <dir>)` row and the E2E block half pass before and after." with "the `bash -c` allow row, the restated `no-create-call-reads-nothing` case and the E2E test fail on an assertion against today's gate; every other row passes before and after."

## Coverage (delta)

| Id | Can fail | Red today |
|---|---|---|
| AC-1 (7 rows) | yes | yes |
| AC-2 (6) | yes, second call included | yes |
| AC-3 (6) | yes | all but `(cd <dir>)` |
| AC-4 (2) | yes | yes |
| AC-5 | as AC-1..4 | as AC-1..4 |
| UB-1..UB-4 new rows | yes | pass, except the `bash -c` allow and `no-create-call-reads-nothing` (C10) |
| UB-5 | yes | pass |
| E2E | yes | `issue search` half |

Counts: 0 A, 0 B, 3 C, 0 D.

Verdict: READY
