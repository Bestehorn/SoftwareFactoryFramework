# Best-practice review — issue #92 implementation (VERIFY), verify-01

Scope: `git diff origin/main...HEAD` at a048f2f: `src/hooks/hooklib.py`, `src/hooks/gate_reinject.py`,
`src/hooks/gate_issue_loop.py`, the restated `test_stop_gates.py` expectation, and the fast-forward in the D10 texts.
Sources read 2026-12-23 from the official web documentation, because no documentation MCP server covers git or the
Python standard library: git-scm.com/docs git-cat-file, git-merge-base, git-status, git-diff, git-merge,
git-for-each-ref, git-check-ref-format, git (OPTIONS), gitrepository-layout, git-init; and
docs.python.org/3.9 subprocess. Local git: 2.53.0.windows.1.

## Design-review findings: were they implemented?

- **BP1-1 (A) implemented.** `hooklib.FOLLOW_MOVE` is `merge --ff-only --no-overwrite-ignore --no-autostash`.
  `framework_follow_lines` prints it against `refs/remotes/<stale.ref>`, and
  `test_freshness_stale_framework_not_yet_told_blocks` expects that form. git-merge says: "Silently overwrite ignored
  files from the merge result. This is the default behavior. Use --no-overwrite-ignore to abort."
- **BP1-2 (B) implemented.** `_changed_touched_paths` runs `--no-optional-locks status ...`, with the global option
  before the command. git(1): "Do not perform optional operations that require locks."
- **BP1-3 (C) implemented.** `--no-autostash` is in `FOLLOW_MOVE`. git-merge `merge.autoStash`: "can be overridden by
  the --no-autostash and --autostash options".
- **BP1-4 (C) implemented.** `test_follow_when_strictly_behind_and_touched_paths_clean` runs the printed move as an
  argv beside one modified and one staged untouched path. It asserts exit 0, and that both changes are still there.
