# Review — VERIFY: one delta pass of the panel over the implemented diff (aggregate)

The design closed at iteration 04 (DL-006) and the tasks at tasks iteration 01; those aggregates are in git history.
Six lanes on `git diff origin/main...HEAD -- src clients docs test` at `a84c885` (rebased onto `fcbda63`).

| Lane | A | B | Verdict |
|---|---|---|---|
| spec-review-agent | 0 | 0 | READY |
| test-architect | 0 | 0 | READY, coverage 20 rows, 0 GAP |
| standards-reviewer | 0 | 1 | NOT-READY |
| best-practice-reviewer | 0 | 0 | READY |
| security-reviewer | 0 | 0 | READY |
| devops-iac-reviewer | 0 | 0 | READY |

Combined A+B = 1 → the affected work is reopened as task R.1 (`tasks.md`), with no further panel round
(`spec-phase-implement.md` VERIFY).

## Material defect

1. `verifying.history_key` duplicates `lock._release_key`, both added by this change (standards B1, spec C2). Make
   `lock.release_key` public, call it from `verifying.check_history`, delete `history_key`.

## C/D applied in R.1

- `commands.MESSAGE_OTHER_RELEASE` prints the working tree lock's tag with `!r` (security C1).
- The Claude `/framework-update` rollback paragraph names the Bash timeout the verb's commit needs (devops C1).
- The squash-merge route names the merge of the `changed since install` paths, as `prompts/update.txt` step 5 does
  (devops C2), in both client texts.
- "merged by squash" reads "merged by squash or by rebase" (devops D1), in both client texts.

## Routed to the findings ledger (not this change)

- The rollback's restore skips a `HEAD` read failure after its commit and an interrupt during the commit (spec C1,
  security C2): both outside the design's restore steps.
- After a rollback lands, a machine's main checkout keeps the rolled-back release until its operator moves it
  (devops C3): outside the ask.

## Not applied

- Standards C1, C3, D1 (style parity with existing code); standards C2 (a ledger row's DL number: rows are tool-written).
</content>
