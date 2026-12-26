# Decision Log

## DL-001 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: batch scheduling of one component (`merge_steward.py`) with design choices in stacking, judging and rebuild.
**Driver:** issue #102 `Tier:` line and Ask; fleet-implementation-plan-2026-12-20.md §5 ST2 (tier M).
**Alternatives considered:** L: the ask touches no second subsystem.
**Evidence:** issue #102 body; `src/payload/scripts/merge_steward.py` `Steward.tick`, `finish`, `plan`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** A stacked batch's `Steward-Base` is its predecessor's last train SHA; the chain of bases, never the batch id, orders the stack, and the state stays in git (no new trailer, no state file).
**Driver:** issue #102 AC-1; merge_steward.py module docstring "ONE TICK. Stateless"; `_fresh_batch` ids of one second sort by hex suffix.
**Alternatives considered:** a predecessor-batch trailer: duplicates what `Steward-Base` already names.
**Evidence:** merge_steward.py `Train.base`, `trains_in_flight`, `_fresh_batch`, `TRAIN_REF_RE`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** `finish` walks the stack bottom-up against the trunk as it is after each landing: a batch whose base is the trunk is judged and may land; one whose base is the last train of an ordinary batch still in flight waits, unjudged, whatever its CI says; any other base is abandoned without blame and its PRs stay queued (the rebuild is the existing abandon-and-replan path, after the predecessor is judged, never early).
**Driver:** issue #102 AC-2, AC-3; invariant that a train is judged only on a valid base (no blame from a base's fault); `finish` today compares against the trunk read at tick start.
**Alternatives considered:** rebuild the same PR set on the new trunk (needs state); rebuild early on the predecessor's first red train (wastes the green prefix's runs).
**Evidence:** merge_steward.py `finish` abandon rule, `land` `is_ancestor`, `_landed_upto`, `after_red_train`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The landing guard is exact equality of the batch's base with the current trunk, checked before `land`; `land`'s ancestor check stays as a second guard.
**Driver:** a batch stacked on train n of a batch that landed only up to L passes `is_ancestor(trunk, target)` and would land the untested trains L+1..n.
**Alternatives considered:** none that keeps "every landed state is a state CI tested".
**Evidence:** merge_steward.py `land` (`git.is_ancestor`), `finish` abandon rule; test `test_the_landed_commit_is_exactly_the_tested_train`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-005 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The solo retry (#100) does not count toward the in-flight setting; at most one solo train is in flight; a solo train is never a base; the solo is built on the trunk and judged once the ordinary batch built on that same base is judged, after which #100 D7's moved-trunk rule applies.
**Driver:** issue #102 AC-4 (setting one = today: one batch plus one solo beside it); #100 design.md D5, D6, D7; #100 D6's "once no ordinary batch is in flight" would starve the solo while the stack refills.
**Alternatives considered:** plan nothing new while a solo waits (halves throughput); stack the solo (breaks "alone on the trunk").
**Evidence:** merge_steward.py `_choose`, `_finish_solo`, `_judge_solo`, `_end_retry`; .claude/specs/issue-100-steward-solo-retry/design.md D5–D7.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-006 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** `_choose` leaves out every PR in an in-flight train; a new batch's overlap test spans the PRs of every in-flight ordinary batch (minus the exempt paths), so an overlapping PR waits for a later plan; a `Depends-on` naming a PR in the stack counts as ahead.
**Driver:** a stacked plan would otherwise pick in-flight PRs again; #100 D2 judged a conflict-and-return worse than deferring.
**Alternatives considered:** overlap within one batch only (conflicts against the stacked base return issues for rework).
**Evidence:** merge_steward.py `_choose`, `eligibility` `ahead`, `build` `dropped`; #100 design.md D2.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-007 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** One tick fills every free slot, each new batch on the newest one; the setting is `batches_in_flight`, an integer, default 2, the last row of `framework_settings._STEWARD_ROWS`, refused below 1 (exit 2); the CI-concurrency bound is documented (the load formula in delivery.md and the two CI templates' comments), not a second setting.
**Driver:** issue #102 Ask ("a setting, default two (Decision 9), bounded by the project's CI concurrency"); `templates/config/delivery.json.template` was retired by #91 (`test_the_old_templates_are_gone`), so the schema row is the one definition (#100 D1).
**Alternatives considered:** a train-run cap setting; adaptive bounding (both adapters report queued and running alike as `pending`).
**Evidence:** framework_settings.py `_STEWARD_ROWS`; merge_steward.py `_refuse_steward_shapes`, `Settings.batch_size`; test/test_framework_settings_texts.py `test_the_old_templates_are_gone`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-008 — 2026-12-26T14:50Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Several landings in one tick dispatch one deploy, for the tip, after the last; `_landing_due` treats a stacked PR as due only once its whole chain is judged; `status --json` gains a `base` per batch (additive).
**Driver:** two `trigger_deploy` calls per tick race and `deploy_guard` refuses the non-tip; #100 D9's reasoning for `_landing_due`; the open ledger row "merge_steward status".
**Alternatives considered:** a deploy per landing (one wasted, refused run per extra landing).
**Evidence:** merge_steward.py `after_batch_landed`, `trigger_deploy`, `_landing_due`, `status`; docs/findings-ledger.md row "merge_steward status".
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-009 — 2026-12-26T15:45Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Correct DL-005's citation: the moved-trunk rule that applies once the solo train is judged is #100 design.md D6 (`_judge_solo`), and the drop of a red or not-run solo PR is #100 D7 (`after_red_train`); DL-005's decision is unchanged.
**Driver:** spec-author report on design.md: "in #100 that rule is D6 (`_judge_solo`); D7 is the drop in `after_red_train`".
**Evidence:** .claude/specs/issue-100-steward-solo-retry/design.md D6, D7; merge_steward.py `_judge_solo`, `after_red_train`.
**Supersedes:** DL-005 (citation only)
**Artifacts touched:** decisions/decision-log.md

## DL-010 — 2026-12-26T15:08Z — issue-work-orchestrator — phase:DESIGN

**Decision:** At `batches_in_flight` 1 a solo train in flight holds the one slot, so setting 1 behaves exactly as today; above 1 a solo train takes no slot (DL-005 holds there).
**Driver:** review/spec-review/iteration-01.md#B1; issue #102 AC-4 "When the in-flight setting is one, the steward shall behave as it does today".
**Alternatives considered:** keep the solo slot-free at every setting (contradicts AC-4: a batch planned beside a lone pending solo makes the green solo end its retry unlanded).
**Evidence:** merge_steward.py `Steward.tick` (`if self.finish(trunk): return EXIT_OK`), `finish`, `_finish_solo`.
**Supersedes:** DL-005 (at setting 1 only)
**Artifacts touched:** requirements.md, design.md

## DL-011 — 2026-12-26T15:08Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The stacked forge scenario runs on its own provisioned `sff-test-*` repository (`stacked_queue`), not as a second test on `steward_queue`'s repository.
**Driver:** review/standards/iteration-01.md#STD-C2; AC-5.3; UB-12 (#100's rounds and asserts unchanged).
**Alternatives considered:** a second test on `steward_queue`'s repository with its settings rewritten between the scenarios (couples the two scenarios' state).
**Evidence:** test/forge/forge_merge_steward.py `steward_queue`; test/test_forge_suite_layout.py `own_repository_problems`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2026-12-26T15:29Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Requirements and design approved after design iteration 03: every lane READY with 0 A and 0 B (iteration 01: 9 B in 7 root causes; iteration 02: 2 B in 2 root causes; all applied by restatement).
**Driver:** review/<lane>/iteration-02.md READY for spec-review, best-practice, security, devops; review/standards/iteration-03.md and review/test-architect/iteration-03.md READY.
**Evidence:** review/standards/iteration-03.md (STD3-D1 applied); review/test-architect/iteration-03.md (39 COVERED, 0 GAP).
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-013 — 2026-12-26T15:55Z — issue-work-orchestrator — phase:TASKS

