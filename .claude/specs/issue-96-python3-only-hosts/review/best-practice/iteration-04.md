# Best-practice review — iteration 04 (delta d4a27ff..507d549)

Sources read 2026-12-23: code.claude.com/docs/en/settings ("Where Claude Code keeps the local file in a git
repository", "When edits take effect"), /docs/en/hooks ("Exit code 2 behavior per event", identical handlers);
git-scm.com/docs/git-worktree (DETAILS), /docs/git-init (`--separate-git-dir`); docs.python.org/3/using/cmdline.html
(`-I`, `-B`), /3/library/pathlib.html (path normalisation); `src/hooks/hooklib.py` `_git_common_dir_noexec`,
`refs_fingerprint`; `src/hooks/hooks.py` `main`, `_selftest`'s install loop. No MCP documentation server covers
these technologies.

## Iteration-03 findings

- C1 — RESOLVED. The D7 `setup-claude.txt` bullet now leads with `python .claude/hooks/hooks.py registration --local`
  and gives the full `python3` command for a host without `python`, so the AC-4.1 row still finds it.

## Delta choices that match their documentation

- D1's new "differs from the git dir the `.git` file names" is git's own definition of a linked worktree: "Within a
  linked worktree, `$GIT_DIR` is set to point to this private directory … and `$GIT_COMMON_DIR` is set to point back
  to the main worktree's `$GIT_DIR`" (git-worktree DETAILS). A `--separate-git-dir` checkout is a main worktree whose
  `.git` is "a text file … containing the path to the actual repository" (git-init) and has no `commondir`, so
  `_git_common_dir_noexec` returns its git dir unchanged and D1 falls back to `project_dir`, the checkout root where
  Claude Code keeps the file. `_git_dir_noexec` splitting out the `gitdir:` half leaves `refs_fingerprint` reading
  the same common dir.
- The step-aside row's `__pycache__` exclusion is right: "-I … This also implies -E, -P and -s options" (cmdline);
  `-B` is not among them, and `-E` makes the child ignore `PYTHONDONTWRITEBYTECODE`, so imports write bytecode.
- The AC-3.1 scan over `HERE.glob("*.py")` is the set `_selftest` copies (`for src in HERE.glob("*.py")`), project
  gates left out by the same `_is_project_gate`.
- D7's Part 12.1 site holds the `python .claude/hooks/hooks.py selftest` command it names. The `update.txt` reason
  for running only at step 9 is still the settings page's "Claude Code watches your settings files and reloads them
  when they change … including edits to `permissions`, `hooks`".
- The AC-1.5 edit removes text only; no technology claim changed.

### C1 — The new residual reports an exit 2 without what Claude Code does with it
Severity: C
Location: design.md § Residuals (the per-host record every checkout of a clone shares)
Defect: "A checkout whose dispatcher lacks an event the record holds exits 2 on it" states the code, not the effect.
The hooks page: "Exit with code 2 to block the action. On events that can block, Claude Code stops the action", and
its per-event table lists `Stop` ("Prevents Claude from stopping, continues the conversation"), `PreToolUse`,
`UserPromptSubmit` and `PreCompact` among those that can. On such a checkout an unknown event of that kind blocks.
Material-because: clarification; the residual is accepted risk, and the edit states its size.
Proposed-edit: "A checkout whose dispatcher lacks an event the record holds exits 2 on it (`main`'s unknown-event
branch), which Claude Code treats as a block on every event that can block (code.claude.com hooks, \"Exit code 2
behavior per event\"), and so does one rolled back to such a release."

### C2 — D1 does not say the "differs" comparison is between resolved paths
Severity: C
Location: design.md § D1 (`local_settings_file`)
Defect: The text takes "the parent of the resolved common dir, when that directory is named `.git` and differs from
the git dir the `.git` file names", but `_git_common_dir_noexec` joins a relative `gitdir:` to `project_dir` without
resolving it, and pathlib keeps `..`: "Spurious slashes and single dots are collapsed, but double dots ('..') … are
not" (pathlib). A resolved common dir compared with that unresolved git dir differs although both name one directory,
so a separate git dir named `.git` behind a relative `gitdir:` line would map to its parent — the case DL-006 removed.
Material-because: clarification; the comparison the delta added holds only when both sides are in one form.
Proposed-edit: "…when that directory is named `.git` and differs, both resolved, from the git dir the `.git` file
names: the main checkout of a linked worktree…".

Verdict: CLEAN — READY
