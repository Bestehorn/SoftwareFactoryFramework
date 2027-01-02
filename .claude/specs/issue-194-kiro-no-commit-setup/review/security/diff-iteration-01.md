# Security review — issue #194 implemented diff, iteration 01 (origin/main...cc99e45)

## No finding at A or B

- Paths and arguments: `--client` is argparse `choices=CLIENTS`, and `_command_marker` looks it up in `MARKER_OF`, so the
  marker path is one of two constants and never comes from the caller. UNIT-5 shows `--client codex` exits 2 and
  writes nothing. `write_marker` still runs `_refuse_marker_line` (three `fullmatch` fields) and `_refuse_tracked`
  before `add_excludes` and `_write`. Its entry is `ENTRY_ANCHOR` plus that constant, and it still goes through
  `_refuse_entries`. `read_mode` reads the record first, then calls `.exists()` on the two
  `framework_update_check.MARKER_PATHS`. It reads no marker content and starts no process other than `Clone.at`'s.
- Subprocess: install_mode.py gains no new call. The existing `_is_tracked` runs `git ls-files -z -- <relative>` as a
  list with `isolated_git_env()`, stdin closed and a timeout. The E2E runs every child through `run_bounded`: list
  argv, no shell, the `GIT_*`, `PYTHONPATH` and project-dir variables removed, a timeout. Every git call gets `-C`
  with an absolute directory inside the world, `core.hooksPath` set to an empty directory and an empty
  `core.excludesFile`. T is proved to be its own repository before any write (`FixtureGit.assert_own_repository`).
- Git-directory writes: only `info/exclude` (appended, prior bytes kept) and the mode record are written. Nothing goes
  to `core.excludesFile`. The marker holds `<sha> <YYYY-MM-DD> <tag>` and nothing else.
- Secrets: `/credentials` and PART 3's `credentials/*` go to the exclude file. The `!` lines are left out, so no
  credential path is re-included. `credentials` is among the leak guard's `framework_paths` (E2E-4). The implemented
  search bullet keeps "never `.` and never `credentials/`". The output of `get`, `set`, `exclude` and `marker` contains
  no file content. The standard error of `get` that Rule 7 quotes holds paths and git's message. The E2E holds no
  token, and its marker sha is `"5" * 40`.
- Disclosure: the answer stays `unasked` until it is recorded. The wrappers refuse to open a pull request while it is
  `required` or `unasked`, so it fails closed.

### C1 — "Only the operator can write" the staging directory does not hold on Windows before Python 3.13 for a chosen `dir`
Severity: C
Location: prompts/setup-kiro.txt § Rule 6, the staging sentence (pinned as `RULE_6_STAGING_TEXT` in
test/test_kiro_no_commit_texts.py)
Defect: The sentence relies on `tempfile.mkdtemp` for the property, and `mkdtemp` calls `_os.mkdir(file, 0o700)`
(checked in the CPython 3.14 source). On Windows, os.mkdir applies that mode only from 3.13 ("Changed in version
3.13: Windows now handles a mode of `0o700`", docs.python.org/3/library/os.html). `tech-stack.md` supports 3.9+.
The default `gettempdir()` lies in the user profile and is per-user. The other `dir` the sentence asks for has no
constraint, though. On Windows 3.9 to 3.12 the new `<staging>`, whose `install_mode.py` setup runs, inherits that
parent's access.
Proposed-edit: replace "given a `dir` outside the target where" with "given a `dir` outside the target that only the
operator can write, such as the operator's home directory, where", in the prompt and in `RULE_6_STAGING_TEXT`.
`prompts/setup-claude.txt` Rule 6 has the same sentence; it is outside this change's files and gets one
findings-ledger row.

## Residuals

- C: `install_mode.py` uses `Path.cwd()` as the root and checks the top level only for `companion bind`
  (`_main_top_problem`); `exclude`, `marker` and `set` do not check it. Patterns in `info/exclude` "are treated as if
  they are specified at the root of the working tree" (git-scm.com/docs/gitignore). So from a target root below the
  work tree's top, `/credentials` and `/.kiro` do not hide `<root>/credentials` and `<root>/.kiro`. This has existed
  since #177, is shared with setup-claude Rule 6, and a top-level refusal would be a new mechanism → findings ledger.

CLEAN

Verdict: READY
