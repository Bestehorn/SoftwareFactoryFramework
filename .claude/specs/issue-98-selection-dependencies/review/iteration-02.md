# Review — issue-98-selection-dependencies — iteration 02 (tier S, delta review)

Scope: the revised `change.md` (it is under its 8,000-byte cap) against the iteration-01 findings, plus the sites and
phrases the revision added. Text that passed in iteration 01 was not reopened.

## Resolution of iteration-01 findings

| Finding | Status | Evidence |
|---|---|---|
| B1 — AC-1's DONE route contradicted the DONE conditions | Resolved as proposed | AC-1 now says the stop sections "SHALL count a candidate skipped for an open blocker or open sub-issue as not workable". Files names `## DONE` (both orchestrators), item 1 of `# When you may stop (the only three exits)` (both auto-work files) and `issues-work.md` `## The lifecycle to run`. Each of these sections exists exactly once: `## DONE` in each orchestrator, `1. **DONE**` in each auto-work file, and `## The lifecycle to run` in issues-work.md. The Tests row `open blocker or open sub-issue` is absent from every target file today, so it starts red. T2 still touches the same six `clients/` files. |
| B2 — AC-4's continue clause had no test | Resolved as proposed | The Tests row is now `is not claimed and the run continues`, which is absent from all three named-issue paths today. Kiro's "is set aside and the run continues" does not match the whole phrase. AC-4 quotes the Claude auto-work outer-loop wording ("work that one first, then continue with the rest of the backlog"), and the quote matches the source once whitespace is folded. |
| C1 — the Kiro named-issue sentence could be written two ways | Resolved as proposed | AC-4: "the Kiro sentence states only this rule and adds no work-it-first ordering", in line with DL-002 ("no argument parsing is added"). |
| C2 — the absent-issue stop that UB-2 protects had no test | Resolved as proposed | The UB row `not started: <the wrapper's error>` is present today in the `work-issue.md` Step 1 bullet "If X does not exist", so it starts green. |
| C3 — `/work-issue` stops with `Phase: ABANDONED` | Applied; no defect | This finding was withdrawn before iteration-01.md was finalised and is not in that file. The applied text is consistent with work-issue.md Step 0's "EVERY exit" bullet ("`ABANDONED` when you are standing down") and with `run-identity.md` §5, where `ABANDONED` is a terminal Phase value. A stop with a `not started` row already gives the `NOT DONE` head. |
| D1 — AC-3 wording | Resolved as proposed | AC-3: "THEN SELECT SHALL skip it and record it as a tracking parent in that entry". |

## Re-verification of the revision

- AC-5 now adds "the stop sections AC-1 names". This matches the new Tests row, and T1's red claim ("no target file
  names these phrases today") still holds for every AC row, the new ones included.
- No acceptance-criterion id was added. The UB clauses are unchanged apart from C2's test row.

## New findings

None.

Verdict: READY
A=0 B=0 C=0 D=0
