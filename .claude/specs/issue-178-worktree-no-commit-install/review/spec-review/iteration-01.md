# Spec review — iteration 01 (combined lens, tier M)

### B1 — The design departs from AC-2.3 and AC-6.2 instead of the ACs being restated
Severity: B
Location: requirements.md § AC-2.3, § AC-6.2; design.md § Deviations flagged 1 and 2
Defect: AC-2.3 requires "each file of the main checkout's `.claude/hooks/` and `.claude/rules/`" in the worktree with the main checkout's bytes, and AC-6.2 requires the step to write "no path outside the worktree". The design carries only untracked files (a tracked file there comes from `origin/<main>` with the branch's bytes), and it accepts the `scripts/__pycache__/` that CPython writes in the main checkout. Its oracles P-2.3 and P-6.2 test the narrower behaviour. If a target tracks a rule file whose bytes differ from `origin/<main>`, AC-2.3 cannot hold unless a tracked path is written, and AC-6.2 forbids that.
Material-because: AC-2.3 and AC-6.2 are contradicted by the design. A verification against the ACs as written fails on the behaviour the design builds.
Proposed-edit: AC-2.3 becomes "… each file of the hidden install under `.claude/hooks/` and `.claude/rules/` (a file there the main checkout does not track), and each path `install_mode.hidden_paths` lists under `scripts/` for the main checkout, SHALL be readable …". At the end of AC-6.2, add ", Python caches (`__pycache__/`) excepted". Delete design.md Deviations flagged 1 and 2.

### B2 — T3's oracle cannot pass on two of the six teardown passages D7 writes
Severity: B
Location: design.md § Correctness Properties P-7.1; § D7 "Teardowns (AC-7.1)"
Defect: P-7.1 requires each teardown passage to hold `git worktree remove` and the carried-install clause. D7 adds a clause to each passage and states "no command is added or changed". Two passages do not contain `git worktree remove`: `work-issue.md` "Escalation and the ambiguous-issue path" ("tear down the worktree venv and remove the worktree") and `## HAND_OFF` step 4 ("Clean up as MERGE_CLEANUP step 2 (… venv first; worktree; local branch)"). With D7's text in place, T3 is red. It can only go green by adding a command, which D7 forbids, or by weakening the test.
Material-because: AC-7.1 is not testable as specified: its oracle contradicts the texts the design fixes.
Proposed-edit: P-7.1 becomes "Each teardown passage holds the carried-install clause. The `/work-issue` close-out, `## MERGE_CLEANUP` step 2 and `/close-session` Step 6 also hold `git worktree remove`, and `## HAND_OFF` step 4 holds `MERGE_CLEANUP step 2`."

### B3 — E3 runs `git status` before the AC-6.2 snapshot of every file outside the worktree
Severity: B
Location: design.md § Testing Strategy, End to end, E3; § P-6.2
Defect: E3 checks "the worktree's status is empty (AC-2.2)" before it compares "every file outside the worktree" with the "before" half. The worktree's index (`<common>/worktrees/issue-7/index`) lies outside the worktree. git-scm.com/docs/git-status ("BACKGROUND REFRESH") says: "By default, git status will automatically refresh the index … and writing out the result". The index that `git worktree add` just wrote has racily clean entries, so that status call rewrites it. AC-6.2's assertion then fails even when the step is correct. The step itself runs only `rev-parse`, `worktree list` and `ls-files`, and none of these writes the index.
Material-because: AC-5.1 (assert AC-6.2) — as specified, the end-to-end check is red on a correct step on both runners of AC-5.2.
Proposed-edit: In E3, put the AC-6.2 comparison ("the worktree's tracked files with their bytes and every file outside the worktree, `__pycache__/` excepted, equal the 'before' half") directly after "`worktree-install` … exits 0 (AC-1.3)" and before any other git call. Then follow with "the worktree's status is empty (AC-2.2)" and the P-6.1 check.

### C1 — P-1.1's "precedes every other command of the passage" is false for Step 3's fetch
Severity: C
Location: design.md § P-1.1; § Text (T1)
Defect: The cut from `**Step 3:` to `**Step 4:` starts with `git fetch origin --prune --no-auto-gc`, which comes before the add. Read literally, the oracle fails on the text D7 writes.
Proposed-edit: "… the step's command follows the `git worktree add` command and precedes every command the passage names after it …".

### C2 — The PREPARE site puts the step after the `WORKTREE`/`BRANCH` record; `/work-issue` puts it before
Severity: C
Location: design.md § D7, Sites, `## PREPARE` step 2
Defect: D7 says the step's text is "the same in both creation sites … directly after the `git worktree add` command", and Step 3 puts it before the record bullet. In PREPARE, "the same sentences at the end of step 2" puts it after "Resolve and record the ABSOLUTE worktree path as `WORKTREE` … (and in your registry entry)". If the step fails there, `WORKTREE` is left recorded for a worktree that the failure path removes.
Proposed-edit: "`## PREPARE` step 2: the same sentences directly after the `git worktree add …` command sentence, before 'Resolve and record'; step 3 (the venv) follows; no step is renumbered".

### C3 — The shared readers raise companion classes, not the classes in Error handling
Severity: C
Location: design.md § D1 (the shared readers' `command` keyword); § Error handling
Defect: Error handling describes the verb's errors as `WorktreeInstallError` subclasses. The readers D1 shares raise other classes, though: `CheckoutWalk._names` raises `CompanionBindRefusalError`, and `_tracked` and `_working_trees` raise `CompanionGitError`. The keyword changes only the message. Exit 1 is unaffected because `main` catches `InstallModeError`. A unit test that asserts a `Worktree*` class on a reader failure would be wrong.
Proposed-edit: Add to D1: "the shared readers keep their exception classes; only the verb named in their messages changes".

### D1 — Cross-references
Severity: D
Location: design.md § D1 step 1; header "Inputs"
Defect: D1 step 1 cites "D5 refusals R1 to R3", but the R-list is under `## Error handling`. The design's inputs list "DL-001 to DL-006", but the design's own decisions are DL-007 to DL-014.
Proposed-edit: "(Error handling, refusals R1 to R3)"; "DL-001 to DL-014".

Verified with no finding: the launcher's `gitdir:`/`commondir` resolution for a linked worktree (`hooks.LAUNCHER`); `_local_settings_root` (Linux uses the main checkout's file, Windows the worktree's); the selftest path through `_hooks_start_line` and `local_registration_check`; spec-tdd-gate's "forbidden" block; `WORKTREE_ADD_RE` against the step's command; `check_clean_worktree` (`--untracked-files=normal`, no `--ignored`); `write_atomically` creating parents; `str(scoped.resolve())`; `install_mode.py` shipped to every install (Part 5.3); `github_wrapper.GIT_CONFIG_FILE`; the read-through of agents, commands and skills (code.claude.com/docs/en/worktrees).

Verdict: NOT-READY (0 A, 3 B; A+B = 3)
