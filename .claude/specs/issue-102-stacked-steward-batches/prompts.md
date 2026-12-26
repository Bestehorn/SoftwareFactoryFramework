# Prompts — issue #102

## 2026-12-19 — the decision this issue implements

`docs/reports/fleet-keeper-design-2026-12-04.md` re-asked Decision 9, whose option 3 reads "several batches in flight,
each built on top of the previous batch's last train (speculative stacking, as GitLab merge trains and Zuul do), so
every landed state is still the exact state CI tested; a batch whose predecessor lands only partly is rebuilt, which
costs CI runs; the number in flight is a setting (default 2) bounded by the project's CI concurrency". The operator's
answer (verbatim):

> Do both

`docs/reports/fleet-implementation-plan-2026-12-20.md` §5 ST2 filed it as #102, tier M, its acceptance criteria the
issue's AC-1 to AC-5.

## 2026-12-26 — the run that took this issue

The operator's message that started the run (verbatim):

> /auto-work

The run claimed #102 at 2026-12-26T14:14:58Z, once #100 had closed (PR 157, 949034c), on the branch
`issue-102-stacked-steward-batches` in the worktree `.claude/worktrees/issue-102`, tier M as filed (its claim comment
on #102).

## The issue's prompt (verbatim, from #102)

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

## Exchanges in this spec

- 2026-12-26, the orchestrator's research brief (read-only findings at 949034c, by symbol): the steward's stateless
  tick, `finish`, `plan`/`_choose`, `land`, the culprit and the solo retry of #100, its marks, its settings and their
  refusals, `status --json` and its consumers, CI ownership on both hosts, `_landing_due`; the invariants I1 to I8
  (design.md D0); the two CI templates, the train-run load and the runners' concurrency bounds; the sources (Decision 9
  and §5 ST2 above); the docs and settings a new key touches; the suite's `World` and helpers and the forge test's
  fixture and layout rule.
- 2026-12-26T14:50Z, the orchestrator's decisions (`decisions/decision-log.md`):
  - DL-001 — tier M: batch scheduling of one component with design choices in stacking, judging and rebuild.
  - DL-002 — a stacked batch's `Steward-Base` is its predecessor's last train; the chain of bases orders the stack;
    no new state.
  - DL-003 — `finish` walks the stack bottom-up against the trunk after each landing: a batch on the trunk is judged,
    one on a batch in flight waits unjudged, any other is abandoned without blame and replanned.
  - DL-004 — the landing guard is exact equality of the base with the trunk; `land`'s ancestor check stays second.
  - DL-005 — the solo retry takes no slot, at most one is in flight, it is never a base, it is built on the trunk and
    judged once the ordinary batch on its base is judged.
  - DL-006 — `_choose` leaves out PRs in flight, overlap spans the stack, a `Depends-on` in the stack counts as ahead.
  - DL-007 — one tick fills every free slot; `batches_in_flight`, integer, default 2, last row of `_STEWARD_ROWS`,
    refused below 1; the CI bound documented, not a second setting.
  - DL-008 — one deploy per tick for the tip; `_landing_due` waits for the whole chain; `status --json` gains `base`.
- 2026-12-26, the orchestrator to the spec author: write `requirements.md`, `design.md` and `prompts.md` under the
  tier-M caps, stating DL-001 to DL-008 without reopening them.
