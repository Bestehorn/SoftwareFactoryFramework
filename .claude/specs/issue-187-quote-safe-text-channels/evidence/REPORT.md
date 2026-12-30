# Evidence report — issue #187: free text holding quotes reaches both forge wrappers intact

Tier M. PR 201. Implementation head d4df2b6.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the readers | T1–T4 | `red-wave-1.txt`: 91 failed, 247 passed, every failure an `AssertionError` | `green-wave-1.txt`: 338 passed |
| 2 — file options, `call`, `dequeue-pr`, search | T5–T17 | `red-wave-2.txt`: 307 failed, 1312 passed, every failure an `AssertionError` | `green-wave-2.txt`: 1799 passed |
| 3 — the shared quoting text | T18–T23 | `red-wave-3.txt`: 86 failed, 318 passed, every failure an `AssertionError` | `green-wave-3.txt`: 482 passed |

The wave 2 green run includes the guards that pin the existing behaviour: the GraphQL-only pin of `refuse_both_bodies`, both comment-marker suites, and both forge layout suites. The wave 3 green run includes both corpus budgets, the install layout, both contract suites and the intake twins. A further 1,123 tests across the other suites that read the changed prompts, settings and texts passed locally. `run_checks.py --group lint --group types --group security` reported `CHECK SUMMARY - 5 passed, 0 failed, 0 skipped`.

## CI verdict (T24)

Run 52462812269 on d4df2b6 concluded `success` (`ci-verdict.txt`):
- verify (tests): 8,485 passed.
- forge: 53 passed. forge-gitlab: 50 passed.
- installer-e2e: 8 passed on Windows and 8 on Ubuntu.
- No job reported a skip.

The end-to-end case `test_quote_bearing_text_and_a_phrase_cross_no_argv` PASSED in both `forge` and `forge-gitlab`.

## Verification

`verifier-report.md`: **VERIFIED**.
- 18 mutants were tried, 4 in wave 1, 11 in wave 2 and 3 in wave 3, and every one was killed (`verify/mutant-wave-*.txt`).
- No vacuous or dodged test was found.
- The red runs failed for the right reason.
- Every acceptance criterion and UB clause has a test that fails when it breaks.

## Residuals

There is one findings-ledger row for each bullet of design § Residuals: argv-only values, F10, F8, no PowerShell 5.1 job, the filing hook, and Kiro. Two more rows record observations from this run:
- A repeated `checklist --tick` keeps only its last value.
- GitLab `call` names `-f/-F` for a file member's undocumented name.