**Decision:** tasks.md approved at tasks iteration 01 (spec-review and test-architect READY, 0 A, 0 B); the C/D restatements applied; three waves, wave 3 holding D10 and D11 so the `merge_steward.py` change lands in two IMPL tasks.
**Driver:** review/spec-review/tasks-iteration-01.md, review/test-architect/tasks-iteration-01.md (39 of 39 criteria mapped).
**Alternatives considered:** two waves (one IMPL task carrying all of D1 to D12).
**Evidence:** tasks.md § Wave 3, § Coverage.
**Supersedes:** none
**Artifacts touched:** tasks.md, decisions/decision-log.md

## DL-014 — 2026-12-26T18:43:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** VERIFY iteration 01 is READY on all four lanes (0 A, 0 B); STD-V-1, TA-V-1 and TA-V-2 are fixed in the change, OPS-V-1, the status-key residual and the forge-deploy residual go to the findings ledger.
**Driver:** issue-filing-discipline fix-first (the three fixes are a few lines of test and spec text); proportionality scope freeze (the other three are outside the ask or pre-existing on origin/main).
**Alternatives considered:** converting every status --json key to a constant here (pre-existing code beyond the entry this change touched); an except/else split in finish for OPS-V-1 (a behaviour change for a C finding).
**Evidence:** review/standards/verify-01.md#STD-V-1, review/test-architect/verify-01.md#TA-V-1, review/devops/verify-01.md#OPS-V-1, review/security/verify-01.md
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_merge_steward.py (World pin, admitted_landings), design.md § Correctness Properties, docs/findings-ledger.md

## DL-015 — 2026-12-26T19:59:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Verify iteration 01 is REFUTED; TA-V-1 is rejected and its oracle term reverted, and V1-1 to V1-3 are closed by two new rows that put an earlier complete landing before the failing one in the same tick.
**Driver:** verify/verify-01.md V1-4 (mutant O-1: the term admits what the old oracle did) and V1-1 to V1-3 (mutants M2-c, S-1, S-2 survive the whole file).
**Alternatives considered:** keeping the term as a harmless guard (it claims a tightening it does not make); a P1 that also reads dequeued PRs (new oracle machinery; AC-2.4 is already killed there by the row's own asserts).
**Evidence:** verify/verify-01.md#V1-1, #V1-2, #V1-3, #V1-4
**Supersedes:** DL-014 (its TA-V-1 disposition only)
**Artifacts touched:** src/payload/test/test_merge_steward.py (admitted_landings; the two rows and FakeHost.trigger_deploy failure injection to come)
