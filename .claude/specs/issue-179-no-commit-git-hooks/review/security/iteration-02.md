# Security review — issue #179, design iteration 02 (delta 48b6db1..b50df4b)

## Iteration-01 findings

- A1 — resolved. requirements.md § AC-2.5 and design.md § C2 step 4 look the name up as `<entry>/<name>.exe` over the
  absolute `PATH` entries only, never the working directory, and drop `shutil.which`. § Security Considerations "The
  chained hook gains no trust" restates this, and § Correctness Properties AC-2.5
  `test_path_lookup_searches_absolute_path_entries_only` covers a relative entry and the working directory.
- B1 — resolved. § AC-2.4 and § C2 step 3 use the own-file guard (`hook.samefile(self.program)`). A second copy reads
  the same chain record, so its chained hook is itself. § Correctness Properties AC-2.4 adds the row "a directory
  holding another copy of the program".
- B2 — resolved (DL-012). § AC-1.9, AC-2.8 and AC-5.6, § C4 step 3.4, § C5 step 3.3 and § C7's Part 2.3 row ("under
  each name it holds") cover it. A name added between session starts is listed in § Residuals.
- B3 — resolved. § Security Considerations "Secrets", § C3's last paragraph, § C7's Part 2.2 row and § Residuals
  restate the coverage. `run_checks.py` `NoCommitCommands.detect_secrets` and `scanned_files` match that text.
- C1 — applied. § C2 step 4 `first_line` reads at most `MAX_PATH - 1` bytes, decodes with `errors="replace"`, and gives
  no name when no line end falls inside those bytes.

## New mechanisms

These are clean, with no finding:
- **PATH-only lookup.** A relative entry is skipped, so this is stricter than `path_lookup`, which uses one relative to
  the working directory. An absolute entry that is the work tree is the operator's own `PATH`, and Git for Windows
  searches it the same way.
- **The `/bin/sh` retry.** It is an absolute path, on `ENOEXEC` only, as `run-command.c` does.
- **Mirror copies.** The names come from the constant `GITHOOKS_NAMES`. The destination is
  `<common>/framework-hooks/<name>` and the source is `DIR/pre-commit`, or for the repair `framework-hooks/pre-commit`.
  A file of the chained directory only decides which of those constant names get a copy, so nothing is written outside
  the framework hook directory and nothing but the program is copied.
- **Reading the chain record.** The setup step reads it only to stat `<dir>/<constant name>`, and a malformed record
  fails before any write.
- **The `worktree` refusal.** It fails closed before any write.

The two C findings below are the exceptions.

### C1 — An empty recorded value makes the work tree's top the chained directory
Severity: C
Location: design.md § C2 step 1; requirements.md § Glossary "Chained directory"
Defect: The grammar accepts `""` as a value, and `Path("")` is relative, so it is joined to the top. Git, though,
takes an empty `core.hooksPath` as `/`: `git -c core.hooksPath= rev-parse --git-path hooks/pre-commit` prints
`/pre-commit` (git 2.53.0.windows.1, run here), and `--type=path --show-scope` lists the empty value as it is. So an
executable `pre-commit` tracked at the target's root would be chained, and mirrored under each githooks name it
matches, where git runs no file of the tree. The trigger is an empty value at setup or at session start.
Proposed-edit: in C2 step 1, after "else `value`, joined to `top` when it is relative.", insert "An empty `value` is
`/`, as git takes it (`git rev-parse --git-path hooks/pre-commit` prints `/pre-commit`), so it never names the work
tree's top." In the Glossary "Chained directory", after "joined to the work tree's top when it is relative", insert
"(an empty value is `/`, as git takes it)".

### C2 — The up-front refusal leaves out the `command` scope, which also outranks the local value
Severity: C
Location: requirements.md § AC-1.8, § AC-5.5; design.md § C4 step 3.2, § C5 step 3.2
Defect: `git -c core.hooksPath=/dev/null config --type=path --show-scope --get-all core.hooksPath` lists
`command nul` last, after `local`. So when the setup step or the repair runs with a `-c` or `GIT_CONFIG_COUNT` value,
it overwrites the chain record with that transient value before the read-back fails. Every later commit then chains
`<top>/nul/<name>`, which is nothing, and the target's hooks stop running without a word. This is reachable only from
an environment that carries command-scope config.
Proposed-edit: in AC-1.8 and AC-5.5, replace "has the scope `worktree`" with "has the scope `worktree` or `command`".
In C4 step 3.2, replace "When `before.scope` is `worktree`" with "When `before.scope` is `worktree` or `command`". In
C5 step 3.2, replace "A `worktree` scope" with "A `worktree` or `command` scope". The conductor routes this to
§ Residuals if it judges the wider condition to be scope.

CLEAN
