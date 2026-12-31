# Best-practice review — iteration 02 (design, delta mode)

Sources fetched 2026-12-29: git-scm.com/docs (git-reset, git-revert, githooks, git-rev-parse, git-merge-base,
git-cat-file, git), the git/git `master` sources on GitHub (`builtin/reset.c`, `branch.c`, `sequencer.c`,
`builtin/rev-parse.c`), docs.python.org subprocess. No MCP documentation server covers git or Python.

## Iteration-01 findings

- BP-B1 — resolved. D4 restores with `git reset --hard --quiet HEAD`; git-scm.com git-reset: `--hard` "Tracked files
  not in <commit> are removed so that the working tree matches <commit>. Update the index to match the new `HEAD`";
  example "Undo a merge or pull": "`git reset --hard` which is a synonym for `git reset --hard HEAD` clears the mess
  from the index file and the working tree". `REVERT_HEAD` removal confirmed: `builtin/reset.c` `if (!pathspec.nr)
  remove_branch_state(...)` → `branch.c` `remove_branch_state` → `sequencer.c` `sequencer_post_commit_cleanup`
  deletes `REVERT_HEAD`. Step 7, § Components (`restore_head`) and the tests (a failing `git add`) carry the edit.
- BP-C1 — resolved. Step 7 runs `git revert --no-commit --no-rerere-autoupdate -m 1 M`; git-scm.com git-revert:
  "`--no-rerere-autoupdate` is a good way to double-check what git-rerere did and catch potential mismerges".
- BP-D1 — resolved (§ The message).

Checked and consistent with the documentation: `merge-base --is-ancestor` behind `IsolatedGit.is_ancestor` (git-scm.com
git-merge-base: "exit with status 0 if true, or with status 1 if not. Errors are signaled by a non-zero status that is
not 1", as `CacheGit.on_main` maps it); `cat-file --batch` behind `IsolatedGit.read_objects` ("By default, the whole
line is considered as an object, as if it were fed to git-rev-parse"; "`<object> SP missing LF`"); the residual's
`GIT_NO_LAZY_FETCH` (git-scm.com git: "tells Git not to lazily fetch missing objects from the promisor remote on
demand").

## New findings

### BP-B2 — the restore resets to `HEAD`, which names the rollback commit when the commit's bound expires after git made it
Severity: B
Location: design.md § D4 "Steps" (the paragraph "A failure in steps 7 to 9 ..." and step 9)
Defect: Step 9 bounds `git commit` by `COMMIT_TIMEOUT_SECONDS`; githooks: post-commit "is invoked after a commit is
  made" and "cannot affect the outcome of `git` `commit`"; Python subprocess: "If the timeout expires, the child
  process will be killed and waited for"; `IsolatedGit.run` turns `subprocess.TimeoutExpired` into `GitCallError`. A
  post-commit hook that outlasts the bound therefore fails step 9 after `HEAD` moved to the rollback commit, and
  `git reset --hard --quiet HEAD` resets to that commit: the verb exits with the error status, the restore succeeds,
  and the rollback commit stays on the branch. Separately, `HEAD` as the bare argument dies when the project root
  holds a file named `HEAD`: `builtin/reset.c` `parse_args` calls `verify_non_filename` on a revision given without
  `--`.
Material-because: AC-3.3 "Any failure after the revert began SHALL leave them as they were too, with the error
  status": here the error status is given and `HEAD` is not as it was.
Proposed-edit: in step 4, after "gives the full id `M`.", insert "`IsolatedGit.resolve_commit` of `HEAD` gives the full
  id `H`." In the restore paragraph, replace "runs `git reset --hard --quiet HEAD` before the error propagates" with
  "runs `git reset --hard --quiet H --` before the error propagates (a commit whose post-commit hook outlasts the bound
  has already moved `HEAD`: githooks, post-commit "is invoked after a commit is made")", and replace "and a hook that
  refuses the commit." with "a hook that refuses the commit, and a post-commit hook that outlasts the commit's bound
  (`HEAD` is `H` after it)." In § Data flow, replace "any failure resets to `HEAD` (D4)" with "any failure resets to
  the `HEAD` step 4 read (D4)".

### BP-C2 — `resolve_commit` must keep `rev-parse --verify --quiet`'s exit 1 apart from a failure
Severity: C
Location: design.md § D4 "Steps", step 4
Defect: Step 4 refuses a value that is no commit or no merge (`M^2`), so the shared `IsolatedGit.resolve_commit` must
  answer "no such object" for exit 1 (git-scm.com git-rev-parse `--quiet`: "exit with non-zero status silently";
  `builtin/rev-parse.c` `die_no_single_rev`: `if (quiet) exit(1);`) and raise for any other status. Today
  `commands.release_commit` raises on every non-zero status through `check`; a shared method written that way turns
  the "not a merge" refusal (22) into the error status (1).
Material-because: AC-3.3 — the refused status for "a commit that is not a merge `HEAD` contains".
Proposed-edit: after "which `commands.release_commit` and `CacheGit.on_main` now call." insert "`resolve_commit`
  returns None when `rev-parse --verify --quiet` exits 1 and raises `GitCallError` on any other non-zero status, as
  `on_main` maps `merge-base`; `release_commit` raises on None as it raises today."

Verdict: NOT-CLEAN (0 A, 1 B)
