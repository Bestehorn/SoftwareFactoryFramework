# Best-practice review — VERIFY pass 01 (implemented diff, `origin/main...HEAD`)

Lens: the git calls the diff makes, against git's own documentation and, where the manual names no exit status,
git/git's source. Sources read 2026-12-29. No MCP documentation server covers git; the official web pages were used.

## Findings

None at A or B. None at C or D.

## Checked against git's documentation (each call conforms)

- `ProjectGit.revert_merge`, `REVERT_MERGE` (`revert --no-commit --no-rerere-autoupdate -m 1 <M>`): git-revert `-m`
  "reverse the change relative to the specified parent", `--no-commit` leaves the changes in the index and the working
  tree, and `--no-rerere-autoupdate` leaves a rerere resolution unstaged, so `unmerged_paths` still lists it
  (https://git-scm.com/docs/git-revert). `REVERT_ACCEPTED` {0, 1}: git/git `builtin/revert.c` `cmd_revert` does
  `die()` (status 128) when the sequencer returns a negative value and otherwise returns it; `sequencer.c`
  `do_recursive_merge` returns `!clean`, so 1 means conflicts. Any other status raising `GitCallError` is the right
  mapping. `test_revert_merge_raises_on_other_exits` pins it. The manual's caveat that later merges skip a reverted
  merge's ancestors does not apply here: a later update writes its files fresh on a new branch (D5), and the hold
  keeps the reverted tag from being offered again.
- `ProjectGit.unmerged_paths`, `UNMERGED_PATHS` (`diff --name-only --diff-filter=U -z`): git-diff lists `U` as
  "Unmerged", and `-z` means "do not munge pathnames and use NULs as output field terminators", so `core.quotePath`
  does not apply (https://git-scm.com/docs/git-diff). Deduplicating with a set and decoding with `surrogateescape` is
  sound. The paths are relative to the root because the call runs from the top level.
- `ProjectGit.restore_head`, `restore_arguments` (`reset --hard --quiet <H> --`): git-reset `--hard` overwrites the
  index and the working tree from `<commit>`, and "Tracked files not in `<commit>` are removed"; its example uses
  `reset --hard` to "clear the mess" after a conflicted merge (https://git-scm.com/docs/git-reset). git/git
  `builtin/reset.c` `parse_args` reads `<rev> --` as the revision with no pathspec, and `cmd_reset` calls
  `remove_branch_state` when `!pathspec.nr`, which deletes `REVERT_HEAD`. The sequencer writes `REVERT_HEAD` for a
  `--no-commit` revert (`do_pick_commit`, `opts->no_commit && res == 0 || res == 1`), so the reset is needed and
  sufficient. `H` is resolved in full before the revert (`MergeCommits.head`), so the reset returns to the start
  commit even after a commit that outlasted its bound. Both design-iteration fix sites (BP-B1: `--abort` replaced by
  `reset --hard`; BP-B2: reset to `H`, not `HEAD`) are implemented as approved.
- `ProjectGit.add` (`add -- <paths>`) and `ProjectGit.commit` (`commit --quiet -m <subject> -m <body>`): with several
  `-m` options "their values are concatenated as separate paragraphs"; the hooks run and `--no-verify` is not passed
  (https://git-scm.com/docs/git-commit). The two lock paths are constants after `--`.
- `IsolatedGit.resolve_commit` (`rev-parse --verify --quiet <rev>`): git-rev-parse `--quiet` means "exit with
  non-zero status silently", and the manual recommends `<rev>^{commit}` to require a commit
  (https://git-scm.com/docs/git-rev-parse). The verb peels the `--merge` value with `PEEL_TO_COMMIT`. The value is
  checked against `MERGE_ID_RE` before any git process, so it cannot be read as an option, the risk behind the manual's
  `--end-of-options` advice. Exit 1 gives None and any other non-zero status raises (design-iteration BP-C2, applied).
  The three tests that pin these paths pass.
- `IsolatedGit.is_ancestor` (`merge-base --is-ancestor`): "exit with status 0 if true, or with status 1 if not. Errors
  are signaled by a non-zero status that is not 1" (https://git-scm.com/docs/git-merge-base). `ANCESTOR_YES`,
  `ANCESTOR_NO` and the `GitCallError` branch match.
- `IsolatedGit.read_objects`, `PREVIOUS_LOCK_OBJECT` (`HEAD^1:config/framework-lock.json` on the standard input of
  `cat-file --batch`): the input line is read "as if it were fed to git-rev-parse" and "can include extended SHA-1
  expressions of the form `tree-ish:path-in-tree`"; a name git cannot find answers `<object> SP missing LF`
  (https://git-scm.com/docs/git-cat-file), so a root commit or a shallow boundary gives None (AC-4.2). The partial
  clone's lazy fetch is a recorded residual in `requirements.md` § Residuals.
- `framework_update_issue.trunk_files` (`git show <trunk>:<path>`): git-show "For plain blobs, it shows the plain
  contents", and textconv runs only when `--textconv` is passed on the command line (https://git-scm.com/docs/git-show).
  This is the read `trunk_installed_tag` already made, now shared with `trunk_holds`.

Evidence: `python scripts/run_tests.py --workers 1 src/payload/test/test_framework_installer_commands.py
src/payload/test/test_framework_installer_git.py -k "rollback_conflict_restores or
rollback_failure_after_revert_restores or rollback_commits_revert_and_hold or revert_merge_raises_on_other_exits or
resolve_commit or is_ancestor"` printed `4 passed, 49 deselected in 94.74s`. These tests run the real git: a
conflicting revert gives exit 22 and the restore leaves `snapshot` and the repository state unchanged; a failing
`git add`, a refusing hook and an outlasting commit each give exit 1 and are restored.

CLEAN

Verdict: READY
A+B = 0
