# Decision Log

## DL-001 — 2026-12-30T14:57:56Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, as filed. The artefacts are requirements, design and tasks, the full panel reviews them, and the cap is 4 design iterations.
**Driver:** The ask spans several components (hooklib's release predicate and paths, four Stop gates, the supervisor, the register gate, the dispatcher and the run-identity contract), and how ownership is proven is a design choice. It adds no subsystem, so it is not L.
**Alternatives considered:** S — refused, because the ask names a design choice and a new interface (host paths and a run-id function).
**Evidence:** issue #104 body, "Tier:" line and "Ask"; `.claude/rules/proportionality.md` tier table.
**Artifacts touched:** prompt.md, qa_log.md, prompts.md

## DL-002 — 2026-12-30T15:06:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Keep the full H1 scope (work item 1, "Apply X1's verdicts"). §6.1 is proven, so H1 does not shrink to the vocabulary and the ownership contract. The record's file, fields and staleness bound, the host root name and fleet-mode detection are design choices this spec settles, not questions for the operator.
**Driver:** #99's §6.1 `turn-continues` was proven (CI run 52563430475), and #99's DL-017 says "H1 #104 … keep their bodies". The design report names the record and the heartbeat but leaves their shape open. Each choice is reversible and internal to the hook runtime.
**Alternatives considered:** asking the operator about the record's shape and the root name — not asked, because they are implementation details that the design report (§8 need 1, `~/.sff/`) and the tick cadence (design §2) settle.
**Evidence:** `.claude/specs/issue-99-client-contract-suite/evidence/ci-verdict.txt`; `.claude/specs/issue-99-client-contract-suite/decisions/decision-log.md` DL-017; `docs/reports/fleet-keeper-design-2026-12-04.md` §2 Keeper, §3, §8.
**Artifacts touched:** none

## DL-003 — 2026-12-30T15:35:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Adopt design choices C1 to C10 as written. In short: host root `~/.sff`, injectable through `Context` and `dispatch`; whole-session-id files under `fleet/`; JSON records; keeper-id match plus a beat within twice the tick deadline; `session_run_id`; a `release_kind` enum behind the boolean `run_is_released`; exact fleet mode; a closed PARKED_ON set.
**Driver:** Issue #104 AC-1 to AC-5, design report §3, §5.4 and §8 need 1, and the research facts (the record and the bound are undefined in the design and the plan; `gate_issue_loop` must keep its `check-handoff` and `check-landed` checks).
**Alternatives considered:** one entry per choice, in design.md "Design choices" (C1 to C10), each with its rejected options.
**Evidence:** design.md "Design choices"; `src/hooks/hooklib.py` `run_is_released`, `mode_is_single_issue`; `src/hooks/gate_issue_loop.py` `run`.
**Artifacts touched:** requirements.md, design.md (by spec-author)

## DL-004 — 2026-12-30T16:05:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Keep `CONTRACT_VERSION`; the PARKED release ships without a contract bump. All 13 B of iteration 01 were applied, plus security C1 to C3 (the session-id check becomes a full match, stated as "in full" in AC-3.2: a restatement of the existing `SESSION_ID_RE` rule, not new scope). Best-practice C2 and devops C1 go to Residuals for K1 #107, and test-architect C8 to tasks.
**Driver:** standards C1 and devops C2, iteration 01: MIGRATION.md §3 bumps the version to re-deliver `gate_issue_loop.CONTRACT_TEXT`, which lists no release values and does not change. A bump would block every live run once and hold the framework follow (§3b) for nothing new.
**Alternatives considered:** bump the version — refused, at a cost to every live run with no new text for them.
**Evidence:** review/standards/iteration-01.md C1; review/devops/iteration-01.md C2; `src/hooks/gate_issue_loop.py` `CONTRACT_TEXT`; design.md Operability.
**Artifacts touched:** requirements.md, design.md (by spec-author)

## DL-005 — 2026-12-30T16:04:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Iteration 03 is a test-architect delta only. The five lanes that were READY with no B in iteration 02 keep their verdicts, because the e0e25e6 delta is test-plan and wording text. The UB-9 positive control is worded "leaves a call recorded", not "one call": every Stop gate checks ownership against the one shared context. Correction: DL-004's timestamp is wrong. It was committed in 3a1c830 at 15:50:31Z.
**Driver:** review/review-latest.md (iteration 02): A+B = 1, test-architect R14 only.
**Alternatives considered:** run the full panel again. Rejected, because no design choice changed.
**Evidence:** review/<lane>/iteration-02.md verdicts; `src/hooks/hooks.py` `dispatch` (early stop only for pre-tool-use); `git log` 3a1c830.
**Artifacts touched:** design.md (by spec-author), review/review-latest.md

## DL-006 — 2026-12-30T17:27:49Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Accept the Wave 0 suite run as UB-1's proof with one failure: the run waited for a suite slot and collected after task 1.2 had added its three rows, and its one failure is that task's red row. It is not re-run.
**Driver:** evidence/wave-0-suite.txt: "1 failed, 1466 passed"; the failure is `test_the_resume_request_directory_comes_from_hooklib`. Every other test passes on the stubs, every pre-existing one included.
**Alternatives considered:** re-run the hook suite on a Wave 0-only checkout. Rejected: about 17 minutes of a shared suite slot for no new information, and the Wave 1 green run runs the whole hook suite again.
**Evidence:** evidence/wave-0-suite.txt (FAILURES block, short test summary).
**Artifacts touched:** src/hooks/hooklib.py, src/hooks/hooks.py, src/hooks/supervisor.py (task 0.1), evidence/wave-0-suite.txt

## DL-007 — 2026-12-30T18:05:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Take Wave 2's red capture as two captures of disjoint files: the contract file first, so task 2.4 starts while task 2.1's rows are still being written; the hooklib rows get their own capture before task 2.3.
**Driver:** tasks 2.2/2.4 (`test/test_run_identity_parked.py`, `clients/claude/docs/run-identity.md`) share no file with tasks 2.1/2.3; `parallel-by-default.md`.
**Alternatives considered:** one capture of both files after task 2.1 — rejected, it idles task 2.4 for no extra proof.
**Evidence:** evidence/wave-2-red-contract.txt ("12 failed, 2 passed"; red-for-right-reason OK).
**Artifacts touched:** evidence/wave-2-red-contract.txt

## DL-008 — 2026-12-30T18:55:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Take Wave 3's red capture in two parts as DL-007 did: the stop-gate, no-idle-wait and delivery-gate rows first, so tasks 3.5, 3.6, 3.8, 3.9 and 3.10 start; the session-verdict rows (task 3.2) get their own capture before tasks 3.7 and 3.11. Task 3.5's two `Context` methods are written by the orchestrator, being two calls of the Wave 2 functions every gate task needs first.
**Driver:** the four TEST files are disjoint and only task 3.2's was still being written; 3.6 to 3.10 depend on 3.5.
**Alternatives considered:** wait for task 3.2 before any Wave 3 implementation — rejected, it idles five tasks for no extra proof.
**Evidence:** evidence/wave-3-red-gates.txt ("6 failed, 213 passed"; red-for-right-reason OK); test_hook_state_lib.py 235 passed with 3.5 in place.
**Artifacts touched:** src/hooks/hooklib.py (`Context.release_of`, `Context.owned_parked_leg`), evidence/wave-3-red-gates.txt

## DL-009 — 2026-12-30T20:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** VERIFY iteration 01 yields 3 material findings (verifier F1, standards STD-V-B1, test-architect B1) → 3 root causes, all fixed in one batch with one push: a `supervisor.scan` test, the no-idle-wait rows for a non-fleet MODE and a placeholder PARKED_ON, and named arguments at the listed sites. Security C1 (an empty home gives a relative host root) is fixed too, being a few lines with one test (`issue-filing-discipline.md` branch 2); the 75-character commit subject (standards C1) stays, a force-push being the only remedy.
**Driver:** evidence/verify/REPORT-verifier.md F1; review/standards/verify-01.md; review/test-architect/verify-01.md; review/security/verify-01.md C1.
**Alternatives considered:** a ledger row for security C1 — rejected, the fix is smaller than the row's follow-up.
**Evidence:** evidence/verify/mutant-wave-3-supervisor-scan.txt (survived, 132 passed); CI run 52822722932 success on 50d4fcb.
**Artifacts touched:** src/hooks/hooklib.py, src/hooks/hooks.py, src/hooks/tests/ (five files), test/test_run_identity_parked.py
