# Test architect — design review, iteration 02 (issue #92, delta)

## Iteration 1 findings

| Id | State | Evidence |
|---|---|---|
| TA1-1 | RESOLVED | E2E scenario 2 asserts `Nothing to do`, the run id, no `merge --ff-only`, then the `merge --ff-only` line; scenarios 3 and 4 assert `modified, staged or untracked here` and `HEAD is not an ancestor of`, all substrings of D6; § Correctness Properties AC-3.6 asserts `Nothing to do`. None of them occurs in `gate_reinject.CONTRACT`, and `src/hooks/REVISION_NOTICE.md` is past its `Valid-until: 2026-12-15`, so it is not delivered |
| TA1-2 | RESOLVED | AC-2.3 property parametrized over FOLLOW, BLOCKED and DIVERGED, with the `AWAITING_USER` instruction on the last two |
| TA1-3 | RESOLVED | AC-4.1 to AC-4.3: contract change plus live run with a local commit gives DIVERGED, with a modified touched path BLOCKED; a checkout that is not stale shows no `merge-base` or `diff` (the gate's own working-tree `status` is rightly not excluded) |
| TA1-4 | RESOLVED | AC-2.2, AC-5.2: the head with both tags for each verdict; E2E scenarios 2 to 4 assert the head |
| TA1-5 | RESOLVED | D10 and the AC-2.4 property list all four phrases, whitespace-normalized |
| TA1-6 | RESOLVED for `last_heartbeat` | Holding: "a fresh `last_heartbeat` with both state mtimes outside the window". The third source stays open: TA2-1 |
| TA1-7 | RESOLVED | scenario 1, last bullet; the strings are printed by `gate_reinject.run` and by `hooks.py` |
| TA1-8 | RESOLVED | AC-1.4 property |
| TA1-9 | RESOLVED | scenario 3 |
| TA1-10 | RESOLVED | § End-to-end check, "The baseline" |
| TA1-11 | RESOLVED | § Testing Strategy, "Unchanged" |
| TA1-12 | RESOLVED | D1 step 3, `_git_bytes` beside the unchanged `_git` |
| TA1-13 | RESOLVED | § End-to-end check, the sentence after scenario 5 |

Checked, no finding: the E2E Stop does reach FRAMEWORK FRESHNESS, because `gate_session_register.run` step 3 pre-acknowledges the contract and the appended `CURRENT_ISSUE: 1` is a claim. `test_stop_gates.Freshness` still gives FOLLOW and key `NEW_FRAMEWORK`: HEAD~1 is an ancestor of the trunk, the only changed files are untracked `.claude/agent-state/` files the trunk does not touch, and its one registry entry is the current session. `run_is_released` releases `NOT_STARTED` (`IDLE_STATUSES`), `DONE` and `COMPLETED` (`TERMINAL_PHASES`), as the not-holding cases expect.

## Findings

### TA2-1 — No holding case leaves `workflow_state.md` as the only fresh source
Severity: B
Location: design.md § Correctness Properties, AC-3.2 to AC-3.5, "Holding"
Defect: The cases isolate `last_heartbeat` but no case leaves the `workflow_state.md` mtime as the only fresh source. The `resume_state.md` case does not put `workflow_state.md` outside the window, and every seeded run has that file. So an implementation that ignores `workflow_state.md`, or that reads it in place of `resume_state.md`, passes every case.
Material-because: AC-3.3 names three sources of life. A spec run that writes only `workflow_state.md` would be read as dead, and the checkout would move under it.
Proposed-edit: Replace the first two Holding cases with "exactly one fresh source, the other two outside the window or absent: a fresh `last_heartbeat`; a fresh `resume_state.md` mtime; a fresh `workflow_state.md` mtime".

### TA2-2 — The linked-worktree loop-gate check passes with no run held
Severity: B
Location: design.md § Correctness Properties, "Checkout (DL-008)"
Defect: A `git worktree add` checkout carries none of the clone's untracked `.claude/agent-state/`. With no run seeded there, `gate_issue_loop.run` returns `allow` at its `UNREGISTERED` release, before FRAMEWORK FRESHNESS. So "no freshness refusal" and "no `merge-base` call" also hold for a loop gate that ignores `is_main_checkout`.
Material-because: Glossary "Checkout" (DL-008) says the loop gate never refuses on account of a release in a linked worktree. The false refusal that DO1-2 named would go untested.
Proposed-edit: "in a `git worktree add` checkout of a stale clone, with a run seeded there that has claimed work (`Status: IN_PROGRESS`, a `CURRENT_ISSUE`, its contract acknowledged), session start prints the head and no verdict sentence, the loop gate's refusal is the brake's (`records itself as UNFINISHED`, no `FRAMEWORK REVISION`), and the recorder sees no `merge-base` call."

### C findings
- TA2-3 (C) E2E: no scenario says which `session_id` its events carry. In scenario 2 a second id makes the first session's run (`Status: IN_PROGRESS`, `CURRENT_ISSUE: 1`, fresh) a second live run, and the `Phase: PARKED` step still reads HOLD against a correct implementation. Edit, § The fixture: "Every event of a scenario carries the `session_id` of its first session start."
- TA2-4 (C) Scenario 2: change "today's decision log" to "`.claude/agent-state/issue-work-orchestrator/.hook-decisions/<UTC date>.log` (`hooklib.decision_log`)", which is not the spec's decision log.
- TA2-5 (C) AC-2.4 property: "each D10 section holds P1's phrases" also covers `MIGRATION.md` §3, whose D2 sentence holds no P1 phrase when the section ends at `### 3a`. Edit: "each AC-2.4 section holds P1's phrases and `live and not parked`; `MIGRATION.md` §3 holds the D2 sentence."
- TA2-6 (C) AC-4.4 property: "unless a comment naming `<host>` and `<tag>` is already there" and "With no such issue, do nothing" are asserted nowhere. Edit: add `already there` and `do nothing` to the phrases it checks.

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
| AC-3.3 | CP | GAP (TA2-1) |
| AC-3.4 | CP; s2 | COVERED |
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
| Glossary "Checkout" (DL-008) | CP | GAP (TA2-2) |
| UB-1 | CP | COVERED |
| UB-2 | CP; SG | COVERED |
| UB-3 | CP; SG; s1 | COVERED |
| UB-4 | CP; SG | COVERED |
| UB-5 | CP; s2 to s4 | COVERED |

NOT-READY — NOT-CLEAN (0 A, 2 B); 29 COVERED, 2 GAP.
