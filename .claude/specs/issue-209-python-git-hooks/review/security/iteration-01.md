# Security review — design iteration 01 (whole artefact)

Lens: the programs the hooks and the gate start, the framework-root record, the gate's local config write,
`gate_tdd`'s refusals (UB-9), the E2E's environment, and what gets printed.

### B1 — The session-start form writes `core.hooksPath` in a work tree that holds no `.githooks`, then reports a repair
Severity: B
Location: design.md § C2 `session_start` (with § Correctness Properties AC-2.2)
Defect: `session_start` leaves out the `.githooks` check that `enable` step 3 makes ("It does not check `.githooks`").
`resolves` only compares paths (`Path.resolve()` with no existence test), so in a work tree with no `.githooks` the gate
writes `.githooks`, reads the value back as resolving, and returns status 0 with the line "set the local
core.hooksPath to .githooks, replacing the <scope> value <value>".
Material-because: security — the write replaces a system or global hooks tool (the git-defender case of Part 2.3's
trade-off bullet) with a directory that does not exist, so git runs no hook at all, and the gate calls that a repair.
The bash step refused this case before it wrote anything (`templates/setup-hooks.sh.template` checks `[ ! -d
"$HOOKS_DIR" ]` first). UB-8 keeps that refusal for the setup step. AC-2.2 wants the setup command printed when the
value does not resolve to "that working tree's own `.githooks` directory" (glossary), and here there is no such
directory.
Proposed-edit: (a) In C2 `session_start`, insert before the write step: "When `<top>/.githooks` is not a directory, it
returns status 1 with `GIT HOOKS NOT ENABLED: <top>/.githooks is not a directory. Run: <setup command>`, and writes
nothing (UB-8, AC-2.2)." Renumber the later steps. (b) Replace "It does not check `.githooks`, change the executable
bit or print notes." with "It does not change the executable bit or print notes." (c) In the lines table's
`--session-start` row, add that failure text to the failure forms. (d) In § Correctness Properties AC-2.2, append:
"With no `.githooks` in the work tree and a global foreign value, the gate prints the setup command and the path. The
config bytes and the listing do not change."

### C1 — `LocalGit` keeps the variables that point git at another repository, which the installer's runner strips
Severity: C
Location: design.md § C2, "A git runner (Strategy)"
Defect: `LocalGit` "gets the process environment". `ProjectGit` runs with `framework_update_check.listing_env()`, which
drops `framework_settings.GIT_LOCAL_ENV` (`GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, `GIT_CONFIG_PARAMETERS`,
`GIT_CONFIG_COUNT`, …). That module explains why: "Run from a git hook or under another git command, a git call here
would otherwise read a different clone". With `GIT_DIR` inherited, the command-line and `--session-start` forms read
and write the config of the repository that `GIT_DIR` names, and the same clone is judged one way under `install` and
another way from the command line.
Proposed-edit: Replace "it gets the process environment" with "it gets the process environment without the names in
`framework_settings.GIT_LOCAL_ENV` and the `GIT_CONFIG_KEY_`/`GIT_CONFIG_VALUE_` prefixes; a test holds its copy equal,
as it holds the mode reader's constants equal (`GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` are kept, so the tests'
foreign values still reach it)". If the conductor reads the copied constant as a new mechanism, record this under
Residuals instead.

### C2 — Security Considerations does not say where the gate's child program comes from
Severity: C
Location: design.md § Security Considerations, "Children"
Defect: The bullet names `-I` and a fixed argument list. It does not say that the script is
`<framework root>/scripts/setup_hooks.py`, with the root taken from `Context.framework_root`, which reads the record by
the issue-182 grammar (`hooklib._root_record_value`, `_is_usable_root`: no UNC form, no `\`, no part that ends in a
space or a period). That is the same root `hooks.LAUNCHER` already runs `.claude/hooks/hooks.py` from, so the record
grants no new execution. The reader cannot see that the boundary did not widen.
Proposed-edit: Append to the "Children" bullet: "The gate's script is `<framework root>/scripts/setup_hooks.py`, the root
`Context.framework_root` reads by the issue-182 grammar. The launcher already runs `.claude/hooks/hooks.py` from that
root, so the record grants nothing new. A foreign `core.hooksPath` value is only compared and printed. It never becomes
an argument, and the write is always the fixed `.githooks`."

### D1 — The hook's unusable-record message does not say when it prints the value
Severity: D
Location: design.md § C1, "Framework root (UB-5)"
Defect: `ERROR: <record> names no usable framework root (<v> is not a directory)` does not say whether `<v>` also
appears for a record the grammar refused. The bash hooks print the parenthetical only for a value that matched the
grammar (`${ROOT_VALUE:+ …}`), so bytes outside printable ASCII never reach the terminal.
Proposed-edit: After the message, add: "The parenthetical appears only when the value matched the grammar, as in the
bash hooks."

## Residuals

- C — `gate_tdd` `HOOKS_PATH_RE` matches only `core.hooksPath`, so `git config include.path <file>`, where the file
  sets `[core] hooksPath`, is not refused. This was there before this change and is outside the ask, so it gets a
  findings-ledger row. This change does not widen it: `effective()` searches every config file, which follows includes
  (git-config `--includes`), so the gate reports such a value instead of claiming a repair.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY. Counts: A 0, B 1, C 2, D 1, plus 1 residual (C).
