# Spec review — iteration 01 (spec lane: completeness, consistency, traceability, testable EARS)

### B1 — AC-2.8 keeps the worktree on an escalation that AC-2.5 removes it on
Severity: B
Location: requirements.md § AC-2.8, § AC-2.5; design.md § C7 (§ 8.29 worktree bullet), § C4 (Non-negotiable 5), KT7
Defect: AC-2.5's failure path escalates and removes the worktree and its branch, while AC-2.8 says the close-out of every no-commit issue, "an escalation included", keeps both. The design carves out the exception only in the orchestrator section's Close-out row ("The only removal is PREPARE step 2's failure path"), and DL-014 keeps just the lock half of AC-2.8. § 8.29's bullet and non-negotiable 5, which KT7 pins with "escalation" and `KEPT_ITEMS`, state the keep with no exception. The Claude twin (`clients/claude/commands/work-issue.md` No-commit install block) says "a disclosure stop included" and never claims an escalation keeps the worktree.
Material-because: AC-2.5 and AC-2.8 contradict each other for the PREPARE-failure escalation, so no text can meet both, and the always-loaded steering would tell the agent the opposite of PREPARE step 2.
Proposed-edit: end AC-2.8 with "; the one exception is AC-2.5's failure path, which removes the worktree and its branch and keeps the local lock." In design § C7's § 8.29 worktree-bullet row and § C4's Non-negotiable 5 row, append "but for PREPARE's failure path, which removes a worktree the step could not install".

### B2 — The unchanged `/goal` sentence makes "closed" the goal of a no-commit session
Severity: B
Location: requirements.md § AC-5.8 (last sentence), § UB-1; design.md § C5 ("The `/goal` paragraph is unchanged"), KT11; DL-002 (d)
Defect: `continue-work.md` and PART 8A.5 keep recommending `/goal continue to work until the current issue is implemented and closed` in a no-commit install. kiro.dev/docs/cli/chat/goal/ states "The agent derives acceptance criteria from your goal statement" and "Marks the goal complete once all criteria pass", which contradicts DL-002 (d)'s ground (R2: "The Kiro `/goal` takes no completion condition"). The loop those texts recommend therefore works toward a close the session may not make. The Claude twin (`clients/claude/commands/auto-work.md`, "Belt and braces") names the no-commit end state in its `/goal`.
Material-because: AC-3.1 (the Kiro texts direct no close) and AC-5.1 (the session ends at the open pull request): the recommended goal loop's done criterion is the close.
Proposed-edit: make AC-5.8's last sentence read "The end state SHALL be held by the SESSION verdict and the run state; in a no-commit install the `/goal` sentence of `continue-work.md` and of PART 8A.5 SHALL name the end state `pull request open — target CI green` in place of `implemented and closed`." In UB-1, write "PART 8A.5's `/goal` sentence keeps its committed wording". § C5: the `/goal` paragraph gains that one no-commit clause. KT11 becomes: every `/goal` sentence in continue-work and 8A.5 keeps `implemented and closed` and holds `END_STATE` in a clause naming "no-commit install". Record it as a DL entry that supersedes DL-002 (d).

### C1 — AC-5.2 leaves a non-zero `get --disclosure` exit without a row (author point 2)
Severity: C
Location: requirements.md § AC-5.2; design.md § C2, the "PR step 3" row
Defect: `get --disclosure` prints `required`, `not-required` or `unasked`, or exits 1: `read_disclosure` raises `ModeRecordError` on any other member value (the `install_mode.py` docstring, FILES). AC-5.2 pushes only on `not-required`, so nothing leaks, but the exit-1 case has no row and no `AWAITING_USER` line. The Claude twin's block ends "Any other exit stops the step, its standard error quoted".
Proposed-edit: append to AC-5.2 and the PR step 3 row: "Any other exit: no push and no pull request; the step stops, its standard error quoted in the `AWAITING_USER` line."

### C2 — close-session Step 6 has no row value for an escalated issue with no pull request
Severity: C
Location: requirements.md § AC-5.7; design.md § C6, Step 6; Resolution 2
Defect: AC-5.7 fixes Step 6's row to `kept for open PR #<n>` or `kept: disclosure stop, no pull request`. But AC-2.8 and Resolution 2 also keep the worktree of an escalated issue that has no pull request (the ambiguous-issue path, a review or PROOF_GATE cap), and neither value fits that case.
Proposed-edit: in AC-5.7 and § C6 Step 6, add "or ✅ `kept: escalated, no pull request`".

### C3 — The orchestrator's `# Resume protocol` still routes a green pull request to QUEUE
Severity: C
Location: design.md § C2, the "QUEUE, HAND_OFF, MERGE_CLEANUP, RESOLVE" row
Defect: `clients/kiro/agents/issue-work-orchestrator.md` `# Resume protocol` says "PR green but not yet enqueued → resume at QUEUE", "merged but not cleaned → resume at MERGE_CLEANUP" and "returned … re-claim". The new section does not name these bullets, yet it says QUEUE and MERGE_CLEANUP are not run. C5 fixes only `continue-work.md`'s twin of them.
Proposed-edit: make that row read "QUEUE, HAND_OFF, MERGE_CLEANUP, RESOLVE, and the Resume protocol bullets that lead to them | Not run; a resumed open pull request goes to PR step 6's CI wait and its end state, as continue-work Step 4 says (AC-5.8)."

### C4 — Two criterion clauses have no pinned phrase
Severity: C
Location: design.md § Testing strategy, KT10 and KT5
Defect: KT10's section phrases miss two clauses of AC-5.6: "a sibling branch's open pull request does not hold the push" and the clause that QUEUE, HAND_OFF, MERGE_CLEANUP and RESOLVE are not run. The bare "not run" is already met by the PR step 5 row. KT5's failure path misses AC-2.5's "not on the issue" and "dispatch no delegate".
Proposed-edit: add "does not hold the push" and "QUEUE, HAND_OFF, MERGE_CLEANUP" to KT10's section phrases. Add "not on the issue" and "delegate" to KT5's failure-path phrases.

## Author's points

1. AC-2.5 against AC-2.8: confirmed as B1. Treating AC-2.5 as the single exception is the right reading, but it has to be stated in AC-2.8 and at every site that states the keep, not only in the section's Close-out row.
2. No branch for another `get --disclosure` answer: only a non-zero exit is possible. It causes no push, so it is C1.
3. The shell tool's `command` key: kiro.dev/docs/reference/built-in-tools/ names the tool `shell` (aliases `execute_bash`, `execute_cmd`) and no input key, which confirms the design's statement. KE3 builds its own payload, and AC-2.3 defines the payload itself, so the check does not depend on the key. Real Kiro sessions being gated is already in force (UB-4), outside this ask. The Residual is correctly placed; no finding.

NOT-CLEAN (0 A, 2 B)
