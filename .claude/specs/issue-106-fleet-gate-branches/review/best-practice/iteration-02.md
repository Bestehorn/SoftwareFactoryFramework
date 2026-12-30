# Best-practice review — design iteration 02, delta (issue #106)

Sources consulted 2026-12-30: tiswww.case.edu/php/chet/bash/NEWS (bash-5.3 item s), kiro.dev/docs/tools,
kiro.dev/docs/ide/chat/terminal, and the local shell, `GNU bash, version 5.2.37(1)-release (x86_64-pc-msys)`, with its
`help set`, plus `git version 2.53.0.windows.2`. gnu.org answered HTTP 429 again. No documentation MCP server covers
these technologies. Scope: the diff 97286bf..d0cadbf and the fix sites of A1, A2 and C1.

## Iteration-01 findings

A1 (bash expansions before the scanner): RESOLVED. A throwaway model of D5 as written (`FORBIDDEN_ANYWHERE`,
`FORBIDDEN_UNQUOTED`, the three-state `simple_commands`, `is_drain_invocation`), since deleted, refuses every exploit
string: `{--delete,origin}` and `{-f,origin}` (unquoted `{`); `${U:--f}${IFS}`, `"${ rm -rf src; }"`, `$'\x2df'`,
`$"-f"` and `$((1))` (`$` anywhere); `<(id)` (unquoted `<`); `--fo"rce"` and `"-"-force` (they join to `--force`, which
is no push option); `"-c"` after `git` (the subcommand word is `-c`); `"+<B>"`, `<B>:main` and `<B> main` (the
refspec rule); `IFS=- git …` and `! git …` (the first word is not `git`). Four strings pass, and bash gives each one
harmless word, matching the scanner:
- `~` becomes one path word. The local bash gives `[git][push][/d/Users/bestem][origin]`. Tilde output is not field-split,
  and it never starts with `-`, so the only words it can reach are the remote and the `-C` directory, which the design
  already leaves open (§ Residuals, the `<remote>` row).
- `"{--delete,origin}"` stays one word, because brace expansion needs unquoted braces. The local bash gives
  `[git][push][{--delete,origin}][x]`.
- `!` has no effect in the tool's shell. `help set` says "-H Enable ! style history substitution. This flag is on by
  default when the shell is interactive", and the tool shell shows `$-` = `hBc` and `histexpand off`. Measured:
  `"!!"` and `x!-1` pass through unchanged.
- `git -C -c -C core.hooksPath=x commit` reads `-c` as a directory, as the scanner does. git answers
  `fatal: cannot change to '-c': No such file or directory`, so no config is injected.
IFS tricks without `$` cannot split words, because only the results of expansions are field-split, and every expansion
left starts with `$`. Process substitution and arithmetic `$((…))` are refused through `<`, `(` and `$`.

A2 (P-AC3 `MESSAGE` held `$`): RESOLVED. `MESSAGE` and `WORD` hold none of `FORBIDDEN_ANYWHERE`, nor a `"`. Inside the
double quotes, the characters of `FORBIDDEN_UNQUOTED` are inert. A `WORD` that starts with `-` after `-C` is consumed as
the directory. So every `DRAIN` value is allowed. Every `POISON` entry, including the new `" ${ id; }"`, `" $x"`,
`" {-f,x}"`, `" {a,b}"` and `" *"`, appended after a final invocation, raises in `simple_commands` or fails the grammar.

C1 (PowerShell residual): LANDED in requirements § Residuals (second bullet), in design § Security Considerations
"Trust boundary" ("refuses every shell and write call the matcher routes to it"), and in design § Residuals, which
points to the requirements.

## New in this revision

### C2 — The drain-command grammar is bash's; Kiro's shell tools on Windows may run cmd.exe or PowerShell
Severity: C
Location: design.md § D5 "Registration" (the Kiro sentence), § Residuals
Defect: D5 runs the gate under Kiro "on Kiro's tool names in `TOOLS`", but its scanner reads quotes as bash does, and the
Kiro shells on Windows read them differently:
- kiro.dev/docs/tools names `shell` and `execute_cmd` as the CLI 2.x names of the shell tool and `execute_pwsh` as the
  Windows one.
- kiro.dev/docs/ide/chat/terminal: "On Windows, agent commands run in the shell configured as your default terminal
  profile. Supported profiles include PowerShell, Command Prompt, Git Bash, and WSL."
- cmd.exe takes `'` literally. Measured: `cmd //c "echo git commit -m 'x & echo SECOND-COMMAND-RAN & echo '"` ran
  `SECOND-COMMAND-RAN` as a command of its own, while the scanner model allows the same text as one `git commit`.
No Kiro session is a leg before KR3 #133 (fleet-implementation-plan M4; Kiro IDE is a front end, not a worker), so
nothing in this change breaks.
Proposed-edit: design § Residuals, add "- The drain-command grammar is bash's, the shell of Claude Code's `Bash` tool;
cmd.exe and PowerShell quote otherwise, and Kiro CLI's Windows shell tool `execute_pwsh` is outside `TOOLS`, so Kiro
legs (KR3 #133) need their own shell's grammar: a comment on KR3 #133."

### D1 — The rationale for refusing `$` and backtick leaves out `!`
Severity: D
Location: design.md § D5 `simple_commands`
Defect: The claim "every expansion that runs inside double quotes starts with one of them" leaves out history
expansion. `!` is special inside double quotes when history expansion is on, and the scanner is right only because the
tool's shell is non-interactive (`help set`, `-H`).
Proposed-edit: after "(the same manual, "Shell Expansions")", add "; `!` history expansion, the one other, is off in a
non-interactive shell (`help set`, `-H`)".

CLEAN

Verdict: READY (A+B = 0)
