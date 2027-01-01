# Review — tasks iteration 01 — consolidated

Design: APPROVED at iteration 03 (DL-011). Tasks lanes: spec-review READY (0 A, 0 B, C1–C5), test-architect NOT-READY
(0 A, 1 B, C1–C4) (`review/<lane>/tasks-iteration-01.md`). Verdict: NOT-READY (1 B), DL-013.

## Root cause (B) and the accepted edit

- **U1 — no wave 3 row fails while the session-start gate still judges an interpreter** (test-architect B1, AC-3.4).
  With `patch_which` gone, the real `python` resolves on every CI leg. Accepted: 3.3's
  `test_the_gate_hands_on_both_lines_of_the_setup_child` runs with the gate's `lib.hook_interpreter` replaced by a fake
  that finds no `python`, so a gate that still appends its interpreter line goes red.

## C findings accepted (restatements only)

- test-architect C1 (AC-4.1's row counts the record write), C2 (P1 drives `_write_config` directly), C3
  (`host_command()` read inside a row, never at import), C4 (the foreign hooks' two lines built from the
  `setup_hooks` constants).
- spec-review C1 (each wave command's sentence matches its globs), C2 (2.2's red is the seam assertion), C3 (one module
  defines `host_command()`), C4 (3.8 names the map's git-hooks text), C5 (2.6 restates the `--session-start` help).

## Iteration 02

Test-architect alone, the last tasks iteration of tier M: READY (0 A, 0 B); U1 and every C of iteration 01 FIXED;
its one C (AC-3.4 traced to 3.3 and 3.6) applied. Verdict: tasks APPROVED (DL-015).
