# Design review — iteration 03 (delta 23b0a64..1217470), aggregated (issue 179)

Lanes: spec-review READY (0 A, 0 B), test-architect NOT-TEST-READY (0 A, 1 B; 44 COVERED, 2 GAP), standards CLEAN,
best-practice CLEAN, security CLEAN, devops CLEAN. Combined A+B: 1 finding, 1 root cause. Every iteration-02 item is
resolved in every lane. Lane files: `review/<lane>/iteration-03.md`.

## Root cause and its fix

- **R1 — the empty-value rule (DL-017) has no row that catches the likely bug** (test-architect B1; spec-review C2).
  The AC-2.4 row puts stubs only at the work tree's top, so an `if not value` that sends `""` to `<common>/hooks`, or
  a record write that turns `""` into null, passes every row. Fix (test rows only): the AC-2.4 empty-value row also
  puts stubs in `<common>/hooks` and asserts none runs; AC-1.2 gains an example with an empty global value and a
  `commit-msg` at the top and in `<common>/hooks`: exit 0, a record holding `global` and `""`, no mirrored
  `commit-msg`.

## C and D applied in the same pass

- spec-review C1: the glossary "Chained directory" and `mirror_names` restated so the received-push hooks' relative
  base (`$GIT_DIR`) is named; the divergence folded into the existing findings-ledger bullet of Residuals (the
  section stays at 10 lines).
- spec-review D1 = best-practice D1: "For an empty `value` it returns None, so nothing is chained".
- standards C1: the `git_hook_stubs.py` entry says `refuse_unknown_programs` admits a `python <script file name>` key
  whose first word is in `TOOL_PROGRAMS`, and the module docstring and `RECORDER_TEMPLATE` comment name it.
- devops D1: the rollback compares with the absolute `<git common dir>/framework-hooks` in forward slashes (AC-1.3).
- test-architect (AC-5.6 order, C): the ordering clause of AC-5.6 is removed; C5 keeps the order (DL-018).

## Rejected or downgraded

None.
