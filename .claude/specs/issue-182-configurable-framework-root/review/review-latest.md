# Review — issue #182 design, latest

## Iteration 03 (2026-12-29) — READY: A=0, B=0 — design approved

| Lane | Verdict | A | B | C | D | File |
|---|---|---|---|---|---|---|
| test-architect | READY | 0 | 0 | 0 | 0 | test-architect/iteration-03.md |
| security | READY | 0 | 0 | 0 | 0 | security/iteration-03.md |
| best-practice | READY | 0 | 0 | 0 | 1 | best-practice/iteration-03.md |

The standards and devops lanes were READY at iteration 02, and the delta only restates their C and D findings.
T13 is resolved:
- no part of the value may end in a space or a period;
- both the launcher and D10 were measured;
- the agreement rows can fail on Linux.

P6 (D, wording of D1's reason) is applied with the tasks. Security's `::$INDEX_ALLOCATION` observation fails open
nowhere and predates this change, so it goes to the findings ledger with the implementation.

## Iteration 02 (2026-12-29) — NOT-READY: A=0, B=1

| Lane | Verdict | A | B | C | D | File |
|---|---|---|---|---|---|---|
| standards | READY | 0 | 0 | 2 | 0 | standards/iteration-02.md |
| test-architect | NOT-READY | 0 | 1 | 4 | 1 | test-architect/iteration-02.md |
| best-practice | READY | 0 | 0 | 1 | 0 | best-practice/iteration-02.md |
| security | READY | 0 | 0 | 1 | 0 | security/iteration-02.md |
| devops | READY | 0 | 0 | 1 | 2 | devops/iteration-02.md |

All 33 iteration-01 findings are resolved. There is one B, with one root cause:

1. A trailing space or period passes the grammar but is ignored by Windows (test-architect T13, measured on this
   machine). Such a value names an existing directory to `os.path.isdir` but opens no file under it. The result is
   that the launcher exits 0 with every gate off, which AC-3.3 rules out, and the readers disagree, which AC-4.3 rules
   out. Fix by restating D1 "Usable" and the readers' checks that apply it: no part of the value ends in a space or a
   period. Add the agreement rows T13 names.

The C and D findings are fixed by restatement in the same pass:
- S12: the `OS` limitation contradicts AC-4.3.
- S13 and P5 (one cause): a non-ASCII root cannot be configured. Fix the scripts' message and add one sentence for
  #174.
- X5: the "never unseen" sentence has an exception.
- O7: take the rollback step from this release's §8 before reverting.
- O8: say whose `settings.local.json`.
- T14 to T17.
- O9 and T18 (one cause): the empty excludes file goes in `tmp_path`, outside the target.

`## Residuals` is at its 10-line limit, so a new residual must merge with or replace an existing line. The scope is
frozen.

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
