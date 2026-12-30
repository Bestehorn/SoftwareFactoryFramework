# Evidence report — issue #177: the install-mode question and the no-commit path in the Claude setup prompt

Tier M. PR 203.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — `install_mode.py` and its layout row | T1–T5 | `red-wave-1-unit.txt`: 53 failed, every failure an `AssertionError`; `red-wave-1-e2e.txt`: 6 failed, 8 passed | `green-wave-1-unit.txt`: 124 passed; `green-wave-1-e2e.txt`: 14 passed |
| 2 — the setup prompt, the map, the README | T6–T8 | `red-wave-2.txt`: 38 failed on assertions, 2 passed (the unchanged-wording rows) | `green-wave-2.txt`: 1466 passed |
| Rework 1 — stronger text checks and two unit rows | V1–V4 | `red-rework-1.txt`: the seven mutants that survived verify-01, each now killed, every failure an `AssertionError` | `green-rework-1.txt`: 103 passed |
| Rework 2 — Rules 6 and 7 pinned verbatim; the SHA-256 and length rows | W1–W4 | `red-rework-2.txt`: all 25 mutants of verify-01 and verify-02 killed, 39 failures, every one an `AssertionError` | `green-rework-2.txt`: 165 passed (texts, unit, E2E, layout) |
| Rework 3 — the pin keeps backticks, so a moved fence line breaks it | X1 | `red-rework-3.txt`: all 27 mutants (verify-01, verify-02, and verify-03's N-01 and N-02) killed, 41 failures, every one an `AssertionError` | `green-rework-3.txt`: 165 passed (texts, unit, E2E, layout) |

`run_checks.py --group lint --group types --group security` reported `CHECK SUMMARY - 5 passed, 0 failed`, after
each rework.

## CI verdict (T9)

Run 52495200431 on c9aea2d concluded `success` (`ci-verdict.txt`):
- verify (tests): 8,577 passed; `testpaths` covers `src/hooks/tests`, `src/payload/test` and `test`.
- forge: 53 passed. forge-gitlab: 50 passed.
- installer-e2e: 14 passed on Windows and 14 on Ubuntu, `e2e_install_mode.py` among them.
- No job reported a skip.

## Verification

`verifier-report.md` (verify-01): **REFUTED** V1 (AC-1.1) and V2 (AC-1.2).
- 59 mutants: 52 killed, 7 survived. Five were text mutants the wave 2 checks missed: a negated ask, a write-nothing
  sentence with its location reversed, staging moved inside the target, and two negated one-message sentences. Two
  were unit gaps: short or uppercase commit hashes (V3), and `exclude` run from a linked worktree (V4).
- No vacuous or dodged test was found, and every red run failed for the right reason (V7).
- Rework 1 (DL-022) strengthens only the tests; the prompt and the script are unchanged.

`verifier-report-02.md` (verify-02, on 76bb62e): **REFUTED** W1, W2 (AC-1.1) and W3 (AC-1.2).
- All 7 re-applied mutants were killed. Of 19 new mutants, 3 were killed and 16 survived.
- The survivors are rewordings that the negation heuristic cannot see: a contraction, "cannot", a negation after the
  verb, a comma inside the clause, or a second "one message".
- W4 does not refute an AC: no row covered 41 to 63, 65, or 64 upper-case digits, or accepted a valid 64-digit sha.
- No assert was weakened, there is no skip or xfail, and every red run was an `AssertionError` (W6, W7).
- CI run 52508638985 on 76bb62e passed, 9/9 jobs green (verify (tests) 8,581 passed).
- Rework 2 (DL-023) pins the whole plain text of Rules 6 and 7 verbatim and adds the W4 marker rows. The prompt and
  the script are unchanged.

`verifier-report-03.md` (verify-03, on 25d9f53): **REFUTED** X1.
- The pin compared text with its backticks removed, so moving a fence line in Rule 6 (N-01) or Rule 7 (N-02) passed.
- X2 is outside the ask: a section other than Rules 6 and 7 that writes before the answer passes the pins (E-01,
  E-02). No criterion bars it, so it is a findings-ledger row.
- X3 does not refute; X4 to X8 confirm the rest, and CI run 52516028523 on 25d9f53 passed, 9/9 jobs green.
- Rework 3 (DL-024) compares the folded text, which keeps backticks, and regenerates the two pinned constants. The
  prompt and the script are unchanged. This was the third of three checks, so the operator was asked how to finish.
