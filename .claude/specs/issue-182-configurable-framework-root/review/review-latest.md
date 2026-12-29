# Review — issue #182 design, latest

## Iteration 01 (2026-12-29) — NOT-READY: A=0, B=10

| Lane | Verdict | A | B | C | D | File |
|---|---|---|---|---|---|---|
| standards | NOT-READY | 0 | 1 | 7 | 3 | standards/iteration-01.md |
| test-architect | NOT-READY | 0 | 6 | 6 | 0 | test-architect/iteration-01.md |
| best-practice | NOT-READY | 0 | 1 | 3 | 0 | best-practice/iteration-01.md |
| security | NOT-READY | 0 | 1 | 3 | 0 | security/iteration-01.md |
| devops | NOT-READY | 0 | 1 | 4 | 1 | devops/iteration-01.md |

Ten B findings across five lanes, five root causes:

1. The readers disagree on the record's text (best-practice P1, test-architect T6; security X2 is the same cause at C).
   Python `str.strip()` and the hooks' `tr -d '\r\n'` and `[[:space:]]` accept different records. Fix in D1, D6 and
   D10: one grammar every reader applies byte for byte. Test it with the property the lane names, since AC-4.3
   quantifies over record texts.
2. An unusable record leaves every gate silently inert (security X1; best-practice P2, test-architect T12 and devops
   O4 are the same cause at C). Fix by restating AC-3.3 and D6: the launcher's behaviour on an unusable record is
   visible to the operator and never wedges a session. The constraint is one line, single quotes, no backslash.
3. The test plan has gaps (test-architect T1 to T5): AC-1.1's fallback row cannot fail, AC-2.4 has no venv, UB-5 has
   no `ci_outage_mode` test, AC-2.1 omits the lessons and the map, and AC-4.1/AC-4.2 have no reuse oracle. Fix by
   restating the test plan. Every test pins an existing criterion; no criterion is added.
4. A public hooklib signature changes without a compatibility statement (standards S1). Fix in D5: each new
   parameter is keyword-only and defaults to today's value.
5. Rolling back is undefined (devops O1). Fix in § Operability: state the rollout and the rollback step, and put
   the same sentence in the `MIGRATION.md` item the design already touches.

The C and D findings are fixed in the same pass where the fix is a restatement. Otherwise they go to
`## Residuals`. The scope is frozen: no finding adds a requirement, a mechanism or a command.
