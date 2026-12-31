# DevOps / IaC review — design iteration 02 (issue #174, delta a5a72e9..e53e94d)

## Iteration-01 findings

- O1 resolved. D6 step 3 keeps a same-bytes path planned, the Runtime row commits independently of the copy, and
  step 5 commits what `git -C P status --porcelain` lists. A re-run after a failed commit therefore commits the
  untracked copies before step 7 records or deletes.
- O2 resolved. D7 step 6 says "A fetch, merge or push that fails → exit 3"; D5 maps it to `EXIT_NOT_PUSHED`, and so
  does the Error-handling row.
- O3 resolved. D5 names the merge to resolve and every conflicting path. D9 Steps 5 and 6 run the merge again and
  delegate the conflict to `code-merge-reviewer`, whose §3 ends with `merge --continue`. The following
  `companion commit` then finds `refs/remotes/origin/<branch>` an ancestor of `HEAD` and pushes. DL-017's choice over
  my operator-action text is accepted.
- O4 resolved. When `companion show` exits 0, D10 runs the bind again and then goes on as after exit 0 (local
  settings, root instructions). The Error-handling row names the paths left and the re-run. The second bind's step 1
  accepts the record naming the same checkout.
- O5 resolved. Item 17 excuses exit 3.
- O6 resolved. The merge is aborted only when `MERGE_HEAD` is present.
- O7 resolved. `framework_update_check.listing_env()` drops the askpass variables and sets `GIT_TERMINAL_PROMPT=0`,
  and the call runs with standard input closed, as `_run_listing` does.

## New findings

### O8 — D9's merge recovery runs outside `companion.lock`, and another session's failed commit then unstages its resolution
Severity: B
Location: design.md § D7 steps 5 and 6; § D9 (`work-issue.md` Step 5 row, DL-017); § Error handling
Defect: The texts DL-016 and DL-017 added meet here. D9 leaves a merge in progress in the shared companion checkout,
unlocked, for as long as `code-merge-reviewer` works. Meanwhile another session's `companion commit` (D9 Step 6 runs
one after every worktree commit) lists the conflicted memory path at step 5, stages it, and has its path-limited
commit refused. It then runs `git -C P reset -q -- <paths>`, which removes the resolution the reviewer staged.
Measured on git 2.53.0.windows.2: during a conflicted merge with the resolution staged, `git commit -F - -- map`
printed `fatal: cannot do a partial commit during a merge.` (exit 128). The following `git reset -q -- map` exited 0
with `MERGE_HEAD` still present, an empty `git diff --cached` and no `git ls-files -u` entries. `git merge --continue`
then committed a merge whose `map` was HEAD's side (`ours`), with the teammate's commit as its second parent.
Material-because: data-loss. The teammate's pushed change is dropped from the merge commit's tree, which the next
`companion commit` pushes. Because the history records that change as merged, no later merge restores it
(AC-3.1: "merge the commits the companion's `origin` holds").
Proposed-edit:
- D7 step 5, new first sentence: "Where `git -C P rev-parse -q --verify MERGE_HEAD` succeeds (a merge D9 is
  resolving), exit 1 naming the merge in progress; nothing is staged."
- D7 step 6: "a commit that fails unstages what the add staged (`git -C P reset -q -- <paths>`) unless `MERGE_HEAD`
  is present, and exits 1".
- Error handling, first row: "A refusal of D6 steps 1 to 3, of D7 steps 1 and 2, or D7 step 5's merge in progress".

### O9 — A merge git refuses before starting has no branch in D9, and the paths git names are not on standard error
Severity: C
Location: design.md § D5 exit status 3; § D9 (`work-issue.md` Step 5 row)
Defect: D7 step 6 makes a merge refused at git's pre-merge check exit 3, with no `MERGE_HEAD`.
- For that case, D5's standard error names only "the failed step". It drops the paths git lists. Measured, for an
  overlapping uncommitted change: `error: Your local changes to the following files would be overwritten by merge:`
  followed by the path, merge exit 1, no `MERGE_HEAD`.
- D9 handles only "a failed fetch or push" and "a stopped merge". Running this merge again refuses the same way and
  leaves `code-merge-reviewer` no conflict to resolve.
Proposed-edit:
- D5: "standard error names the failed step with git's folded standard error, and after a stopped merge …".
- D9 Step 5: "exit 3 after a failed fetch, a merge git refused before starting, or a failed push: the commit rides the
  next `companion commit`, the reason in the spec-approved note; …".

## Checked, no finding

- CI: § End-to-end check still runs `test/e2e_installer/e2e_companion.py` in `installer-e2e` on `ubuntu-latest` and
  `windows-latest`. `.github/workflows/ci.yml` `installer-e2e` has `os: [ubuntu-latest, windows-latest]` and
  `fail-fast: false`. No workflow edit is needed, and there is no human step.
- DL-016's unstage in a new, empty companion: on an unborn branch, `git add -- f` then `git reset -q -- f` exits 0
  and leaves `?? f` (git 2.53.0). A failed first commit of the bind therefore leaves nothing staged.
- The bind's second run on the O4 path plans the files left in the target as "the same bytes". Step 7's atomic write
  repeats the same record. The runtime is not copied again and is still committed where status lists it.
- The new D10 settings writes (`additionalDirectories`, the absolute deny rule) also run on the O4 path ("as after
  exit 0"). IaC/CDK: none.

NOT-CLEAN (0 A, 1 B)
A=0 B=1 C=1 D=0
Verdict: NOT-READY
