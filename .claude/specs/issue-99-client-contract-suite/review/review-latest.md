# Review — tasks iteration 02 (consolidated by the conductor)

Delta reviewed: `tasks.md`, fe5e799..1023a3a. Lanes: spec-review NOT-CLEAN (0 A, 1 B), test-architect NOT-TEST-READY
(0 A, 1 B; every AC and UB id COVERED, no GAP). Every tasks-iteration-01 finding of both lanes is RESOLVED.

Both lanes report the same B: T1.2 used a guard that T1.1, a task of the same wave, defines, and nothing named it
(`parallel-by-default.md`: a wave's tasks depend only on earlier waves). Iteration 02 is the tasks-loop cap for tier
M, so the conductor applied both lanes' proposed edit verbatim, with the non-gating items, and approves the plan as
reviewed (DL-012).

## Applied by the conductor

- B1 (spec-review B1 = test-architect B1): T1.1 names the guard, context manager `offline_guard()` with fixture
  `offline` over it; T1.2 and T2.2 enter T1.1's `offline_guard()`, loaded by path inside each test body.
- test-architect C1: T2.2's property runs under `@settings(deadline=None)`.
- spec-review C1: F.1's fix for a refuted verdict is the AC-9.1 rewrite (`RELIED_ON` and what the amended plan relies
  on), never a changed verdict computation or a signal judged without its precondition.
- spec-review C2: T2.3 states that `start` holds the one process start, its argv the call `arguments(...)` itself.
- spec-review D1: T2.3 names the `kind_of` bullet of "The capture hook and the shapes".
- To stay under the 15,000-byte cap: the preamble's secret-scan pragma sentence (an implementation hint, given in the
  dispatch briefs), the runner name in "Live tests", one path in "Bounds" (T1.4 still guards it) and the Final
  heading's subtitle were cut.

## Loop record

| Iteration | A | B | Test-architect |
|---|---|---|---|
| tasks 01 | 1 | 0 | TEST-READY |
| tasks 02 | 0 | 1, applied by the conductor | NOT-TEST-READY on that B only |
