# Security review — issue #178 implemented diff, iteration 01 (origin/main 397ac99...HEAD 3347aab, specs excluded)

## Checks the dispatch asked for

- `--path` validation (R3). `_linked_worktree` resolves `clone.root / given` and accepts it only when it equals a
  resolved entry of `git worktree list --porcelain` other than the first. A path naming the main checkout is the first
  entry and is refused. So is a subdirectory of a worktree, a plain directory, or a `..` form that resolves to neither.
  A worktree whose directory is a link is compared by its resolved target. If that target is the main checkout, it is
  refused as the main checkout. Rows `r3-the-main-checkout` and `r3-a-directory-that-is-no-worktree` of
  `test_a_refusal_names_its_path_and_writes_nothing` exercise both refusals.
- Writes outside the worktree (R5, R8). Every destination is `<resolved worktree>/<relative>`, and `relative` comes
  from `CheckoutWalk`: a carried root joined with `iterdir` names. `_source_problem` refuses a `..` part, and that
  covers a hidden entry such as `/scripts/../credentials` that `_runtime_roots` admits by its `scripts/` prefix.
  `_destination_problem` refuses a destination where anything is. `_holds` counts a dangling link as something, so a
  dangling link is refused too. It also refuses a destination whose nearest existing parent, resolved, is not its own
  path at or under the worktree, so a link anywhere on the path is refused, even one pointing inside the worktree.
  Rows `r5-a-dot-dot-exclude-line`, `r5-a-hooks-link-out-of-the-main-checkout` and
  `r8-a-claude-link-out-of-the-worktree` exercise this with a symlink on Linux and a junction on Windows. Both
  `installer-e2e` jobs and `verify (tests)` are green in run 53108784789 (`evidence/ci-verdict.txt`). Nothing is
  written in the common directory: `assert_refused` and `test_the_step_leaves_the_clone_records_unchanged` compare its
  entries before and after the run.
- `credentials/` and other secrets. No carried root reaches `credentials/`. The roots are `.claude/hooks`, the hidden
  `scripts` entries, `.claude/rules` and, on Windows, `.claude/settings.local.json`. A directory link inside a carried
  root that reaches it is walked, because it resolves inside the checkout. Each file found under it then fails
  `resolved != base / relative` and is named, never read (row `r5-a-rules-link-to-the-credentials`). R6 allows a copy
  only under an anchored entry of the shared exclude file. R8 then confirms with `git check-ignore` in the worktree
  that the copy is ignored, so `git add -A` there stages no carried file, the copied settings file included.
- Tracked-file overwrite (R7). Three independent checks each refuse it:
  - `_tracked` in the worktree, with `--literal-pathspecs ls-files -z --`;
  - `_holds` on the destination;
  - `check-ignore`, which never reports a tracked path.

  The adversarial verifier's mutant 02-46 (R7 off) survived as equivalent, which confirms that the other two checks
  already cover it. `os.replace` is reached only for a destination where nothing was at planning time.
- Permissions of the copies. `framework_settings.write_atomically` creates each file with `tempfile.mkstemp`, which is
  owner-only on POSIX. The source's mode is not copied, so a copy is never more permissive than its source. The
  settings file keeps the main checkout's `permissions` as they are: it adds no grant and drops none. The `./` anchoring
  of its deny rules in the worktree is already routed to the ledger ("on Windows the copied ./-relative Read deny rules
  (Part 5.1) anchor at the worktree"). Before this change no such file was there, so the anchoring loosens nothing.
- A half-copied install. All reads and judgements happen in `worktree_plan` before the first write, and a plan exists
  only when no reason was found. In `_placed`, a write or read-back that raises `InstallModeError`, or reads back other
  bytes, triggers `_undo`. `_undo` unlinks the written files, last first, then `rmdir`s the recorded directories that
  are now empty. `unlink` and `rmdir` act on a link itself, never on its target. It names what it could not delete, and
  the step exits 1. The flow texts in `work-issue.md` Step 3 and `## PREPARE` step 2 run no command and dispatch no
  delegate in the worktree after a non-zero exit, and remove the worktree. A killed process is covered the same way:
  the flows see a non-zero exit. The settings file, which holds the hook registration, is planned last.
- Injection and disclosure:
  - git runs with a fixed argv, `-C <directory>`, no shell and `isolated_git_env`.
  - Destinations reach `check-ignore` NUL-separated on standard input.
  - Every carried root starts with `.claude/` or `scripts`, never `-`, and `ls-files` receives them after `--`.
  - Error lines name paths and OS reasons only. A settings file that is not JSON is reported by error position
    (`_record_document`), never by content.
  - `__pycache__` is never entered.

## New findings

None.

Verdict: CLEAN
