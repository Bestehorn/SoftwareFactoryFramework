# Review — VERIFY iteration 02 (delta aggregate)

Iteration 1 covered the implemented diff `origin/main...a8f6016` with the full panel and the adversarial verifier.
Iteration 2 is a delta over `a8f6016..cfe9bf5` (the fixes and the gap tests), with the standards lane and the
verifier. Verdict: READY. The change is verified; only the whole-suite run (UB-10) is owed by CI.

| Lane | Iteration 1 | Iteration 2 |
|---|---|---|
| adversarial-verifier | REFUTED F-1..F-6 (29 surviving mutants of unexercised lines) | VERIFIED (each mutant killed alone) |
| standards-reviewer | NOT-READY, B1 | READY, A+B 0 |
| best-practice-reviewer | READY | not re-run (no finding) |
| security-reviewer | READY | not re-run (C1 routed to the ledger) |
| devops-iac-reviewer | READY | not re-run (C1 routed to the ledger) |
| test-architect | READY, 45 of 45 covered | not re-run (C1 applied) |
| spec-review-agent | READY | not re-run (C1, C2, D1, D2 applied) |

## Fixed

- Standards B1: the trees check of the structured paths lives once, in `release.structured_in_trees` (debf17d).
- Verifier F-1..F-6: gap tests for the gate's fail-open paths, the structured copy and target refusals, the overlay
  shape rules, the lock rules, the layout and release source refusals, and `project_copy` (76b1942).

## C/D applied

- Iteration 1: the `noqa: SLF001` markers in the gate; the installer USAGE for `verify`'s skipped classes and `own`'s
  path-rule refusal; the setup prompt's gate paragraph (it asks git for a reftable HEAD); the AC-8.4 test pins the
  overlay route's words; DL-036 records the section comparison without trailing blank lines.
- Iteration 2: one `lock_outcome` helper behind the two lock test helpers; `expected_exception` and `pattern` named;
  the gate paragraph re-wrapped (cfe9bf5).

## Not applied

- Standards iteration 1 C2 (derive `lock.IDENTITY_SHAPES` from `structured.FORMATS`): declined, DL-037.
- Security C1 (the gate's case-exact lock lookup) and devops C1 (the promotion step for
  `templates/framework-entries/*`): findings-ledger rows.