- **BP1-5 (C) implemented.**
  - `_git_bytes` sets no `text`, `encoding` or `errors`, so stdin and stdout are bytes (Python subprocess: "otherwise
    it is a byte stream").
  - Paths are compared as bytes. They are decoded with `errors="replace"` only for `FollowVerdict.paths`, and
    `_first_line` does the same for blobs.
- **BP1-6 (C) is present** in design.md § Residuals, as the reftable line.
- **BP1-7 (D) implemented.** `RELEASE_TAG_RE` uses `[0-9]` and `re.ASCII`, and `release_tag_key` applies it with
  `fullmatch`.
- **BP2-1 (A) implemented.** Every text names the D5 form: `keep-git-clean.md`, `setup-kiro.txt` 8.29, both
  orchestrators' 1b, `MIGRATION.md` §3b, `setup-claude.txt` Part 12.1 and Part 12.2b, and `update.txt` step 9. Grep
  finds no bare `merge --ff-only` in those sections.

## The implemented calls, checked against the documentation

- **`cat-file --batch`.** `_batch_answers` reads the header `<oid> SP <type> SP <size> LF`, then exactly `size`
  bytes, then the LF. It counts every other header (`<object> SP missing LF`, `ambiguous`) as one empty answer, and
  it steps over a non-blob by its size. This matches BATCH OUTPUT ("followed by the object contents (consisting of
  %(objectsize) bytes), followed by a newline") and "the whole line is considered as an object". A ref cannot contain
  a space (git-check-ref-format rule 4), so a `missing` header always has two fields. Answers are matched to their
  object names by position. A failed batch call yields no answers. Correct.
- **`merge-base --is-ancestor HEAD <ref>`.** Exit 0 goes on to the touched-paths check, exit 1 gives DIVERGED, and
  any other status gives UNCHECKED. This follows the doc: "exit with status 0 if true, or with status 1 if not.
  Errors are signaled by a non-zero status that is not 1". `test_a_failed_verdict_call_is_unchecked` covers the third
  case. Correct.
- **`diff --no-renames --name-only -z HEAD <ref>`.** git-diff `-z`: "do not munge pathnames and use NULs as output
  field terminators". `--no-renames` applies "even when the configuration file gives the default to do so". Without
  `--exit-code` the call exits 0, which `_git_output` requires. Correct.
- **`--no-optional-locks status --porcelain -z --untracked-files=all --no-renames`.**
  - Porcelain v1 is "guaranteed not to change ... based on user configuration", and its paths "will always be
    relative to the repository root", the same base as the diff. The byte intersection is therefore sound.
  - With `-z`, "pathnames are printed as is and without any quoting" and "a space still separates the status field
    from the first filename", so `STATUS_PATH_OFFSET = 3` is right.
  - `--no-renames` removes the two-path rename entry.
  - Correct.
- **`for-each-ref --format=%(refname) %(symref) refs/remotes`.** The call is unchanged and now lives in
  `_trunk_refs`. `%(symref)`: "The ref which the given symbolic ref refers to. If not a symbolic ref, nothing is
  printed." Correct.
- **Linked worktree.** `is_main_checkout` tests that `.git` is a directory. gitrepository-layout says a gitfile "is
  usually managed via the git submodule and git worktree commands". This matches DL-008 (see C1).
- **Python `subprocess.run`.**
  - `_git_bytes` passes `input` as bytes, with `capture_output`, `timeout`, `check=False`, a fixed argv and no
    shell.
  - It catches `OSError` ("when trying to execute a non-existent file") and `SubprocessError`. `TimeoutExpired` is
    a subclass of `SubprocessError`, and on expiry "the child process will be killed and waited for".
  - It raises `GitCallError(details=...)`, which `framework_follow_verdict` maps to UNCHECKED.
  - Correct.
- **The printed merge.** It is the form design iterations 02 and 03 checked: the full ref, with the git 2.27 floor
  stated in design.md § Operability.

## Findings

### C1 — A `--separate-git-dir` main checkout is read as a linked worktree
Severity: C
Location: `src/hooks/hooklib.py` `is_main_checkout`; design.md § D3 (DL-008)
Defect: git-init `--separate-git-dir` creates "a text file there containing the path to the actual repository". A
main checkout made that way therefore gets the lag line only: no verdict and no freshness refusal. This fails safe
(nothing is offered or moved), and it is implemented as designed. The no-spawn comparison that
`_local_settings_root` already uses would tell the two cases apart: `_git_dir_noexec` against
`_git_common_dir_noexec`, the `commondir` file per gitrepository-layout.
Proposed-edit: § Residuals gains "`is_main_checkout` reads a `--separate-git-dir` main checkout as a linked
worktree: lag only, no verdict." Add it as a findings-ledger row.

### C2 — A failed or timed-out git call in the stale check is cached as "not stale" (pre-existing)
Severity: C
Location: `src/hooks/hooklib.py` `framework_stale`, `framework_stale_cached`
Defect: A `GitCallError` on `cat-file`, or `_git` returning `None` on `rev-parse` or `for-each-ref`, yields `None`.
`framework_stale_cached` then writes `None` under the unchanged refs fingerprint, so the release stays hidden until a
fetch moves a tracking ref. The code before this change behaved the same way (UB-3). The verdict side distinguishes
this case as UNCHECKED (DL-011); the stale side does not.
Proposed-edit: § Residuals gains "A failed git call in `framework_stale` reads as not stale and is cached until a
tracking ref moves; pre-existing (UB-3)." Add it as a findings-ledger row.

### C3 — The session-start working-tree note still runs `status` without `--no-optional-locks` (pre-existing)
Severity: C
Location: `src/hooks/gate_reinject.py` `run`, the `lib._git(["status", "--porcelain"], ...)` note
Defect: git-status BACKGROUND REFRESH: "the lock held during the write may conflict with other simultaneous
processes, causing them to fail". This is BP1-2's case on a call that design § D6 leaves unchanged on purpose
("The working-tree note at the end of the gate is unchanged").
Proposed-edit: none in this change. Add a findings-ledger row.

No A or B finding.

READY — CLEAN
