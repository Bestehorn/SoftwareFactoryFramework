# Best-practice review — iteration 01 (design, whole artefact)

Sources fetched 2026-12-29: git-scm.com/docs and the git/git `master` sources on GitHub; actions/checkout README.
No MCP documentation server covers git, Python or actions/checkout.

### BP-B1 — `git revert --abort` cannot restore the tree once step 8 has written a lock file it has not staged
Severity: B
Location: design.md § D4 "Steps" (step 7, step 8 and the paragraph "A failure in steps 7 to 9 ..."); § Components
  `framework_installer/git.py` (`abort_revert`)
Defect: A single-commit revert keeps no sequencer state, so `git revert --abort` runs `git reset --merge HEAD`
  (git/git `sequencer.c`: `sequencer_rollback` → `rollback_single_pick` → `reset_merge`, "strvec_pushl(&cmd.args,
  "reset", "--merge", NULL)"). git refuses `--merge` when the working tree, the index and `HEAD` all differ for a path
  (https://git-scm.com/docs/git-reset, DISCUSSION: "A B C C ... --merge (disallowed)"; "If a file that is different
  between <commit> and the index has unstaged changes, reset is aborted"). After a clean revert, that is the state of
  a lock file: the revert staged the first parent's lock, step 8 wrote the held lock, and `git add` had not run
  because the second write or the `git add` itself failed. A pre-commit hook that rewrites a staged path and then
  exits non-zero leaves the same state at step 9.
Material-because: AC-3.3 "Any failure after the revert began SHALL leave them as they were too": in these failures
  the abort exits non-zero and leaves the revert staged, `REVERT_HEAD` set and the lock files rewritten.
Proposed-edit: replace the paragraph "A failure in steps 7 to 9, a refused hook included, runs `git revert --abort`
  before the error propagates, so `HEAD`, the index and the working tree are as they were (AC-3.3). git-scm.com
  git-revert: `--no-commit` "applies ... does not make the commits"; `--abort` "Cancel the operation and return to the
  pre-sequence state". The tests exercise both a clean and a conflicting revert." with:
  "A failure in steps 7 to 9, a refused hook included, runs `git reset --hard --quiet HEAD` before the error
  propagates, so `HEAD`, the index and the working tree are as they were (AC-3.3). Step 6 proved
  `status --porcelain --untracked-files=normal` empty, so the reset discards only what the verb wrote, and a `reset`
  without a path deletes `REVERT_HEAD` (git/git `builtin/reset.c`, `remove_branch_state`). `git revert --abort` is not
  used: for one commit it is `git reset --merge`, which git refuses for a lock file written and not yet staged
  (git-scm.com git-reset, DISCUSSION). git-scm.com git-revert: `--no-commit` "applies the changes necessary to revert
  the named commits to your working tree and the index, but does not make the commits". The tests exercise a clean
  and a conflicting revert, and a `git add` that fails after a clean revert."
  In step 7, replace "`git revert --abort` runs, and the refusal names the paths" with "the restore below runs, and
  the refusal names the paths". In § Components, replace `abort_revert` with `restore_head`.

### BP-C1 — a rerere auto-update hides a conflict outside the locks from the unmerged-path check
Severity: C
Location: design.md § D4 "Steps", step 7
Defect: With `rerere.enabled` and `rerere.autoUpdate` set in a project, rerere stages its recorded resolution, so
  the path is no longer unmerged, `git diff --name-only --diff-filter=U -z` does not list it, and the refusal of a
  conflict outside the two lock files does not fire. https://git-scm.com/docs/git-revert: "`--no-rerere-autoupdate`
  is a good way to double-check what git-rerere did and catch potential mismerges, before committing the result to
  the index with a separate git-add".
Material-because: wrong-behaviour — the verb commits a resolution of a framework file that AC-3.3's last bullet
  means to refuse.
Proposed-edit: in step 7, replace "`git revert --no-commit -m 1 M`" with "`git revert --no-commit
  --no-rerere-autoupdate -m 1 M`".

### BP-D1 — the commit body is not git's own wording
Severity: D
Location: design.md § D4 "The message"
Defect: git writes the merge body with a line break after "reversing" (git/git `sequencer.c`:
  `", reversing\nchanges made to "`), but the design calls its one-line body "git revert's own body for a merge".
Proposed-edit: replace "(git revert's own body for a merge)" with "(the sentence git revert writes for a merge, on
  one line)".

Verdict: NOT-CLEAN (0 A, 1 B)
