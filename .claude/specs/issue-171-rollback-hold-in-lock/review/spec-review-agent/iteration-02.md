# spec-review-agent — design review iteration 02 (delta), issue #171

## Iteration-01 findings

- B1 — resolved. UB-1 carries the proposed text; D3's order (step 2 before `_is_kept`) and the `file` placement now agree with it.
- B2 — resolved. UB-4 names `plan`/`apply` without `--rollback`, `verify --offline`, `status`, and `verify` but for AC-4.1's line.
- C1 — resolved. AC-4.1 ends "or with the error status when the release half of `verify` fails", matching D7 "The lines".
- C2 — resolved. UB-3 drops "creates"; Correctness UB-3 compares every listed ref and its object.
- C3 — resolved. D4 moves `checked_project_git` to `Command`; it uses only `self.root`, `ProjectGit` and `MESSAGE_NOT_TOP_LEVEL` (`commands.ReleaseCommand.checked_project_git`), so it moves unchanged.
- C4 — resolved by the merged BP-B1 edit: the restore is `git reset --hard --quiet HEAD`, and AC-3.3 names the failing-restore case. Verified: git/git `builtin/reset.c` runs `remove_branch_state` when `!pathspec.nr`, and `branch.c` `remove_branch_state` calls `sequencer_post_commit_cleanup`; the `--hard` path skips `die_if_unmerged_cache`.
- C5 — resolved by the merged TA-B3 edit; see the new C2 below for a defect in the new oracle.
- C6 — resolved. AC-2.1 adds the mode condition; D3 places the hold "after the mode and landed checks", which is `file_step`'s order (`UPDATE_MODE_OFF` → `OFF_OUTCOME`, then `trunk_installed_tag` → `EXIT_LANDED`, then `make_forge`).
- C7 — resolved. design.md `## Residuals` names the unpinned rollback paragraph.
- D1 — resolved ("no assertion removed or relaxed").
- D2 — resolved (`test_render_is_byte_stable` exists in `test_framework_installer_lock.py`).
- D3 — resolved (the helper takes the calling verb's text; `apply`'s unchanged).
- D4 — resolved (step 5 compares with "the lock step 2 read").

New code claims of the delta, verified: `ProjectGit.status` already runs `STATUS_PORCELAIN` with `--untracked-files=normal`, so the shared helper changes nothing for `apply` (UB-4 holds); `git.TAGS_PREFIX = framework_update_check.TAGS_PREFIX` is the cited precedent and `lock.LOCK_PATH` is a `str` today; `release_tag_key` matches `[0-9]+` under `re.ASCII` and calls `int` on the counter, so the `ValueError` clauses of D1, D2, D4 step 5 and D7 name a real path; `ReleaseError` is raised only by the layout and release readers, so dropping it from `RollbackCommand.refusals` is correct; `ReportEntry(word, path)`, `fx.GIT_DIR_OPTION = "--git-dir="`, `GitCall.option_value`, `origin_uses`, `repository_state`, `fx.snapshot`, `fx.INSTALLED`, `OLDER_TAG`/`NEWER_TAG` (`v2000.01.02`/`v2000.01.03`, both older than `v2000.01.03.1`) and `harness.forge.operations()` all exist; a listed `run_check` starts `rev-parse --git-common-dir` and one `ls-remote` (`common_git_dir`, `_run_listing`); `read_settings` for the update namespace starts no process; no update step and no pipeline runs `verify` without `--offline` (`run_checks.FRAMEWORK_VERIFY_ARGS`, `prompts/update.txt`).

## New findings

### C1 — The restore resets to the symbolic `HEAD`, which a recorded-then-timed-out commit has already moved
Severity: C
Location: design.md § D4, the paragraph after step 10
Defect: `git commit` runs the post-commit hook after the commit is recorded (githooks, post-commit: "invoked after a commit is made"), and `IsolatedGit.run` raises `GitCallError` on `subprocess.TimeoutExpired`. So a post-commit hook that outlasts `COMMIT_TIMEOUT_SECONDS` makes step 9 fail with the new commit already on the branch, and `git reset --hard --quiet HEAD` then keeps it. That contradicts "so `HEAD`, the index and the working tree are as they were (AC-3.3)".
Proposed-edit: "A failure in steps 7 to 9 … runs `git reset --hard --quiet <H>`, `H` being the full id `rev-parse --verify HEAD` gives at step 6, before the error propagates, …"

### C2 — The AC-4.3 oracle counts through `record.inputs`, which lists each call twice
Severity: C
Location: design.md § Correctness Properties AC-4.3
Defect: `framework_installer_fixtures.recording_processes` records a `subprocess.run` call in `runs` and the `Popen` it starts in `processes`, and `ProcessRecord.inputs` returns the standard input of both. So one `cat-file --batch` gives two entries, and "exactly one … (`record.inputs(command="cat-file")`)" fails against a correct implementation. The precedent `test_framework_installer_git.py` dedupes with `set(fed)`.
Proposed-edit: "exactly one of `record.git_commands(command="cat-file")` carries standard input naming `HEAD^1:config/framework-lock.json`; it is `cat-file --batch`, …"

### D1 — Data flow says "from step 7 on", D4 says steps 7 to 9
Severity: D
Location: design.md § Data flow `rollback`
Defect: Step 10 runs after the commit, and D4 limits the restore to failures in steps 7 to 9.
Proposed-edit: "From step 7 on, any failure resets to `HEAD` (D4)." → "A failure in steps 7 to 9 resets to `HEAD` (D4)."

CLEAN
