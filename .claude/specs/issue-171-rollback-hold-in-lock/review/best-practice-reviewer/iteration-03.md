# Best-practice review — iteration 03 (design, delta mode)

Sources fetched 2026-12-29: git-scm.com/docs git-reset, gitcli, git-rev-parse, git-update-index; git/git `master`
`builtin/reset.c` and `unpack-trees.c` (raw.githubusercontent.com); docs.python.org/3/library/subprocess.html. No MCP
documentation server covers git or Python. Scope: the iteration-03 delta and its fix sites (D4 step 4, the restore
paragraph and its failure hint, § Data flow `rollback`, the AC-3.3 test plan line, the Residuals line on
`assume-unchanged`).

## Iteration-02 findings

- BP-B2 — resolved. Step 4 now reads `H` through `rev-parse --verify --quiet HEAD`, the restore runs
  `git reset --hard --quiet H --`, § Data flow says "resets to `H`, the `HEAD` step 4 read", and the AC-3.3 plan and
  the traceability row add the post-commit hook that outlasts the bound. Checked against the source:
  `builtin/reset.c` `parse_args` lists the form "git reset [-opts] <tree> -- [<paths>...]" and, for
  `argv[1]` equal to `--`, sets `rev = argv[0]` with no `verify_non_filename` call, so a file named `HEAD` or named
  like the id no longer matters; with nothing after `--` the pathspec is empty, so `cmd_reset`'s
  `if (pathspec.nr) { ... die(_("Cannot do %s reset with paths.") ...` does not fire and `if (!pathspec.nr)
  remove_branch_state(the_repository, 0);` still runs (the `REVERT_HEAD` removal the design cites). gitcli: an
  ambiguous argument "can be disambiguated by placing `--` before or after it", "You can say `git diff HEAD --` to
  ask for the latter". git-scm.com git-reset `--hard`: "Tracked files not in <commit> are removed so that the working
  tree matches <commit>. Update the index to match the new `HEAD`", so resetting to `H` also moves the branch back off
  a rollback commit a timed-out post-commit hook left behind. The bound's mechanics hold for the engine's runner:
  `IsolatedGit._spawned` calls `subprocess.run(..., timeout=timeout)` with both streams to temporary files, and
  docs.python.org: "If the timeout expires, the child process will be killed and waited for. The TimeoutExpired
  exception will be re-raised after the child process has terminated", which `IsolatedGit.run` turns into
  `GitCallError` (`except subprocess.TimeoutExpired`), so the restore runs on that path as step 9 states.
- BP-C2 — resolved. Step 4 now states that `resolve_commit` returns None when `rev-parse --verify --quiet` exits 1 and
  raises `GitCallError` on any other non-zero status, the verb refusing on None and `release_commit` raising on it.
  git-scm.com git-rev-parse `--quiet`: "Do not output an error message if the first argument is not a valid object
  name; instead exit with non-zero status silently"; the exit value 1 is `die_no_single_rev`'s `if (quiet) exit(1);`
  (iteration 02). This matches `CacheGit.on_main`'s mapping of `merge-base` (`ANCESTOR_YES`, `ANCESTOR_NO`, any other
  status raises), and `M^2` on a commit with one parent now reaches the refused status, not the error status.
  `release_commit` today raises through `cache.check` on every non-zero status, so raising on None keeps its
  exception type.

## Changed text checked and consistent with the documentation

- The restore-failure hint, "`git reset --hard --quiet H --`, `H` written in full, discards once the named cause is
  removed": git-reset `--hard` "Overwrite all files and directories with the version from <commit>", and the full id
  `rev-parse --verify` emits ("emit it to the standard output") is unambiguous under `--`. The hint names the same
  command the verb runs, so an operator repeats exactly the restore that failed.
- The Residuals line and the restore paragraph on `assume-unchanged`: `unpack-trees.c` `oneway_merge`, the reset path,
  compares an unchanged entry with `ie_match_stat(..., CE_MATCH_IGNORE_VALID|CE_MATCH_IGNORE_SKIP_WORKTREE)` and sets
  `CE_UPDATE` on a difference, so `reset --hard` does rewrite a locally edited `assume-unchanged` entry, as the design
  says. git-scm.com git-update-index NOTES: using these bits to ignore changes to tracked files "does not work as
  expected", "Git does not provide a way to ignore changes to tracked files", which the design's paraphrase "the bits
  do not protect local changes" states correctly.
- The githooks quotation in the restore paragraph (post-commit "is invoked after a commit is made") is the one
  iteration 02 verified.

## New findings

None.

Verdict: CLEAN (0 A, 0 B)
