# Combined review: issue-188 `change.md`, iteration 01

Exit codes in brackets are today's `gate_filing.run` on that command, measured in a scratch project.

### B1: the create-call term drops wrapper calls that today's gate refuses
Severity: B
Location: change.md § Acceptance criteria, Terms (*create call*, *simple command*); § Residuals; § Tests UB-1
Defect: "a Python interpreter and its options" is undefined, and only `env`/`exec`/`command`/`nohup`/`time` may lead. A gate that matches `python`/`python3` alone therefore meets every Tests row and allows, with no note, `venv/Scripts/python.exe scripts/github_wrapper.py create-issue --title t --body-file bad.md` (the form `test_delivery_gates.py` uses) [2], `py -3 …` [2], `python -X utf8 …` (reading `utf8` as the script) [2], `timeout 60 python …` [2], `if python …; then echo ok; fi` [2] and `{ python …; }` [2].
Material-because: security/regression. Create calls that UB-1 refuses become unnoted allows, which is the loosening DL-001 rejects for `-c` strings.
Proposed-edit: replace "or a `github_wrapper.py` / `gitlab_wrapper.py` script, run directly or after a Python interpreter and its options, whose first subcommand words are" with "or a simple command holding a word whose last path component is `github_wrapper.py` or `gitlab_wrapper.py`, wherever it stands (as `gate_merge_steward.script_call` finds it), the words after it beginning". After "`nohup` or `time`" add "or a reserved word (`!`, `{`, `if`, `then`, `elif`, `else`, `do`, `while`, `until`); `gh`/`glab` are compared by last path component, `.exe` removed". Delete "`uv run`, `xargs`, `timeout`" from Residuals. Append to Tests UB-1: "the `bad.md` create run as `cd "<project>" && source venv/Scripts/activate && venv/Scripts/python.exe …`, `py -3`, `python -X utf8`, `timeout 60`, `if …; then …; fi` and `{ …; }` blocks".

### B2: no row can fail for "every create call of the command is judged"
Severity: B
Location: change.md § Tests, AC-2
Defect: every AC-2 row, and the existing `then-and-chained-second-create-provenance-complete`, refuses on the FIRST create call. A gate that keeps today's first-call-only `_create_call_words` passes them all. Today `<create> --body-file good.md && <create> --body-file bad.md` gives [0, no note].
Material-because: AC-2's "every create call of the command is judged" is not tested.
Proposed-edit: append to the AC-2 row "; `<create> --body-file good.md && <create> --body-file bad.md` blocks".

### B3: the AC-3 IF-clause row cannot fail
Severity: B
Location: change.md § Tests, AC-3 (the `cd "$WT"` row)
Defect: the row names no file. With the bullet's `rel-good.md`, which exists only in the subdirectory, today's gate gives [0, not-readable], and so does a gate that ignores the expanding `cd` and falls back to the project top.
Material-because: AC-3's "IF `<dir>` expands, THEN … unreadable" is not tested.
Proposed-edit: replace "`cd "$WT" && ...` with a relative file is the not-readable note" with "`cd "$WT" && <create> --body-file good.md` (`good.md` is at the project top) is the not-readable note" (today [0, verified]: red).

### B4: the Tasks red claim names rows that pass today
Severity: B
Location: change.md § Tasks, Wave 1
Defect: "the AC-1 to AC-4 rows and the E2E block row fail … against today's gate" is false twice. A provenance-free create is refused today [2], so the E2E block row passes. `(cd <sub>) && <create> --body-file rel-good.md` gets the note its row expects [0, not-readable]. The E2E row that is red is `issue search "issue create"` [2].
Material-because: wrong-behaviour. T-1's red capture contradicts the stated red set, which invites rewording a correct row until it goes red.
Proposed-edit: "Red: the AC-1, AC-2 and AC-4 rows, the AC-3 rows except `(cd <sub>)`, and the E2E `issue search` row fail on an assertion against today's gate. The UB rows, the `(cd <sub>)` row and the E2E block row pass before and after."

