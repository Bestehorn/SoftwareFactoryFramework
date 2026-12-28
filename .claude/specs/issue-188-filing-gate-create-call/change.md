# Change: the filing gate judges each create call and its body, not the command text

Tier: S. Kind: BUGFIX. E2E: `test_the_installed_gate_judges_the_create_call_through_the_launcher` spawns the
launcher over the framework hooks in a scratch project; CI's `verify (tests)` job runs it.

## User Prompts

> The issue-filing gate judges the raw command text, not the issue-create call and its body: it refuses commands
> that create nothing and passes create calls whose body lacks the provenance lines.

Issue #188's ask.

> /auto-work

Operator, 2026-12-27, starting this run.

## Ask

`gate_filing.run` (`src/hooks/gate_filing.py`) matches a create word anywhere in the raw text, reads provenance from
the whole command plus the body file, and fails open on any `$`, backtick or `<<`. Make it judge the create call and
its body only, a relative body file after a leading `cd`. DL-001 to DL-007 record the decisions.

## Acceptance criteria

Terms. A *simple command* is a run of words between `;`, `&`, `&&`, `||`, `|`, `(`, `)` and unquoted newlines; words
are as the shell passes them (quotes removed; a `#` that begins a word starts a comment; a redirection with its `&` is
no argument; it and `$(…)`, `<(…)`, `>(…)` separate nothing; a heredoc body ends at its delimiter line, `<<-`
stripping tabs; a `case` pattern's `)` ends the pattern). The command a `$(…)`, `<(…)`, `>(…)` or backtick runs, also
in a `${…}`, is a command of its own; `$((…))` runs none, unless a `)` closes its inner `(` first. A
*create call* is a simple command whose program, after `NAME=value` words, reserved words and a leading `env`,
`exec`, `command`, `nohup` or `time` with its options and their values, is `gh` or `glab` (last path component,
`.exe` removed) followed by `issue create`; or one holding, wherever it stands, a word whose last path component is
`github_wrapper.py` or `gitlab_wrapper.py` (as `gate_merge_steward.script_call` finds it, an unquoted `\` read as
`/`; with whitespace, only after a Python interpreter), the words after it beginning `create-issue` or `issue
create`. Its *body* is the value of the last inline body flag (`--body`, `-b`, `--description`, `-d`) together with
the text of the file the last body-file flag (`--body-file`, `-F`, `--description-file`) names; `flag value` or
`flag=value`; a flag that is the call's last word names none.

- AC-1: WHEN no simple command of the command is a create call, the gate SHALL allow it without a note, whatever
  create words a quoted argument, a text tool, a search or a commit message holds.
- AC-2: WHEN a create call's body lacks a provenance line, the gate SHALL block the command naming the missing lines,
  whatever its title, its other arguments, a leading or chained command holds; every create call is judged and the
  first refusal decides.
- AC-3: WHEN `cd <dir>` precedes a create call in the same subshell, the gate SHALL read a relative body file in
  `<dir>`, a relative `<dir>` resolved against the directories it reads from today; IF `<dir>` expands, THEN the
  relative body file SHALL count as unreadable.
- AC-4: IF a backtick, `$` or heredoc stands outside the create call's body, THEN the gate SHALL still judge that body;
  the indirect note SHALL be given only when an inline body word expands (`$(`, `$NAME`, `${` or a backtick, outside
  single quotes) and the body lacks a line.
- AC-5: The gate's suite SHALL hold every shape the issue lists under Ask as a case.

## Unchanged behaviour

- UB-1: The gate SHALL CONTINUE TO block a create call whose readable body lacks a provenance line: every
  `BLOCK_TEMPLATES` case and the spawned-without-from and refusal-text tests.
- UB-2: The gate SHALL CONTINUE TO allow, verified, every `ALLOW_TEMPLATES` and creates-nothing case; to allow with
  its note a body file it cannot read and an indirectly assembled inline body; and to accept exactly today's
  provenance values (the #93 and #95 tests).
- UB-3: A create call in a substitution's command or in the string a `bash`/`sh`/`zsh`/`dash -c`, `eval`,
  `powershell`/`pwsh -Command` or `cmd /c` runs SHALL be judged as a command, to a nesting depth of 3; a deeper one
  is judged as UB-4 judges an unsplittable command.
- UB-4: A command the gate cannot split (an unclosed quote, substitution, backtick or heredoc) SHALL CONTINUE TO be
  judged as today: a create word in the raw text, the body file by `BODYFILE_RE`, provenance from the command plus
  that file, the indirect test on the whole command.
- UB-5: The installed toolchain copy SHALL CONTINUE TO change only by release and promotion.

## Files

`src/hooks/gate_filing.py` and `src/hooks/tests/test_gate_filing.py`;
one `docs/findings-ledger.md` row promoting the archived 2026-11-11 `hooks gate_filing` row to #188.

## Tests

In `test_gate_filing.py`; the `project` fixture gains a `cd` directory with `rel-good.md` and `rel-bad.md`, and
`$WT/rel-bad.md`.

- AC-1: creates-nothing rows: the issue's six shapes; create words echoed under `bash -c` or `eval`s, or in a commit
  message from a heredoc, `case`, subshell or `$((` subshell in `$(…)`, after `$((1<<2))`, in a `${…}` default.
- AC-2: block rows: the issue's five shapes; a second create call; one in each substitution, a `case`, a `${…}`
  default, a create call's `eval` string; after `cd`, a heredoc or `$((1<<2))`; quotes, an escaped quote or `$((…))`
  in the title; after each prefix command and option; a spaced wrapper path.
- AC-3: `cd <dir>` then `rel-bad.md` blocks and `rel-good.md` is verified, also after an absolute `cd` and
  `source …`; `(cd <dir>) && …` blocks; after `cd "$WT"` a relative body file is the not-readable note.
- AC-4: a single-quoted backtick body, a heredoc feeding `cat`, `# it's $HOME` block; `${BODY}`, `$BODY`, a backtick
  body are the indirect note.
- AC-5: the AC-1 to AC-4 rows.
- UB-1, UB-2: the existing rows; a row per launch form (`python.exe`, `py -3`, `-X utf8`, `timeout 60`, `{ }`, a
  backslash path) and body spelling (`gh -b`, `glab -d`, `--description=`, `$'…'`, a `#` in a word);
  `no-create-call-reads-nothing` is `(False, "")`.
- UB-3: `-c`, `eval`, `-Command` and `/c` strings block and verify; four nested `eval`s block.
- UB-4: a raw-text row per way a command cannot be split and per outcome; deep nesting gets a decision.
- UB-5: `test/test_toolchain_integrity.py`, unedited.
- E2E: the header's test: a search exits 0, a provenance-free create 2.

## Tasks

Red before green. Wave 1 (T-1, T-2): the issue's shapes, the AC-3 rows but `(cd <dir>)`, the `bash -c` allow,
`no-create-call-reads-nothing`, the E2E test. Rework 1 (T-3, T-4; DL-005): heredoc commit messages, five
substitution rows, `env -u X`, `exec -a x`. Rework 2 (T-5, T-6; DL-006, DL-007): the `case`, `$((…))`, `${…}`
default and `eval`-string rows; the two `${…}` pins came after T-6. Every other row passes before and after.

- [x] T-1 TEST: the wave-1 rows. Files: `test_gate_filing.py`. Validates AC-1 to AC-5, UB-1 to UB-4.
- [x] T-2 IMPL: the create-call lexer and judgement. Files: `gate_filing.py`. Validates AC-1 to AC-4, UB-1 to UB-4.
- [x] T-3 TEST: the rework rows. Files: `test_gate_filing.py`. Validates AC-1 to AC-4, UB-1 to UB-4.
- [x] T-4 IMPL: substitutions as commands; prefix-option values. Files: `gate_filing.py`. Validates AC-1,
  AC-2, UB-3.
- [x] T-5 TEST: the rework-2 rows, the nesting test. Files: `test_gate_filing.py`. Validates AC-1, AC-2, UB-3, UB-4.
- [x] T-6 IMPL: `case`, `$((…))`, `${…}`, a create call's command string. Files: `gate_filing.py`. Validates AC-1,
  AC-2, UB-3.

## Residuals

- Fail-open with a note: an expanding inline body, `--body-file -`, a body file the command writes before it exists.
- RULE-only, today refused by the raw-text match: a create call inside `python -c`/`-m` code, an `env -S` string or
  a heredoc body, `gh`/`glab` behind another launcher; RULE-only as today: the wrapper's `call` verb, `gh api`, curl
  (DL-004). `executePwsh`: DL-002.
