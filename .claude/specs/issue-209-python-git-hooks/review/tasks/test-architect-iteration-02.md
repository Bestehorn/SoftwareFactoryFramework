# Test architect — tasks review, iteration 02 (delta 8ccfe28..c871bff, issue 209)

My iteration-01 findings are resolved:
- **C1 (T-C1).** 1.2 and 2.3 load their modules by path after asserting that each file exists.
- **C2 (T-C2).** Three preconditions are now in the task text:
  - 1.2 sets the ceiling at `tmp_path.parent`;
  - 2.6 asserts "the listing then holding no `local` entry";
  - 3.5 names the absolute, forward-slash path of a `foreign-hooks/` directory outside both clones.
- **C3 (T-C4).** 1.1 and 3.4 now carry their annotations.

2.3's source choice matches `test_delivery_gates.py` `ACCESSOR_SOURCES` (the product path, then
`HOOKS_DIR.parents[1] / "scripts"`), and `accessor_source` asserts when neither file exists. So the row fails on an
assertion in both layouts.

AC-3.4 keeps a falsifiable oracle after T-B1:
- 3.1 compares both templates' first line with `#!/usr/bin/env ` plus the constant read from
  `src/hooks/gate_git_hooks.py`, so a mismatch on either side fails.
- 2.3 still checks that the gate looks up `GIT_HOOK_INTERPRETER` through the patched `which`.
- 1.3 pins the `names` keyword.

Coverage is unchanged: every ID is still in a TEST task's `Validates:`.

### C1 — The first-line check now runs only after the wave that writes the first line
Severity: C
2.7 writes `#!/usr/bin/env python` in wave 2, and 2.1, the wave-2 test of AC-3.1, no longer checks the first line. The
check now lives in 3.1 (wave 3), where it is already green at the red run, so no capture shows it red. A mismatch would
surface in wave 3, where no IMPL task owns `templates/githooks/`. 2.1 is in `test/`, which meets T-B1's reason for the
move. The templates start `#!/usr/bin/env bash` today, so a wave-2 check would be red on an assertion. Edit: add to
2.1 "Both templates' first line equals `#!/usr/bin/env ` plus `GIT_HOOK_INTERPRETER`, read by path from
`src/hooks/gate_git_hooks.py` after asserting that it exists (AC-3.4)", and add AC-3.4 to 2.1's `Validates:`. 3.1 may
keep its copy as the guard for a later Q001 change.

## Coverage

| ID | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | 2.6, 3.5 | COVERED |
| AC-1.2 | 2.6 | COVERED |
| AC-1.3 | 1.2 (property) | COVERED |
| AC-1.4 | 1.2 | COVERED |
| AC-1.5 | 3.1 | COVERED |
| AC-1.6 | 3.1 | COVERED |
| AC-2.1 | 1.2, 2.3, 2.4, 3.5 | COVERED |
| AC-2.2 | 1.2, 2.3 | COVERED |
| AC-2.3 | 1.2, 2.3 | COVERED |
| AC-3.1 | 2.1, 3.1 | COVERED |
| AC-3.2 | 1.2, 3.1, 3.2 | COVERED |
| AC-3.3 | 3.1, 3.2 | COVERED |
| AC-3.4 | 1.3, 2.3, 3.1 | COVERED |
| AC-3.5 | 1.3, 2.3 | COVERED |
| AC-3.6 | 2.3 | COVERED |
| AC-4.1 | 3.1, 3.4; F.1 (CI verdict) | COVERED |
| AC-4.2 | 3.1 | COVERED |
| AC-4.3 | 2.6 | COVERED |
| AC-5.1 | 3.5; F.1 | COVERED |
| AC-5.2 | 3.5; F.1 | COVERED |
| AC-5.3 | 3.5; F.1 | COVERED |
| UB-1 | 1.1, 2.1 | COVERED |
| UB-2 | 1.1, 2.1 | COVERED |
| UB-3 | 2.2 | COVERED |
| UB-4 | 1.1, 2.1 | COVERED |
| UB-5 | 1.1, 2.2 (property) | COVERED |
| UB-6 | 1.2, 2.1 | COVERED |
| UB-7 | 1.2, 3.1, 3.2 | COVERED |
| UB-8 | 1.2, 2.3 | COVERED |
| UB-9 | 2.5 | COVERED |
| UB-10 | 1.2, 2.3, 3.3 | COVERED |
| UB-11 | 1.2, 2.3 | COVERED |
| UB-12 | 2.6 | COVERED |

Verdict: TEST-READY (0 A, 0 B, 1 C, 0 D; 33 COVERED, 0 GAP)
