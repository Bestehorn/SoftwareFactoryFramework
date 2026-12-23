# Best-practice review — iteration 03 (delta)

Sources read 2026-12-23: code.claude.com/docs/en/settings ("Where Claude Code keeps the local file in a git
repository", "When edits take effect"), /docs/en/hooks (the file watcher; "If you define the same handler in more than
one settings file, it runs once"); docs.python.org/3/using/windows.html (the install manager's `python3`); git
gitrepository-layout and git-worktree as listed in iteration 02; `src/hooks/hooklib.py` `_git_common_dir_noexec`,
`read_text`, `write_json_atomic`. No MCP documentation server covers these technologies.

## Iteration-02 findings

- B1 — RESOLVED. AC-4.2 and the D7 `setup-kiro.txt` bullet run the check "on a macOS or Linux host", and the
  Residuals' install-manager line says why Windows is left out, so the Windows install that completes today still does.
- C3 — RESOLVED. D1 builds on `_git_common_dir_noexec`, which joins a relative `gitdir:` to `project_dir` (the
  directory holding `.git`) and a relative `commondir` to the worktree's git dir, as gitrepository-layout states. D1
  then takes the parent of the RESOLVED directory, so `../..` never reaches the `.git` name check unresolved.
- C4 — RESOLVED. D3 step 4: "A `False` return exits 2 naming the file", carried into AC-1.5 and its test row.

## Delta choices that match their documentation

- D7 `update.txt`'s reason for step 9 ("running sessions reload it at once") is the settings page's own: "Claude Code
  watches your settings files and reloads them when they change, so it applies most edits to the running session
  without a restart, including edits to `permissions`, `hooks`".
- D1's Windows branch is the page's "When the file stays with `.claude/settings.json` instead: … on Windows". An
  unreadable `.git` file reaches the fallback: `read_text` returns "" on `OSError`, so the helper returns `None`. A
  bare or separate common dir has a name other than `.git` and falls back, which keeps the main-checkout rule to the
  layout `git worktree add` writes for a normal clone.
- D3's per-hook removal fits the settings shape (event, entries, each entry's `hooks` array), and a pasted shared copy
  stays harmless: "If you define the same handler in more than one settings file, it runs once". The new Residual on a
  broken library rests on the converse: the `python` and `python3` handlers differ, so both run.
- AC-1.5's "leave the file as it was" on a failed write holds by construction: `write_json_atomic` writes its temp
  file in the target's directory, and only `os.replace` touches the target.

### C1 — D7 leads every machine, Windows included, with `python3`
Severity: C
Location: design.md § D7 (`prompts/setup-claude.txt` bullet)
Defect: The bullet now says "run `python3 .claude/hooks/hooks.py registration --local` (`python …` where the host has
`python`) … on every machine". For Windows, Python's documentation says of the install manager's `python3`: "It is
intended to catch accidental uses of the typical POSIX command on Windows, but is not meant to be widely used or
recommended" (docs.python.org/3/using/windows.html). On Windows the lead form is therefore the one that page advises
against, while the shared `python` is the name the registration already relies on. The parenthesis still gives the
working command, so no outcome changes.
Material-because: clarification. The operator reaches the right command through the parenthesis.
Proposed-edit: "run `python .claude/hooks/hooks.py registration --local` (on a host without `python`,
`python3 .claude/hooks/hooks.py registration --local`) and then `selftest`, on every machine". The full `python3`
command stays in the text, so the AC-4.1 test row's assertion still finds it.

Verdict: CLEAN — READY
