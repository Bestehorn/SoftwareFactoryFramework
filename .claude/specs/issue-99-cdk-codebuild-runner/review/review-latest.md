# Review — latest (design iteration 01)

Lanes: spec-review NOT-READY (1 B), standards READY (0), best-practice NOT-READY (2 B), security NOT-READY (2 B),
devops NOT-READY (1 B), test-architect NOT-READY (7 B). Total 0 A, 13 B.

13 B findings across 5 lanes → 6 root causes:

| Group | Findings | Root cause | Fix (restate or remove) |
|---|---|---|---|
| G1 | best-practice B1, devops B1 | termination protection makes a failed first create unrecoverable without a by-hand AWS change | remove it from both stacks (DL-009) |
| G2 | test-architect B1, B2, B3, B4, B6, B7 | test oracles taken from the code's constants, or examples too weak to kill a named mutant | restate the Correctness Properties and Testing Strategy as each finding proposes |
| G3 | security B2, test-architect B5 | the no-leak checks run only on paths that raise nothing | failing-path examples with sentinels and `caplog` at DEBUG |
| G4 | security B1 | `run` has no token-file seam, so a test could read the live token file | `token_path` parameter; tests use `tmp_path` only |
| G5 | best-practice B2 | the AC-3.1 example ignores the stack tag on the secret | expect `Name`, `Description` and `Tags` |
| G6 | spec-review B1 | Operability gives the deploy to the operator, though the ask leaves them only the token | the run executes the deploy and the e2e group |

Accepted C/D (restatements, no new scope): spec-review C1–C4, D1, D2; standards C1–C7, D1 (rename optional, not
taken); best-practice C1, C2; security C1 (DL-010), C2; devops C1 (merged with spec-review C3), C2, D1;
test-architect C1–C10 (C3's ini oracle reads "one key" after standards C5).

Conductor-owned: spec-review C5 and standards C8 (`prompts.md`) are applied by the conductor. best-practice C3 (the
jsii kernel temp directory) is a findings-ledger row, written with the change.

Residuals added: a resource policy on the token secret (security); removing an account leaves its stacks (devops);
`cdk bootstrap` replaces a custom bootstrap template at or below the CLI's version (devops); alarms or a dispatch probe
(devops). Requirements and design keep `## Residuals` at 10 lines or fewer.

Next: spec-author applies all of the above in one pass; iteration 02 is a delta review by the five NOT-READY lanes.
