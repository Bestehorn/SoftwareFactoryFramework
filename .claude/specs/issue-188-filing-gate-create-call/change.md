# Change: the filing gate judges each create call and its body, not the command text

Tier: S. Kind: BUGFIX. E2E: `test_the_installed_gate_judges_the_create_call_through_the_launcher` in
`src/hooks/tests/test_gate_filing.py` installs the framework hooks in a scratch project and spawns the registered
launcher (`hooks.LAUNCHER pre-tool-use`) with Bash payloads, as the harness does; the `verify (tests)` job of
`.github/workflows/ci.yml` runs it on the PR and on the merged trunk run.

## User Prompts

> The issue-filing gate judges the raw command text, not the issue-create call and its body: it refuses commands
> that create nothing and passes create calls whose body lacks the provenance lines.

Issue #188, its ask (filed from the quoting review at the operator's request).

> /auto-work

Operator, 2026-12-27: the instruction that started this run.

## Ask

`gate_filing.run` in `src/hooks/gate_filing.py` looks for a create word anywhere in the raw text, reads provenance
from the whole command plus the body file, and fails open on any `$`, backtick or `<<` anywhere. Make it judge the
create call itself: the create verb counts only as an argv word of a wrapper, `gh` or `glab` call; provenance is read
only from that call's body; a relative body file is resolved after a leading `cd`; the indirection test applies only
to that body. The issue's open questions are answered in DL-001 to DL-003.

## Acceptance criteria

Terms. A *simple command* is a run of shell words between `;`, `&`, `&&`, `||`, `|`, `(`, `)` and unquoted newlines,
its redirections and leading `NAME=value` words removed, after a leading `env`, `exec`, `command`, `nohup` or `time`.
Words are compared as the shell passes them (quotes removed, `#` comments dropped, heredoc bodies not read as
commands). A *create call* is a simple command whose program is `gh` or `glab` followed by the words `issue create`,
or a `github_wrapper.py` / `gitlab_wrapper.py` script, run directly or after a Python interpreter and its options,
whose first subcommand words are `create-issue` or `issue create`. Its *body* is the last inline body argument
(`--body`, `-b`, `--description`, `-d`; `flag value` or `flag=value`) together with the text of the last body file
(`--body-file`, `-F`, `--description-file`).

- AC-1: WHEN no simple command of the command is a create call, the gate SHALL allow it without a note, whatever
  create words a quoted argument, a text tool, a search or a commit message holds.
- AC-2: WHEN a create call's body lacks a provenance line, the gate SHALL block the command naming the missing lines,
  whatever its title, its other arguments, a leading or chained command holds; every create call of the command is
  judged and the first refusal decides.
- AC-3: WHEN `cd <dir>` precedes a create call in the same subshell, the gate SHALL read a relative body file in
  `<dir>`, a relative `<dir>` resolved against the directories it reads from today; IF `<dir>` expands, THEN the
  relative body file SHALL count as unreadable.
- AC-4: IF a backtick, `$` or heredoc stands outside the create call's body, THEN the gate SHALL still judge that
  body; the indirect note SHALL be given only when an inline body word expands (`$(`, `$NAME`, `${`, a backtick or a
  `<<` outside single quotes) and the body lacks a line.
- AC-5: The gate's suite SHALL hold every shape the issue lists under Ask as a case.

## Unchanged behaviour

- UB-1: The gate SHALL CONTINUE TO block a create call whose readable body lacks a provenance line: every
  `BLOCK_TEMPLATES` case (`quoted-create-word` included), the spawned-without-from and refusal-text tests.
- UB-2: The gate SHALL CONTINUE TO allow, verified, every `ALLOW_TEMPLATES` case and every creates-nothing case; to
  allow with its note a body file it cannot read and an indirectly assembled inline body; and to accept exactly
  today's provenance values (the #93 and #95 tests).
- UB-3: A create call inside a `bash`, `sh`, `zsh` or `dash` `-c <string>` SHALL CONTINUE TO be judged: the string
  is judged as a command, to a nesting depth of 3 (DL-001).
- UB-4: A command the gate cannot split into words (an unclosed quote, substitution or backtick) SHALL CONTINUE TO
  be judged as today: a create word in the raw text, the body file by `BODYFILE_RE`, provenance from the command
  plus the body file, the indirect test on the whole command.
- UB-5: The installed toolchain copy SHALL CONTINUE TO change only by release and promotion.

## Files

`src/hooks/gate_filing.py` (its lexer, `run`, `_bodyfile_argument`, the docstring's fail-open and residual lists) and
`src/hooks/tests/test_gate_filing.py`; one findings-ledger row through `memory_compile.py ledger add`.

## Tests

All in `src/hooks/tests/test_gate_filing.py`, on the `project` fixture's real files; every existing test unedited
except where stated.

- AC-1: a creates-nothing case each: `issue search "issue create"` and `issue search 'create-issue body'` (wrapper),
  `comment-issue 5 --body "the create-issue call failed"`, GitLab `issue comment 5 --body 'run issue create later'`,
  `git commit -m "Teach create-issue ..."`, `memory_compile.py search create-issue`, `bash -c 'echo gh issue create'`.
- AC-2: a block case each, body file `bad.md`: a backtick in `--title`; `echo x &&` before the call;
  `printf 'x' > bad.md &&` before it (the file on disk is read); the provenance lines in `--title` only; the
  provenance lines in a chained `comment-issue` only.
- AC-3: a subdirectory holding `rel-good.md` and `rel-bad.md`: `cd <sub> && <create> --body-file rel-bad.md` blocks,
  `rel-good.md` is a verified allow, `(cd <sub>) && <create> --body-file rel-good.md` is the not-readable note, and
  `cd "$WT" && ...` with a relative file is the not-readable note.
- AC-4: a single-quoted inline `--body` holding a backtick blocks; a heredoc feeding another command before a create
  call with `bad.md` blocks.
- AC-5: the AC-1 to AC-4 rows.
- UB-1, UB-2: the existing tests; `test_bodyfile_argument_reads_the_words_the_shell_passes` keeps its cases except
  `no-create-word-reads-all-words`, restated: with no create call no body file is read, `(False, "")`.
- UB-3: `bash -c "<create> --body 'plain'"` and `sh -lc` with the same string block; `bash -c` with a good inline
  body is a verified allow.
- UB-4: the existing unclosed-quote cases, and a block case whose provenance-free body file precedes an unclosed quote.
- E2E: the launcher spawn named above: `issue search "issue create"` exits 0, a provenance-free create exits 2 with
  the refusal.

## Tasks

Wave 1 (red: T-1; green: T-2; one commit). Red: the AC-1 to AC-4 rows and the E2E block row fail on an assertion
against today's gate; the UB rows pass before and after.

- [ ] T-1 TEST: the rows of Tests. Files: `src/hooks/tests/test_gate_filing.py`. Validates AC-1 to AC-5, UB-1 to UB-4.
- [ ] T-2 IMPL: the create-call lexer and judgement. Files: `src/hooks/gate_filing.py`. Validates AC-1 to AC-4,
  UB-1 to UB-4.

## Residuals

- A body the gate cannot read still fails open with a note: an expanding inline body, `--body-file -`, a body file
  the same command writes.
- Create calls through other launchers (`python -c`, `python -m`, `uv run`, `xargs`, `timeout`), the wrapper's
  `call` verb, `gh api` and curl stay RULE-only; a PowerShell command is read with POSIX quoting, as today.
- Kiro's `executePwsh` stays unregistered (DL-002); #130's shared table is not taken here (DL-003).
