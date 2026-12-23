# Security review — issue #96, design iteration 03 (delta)

## Iteration-02 findings

- B1 — RESOLVED. D3 step 4: "A `False` return exits 2 naming the file, which stays as it was (AC-1.5)"; AC-1.5 adds
  "or the file cannot be written"; the AC-1.1 test row adds "a `write_json_atomic` that returns `False` exits 2".
  `write_json_atomic` keeps `mkdir`, the temp-file creation and `os.replace` inside its `except OSError`
  (`src/hooks/hooklib.py` `write_json_atomic`), so every write failure reaches that branch.
- C1 — RESOLVED. D1 takes the parent only when the resolved common dir is named `.git`; a bare repository and a
  `--separate-git-dir` common dir with another name fall back; the residual names the ownership case ("another
  user's"). The `.git`-named separate dir is C1 below.
- C2 — RESOLVED. D3 step 2 removes per hook, then the entries left with no hook; the test row keeps "a project hook
  added to a per-host entry".
- D1 — RESOLVED. Glossary "Per-host hook" requires the launcher in `args` and the trailing marker, as D2 does.

## Delta questions with no finding

- Path resolution. `_git_common_dir_noexec` resolves a relative `gitdir:` against `project_dir` and a relative
  `commondir` against the git dir. It returns `None` when the result is not a directory. `read_text` returns `""` on
  `OSError`, so an unreadable `.git` falls back. The trust base is iteration-02's: `.git` is written by local git or
  by someone who can already write the checkout.
- Input validation (D3 step 2). A non-object entry and a non-array `hooks` stay untouched. File content only selects
  what is REMOVED (an exact `LAUNCHER` in `args` plus the trailing marker). What is written is the fixed block: its
  `command` comes from `HOOK_INTERPRETERS`, never from the file or from PATH, and it starts in exec form, with no
  shell.
- File writes (D3 step 4). The temp file is removed on failure, and `os.replace` is atomic, so a refused write leaves
  the target as it was, which AC-1.5 now states.
- The step-aside's trust base is unchanged. The new residual (a broken library on a host that gained `python`) runs a
  gate twice, and a duplicate PreToolUse run still blocks. That is no weakening.
- One per-host record per clone (new residual). A `--local` run in one checkout sets the matchers that every
  checkout's sessions run. `per_host_check` reports the mismatch in the others, and D7 confines the update's run to
  the main checkout. The launcher runs `CLAUDE_PROJECT_DIR`'s own `.claude/hooks/hooks.py` (`src/hooks/hooks.py`
  `LAUNCHER`), so a record written from another checkout never runs that checkout's code. `main` reads the event as
  `argv[1]`, so an older dispatcher ignores the trailing marker, as the Rollback residual says.
- AC-4.2 narrowed to macOS and Linux removes text. No release has an install check on any OS today, so a Windows
  Kiro host is gated no less than today, and the residual states it.
- Test plan. The children get `PATH` and `CLAUDE_PROJECT_DIR` per spawn only. The spawned interpreter is asserted to
  lie inside the scratch directory, so no interpreter is picked up from the host's PATH.

## Findings

### C1 — a main checkout whose separate git dir is named `.git` resolves outside the checkout
Severity: C
Location: design.md § D1 `local_settings_file`
Defect: in a main checkout made with `git init --separate-git-dir=<dir>/.git`, `<project>/.git` is a file and its git
dir holds no `commondir`, so `_git_common_dir_noexec` returns that git dir (`common = gitdir`), which is named `.git`.
D1 then takes `<dir>`, and `write_json_atomic`'s `mkdir(parents=True)` creates `<dir>/.claude/`. That is neither the
checkout nor the "repository root" where Claude Code keeps the file outside a worktree (code.claude.com/docs/en/
settings, "Where Claude Code keeps the local file in a git repository"). `selftest` and `--check` judge the same
wrong file, so they PASS while the host stays ungated. The design's "a `--separate-git-dir` checkout ... falls back"
holds only when that directory has another name.
Proposed-edit: D1, replace "when that directory is named `.git`" with "when that directory is named `.git` and is
not the git dir `<project>/.git` names (a linked worktree's git dir lies in the common dir's `worktrees/`)".

Verdict: READY — CLEAN
