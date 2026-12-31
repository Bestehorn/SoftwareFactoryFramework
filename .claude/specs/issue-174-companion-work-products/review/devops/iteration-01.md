# DevOps / IaC review — design iteration 01 (issue #174)

### O1 — A bind re-run after a failed commit writes the record while the moved files are uncommitted
Severity: B
Location: design.md § D6 steps 3 to 5 and "Order and recovery"; § Error handling (failed `git add`/`commit` row)
Defect: After a step-5 failure ("no identity, a hook") the copies sit uncommitted in `P`. On the re-run each one is "the same bytes" and is not taken, nothing is seeded ("Where `P` has none"), and the runtime is skipped (`P` now holds `.claude/hooks/hooks.py`). So "Nothing taken → no commit", and step 7 then writes the record and deletes the target's copies.
Material-because: AC-1.2 (the record is "written once the moved work products are committed") and AC-5.1 ("committed") are contradicted on the recovery path the design names. The marker, the runtime and every moved spec but one are never committed later either, because `companion commit` takes only `--spec` and `MEMORY_PATHS`.
Proposed-edit: in step 3, "the same bytes → nothing copied but the path still planned, and a moved path is still deleted". In the Runtime row, "copied only when `P` holds no `.claude/hooks/hooks.py`; committed". In step 5, replace "over the seeded files, the runtime, the work products and the `target.json` files" with "over every planned path, the runtime, `.gitignore`, `.gitattributes` and the `target.json` files that `git -C P status --porcelain -- <path>` lists", and replace "Nothing taken → no commit" with "None listed → no commit".

### O2 — A failed fetch in `companion commit` exits 1 after the commit is made
Severity: B
Location: design.md § D7 step 6; § D5 exit statuses; § Error handling
Defect: D7 step 6 gives exit 3 only to "a merge or push that fails". Under D5 ("1 refused or failed"), a failed `git -C P fetch origin` (offline, no transport credential) therefore exits 1 after the commit, and Error handling calls exit 1 "nothing written". The bind's step 6 keeps any failure of the same sequence for exit 3.
Material-because: AC-3.1 requires a status of its own when integrating with `origin` fails after the commit. Here an offline session's commit is reported as a refusal, and D9 Step 5 handles only exits 0 and 3.
Proposed-edit: D7 step 6 "A fetch, merge or push that fails → exit 3, the commit kept (AC-3.1)."; Error-handling row "A failed fetch, a merge that stops, a rejected or failed push | exit 3, …".

### O3 — Exit 3 after a stopped merge is documented as transient, but it recurs at every later commit
Severity: B
Location: design.md § D9 table (`work-issue.md` Steps 5 and 6, the orchestrator's rows); § D5 exit status 3
Defect: A content conflict (the design's own test: "a conflicting map edit → exit 3"; the map and `config/framework.json` have no `merge=union` line, Part 9) is aborted. The next `companion commit` ("step 6 runs from its fetch") merges the same `refs/remotes/origin/<branch>` and stops again, every time. Yet D9 says "the commit rides the next companion commit", and D5's standard error carries only "the reason".
Material-because: wrong-behaviour. From the first conflict on, this clone's companion neither pushes nor receives the team's commits. Each session records the failure as deferred, and no message names the conflicting paths or how to resolve them.
Proposed-edit: D5 "3 (`EXIT_NOT_PUSHED`) committed, not pushed; standard error names the failed step and, for a stopped merge, every conflicting path and `git -C <companion> merge refs/remotes/origin/<branch>` as the merge to resolve before the next `companion commit`". D9 Step 5: "exit 3 after a failed fetch or push: the commit rides the next `companion commit`; after a stopped merge: its standard error quoted in the spec-approved note as an operator action, the stop recurring until the merge is resolved". Apply the same to Step 6 and the orchestrator's rows.

### O4 — A delete failure in D6 step 7 leaves the clone bound while setup reports stage 1
Severity: B
Location: design.md § D10 "The bind"; § Error handling ("A failure inside D6 step 7")
Defect: Step 7 writes the record before the deletes, and a failing delete exits 1. D10 treats every exit but 0 and 3 as "the install left at stage 1" and skips recomposing `CLAUDE.local.md`. Rule 9 is asked again only while `companion show` exits 10, which it no longer does once the record is written.
Material-because: AC-2.2. The root instructions of a bound clone never name the companion, so agents edit the map, lessons and ledger at target paths the bind emptied, while hooks and scripts act on the companion.
Proposed-edit: D10 "Exit 0, or 3 named in the report. Any other exit: where `companion show` then exits 10, Rule 9 stops with the bind's standard error quoted, the install left at stage 1; where it exits 0, the bind is run once more (D6 'Order and recovery') and the root instructions are recomposed as after exit 0, the report naming any path still left." Error-handling row: "exit 1; standard error names each path left in the target and `companion bind --path <checkout>`, the re-run that deletes them".

### O5 — Part 11 item 17 fails on the exit 3 that Rule 9 accepts
Severity: C
Location: design.md § D10 "Part 11 gains item 17"
Defect: Rule 9 accepts exit 3, but item 17 requires `HEAD` to be the commit of `refs/remotes/origin/<branch>`. That never holds after an unpushed bind, and for a new empty companion that ref does not exist.
Proposed-edit: "its `HEAD` is the commit of `refs/remotes/origin/<branch>`, unless the bind exited 3, as the report names;".

### O6 — `git merge --abort` fails when the merge refused at its pre-merge check
Severity: C
Location: design.md § D7 step 6 ("a merge that stops is aborted")
Defect: When local changes overlap, a merge "will stop without doing anything", and `--abort` "is equivalent to `git reset --merge` when `MERGE_HEAD` is present" (git-scm.com/docs/git-merge). With no `MERGE_HEAD`, git 2.53 answers `fatal: There is no merge to abort (MERGE_HEAD missing).` (exit 128), and that is the stop a shared, dirty checkout produces.
Proposed-edit: "a merge that stops with `MERGE_HEAD` present is aborted (`git merge --abort`)".

### O7 — The network git calls keep git's credential prompt
Severity: C
Location: design.md § Security considerations "Input"; § D7 step 6
Defect: `fetch` and `push` run with `isolated_git_env()`, which keeps any askpass program and the terminal prompt. The update check's network call instead uses `framework_update_check.listing_env()` ("terminal prompt off") with standard input closed (`_run_listing`).
Proposed-edit: "…and a timeout, the `fetch` and `push` with `framework_update_check.listing_env()` and standard input closed, as `_run_listing` runs `ls-remote`; …".

## Checked, no finding
- CI: `installer-e2e` runs on `pull_request`, on `push` to main and on `workflow_dispatch`, with no paths filter, on Ubuntu and Windows with `fail-fast: false`, and it gates `report`. `pytest.ini` (`e2e_*.py`) collects the new module, so no workflow edit is needed. `templates/ci/` is not involved.
- E2E: automated and offline, no human step. Step 5's wrapper finds the moved credential but refuses at `_detect_repo` (a local-path `origin`) before any request.
- Lock: a kernel-released `flock`/`msvcrt` lock, so there is no stale lock after a crash. `suite_semaphore.py` ships Always.
- Exit 10 is informational (UB-2). Rollback: no unbind is a residual, not a defect. Every delete follows a companion commit (with O1), and stage 1 can be restored by hand. IaC/CDK: none.

NOT-CLEAN (0 A, 4 B)
A=0 B=4 C=3 D=0
Verdict: NOT-READY
