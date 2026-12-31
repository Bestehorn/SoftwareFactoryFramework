# Evidence report — issue #106 (PR #214)

The change: the gates now give a live fleet leg fleet behaviour. A live leg is a session a live keeper's ownership
record names as `MODE: SINGLE_ISSUE_FLEET`. Every other session gets today's texts byte for byte.
- `hooklib.Context.live_fleet_leg()` is the one predicate.
- `gate_reinject` gives a leg the fleet contract and the follow lines.
- `gate_issue_loop` tells a leg to park.
- `gate_stop_failure` records a leg's API error and queues no resume.
- The new PreToolUse gate `gate_fleet_stop` lets only the leg's own state-file write and a drain command through while
  the keeper's stop file exists.

## Test-first, per wave

| Wave | Red (right reason) | Green |
|---|---|---|
| 0 — stubs | none (stubs only) | wave-0-green.txt: 2169 passed |
| 1 — the predicate, reinject, the loop texts | wave-1-red.txt: 44 failed | wave-1-green.txt: 2335 passed |
| 2 — the fleet stop gate, stop-failure, the docs | wave-2-red.txt: 48 failed | wave-2-green.txt: 3234 passed |

Every red capture fails on assertions only (verifier iteration 01, red-for-right-reason audit).

## Whole suite and the end-to-end check

CI run 52879081738 on head 8e03fe7, attempt 2, succeeded on all 9 jobs (`ci-verdict.txt`). Task F.1's four dispatcher
tests, one per event, ran in its `verify (tests)` job.

Attempt 1, and attempt 1 of run 52869929623 on 0ec4326, were red only in `forge`. Both failures were GitHub HTTP 500s
to fixture writes this change does not touch. Issue #215 is the recovery.

## Verification

- **Iteration 01:**
  - adversarial: REFUTED F.1 AC-3.1 AC-3.2 AC-3.3 AC-4.2 UB-6, with survivors N1–N15 and S20, S23, S28–S30, L04, F02;
  - security: NOT-READY on B1, a Kiro write naming the state file in one field and a source file in the other;
  - test-architect: NOT-READY on the red CI;
  - standards: READY.
- **The fix batch, 8e03fe7 (DL-015, DL-016):**
  - a write is a state-file write only when every target is the state file, and a `~` target never is;
  - every survivor has a row;
  - `gate_fleet_stop.py` has 100% branch coverage;
  - `verify-fix-green.txt`: 565 passed.
- **Iteration 02:**
  - adversarial: VERIFIED. All 23 survivors are killed. P11, a design-text survivor, was closed by a row (DL-017).
  - security: READY. Its C1 (Kelvin-sign Path equality, older than this change) is a findings-ledger row.
  - test-architect: B1 was the red attempt 1, answered by attempt 2.

## Residuals

These are findings-ledger rows of 2026-12-31:
- `gate_tdd.classify` misses brace expansion.
- A stopped leg may write the `BRANCH` its push is bound to.
- The push's remote word is unconstrained.
- Tools outside today's PreToolUse matcher are not refused under a stop (comment on #110).
- The scanner reads bash quoting (comment on #133).
- `gate_framework_paths._target` reads first-wins.
- Path equality is Kelvin-sign folding.
