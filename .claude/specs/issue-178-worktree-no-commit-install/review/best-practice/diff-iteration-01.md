# Best-practice review — VERIFY, implemented diff, iteration 01 (delta) — issue #178

Scope: `git diff origin/main...HEAD` (397ac99..3347aab) outside `.claude/specs`. No installed MCP documentation server
covers git or the Python standard library, so I used official documentation and upstream git source, fetched
2027-01-01. The design review already settled check-ignore semantics, `Path.resolve`, the exclude source and the
mkstemp mode (iterations 01 to 03), so I checked only where the code or texts could depart from them.

## Checked against the documentation, no finding

- Plain `git worktree remove` takes the carried copies with it. git-scm.com/docs/git-worktree `remove` says "Only clean
  worktrees (no untracked files and no modification in tracked files) can be removed". In git/git master
  `builtin/worktree.c`, `check_clean_worktree` runs `status --porcelain --ignore-submodules=none
  --untracked-files=normal` and does not pass `--ignored`, so an excluded file does not count as unclean.
  `delete_git_work_tree` then deletes the whole directory (`remove_dir_recursively`). The texts' claim "every carried
  path being excluded, so the plain removal succeeds" therefore holds. E7 confirms it on both CI OSes
  (`evidence/ci-verdict.txt`, run 53108784789).
- The texts allow `--force` "only where git refuses because the step was stopped mid-write", and that case is real.
  `write_atomically`'s temporary file is `.framework-settings-*.tmp`, next to its destination. Under `/.claude` it is
  ignored. In `scripts/`, the hidden entries are file lines, so the temporary file is untracked and not ignored, and
  git refuses with "contains modified or untracked files, use --force to delete it" (same source).
- Writes and read-back. os.replace (docs.python.org/3.9/library/os.html): "If dst exists and is a file, it will be
  replaced silently … the renaming will be an atomic operation". R8 allows a write only where nothing exists, so the
  silent replace never applies to an existing file. tempfile.mkstemp: "readable and writable only by the creating user
  ID … executable by no one". Design D5 states this mode. No carried source has mode 100755
  (`git ls-files -s -- src/hooks src/payload/scripts clients/claude/rules`: none), and every carried file runs through
  an interpreter.
- `os.chmod`: neither the new code nor its tests call it. The unreadable-directory case uses a replaced `Path.iterdir`
  seam. That is the right choice, because os.chmod's Note says Windows sets "only … the file's read-only flag … All
  other bits are ignored", so a permission-bit fixture could not fail a read there.
- `_undo`: it deletes files last-written first, then runs `Path.rmdir` on the planned directories deepest first.
  `rmdir` fails on a non-empty directory, and that failure is reported and not retried, so undo never deletes anything
  the run did not create.
- subprocess (`run_git`, e2e `run_child`, the unit `Git.run`). Each call uses a list argv with no shell, bounded
  `timeout` (subprocess.run kills the child on expiry), `capture_output`, and stdin closed or fed through `input`.
  `input` and `stdin` are never both given. The e2e passes a full `env` mapping and never changes its own environment.
  `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_GLOBAL` survive `isolated_git_env`, so host excludes cannot decide R8 in the
  e2e.
- Linked-worktree checks. R3 compares resolved paths against `git worktree list --porcelain`, whose first entry is the
  main worktree. R8 runs `git -C <worktree> check-ignore --stdin -z`, which reads `$GIT_COMMON_DIR/info/exclude`
  (gitignore(5), as cited in design D6). Both run on CI's Ubuntu and Windows git in E2, E3 and E7.

No deprecated or unsupported API, and no documented anti-pattern with a consequence for this change.

CLEAN
