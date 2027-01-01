# Best-practice review — design iteration 02 (delta) — issue #178

Scope: the diff 070620f..d045b4b of `requirements.md` and `design.md`, and its fix sites. No installed MCP
documentation server covers git or the Python standard library. I used official documentation and upstream sources
instead, fetched 2027-01-01 and named at each point.

## Iteration-01 findings

- C1 CLOSED. D6 now quotes gitignore(5) PATTERN FORMAT on `$GIT_COMMON_DIR/info/exclude`. The quote matches
  git-scm.com/docs/gitignore word for word.
- C2 CLOSED. D4 describes the serialization by its parsed object, says the writer gives CRLF on Windows, and has the
  tests compare parsed objects.
- C3 CLOSED. D3 states when the read-through of `.claude/agents`, `commands` and `skills` holds.
- C4 CLOSED. D5 says the source's mode is not copied. One word of the text I proposed needs a correction: see D1.

## The delta's new technical choices, checked against the documentation

`git -C <worktree> check-ignore --stdin -z` (R8, D5, D6, the reads table):
- Exclude source. gitignore(5) DESCRIPTION lists "Patterns read from `$GIT_COMMON_DIR/info/exclude`" among the
  sources. git-check-ignore(1) checks the path against ".gitignore (or other input files to the exclude mechanism)".
  So the clone's one exclude file is honoured in the linked worktree.
- Tracked negation. gitignore(5) ranks a `.gitignore` in the path's directory or in a parent above
  `$GIT_COMMON_DIR/info/exclude`. Without `-v`, check-ignore prints only excluded paths (git-check-ignore(1) `-v`: a
  match on a "!" pattern "means the path is NOT excluded"). So a tracked line that re-includes a destination makes R8
  refuse it. A negation under an excluded parent directory re-includes nothing (gitignore(5): "It is not possible to
  re-include a file if a parent directory of that file is excluded"), and `git status` agrees with that. AC-2.2 holds
  in both cases.
- Tracked destinations. git-check-ignore(1) says "By default, tracked files are not shown at all". So R8 also refuses
  every path R7 refuses, and the two rules agree.
- Paths not yet written. R8 judges before any write. In git/git master `dir.c`, `prep_exclude` matches each leading
  directory with `dt = DT_DIR`, and `resolve_dtype` falls back to `lstat`. So an anchored directory entry covers a
  file that does not exist yet. A directory-only pattern on the file itself matches it neither before the write nor
  after it. The verdict before the write is therefore the one `git status` gives after it.
- Exit codes. git-check-ignore(1) EXIT STATUS: 0 means one or more paths are ignored, 1 means none are, 128 is a fatal
  error. `install_mode.ignore_problems` accepts 0 (`GIT_SUCCESS`) and 1 (`GIT_ANSWER_NO`) and turns any other result
  into a reason. R8 reuses that call.
- Index. `builtin/check-ignore.c` calls `repo_read_index` and writes no index, which confirms DL-018. So E3's AC-6.2
  comparison directly after the step is sound. A path whose leading part is a symbolic link is a fatal error there
  (`parse_pathspec` with `PATHSPEC_SYMLINK_LEADING_PATH`). That becomes R8's git-failure reason, which agrees with R8
  refusing links.

Resolve and compare (R5, R8):
- `Path.resolve` makes the path absolute, "resolving any symlinks", and eliminates ".." parts
  (docs.python.org/3.9/library/pathlib.html).
- On the CPython 3.9 branch, `Path.resolve` calls `_NormalAccessor.realpath = staticmethod(os.path.realpath)`.
  `os.path.realpath` says: "Changed in version 3.8: Symbolic links and junctions are now resolved on Windows"
  (docs.python.org/3.9/library/os.path.html).
- Every path R5 and R8 resolve exists (a walked source, a nearest existing parent). So the non-strict fallback for
  missing parts, and the bug where a missing relative path stayed unresolved, do not come into play.
- The comparison "as the OS compares paths" is `Path` equality. It folds case for the Windows flavour and not for
  POSIX (pathlib, "General properties").
- Both sides take their names from the same disk entries under the same resolved base. So a junction or symbolic link
  inside the main checkout or the worktree gives an unequal path, and a plain path gives an equal one.

No deprecated or unsupported API and no documented anti-pattern in the delta.

### D1 — "owner-only" is true on POSIX only
Severity: D
Location: design.md § D5, the sentence "Each file is written owner-only (the mode `mkstemp` gives)"
Defect: on Windows the CRT uses only the read-only bit of the mode. learn.microsoft.com, C runtime `_open`, `pmode`:
"In Windows, all files are readable; write-only permission isn't available". So the file there gets the ACL it
inherits from its directory. The wording is the one I proposed in iteration-01 C4.
Material-because: none; wording.
Proposed-edit: "Each file gets the mode `mkstemp` gives (owner-only on POSIX) and the source's mode is not copied: no
carried file is executed directly, and AC-2.3 compares bytes."

A+B: 0 (0 A, 0 B) — CLEAN
Verdict: CLEAN (0 A, 0 B)
