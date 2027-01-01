# Spec review — iteration 01 — lane spec-review (issue #172, tier M)

### A1 — The `call` refusal breaks the companion creation of #174
Severity: A
Location: requirements.md § Glossary "Refused verb" (the `call` clause); design.md § C3 step 1
Defect: `prompts/setup-claude.txt` Rule 9 asks its question "only to a `no-commit` answer" and creates a new companion "by the wrapper run from the target root" with `call repos/create-for-authenticated-user`, `call repos/create-in-org` (GitHub) and `call tenant-scale#create-a-project` (GitLab). All three are POST records, and Rule 6 has recorded the mode "before any other write". The clause "`call` of a record that is not a read record, except GitLab `ai-coding#update-a-merge-request`" makes each of them exit 2.
Material-because: regression. The Recommended companion answer of every no-commit install fails, and the refused write is a repository creation, which is neither a tracker write nor a landing (the ask).
Proposed-edit: Glossary and C3 step 1: "… except GitLab `ai-coding#update-a-merge-request` and the companion creations `repos/create-for-authenticated-user`, `repos/create-in-org` and `tenant-scale#create-a-project`". In § Correctness Properties AC-1.1, name these three among the records that are sent.

### B1 — The orchestrator mapping names the wrong PR steps and gives a loop no next iteration
Severity: B
Location: design.md § C5 `issue-work-orchestrator.md` (the PR step and QUEUE…RESOLVE bullets); requirements.md AC-5.2; decision-log DL-009
Defect: In the orchestrator, PR step 5 is "`merge: direct` only — approve + merge" and PR step 6 is the CI wait, which ends in "QUEUE …, merge and HAND_OFF …, or merge and go to MERGE_CLEANUP". The design says "PR step 5 is replaced by the CI wait" and leaves step 6 routing to those phases. RESOLVE is the step that "immediately continue[s] to the next iteration", and DONE is reached only "when SELECT finds no … open issue it can take". With RESOLVE not run and "DONE ends at the end state", an `/auto-work` loop ends after its first issue. AC-5.2 (`Phase: DONE` once the runs are green) makes the same demand. DL-009 says "the lock stops re-selection", but SELECT step 1 discards only a lock "held by another run" that is LIVE. Step 3 knows only a live owner or a dead/stale one, and stale reclaim requires that "the worktree's `.git` pointer no longer resolves", which a kept worktree never satisfies. So a kept lock of an ended run has no defined branch.
Material-because: wrong-behaviour. A loop stops after one issue, or re-selects the open, unclaimed issue X (issue AC-5, AC-2).
Proposed-edit: C5 orchestrator: "PR step 5 is not run; PR step 6's wait is the CI wait of the head, and step 6 ends at the end state instead of QUEUE, HAND_OFF or MERGE_CLEANUP. A single-issue run then ends; a loop marks X `pull request open` in `issue_queue.md`, keeps the worktree, branches and lock, and continues at refresh → LOAD_ISSUES. SELECT steps 1 and 3 skip an issue whose `.locks/issue-<N>.lock` exists, whatever its owner's state." AC-5.2: "… appends `Phase: DONE` and `Status: COMPLETED` when the run is a single-issue run …".

### B2 — The `required` refusal contradicts AC-6.4
Severity: B
Location: requirements.md AC-6.4; design.md § C3 step 4; § Correctness Properties AC-6.4
Defect: AC-6.4 requires "a line naming the answer and the `set` command that records it" for every answer other than `not-required`. The `required` message in C3 ("this clone records that the target requires a disclosure …: the operator discloses and opens this pull request by hand") names no `set` command. `test_required_and_unasked_refuse_naming_the_answer` asserts only the answer. AC-6.5 names the `set` command "for `unasked`" only, so AC-6.4 and AC-6.5 disagree.
Material-because: AC-6.4. Either the criterion is untested or the designed text fails it.
Proposed-edit: AC-6.4: "… with a line naming the answer and, for `unasked`, the `set` command that records it …". This matches AC-6.5 and the C3 text, and the test then asserts both clauses.

### B3 — The disclosure stop's close-out pushes the branch AC-6.5 keeps local
Severity: B
Location: requirements.md AC-5.5; design.md § C5 `work-issue.md` close-out bullet
Defect: For `required` and `unasked`, AC-6.5 says the session "pushes nothing and opens no pull request". AC-5.5 and the close-out bullet cover only "a no-commit issue whose pull request is open". The stopped issue therefore falls under the standard Step 8 close-out: "nothing unpushed (… `log origin/<branch>..HEAD` empty — otherwise push, never discard)". That pushes the branch to a target that requires a disclosure (#166 decision 5, DL-010).
Material-because: security. The branch reaches the target before the operator discloses.
Proposed-edit: AC-5.5 and the close-out bullet: "the close-out of a no-commit issue keeps its worktree, its local branch, its remote branch where one exists and its local lock, pushes nothing, and deletes its run watchdog".

## C — Improvements

- C1 UB-5 / C3 "test marker's refusal runs before this one": in `github_wrapper.main`, `_bind_framework_root`, `_load_token` and `_detect_repo` refuse before `_refuse_unless_ephemeral`. So UB-5's "before any other refusal of the wrappers" is false today. Restate it as "before the no-commit refusal".
- C2 AC-5.3 "a run that concludes otherwise is fixed as Step 7 fixes a red run": `ci.cmd_wait_run` exits 10 for every conclusion but `success`, so a `skipped`, `neutral` or `cancelled` run goes to a red-run fix that has no failed job. State which conclusions count as passed and which get the `blocked` row.
- C3 AC-5.4 "reads neither delivery setting" vs work-issue Step 7: its first bullet reads `delivery.merge` and `delivery.verification`, and the sibling reaction branches on `merge:`. The block should name Step 7's first bullet as not run, and say which sibling reaction applies.
- C4 AC-4.1 "every untracked path … covered": this says nothing of tracked changes. Restate as "no tracked path changed and every untracked path covered by the exclude file".
- C5 design.md § Security "Input", "an ID resolves to the same record in both": GitLab `call` resolves with `registry.lookup(operation_id=…, endpoint=endpoint)`, so the refusal must resolve with the call's `--endpoint`. Say so in C3 step 1. GitHub `call` has no `--endpoint`.
- C6 The work-issue block routes notes for "Steps 4 to 6" only, but Step 7 posts the sibling note and the hold note (AC-1.4: every note). Say "Steps 4 to 7".
- C7 `continue-work.md` Step 5, "PR green but not yet enqueued → QUEUE", and its "re-claim, fix, re-enqueue" are not named among the C5 overrides. A resumed no-commit run reaches QUEUE.
- C8 PROOF_GATE's evidence source in the no-commit mode is not stated. The #166 decision comment names "local runs in stage 1 … that local verdict is this child's evidence".
- C9 C5 notes written to `resume_state.md` should carry no `Name: value` line other than `AWAITING_USER` (agent-state-convention §1b).

## D — Nits

- D1 design.md § E2E step 7, "Runs `set --disclosure required`": `install_mode` `set` requires `--mode`. Write `set --mode no-commit --disclosure required`.
- D2 UB-7 omits the guard's "anchored" match and its "unless the upstream already holds it" exception, so it restates #176 loosely.

## Residuals

- Rule 8's rows "skipped: #172" (Part 7, 7.1, items 5b and 14) are unchanged by UB-6. This is already recorded in design.md § Residuals.

Verdict: NOT-READY — 1 A, 3 B (NOT-CLEAN (1 A, 3 B))
