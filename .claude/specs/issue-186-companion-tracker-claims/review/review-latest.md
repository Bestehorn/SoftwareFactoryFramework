# Review — design iteration 04 (delta, the last of tier M) — consolidated

Lanes: spec-review READY (0 A, 0 B, 2 C, 1 D), test-architect NOT-READY (0 A, 1 B, 3 C); standards, security,
best-practice and devops READY at earlier iterations. Iteration 03's T1–T3 are FIXED in both lanes (DL-016).

## The B and the edit applied

- **V1 — the other-case example names no direction, so a build that folds only one side passes it**
  (test-architect B1). Applied as proposed: AC-1.1's property tests each way round; C3 and C4 step 6 read "each case
  folded, differ".

## C/D applied as proposed

- spec-review C1 (`_compare_with_target` hands the companion caller the body of its first read; no third read);
  spec-review C2 = test-architect C1 (the classes never from the first word or `CreateCall`; splitting is
  `lexer_splits`'s answer); spec-review D1 (AC-1.1's clause has a verb).
- test-architect C2 (AC-3.2 covers an answer with no string name), C3 (UB-2 gains
  `test_a_claims_place_answering_another_name_runs_the_claims_verbs`).

Verdict: APPROVED AS REVIEWED (tier M cap reached, every finding applied).
