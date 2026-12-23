# Security review — issue #96, design iteration 04 (delta)

## Iteration-03 findings

- C1 — RESOLVED. D1 now takes the parent of the resolved common dir only when it "is named `.git` and differs from
  the git dir the `.git` file names". A main checkout made with `--separate-git-dir=<dir>/.git` has no `commondir`
  in that git dir, so `_git_common_dir_noexec` returns the git dir itself (`common = gitdir`, `src/hooks/hooklib.py`
  `_git_common_dir_noexec`). The two are equal and D1 falls back to `project_dir`, as its last sentence now says
  ("whatever its git dir is named"). A linked worktree's `commondir` leads out of `worktrees/<name>`, so the two
  differ and D1 reaches the main checkout. That is where Claude Code keeps the file: "In a worktree, it uses the file
  at the main checkout's root" (code.claude.com/docs/en/settings, "Where Claude Code keeps the local file in a git
  repository").

## Delta questions with no finding

- Write failure (AC-1.5 narrowed). Withdrawing the clause keeps the iteration-02 B1 control. AC-1.1 still requires
  "exit 0" after the write, and D3 step 4 still exits 2 naming the file on a `False` return, leaving the file as it
  was. The AC-1.1 test row still holds "a `write_json_atomic` that returns `False` exits 2 naming the file".
- Settings-file validation (D3 step 2). The new wording selects nothing new. Only per-host hooks are removed, and
  only the entries, event arrays and `hooks` object that this removal empties are dropped. The exit 2 still names the
  file and leaves it untouched. The message names a path and never the file's content, so no `env` value reaches
  stderr.
- Path resolution (`_git_dir_noexec`). The split adds no input. Both halves read the same `gitdir:` line and
  `commondir` file as today, and `refs_fingerprint` is unchanged. The trust base is still iteration-02's: `.git` is
  written by local git or by someone who can already write the checkout.
- Step-aside (D4). Its text is unchanged. The test row only leaves `__pycache__` out of the file comparison. Every
  hook start writes that cache today, because `INTERPRETER_FLAGS` is `["-I", "-X", "utf8"]` with no `-B`
  (`src/hooks/hooks.py`).
- The update-worktree FAIL (D7). Excusing the per-host line and the per-host half's exit 1 in the update worktree
  defers the proof rather than dropping it. Step 9 runs `registration --local` in the main checkout before its
  `selftest`. Under AC-1.1, an exit 0 there means the record was written equal to the new release's block. D5's
  report names the file and the remedy, which tells the per-host half's exit 1 apart from the shared half's diff.
- Injection. Every new command text is a fixed string: `python` or `python3`, then
  `.claude/hooks/hooks.py registration --local`. No command takes text from a file or from PATH.
- New residual: a checkout whose dispatcher lacks an event in the shared per-host record exits 2 on it. That fails
  closed on the older checkout, not open. It costs availability, and the residual says so.
- AC-3.2 test row. stderr carries the resolver's message, which holds interpreter names and the paths they resolved
  to, and no secret.

## Findings

None.

Verdict: READY — CLEAN
