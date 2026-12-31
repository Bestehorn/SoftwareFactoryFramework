# Best-practice review — design iteration 01 (issue #106)

Sources consulted 2026-12-30: code.claude.com/docs/en/hooks (exit 2, stderr as the block reason, StopFailure output
ignored, error types, SessionStart sources, Monitor under a `Bash` matcher), code.claude.com/docs/en/tools-reference
(PowerShell tool), git-scm.com/docs/git-push, tiswww.case.edu/php/chet/bash/NEWS (bash-5.3), POSIX.1-2024 XCU §2.6
Word Expansions, and the local Git Bash (`GNU bash, version 5.2.37(1)-release (x86_64-pc-msys)`). gnu.org answered
HTTP 429 to every fetch, so the Bash manual is cited by section name only. No documentation MCP server covers these
technologies.

### A1 — The scanner judges words before bash expands them, so a refused push option or a command still runs
Severity: A
Location: requirements.md § Glossary "Drain command", AC-3.3; design.md § D5 (`FORBIDDEN_ANYWHERE`,
`FORBIDDEN_UNQUOTED`, `simple_commands`), § D6 `stop_message`, § Security Considerations "Input handling", § Correctness
Properties P-AC3 `POISON`
Defect: Bash performs brace expansion, parameter expansion with field splitting, and (from bash 5.3) a third
command-substitution form after the text is split into words. None of these needs a backslash, a backtick or `$(`, so
`is_drain_invocation` judges words that differ from the ones git receives:
- `git push {--delete,origin} <B>`: the scanner sees two non-option words, the second `<B>`, and allows it. The local
  bash expands it to `[git][push][--delete][origin][B]`. git-push documents `--delete` as "All listed refs are deleted
  from the remote repository", which deletes the run's remote branch and closes its PR.
- `git push {-f,origin} <B>` expands to `[git][push][-f][origin][B]`. git-push says of `--force`: "It can cause the
  remote repository to lose commits".
- `git push ${U:--f}${IFS}origin <B>` expands to `[git][push][-f][origin][B]`. Unquoted parameter expansion is
  field-split, as POSIX §2.6 step 2 requires.
- bash-5.3 NEWS item s: "New form of command substitution: ${ command; } or ${|command;}". So
  `git commit -m "${ rm -rf src; }"` passes as a quoted commit message, and bash 5.3 runs `rm`. D5's statement that `$(`
  and the backtick are the command substitutions that run inside double quotes is wrong for the current bash.
Material-because: AC-3.3 (a push option other than `-u`/`--set-upstream` SHALL be refused) and AC-3.1 (every call
that is not a drain command SHALL be refused). Wrong behaviour and data loss on the remote.
Proposed-edit:
- design § D5: `FORBIDDEN_ANYWHERE = ("\\", "`", "$")` and `FORBIDDEN_UNQUOTED = frozenset("<>()#{}*?[")`.
- In `simple_commands`, replace "and `$(` and the backtick because command substitution runs inside double quotes too
  (same section)" with "a backtick and `$` because every expansion that runs inside double quotes starts with one of
  them (parameter and arithmetic expansion, `$(…)`, bash 5.3's `${ command; }`); and unquoted braces and glob
  characters because brace and pathname expansion make new words after the scan (bash manual "Shell Expansions")".
- requirements § Glossary: "holds no backslash, backtick or `$`; whose text, read with shell quoting, holds no unquoted
  `<`, `>`, `(`, `)`, `#`, `{`, `}`, `*`, `?` or `[`".
- AC-3.3: "a backslash, a backtick, a `$`, an unquoted `<`, `>`, `(`, `)`, `#`, `{`, `}`, `*`, `?` or `[`".
- D6: "A backslash, a backtick or `$` anywhere, or an unquoted `<`, `>`, `(`, `)`, `#`, `{`, `}`, `*`, `?` or `[`,
  refuses the whole call".
- Security "Input handling": "(`$`, backtick)" in place of "(`$(`, backtick)".
- P-AC3 `POISON`: add `" ${ id; }"` and `" {-f,x}"`.

### A2 — P-AC3's allowed-command strategy generates commands the design refuses
Severity: A
Location: design.md § Correctness Properties P-AC3 (`MESSAGE`)
Defect: The `MESSAGE` alphabet holds both `$` and `(`, so `DRAIN` generates commands such as `git commit -m "$("`.
`FORBIDDEN_ANYWHERE` makes `simple_commands` raise on any `$(`, wherever it occurs, so `is_drain_command` answers
false. `test_drain_commands_are_allowed` then fails on a value Hypothesis can draw from its stated strategy.
Material-because: AC-3.2. The property that tests it cannot pass as written, so the change cannot be implemented as
specified.
Proposed-edit: `MESSAGE = st.text(alphabet=string.ascii_letters + " ;&|<>()#'", min_size=1, max_size=20)` (drop `$`;
this is also required by A1's `$` rule).

### C1 — The PowerShell tool also reaches no PreToolUse gate; the residual names only read-only tools
Severity: C
Location: requirements.md § Residuals (second bullet); design.md § Design choices C3, § Residuals (second bullet),
§ Security Considerations "Trust boundary"
Defect: tools-reference documents the following for Windows with Git Bash: "the tool is on by default for claude.ai and
Console accounts", "Claude treats PowerShell as the primary shell", and "Match `Bash|PowerShell` in hooks that inspect
shell commands". `PowerShell` is in no gate's `TOOLS`, so the derived matcher does not route it. On the Windows host of
M1, a stopped leg could go on working through PowerShell. The claim that the allow-list "refuses everything that
continues the work" is therefore wider than the design delivers. A `Bash` matcher does reach Monitor commands from
v2.1.314 on (hooks, "Match Monitor commands"). The fix is a registration change, which UB-6 freezes, so it is out of
scope here.
Proposed-edit: in both Residuals, "Read-only and agent tools (Read, Grep, Glob, Task, WebFetch) and the PowerShell
tool, on by default on Windows for claude.ai and Console accounts, reach no PreToolUse gate under the derived matcher".
In Security, "it refuses every shell and write call the matcher routes to it" in place of "refuses everything that
continues the work".

NOT-CLEAN (2 A, 0 B)

Verdict: NOT-READY (A+B = 2)
