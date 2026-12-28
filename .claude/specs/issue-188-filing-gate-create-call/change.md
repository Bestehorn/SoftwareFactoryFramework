# Change: the filing gate judges each create call and its body, not the command text

Tier: S. Kind: BUGFIX. E2E: `test_the_installed_gate_judges_the_create_call_through_the_launcher` spawns the
registered launcher over the framework hooks installed in a scratch project, as the harness does; CI's
`verify (tests)` job runs it on the PR and the trunk.

## User Prompts

> The issue-filing gate judges the raw command text, not the issue-create call and its body: it refuses commands
> that create nothing and passes create calls whose body lacks the provenance lines.

Issue #188, its ask (filed from the quoting review at the operator's request).

> /auto-work

Operator, 2026-12-27: the instruction that started this run.

## Ask

`gate_filing.run` (`src/hooks/gate_filing.py`) matches a create word anywhere in the raw text, reads provenance from
the whole command plus the body file, and fails open on any `$`, backtick or `<<`. Make it judge the create call and
its body only, a relative body file after a leading `cd`. DL-001 to DL-004 answer the issue's questions and the review.

## Acceptance criteria

Terms. A *simple command* is a run of words between `;`, `&`, `&&`, `||`, `|`, `(`, `)` and unquoted newlines; words
are as the shell passes them (quotes removed; a `#` that begins a word starts a comment; a redirection with its `&` is no
argument; it and `$(…)`, `<(…)`, `>(…)` separate nothing; a heredoc body ends at its delimiter line, `<<-`
stripping tabs). A *create call* is a simple command whose program, after `NAME=value` words, reserved words and a
leading `env`, `exec`, `command`, `nohup` or `time`, is `gh` or `glab` (last path component, `.exe` removed) followed
by `issue create`; or one holding, wherever it stands, a word whose last path component is `github_wrapper.py` or
`gitlab_wrapper.py` (as `gate_merge_steward.script_call` finds it, an unquoted `\` read as `/`; with whitespace, only after a Python interpreter),
the words after it beginning `create-issue` or `issue create`. Its *body* is the value of the last inline body flag
(`--body`, `-b`, `--description`, `-d`) together with the text of the file the last body-file flag (`--body-file`,
`-F`, `--description-file`) names; `flag value` or `flag=value`; a flag that is the call's last word names none.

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
- UB-3: A create call in the string a `bash`/`sh`/`zsh`/`dash -c`, `eval`, `powershell`/`pwsh -Command` or `cmd /c`
  runs SHALL CONTINUE TO be judged, the string as a command, to a nesting depth of 3; a deeper string is judged as
  UB-4 judges an unsplittable command.
- UB-4: A command the gate cannot split (an unclosed quote, substitution, backtick or heredoc) SHALL CONTINUE TO be
  judged as today: a create word in the raw text, the body file by `BODYFILE_RE`, provenance from the command plus
  that file, the indirect test on the whole command.
- UB-5: The installed toolchain copy SHALL CONTINUE TO change only by release and promotion.

## Files

`src/hooks/gate_filing.py` (lexer, `run`, `_bodyfile_argument`, docstring) and `src/hooks/tests/test_gate_filing.py`;
one `docs/findings-ledger.md` row, `promoted #188`, pointing at the archived 2026-11-11 `hooks gate_filing` row.

## Tests

All in `src/hooks/tests/test_gate_filing.py` on the `project` fixture's files, which gain a `cd` directory holding
`rel-good.md` and `rel-bad.md`; existing tests unedited except where stated.

- AC-1: creates-nothing rows: wrapper `issue search "issue create"` and `issue search 'create-issue body'`,
  `comment-issue 5 --body "the create-issue call failed"`, GitLab `issue comment 5 --body 'run issue create later'`,
  `git commit -m "Teach create-issue …"`, `memory_compile.py search create-issue`, `bash -c 'echo gh issue create'`.
- AC-2: block rows: a backtick in `--title`; `echo x &&` before; `printf 'x' > bad.md &&` before (the file on disk
  is read); provenance only in `--title`; provenance only in a chained `comment-issue`; `<create> --body-file good.md
  && <create> --body-file bad.md`.
- AC-3: `cd <dir> && <create> --body-file rel-bad.md` blocks and `rel-good.md` is a verified allow, both also after
  an absolute `cd "<dir>" && source venv/Scripts/activate &&`; `(cd <dir>) && <create> --body-file bad.md` blocks;
  `cd "$WT" && <create> --body-file good.md` (`good.md` at the project top) is the not-readable note.
- AC-4: a single-quoted inline `--body` holding a backtick blocks; a heredoc feeding `cat` before a create call with
  `bad.md` blocks.
- AC-5: the AC-1 to AC-4 rows.
- UB-1: the existing rows; block rows for `venv/Scripts/python.exe`, `py -3`, `python -X utf8`, `timeout 60`, `if`,
  `{ }`, `./scripts/…`, `env`, a backslash path, GitLab `--description`. The `APOSTROPHE_COMMENT` rows, renamed, now
  exercise the comment rule.
- UB-2: the existing rows; verified-allow rows for `gh -b`, `glab -d`, GitLab `--description=`;
  `test_bodyfile_argument_reads_the_words_the_shell_passes` keeps its cases but `no-create-word-reads-all-words`,
  restated: no create call reads no body file, `(False, "")`.
- UB-3: `bash -c` and `sh -lc` with a plain body, `eval`, `powershell -Command`, `cmd /c` and four nested `eval`s with
  `bad.md` block; `bash -c` and three nested `eval`s with `good.md` are verified allows.
- UB-4: the existing unclosed-quote rows; a `bad.md` create followed by an unclosed quote blocks.
- UB-5: `test/test_toolchain_integrity.py`, unedited.
- E2E: the launcher spawn: `issue search "issue create"` exits 0, a provenance-free create exits 2 with the refusal.

## Tasks

Wave 1 (red: T-1; green: T-2; one commit). Red: the AC-1, AC-2 and AC-4 rows, the AC-3 rows but `(cd <dir>)`, the
`bash -c` allow row, the restated `no-create-call-reads-nothing` case and the E2E test fail on an assertion against
today's gate; every other row passes before and after.

- [x] T-1 TEST: the rows of Tests. Files: `src/hooks/tests/test_gate_filing.py`. Validates AC-1 to AC-5, UB-1 to UB-4.
- [x] T-2 IMPL: the create-call lexer and judgement. Files: `src/hooks/gate_filing.py`. Validates AC-1 to AC-4,
  UB-1 to UB-4.

## Residuals

- Fail-open with a note: an expanding inline body, `--body-file -`, a body file the command writes before it exists.
- RULE-only, today refused by the raw-text match: a create call inside `python -c`/`-m` code, `gh`/`glab` behind
  another launcher; RULE-only as today: the wrapper's `call` verb, `gh api`, curl (DL-004). `executePwsh`: DL-002.
