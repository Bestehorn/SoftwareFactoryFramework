# Evidence report — issue #172: work an issue in the no-commit mode, with no tracker writes, ending at an open pull request

This is a tier M change, delivered as PR 227.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the disclosure member and the hooks' mode reader | T1.1–T1.4 | `red/wave-1.txt`: 18 failed, 658 passed | `green/wave-1.txt`: 676 passed |
| 2 — the wrappers' refusal | T2.1–T2.4 | `red/wave-2-wrappers.txt`: 77 failed, 810 passed | `green/wave-2-wrappers.txt`: 887 passed |
| 2 — the gates | T2.5–T2.11 | `red/wave-2-gates.txt`: 8 failed, 1048 passed | `green/wave-2-gates.txt`: 1056 passed |
| 3 — the work texts, the rules and docs, Rule 8 | T3.1–T3.9 | `red/wave-3.txt`: 37 failed, 1315 passed | `green/wave-3.txt`: 1352 passed |
| 4 — the end-to-end checks | T4.1–T4.2 | forge-only modules; they run in the `forge` and `forge-gitlab` jobs | `green/wave-4.txt`: 95 passed |
| Final — the map and the ledger | F.1–F.2 | — | `green/final.txt`: 611 passed; `green/installer-e2e.txt`: 48 passed |
| Verification fixes (DL-026) | V-1, V-2, V-3 | the mutants in `verify-01.md` | `green/verify-fixes.txt`: 821 passed |

T2.11 pins behaviour that already held, so it was green before any implementation, as planned. Its result is part of the wave 2 gates green run.

## CI verdict

Run 53086219443 on 4f65bba concluded `success`, with all ten jobs green:

| Job | Result |
|---|---|
| verify (tests) | 11,497 passed, plus 1,273 in the second group |
| forge | 58 passed |
| forge-gitlab | 51 passed |
| e2e | 3 passed |
| installer-e2e (Windows) | 48 passed |
| installer-e2e (Ubuntu) | 48 passed |

No job reported a skipped test.

The end-to-end check `forge_no_commit_session` ran in both forge jobs:
- In `forge`, issue #20 kept its labels, assignees, comments and state, and PR #21 is open.
- In `forge-gitlab`, issue #17 kept the same four things, and MR !4 is open.

The verification fixes (8267ff8) add tests only. The CI run for the pushed head is recorded on PR 227.

## Verification

- `review/adversarial-verifier/verify-01.md`: REFUTED on V-1, V-2 and V-3. Each was a surviving mutant on a line this change added:
  - V-1: the wrappers' handling of a missing or failing `install_mode` import;
  - V-2: `call` with an ID that no record declares;
  - V-3: `record_mode` given a disclosure that is no answer.
- DL-026 closed all three with tests only.
- `review/adversarial-verifier/verify-02.md`: **VERIFIED**.
  - Seven mutants were tried: the three from verify-01 and four siblings on the same lines. Every one was killed.
  - Five failed on assertions about behaviour. V1d and V2b failed because the product code raised at the mutated line, after every fixture had run.
  - No vacuous or dodged test was found.

## Residuals

Each bullet of design § Residuals is routed as follows:
- to #191: the shared claim place;
- to #186: writes to a companion's tracker;
- to #196: the Kiro texts;
- to findings-ledger rows (subject "no-commit work session"): the rest.
