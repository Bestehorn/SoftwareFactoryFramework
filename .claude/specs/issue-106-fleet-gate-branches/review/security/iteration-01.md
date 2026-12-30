# Security review — issue #106 — design iteration 01

### B1 — Brace and parameter expansion turn one scanned word into several git arguments, so the drain allow-list admits a force push, a remote deletion, an extra refspec and `git -c`
Severity: B
Location: requirements.md § Glossary "Drain command", AC-3.3; design.md § D5 (`FORBIDDEN_UNQUOTED`, `simple_commands`,
`is_drain_invocation`), § D6 `stop_message`, § Security Considerations "Input handling", § Testing Strategy
(`test_a_command_that_is_not_a_drain_command_is_refused`, P-AC3 `POISON`)
Defect: The scanner splits words before Bash runs brace expansion and the field splitting of an unquoted `$` expansion,
and it does not examine the `-C <dir>` word or the `<remote>` word, so one word that passes the scanner reaches git as
several arguments.
Evidence: In Git Bash, `printf '[%s]\n' git push {origin,--force} issue-106` prints `[origin]` and `[--force]` as two
words. `{origin,:main}` prints `[:main]`, a deletion refspec. `git -C {.,-c,'core.fsmonitor=sh -c x'} add -A` prints
`[-C] [.] [-c] [core.fsmonitor=sh -c x] [add] [-A]`. `git push origin${IFS}--force issue-106` prints `[--force]`. Each of
these commands is a drain command as the Glossary defines it, because `<remote>` and `<dir>` are single unquoted words
with no forbidden character in them. The later gates do not catch them either (the design relies on them, UB-7):
`gate_tdd.classify("git -C {.,-c,core.hooksPath=x} commit -m x")` and its `${IFS}` variant return `bypass=''`, while the
literal `git -c core.hooksPath=x commit -m x` returns `bypass='-c core.hooksPath=…'`. `gate_merge_steward`, the only gate
that names `--force`, `--delete` or `+main`, judges only under `delivery.merge = steward`, and this project uses direct
merge mode.
Scenario: A stopped leg runs `git push {origin,+HEAD:main} <B>`, which force-pushes the trunk. `git push {origin,:main} <B>`
deletes the trunk on the remote. `git -C {.,-c,core.hooksPath=x} commit -m wip` runs the hooks found in `x`. Step 7 allows
all three. This contradicts three clauses of AC-3.3 (an option on `git` other than `-C`, a push option other than `-u`,
a refspec other than `<B>`/`HEAD:<B>`). It also contradicts the sentence "`+<B>`, `<B>:main` and a second refspec are
refused" and D5's claim that the push is "bound to the run's recorded `BRANCH`".
Material-because: security — the only binding the design puts on the one act that leaves the machine (the push), and
AC-3.3's git-option clause, can both be bypassed by a command that the scanner, as specified, accepts.
Proposed-edit: Add `$`, `{` and `}` to the set of characters forbidden when unquoted, and restate it in each place:
requirements Glossary "holds no unquoted `<`, `>`, `(`, `)`, `#`, `$`, `{` or `}`"; AC-3.3 "an unquoted `<`, `>`, `(`,
`)`, `#`, `$`, `{` or `}`"; D5 `FORBIDDEN_UNQUOTED = frozenset("<>()#${}")`; the D6 refusal "or an unquoted `<`, `>`,
`(`, `)`, `#`, `$`, `{` or `}`"; Security Considerations "Input handling" "…and the unquoted ones that redirect, open a
subshell, start a comment or expand into several words (`$`, `{`, `}`)". Add rows to
`test_a_command_that_is_not_a_drain_command_is_refused`: `git push {origin,--force} <B>`,
`git push origin${IFS}+HEAD:main <B>`, `git -C {.,-c,core.hooksPath=x} commit -m x`. Add `" {a,b}"` and `" $x"` to
`POISON`. A quoted `$` (a `-m "…"` message) stays allowed. `$(` and the backtick stay forbidden everywhere.

### C1 — P-AC3's generator emits commands that the specified scanner refuses (test lane)
Severity: C
Location: design.md § Correctness Properties, `MESSAGE`
Defect: The `MESSAGE` alphabet contains both `$` and `(`, so `DRAIN` can produce `git commit -m "…$(…"`.
`FORBIDDEN_ANYWHERE` refuses that command, so `test_drain_commands_are_allowed` fails against the D5 scanner as written.
Proposed-edit: remove `$` from `MESSAGE`'s alphabet (`string.ascii_letters + " ;&|<>()#'"`).

### C2 — The detail of the `BLOCK` log line is unspecified, and the nearest precedent logs the command text
Severity: C
Location: design.md § D5 `run` step 8; § Operability "Logs"
Defect: Step 8 says "log `BLOCK`" without saying what the detail holds. `gate_merge_steward.run` logs
`command={offending[:160]!r}`, so an implementer who follows that precedent would write the leg's refused command,
including any token typed inline, into the decision log.
Proposed-edit: step 8 "log `BLOCK` with `tool=<tool name>`; no command text is logged", and in Operability "(`BLOCK`
with the tool name, `ALLOW_DRAIN` with `state file` or `drain command`; no command text)".

### C3 — Residual: `<B>` has no shape check, and the stopped leg may rewrite it
Severity: C
Location: requirements.md § Glossary "Drain command"; design.md § D5 `is_drain_invocation`, C5
Defect: AC-3.2 lets the stopped leg write its state file, and the gate compares the push refspec with whatever `BRANCH`
the state file records last. A recorded `BRANCH` of `+main` or `x:main` therefore makes `git push origin <B>` a force push
or a trunk push. Under the cooperative trust model this requires the leg to rewrite its own field. Validating the
branch's shape would be a guard the criteria do not call for, so this is a residual (findings ledger), not part of this
change.

### C4 — Residual: the remote word is unconstrained, and unquoted globs remain
Severity: C
Location: design.md § D5 `is_drain_invocation`; § Security Considerations
Defect: `<remote>` can be any URL or local path, so a stopped leg may push `<B>` to an arbitrary host. Git's default
`protocol.allow` blocks `ext::`, and `-c` stays refused once B1 is applied. Unquoted `*`, `?` and `[` in the `-C`, remote
and refspec words can expand to several file names that already exist. No file can be created while the stop is in force,
so this is hardening, and it is recorded here as a residual.

### C5 — Pre-existing, not this change: `gate_tdd` does not see brace expansion
Severity: C
Location: src/hooks/gate_tdd.py `classify`
Defect: `classify("git commit {-m,x,-n}")` returns `bypass=''`, but Bash runs `git commit -m x -n`, which skips the
hooks. This blind spot exists whether or not a stop is in force. Route it as one findings-ledger row, not as an edit to
this spec.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
