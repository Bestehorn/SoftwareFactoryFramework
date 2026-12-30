# Evidence report — issue #188

Make the issue-filing gate judge each issue-create call and that call's own body, not the command text. Tier S
(`change.md`, DL-001).

## What changed

`src/hooks/gate_filing.py` splits the command the way the shell does (`ShellLexer`): it removes quotes, drops comments,
redirections and heredoc bodies, and splits simple commands at the control operators. It then finds each create call
(`_create_calls`) and reads provenance only from that call's last inline body and last body file (`_body_of`). A
relative body file is resolved in the directory a preceding `cd` names. The command a `$(...)`, `<(...)`, `>(...)` or
backtick runs is read by a nested lexer, so its quotes and heredocs end where the shell ends them. That command and the
command strings of `bash`/`sh -c`, `eval`, `powershell -Command` and `cmd /c` are judged as commands, down to three
levels. A prefix command's option skips its value (`env -u X`). A `case` pattern's `)` closes no substitution. A
`$((...))` is skipped as arithmetic, unless a `)` closes its inner `(` first, which is how bash reads a substitution
that opens with a subshell. A substitution inside `${...}` is judged, and so is a create call's own command string. A
`$(...)`, backtick or `${...}` inside `$((...))` is judged too (rework 3). A command the lexer cannot split keeps the
old raw-text judgement (`_raw_text_decision`).

Two CI failures outside the gate were fixed on this branch (DL-008). `test/forge/forge_framework_update.py` now logs
each update step's standard error, and the installer fixtures turn git's automatic maintenance off. The forge step's
own exit 1 left no cause in the log; the findings-ledger row added below keeps it open.

## Captures

| Step | Red | Green |
|---|---|---|
| Wave 1 (T-1, T-2) | `red-wave-1.txt`: 23 failed, all AssertionError against the old gate; 110 passed | `green-wave-1.txt`: 154 passed (`test_gate_filing.py` and `test_dispatcher.py`) |
| Rework 1 (T-3, T-4) | `red-rework-1.txt`: 9 failed, all AssertionError against wave 1's gate; 168 passed | `green-rework-1.txt`: 198 passed (the same two modules) |
| Rework 2 (T-5, T-6) | `red-rework-2.txt`: 9 failed, all AssertionError against rework 1's gate; 188 passed. `red-rework-2b.txt`: the two `$((` subshell rows, 2 failed; 197 passed | `green-rework-2.txt`: 222 passed (the same two modules) |
| Rework 3 (T-7, T-8) | `red-rework-3.txt`: 4 failed, all "not blocked" AssertionError against rework 2's gate; 207 passed | `green-rework-3.txt`: 232 passed (the same two modules) |

`checks.txt` (wave 1), `checks-rework-1.txt`, `checks-rework-2.txt` and `checks-rework-3.txt`: `run_checks.py --group
lint --group types --group security`, 5 of 5 passed each.

## Review and verification

- Combined review iteration 01: NOT-READY with four B findings: the launch forms, the second create call, `cd "$WT"`
  with a good body file, and the red claim. All were applied, along with the C and D findings (DL-004).
- Combined review iteration 02: READY. Its three C findings were applied: the backslash path, the redirection
  wording and the red claim.
- Verify iteration 01 (`verify/verify-01.md`) was REFUTED with R-1 to R-8:
  - R-1, a real misbehaviour: a heredoc commit message in `$(...)` with one apostrophe got the fail-open note.
  - R-2 to R-8: rules no test pinned. Eight of 17 mutants survived.
  - F-1 and F-2, outside the claims: a create call in a substitution, and `env -u X gh ...`, were allowed silently.
  - Rework 1 takes all of them (DL-005).
- Verify iteration 02 (`verify/verify-02.md`) was REFUTED with V2-1 to V2-8:
  - V2-1: a `case` pattern's `)` ended a `$(...)`, so a create call after it went unjudged.
  - V2-2, a regression of rework 1: `<<` inside `$((...))` was read as a heredoc.
  - V2-3: a `$(...)` inside `${...}` was not judged. V2-4: a create call's own `eval` string was not judged.
  - V2-5 to V2-8: rules no test pinned (close detection, backtick unescaping, the nesting bound, a lone redirection).
  - Rework 2 takes all of them (DL-006). It also reads a `$((` that a `)` closes early as a substitution, and pins
    the parameter reader's escape and nesting branches (DL-007).
- Verify iteration 03 (`verify/verify-03.md`) was REFUTED with V3-1 to V3-8:
  - V3-1 to V3-3 (B): rules no test pinned. Rework 3 adds the rows.
  - V3-4 (C): a create call in a substitution inside `$((...))` went unjudged. Rework 3 fixes it test-first.
  - V3-5 and V3-6 (C): bash readings the lexer still misses. They stay residuals in `change.md`.
  - V3-7 (C): mutants told apart only by shapes no agent types.
  - V3-8: the red run 52413415178 on head 640ef0e, fixed by the installer fixtures (DL-008).
  - This was the third reject cycle, the cap. The merge waits on the operator's answer on the issue (DL-009).

## CI

PR 198's first run, 52396268801, passed all 9 jobs on head f8cad36. Its `verify (tests)` job ran 8134 tests plus the
1273-test installed hook suite, and every statement of `test_gate_filing.py` ran. That includes
`test_the_installed_gate_judges_the_create_call_through_the_launcher`, the end-to-end check (`ci-verdict.txt`). The
rework's run, 52403645271 on head 0147e08, passed all 9 jobs: 8178 tests plus the hook suite's 1273, with every
statement of `test_gate_filing.py` run.

Rework 2's run, 52409690960 on head 5348e71, failed in `forge`. Five failures had one cause: the update steps' `file`
exited 1 on both machines. The run after the logging fix, 52413415178 on head 640ef0e, failed one installer test in
`verify (tests)`, because of a maintenance lock in the decoy snapshot. Rework 3's run, 52418111441 on head bb91be1,
passed all 9 jobs: 8212 tests plus the hook suite's 1273, 52 forge and 49 forge-gitlab tests (`ci-verdict.txt`).

## Ledger rows added

- `hooks gate_filing`: the archived 2026-11-11 row (any create phrase in the text blocks) is now `promoted #188`.
- `forge framework_update`: the `file` step exited 1 on both machines with no standard error in the log (CI
  52409690960). Status `open`; standard error has been logged since 640ef0e.

## Residuals

RULE-only, as `change.md` lists them:
- a create call inside `python -c`/`-m` code, an `env -S` string or a heredoc body;
- `gh`/`glab` behind another launcher;
- the wrapper's `call` verb, `gh api` and curl;
- `executePwsh` (DL-002).

## Observed during the work

The installed gate refused this branch's own `git commit -m` because the message names the create verbs. The commit
went through with the message in a file. The iteration-02 reviewer's probe was refused the same way.
