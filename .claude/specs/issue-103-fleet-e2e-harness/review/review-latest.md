# Review — issue #103 design, iteration 03 (commit 80a92a8, delta review)

Verdict: READY. Lanes: test-architect READY (C2); best-practice READY (C2, D1). Every B of iteration 02 is CLOSED
(R9 to R11). spec-review, standards and security were READY in iteration 02. The design is approved as reviewed; the
non-material items below are applied by restatement together with `tasks.md`, under the frozen scope.

## Non-material items applied with the tasks

- AC-1.7 oracle, the `--max-turns 1` always-blocking case: "one assistant event, then `error_max_turns`, `is_error`
  true, exit 1", so a fake that checks "greater than" instead of "equals" fails (test-architect C1).
- AC-1.2 oracle, the flag clause: StopFailure entries that ran also carry `hook_started` and `hook_response`
  (test-architect C2).
- D9: the scenario captures the fake's output as bytes (no `text=True`) and decodes it as UTF-8 with
  `errors="replace"`, on the normal and the timeout path alike, since Windows returns text and POSIX bytes from
  `TimeoutExpired` (best-practice C1).
- `CONTINUATION_CAP` is the client's DEFAULT cap; the `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` override joins the "Not
  modelled" residual (best-practice C2).
- The fake defines its own decode-errors constant with `session_builder.DECODE_ERRORS`'s value and imports nothing
  outside the standard library (best-practice D1).

## Decision log

DL-007 records the approval.
