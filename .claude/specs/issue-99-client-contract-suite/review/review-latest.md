# Review — tasks iteration 01 (consolidated by the conductor)

Reviewed: `tasks.md` at fe5e799. Lanes: spec-review NOT-CLEAN (1 A, 0 B), test-architect TEST-READY (0 A, 0 B; every
id COVERED). The design stays approved (iteration 03, DL-011).

**A = 1, B = 0 → A+B = 1.** Cap for the tasks loop: 2 iterations.

## Surviving A

1. A refuted verdict can never reach a green F.1 (spec-review A1): every `RELIED_ON` entry is `proven` today, so a
   refutation fails `assert not problems`, and F.4 (the decision-log entry and the `RELIED_ON` rewrite) is placed after
   F.1's green run. Restate the Final preamble, F.1 and F.4: on a red F.1 whose cause is a `refuted` verdict, the fix
   before the next push is the decision-log entry plus the `RELIED_ON` rewrite in that scenario (never a change to how
   the verdict is computed, AC-4.2); the issue revisions, `call` operations, F.3 and F.5 stay after the green run.

## C and D (apply in the same pass; restate only)

- T4.7's Done-when: T4.1's module rules pass over it in the wave's green run, and T4.2 and T4.3 judge its behaviour in
  F.1 (spec-review C1 = test-architect C6).
- The capture-record keys and `SFF_CONTRACT_MARKER` are defined in `payload_shapes.py` (T2.6), so no scenario imports
  `capture_hook` (spec-review C2).
- T4.1 lists `payload_shapes.py` among the helpers it loads by path before the scenarios (spec-review C3).
- T4.3 to T4.5 name `RELIED_ON`, as T4.2 does (spec-review C4).
- T4.4 lists its constants, `OUTPUT_BURNDOWN_FACTOR` included, as the design names them for `contract_cold_resume.py`
  (spec-review D1).
- T2.1's AC-3.1 oracle ties the flags: `resume` true gives `--resume S`, false gives `--session-id S`;
  `--include-hook-events` present only when `include_hook_events` is true (test-architect C1).
- T4.1's AC-3.2 AST rules include that the one process start in `session_builder.py` is inside `start` and takes a call
  of `arguments` as its argv (test-architect C2).
- T3.1 drives `main`: exit 1 when `identity_problem` or `session_problem` (replaced) gives a problem, 0 when neither does;
  the `aws` runs and `session_builder.start` replaced by recorders, `os.geteuid` set with `raising=False`
  (test-architect C3).
- T2.2's Hypothesis property applies the guard inside its body as a context manager, never through a function-scoped
  fixture (test-architect C4).
- The UB-3 guard is a context manager with a fixture over it in `test/test_client_contract_layout.py` (T1.1);
  `test/test_installed_clone.py` and `test/test_payload_shapes.py` load it by path from that file (conductor's choice
  of test-architect C5: reuse over a copy, and no new file).
- Wave 1's run set adds `test/test_layout.py`, which scans the edited `.claude/rules/project-specific.md`
  (test-architect C7).
- The coverage row reads "AC-8.6 | T3.1; live F.1 (probe step)" (test-architect D1).
