# Test architect — design review, iteration 03 (issue #92, delta)

## Iteration 2 findings

| Id | State | Evidence |
|---|---|---|
| TA2-1 | RESOLVED | § Correctness Properties AC-3.2 to AC-3.5, Holding: "exactly one fresh source and the other two outside the window: a fresh `last_heartbeat`; a fresh `resume_state.md` mtime; a fresh `workflow_state.md` mtime" |
| TA2-2 | RESOLVED | "Checkout (DL-008)" seeds a claimed run with its contract acknowledged and asserts `records itself as UNFINISHED` (the `gate_issue_loop` brake text) and no `FRAMEWORK REVISION` |
| TA2-3 | RESOLVED | § The fixture: "Every event of a scenario carries the `session_id` of its first session start" |
| TA2-4 | RESOLVED | scenario 2 names `.claude/agent-state/issue-work-orchestrator/.hook-decisions/<UTC date>.log`, the directory `hooklib.decision_log` writes |
| TA2-5 | RESOLVED | AC-2.4 property: "each section AC-2.4 lists holds P1's phrases and `live and not parked`"; §3 is not in AC-2.4's list, and "`MIGRATION.md` §3 holds the D2 sentence" |
| TA2-6 | RESOLVED | AC-4.4 property lists "already there" and "do nothing" |

## Findings

### TA3-1 — The parked cases leave the other run's `workflow_state.md` unstated, so AC-3.4's rule is half-tested
Severity: B
Location: design.md § Correctness Properties, AC-3.2 to AC-3.5, the preamble of `test_hold_while_another_run_is_live_and_unparked`
Defect: "its state records `Status: IN_PROGRESS` and a single-issue or loop `MODE`" does not say what `workflow_state.md` records; read as both files, the not-holding cases `Status: NOT_STARTED`, `Phase: DONE`, `Status: COMPLETED` and single-issue `Phase: HANDED_OFF` expect "not holding" where DL-012's rule gives "holds", and no case pairs a working `resume_state.md` with a released `workflow_state.md`, so an implementation that reads `workflow_state.md` in place of `resume_state.md` whenever it exists passes every case.
Material-because: AC-3.4 ("for each of its state files that exists"): `gate_session_register.run` seeds every run's `workflow_state.md` at `Status: NOT_STARTED`, which `run_is_released` releases (`status_is_idle`), so that implementation reads every working loop run as parked and AC-3.2's HOLD never occurs for one.
Proposed-edit: Replace "and its state records `Status: IN_PROGRESS` and a single-issue or loop `MODE`, unless the case says otherwise." with "its `resume_state.md` records `Status: IN_PROGRESS` and a single-issue or loop `MODE`, and its `workflow_state.md` is the one `gate_session_register` seeds (`Status: NOT_STARTED`), unless the case says otherwise; a field a case names is written to `resume_state.md`." In E2E scenario 2, replace "whose state records `Status: IN_PROGRESS`, a loop `MODE` and `Phase: FIX`" with "whose `resume_state.md` records `Status: IN_PROGRESS`, a loop `MODE` and `Phase: FIX`, beside the seeded `workflow_state.md`".

### TA3-2 — The single-run spec state cases test neither `Phase: PARKED`, the other host, nor the name
Severity: B
Location: design.md § Correctness Properties, AC-3.2 to AC-3.5, "The single-run spec state (DL-013)"
Defect: The cases vary only `SESSION_ID`, `Status: COMPLETED` and the mtime, under one host, and assert that the file holds without its name; an implementation that skips the `PARKED_PHASES` check on that file, reads only the session host's file, or names the run otherwise than `spec-conductor` passes them.
Material-because: AC-3.4: "Each host's single-run spec state ... SHALL hold as one run named `spec-conductor` while ... it does not record `Phase: PARKED`".
Proposed-edit: Replace "It does not hold when its `SESSION_ID` is the current session's, at `Status: COMPLETED`, or with its mtime outside the window." with "It holds as `("spec-conductor",)`, from `.claude` and, with the session on the Claude host, from `.kiro`. It does not hold when its `SESSION_ID` is the current session's, at `Status: COMPLETED`, at `Phase: PARKED`, or with its mtime outside the window."

### C findings
- TA3-3 (C) AC-4.1 to AC-4.3, the UNCHECKED case: "gives UNCHECKED and no refusal" does not check D6's "Neither writes an acknowledgement" (DL-011); an implementation that writes it on UNCHECKED never tells the run once git recovers. Edit: "gives UNCHECKED, no refusal and no `framework-ack-*` file".

Checked, no finding: `test_stop_gates.Freshness.build` registers only the current session and writes no `spec-conductor/workflow_state.md`, so its FOLLOW and key `NEW_FRAMEWORK` stand under DL-013. No E2E scenario writes a single-run spec state, and scenarios 1 and 5 carry no contract change, so DL-013 cannot turn them into HOLD. DL-012's command form: the AC-2.4 property's "every `merge --ff-only` reads `merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/`" covers `update.txt` step 9 and §3b, and `test_framework_settings_texts.STEP_9_FAST_FORWARD` (`merge --ff-only`) stays a substring. AC-3.5 re-check: "the current session's own entry" (default state, fresh, so a gate that does not skip it would hold), a single-run spec state whose `SESSION_ID` is the current session's (not holding), and one with no `SESSION_ID` line (holding) cover both sentences. DL-011: AC-2.2 asserts `could not be read`, AC-4.3 asserts UNCHECKED on a `merge-base` status other than 0 and 1.

`tasks.md` does not exist yet, so the wave order is not reviewed.

## Coverage

CP = § Correctness Properties in `test_framework_follow.py`; TX = `test/test_framework_follow_texts.py`; sN = E2E scenario N, collected by `testpaths` and run in the `ci.yml` `verify` job, `tests` leg; SG = the existing `test_stop_gates.py` case.

| Criterion | Tests | State |
|---|---|---|
| AC-1.1 | CP; s1 | COVERED |
| AC-1.2 | CP grid; s1 | COVERED |
| AC-1.3 | CP | COVERED |
| AC-1.4 | CP | COVERED |
| AC-1.5 | CP | COVERED |
| AC-2.1 | CP; s1 | COVERED |
| AC-2.2 | CP; s1, s5 | COVERED |
| AC-2.3 | CP parametrized; s1, s3, s5 | COVERED |
| AC-2.4 | TX | COVERED |
| AC-2.5 | TX | COVERED |
| AC-3.1 | CP | COVERED |
| AC-3.2 | CP; s2 | COVERED |
| AC-3.3 | CP | COVERED |
| AC-3.4 | CP; s2 | GAP (TA3-1, TA3-2) |
| AC-3.5 | CP | COVERED |
| AC-3.6 | CP; s2 | COVERED |
| AC-3.7 | TX | COVERED |
| AC-4.1 | CP; s4 | COVERED |
| AC-4.2 | CP; s3 | COVERED |
| AC-4.3 | CP | COVERED |
| AC-4.4 | CP; s3 | COVERED |
| AC-5.1 | CP; s5 | COVERED |
| AC-5.2 | CP; s1 to s4 | COVERED |
| AC-5.3 | TX | COVERED |
| AC-6.1 | s1 to s5 | COVERED |
| Glossary "Checkout" (DL-008) | CP | COVERED |
| UB-1 | CP | COVERED |
| UB-2 | CP; SG | COVERED |
| UB-3 | CP; SG; s1 | COVERED |
| UB-4 | CP; SG | COVERED |
| UB-5 | CP; s2 to s4 | COVERED |

NOT-READY — NOT-CLEAN (0 A, 2 B); 30 COVERED, 1 GAP.