### C1: the Terms do not qualify separators, comments or heredocs
Severity: C
Location: change.md § Acceptance criteria, Terms
Defect: read literally, `&`, `(` and `)` always separate. The existing `redirect-2-to-1-then-flag`, `good-then-redirect-2-to-1-then-last-flag-bad`, `process-substitution-is-read-as-a-file-name` [0, not-readable] and `name-with-hash` cases need `2>&1`, `<(…)` and a `#` inside a word to separate nothing. A misread heredoc end (`<<-EOF`) would swallow a later create call.
Proposed-edit: restate the parenthesis as "(quotes removed; a `#` that begins a word starts a comment; a redirection's `&` and `$(…)`, `<(…)`, `>(…)` separate nothing; a heredoc body ends at its delimiter line as bash ends it, `<<-` stripping tabs, and an unclosed heredoc makes the command unsplittable, UB-4)".

### C2: `<<` as an inline-body expansion
Severity: C
Location: change.md § AC-4
Defect: in bash a `<<` inside double quotes is literal, and an unquoted one is a redirection that the Terms remove. So `--body "a << b"` without provenance gets the indirect note instead of the refusal. The heredoc case of the indirect test is already caught by `$(`.
Proposed-edit: "(`$(`, `$NAME`, `${` or a backtick, outside single quotes)".

### C3: UB-3 does not say what happens past depth 3
Severity: C
Location: change.md § UB-3
Proposed-edit: append "; a string nested deeper is judged as UB-4 judges an unsplittable command."

### C4: the Residuals misstate today's behaviour
Severity: C
Location: change.md § Residuals, second bullet
Defect: "stay RULE-only" is false for `python -c` and `python -m`. Today the raw-text match refuses them, and also `eval "<create>"`, `powershell -Command "<create>"`, `cmd /c "<create>"` and a PowerShell `python scripts\github_wrapper.py …`, whose backslash POSIX lexing removes.
Proposed-edit: "Create calls through `python -c`, `python -m`, `eval`, `powershell -Command` or `cmd /c`, or a backslash wrapper path in a PowerShell command, are refused today by the raw-text match and become RULE-only; the wrapper's `call` verb, `gh api` and curl stay RULE-only." Record this loosening in the decision log, as DL-001 does for `-c`.

### C5: the residual contradicts the AC-2 `printf` row
Severity: C
Location: change.md § Residuals, first bullet
Proposed-edit: "a body file the same command writes, before it exists; one that exists is read as it stands before the command runs".

### C6: "the last body file" is ambiguous
Severity: C
Location: change.md § Terms (*body*)
Defect: `repeated-flag-last-as-last-word-after-provenance-complete-file` (UB-1) needs "none" there, not `good.md`.
Proposed-edit: "the last body-file flag's value (none when that flag is the call's last word)".

### C7: the ledger row has no subject, and UB-5 has no row
Severity: C
Location: change.md § Files; § Tests
Proposed-edit: name the finding that the ledger row records, or delete the row. Add "UB-5: `test/test_toolchain_integrity.py`, unedited."

### D1: some test ids become misnomers
Severity: D
Location: change.md § Tests, UB-4
Defect: once a `#` word starts a comment, the `APOSTROPHE_COMMENT` cases (`unsplittable-*`, `fallback-last-unquoted-value`, `fallback-flag-inside-a-label-is-no-flag`) split. Their outcomes stay the same; their ids no longer describe them.
Proposed-edit: "UB-4: the unclosed-quote cases without `APOSTROPHE_COMMENT`; the `APOSTROPHE_COMMENT` cases now exercise the comment rule, outcomes unchanged."

The spec is 7,462 B. To fit the B1 and C edits, cut UB-1's parenthesis and the Residuals.

## Coverage

| Id | Can fail | Red today |
|---|---|---|
| AC-1 (7 rows) | yes | yes, `CREATE_RE` matches each |
| AC-2 (5) | first call only (B2) | yes |
| AC-3 (4) | `$WT` row no (B3) | 2 of 4 (B4) |
| AC-4 (2) | yes | yes |
| AC-5 | as AC-1..4 | as AC-1..4 |
| UB-1 | interpreter forms absent (B1) | pass |
| UB-2, UB-3, UB-4 | yes | pass |
| UB-5 | no row (C7) | n/a |
| E2E | yes | allow row only (B4) |

Counts: 0 A, 4 B, 7 C, 1 D.

Verdict: NOT-READY
