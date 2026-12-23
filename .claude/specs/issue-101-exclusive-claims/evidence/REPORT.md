# Evidence report — issue #101, exclusive claims by an atomic claim label (tier M)

Verdict: VERIFIED (adversarial verifier, iteration 2: `verify/verifier-report-iteration-02.md`; iteration 1 REFUTED
R-1, R-2 and C-1 to C-5: `verify/verifier-report.md`, closed by rework 1).

## Captures

| Step | Capture | Result |
|---|---|---|
| Wave 1 red (T1–T5) | `red/wave-1.txt` | `296 failed, 185 passed`; `red_for_right_reason.py`: OK |
| Wave 1 green (T1–T8) | `green/wave-1.txt` | `526 passed` |
| Wave 2 red (T9–T12) | `red/wave-2.txt` | `144 failed, 590 passed`; `red_for_right_reason.py`: OK |
| Wave 2 green (T9–T14) | `green/wave-2.txt` | `757 passed` |
| Wave 3 red (T15) | `red/wave-3.txt` | `46 failed, 144 passed`; `red_for_right_reason.py`: OK |
| Wave 3 green (T15–T19) | `green/wave-3.txt` | `625 passed` |
| Wave 4 (T20, T21), collection and layout | `green/wave-4.txt` | `22 passed` |
| T23, docs, corpus budget and contracts | `green/final-t23.txt` | `73 passed` |
| T22, the end-to-end check | `ci/pr-147-run-51222660857.txt`, `verify/ci-forge-jobs.txt` | CI run 51222660857 on PR #147 head `9b0d08a`, `success`, 7/7 jobs: `forge` 34 passed and `forge-gitlab` 34 passed, each with the four `forge_claim_race.py` tests PASSED; `verify (tests)` 6151 + 1055 passed |
| Mutation, iteration 1 | `verify/mutant-wave-*.txt` | W1a, W1b, W1c, W2a, W2c, W3 killed; R-1 (`mutant-wave-2b.txt`) and R-2 (`mutant-wave-2d.txt`) survived |
| Rework 1, texts (devops B1) | `green/rework-texts.txt` | `634 passed` |
| Rework 1, claim verbs (R-1, R-2, C-1..C-5, test-architect B1 C2, devops C1) | `green/rework-1.txt` | `1061 passed` |
| Mutation, iteration 2 | `verify/iteration-02-*.txt`, `verify/coverage-iteration-02.txt` | R-1, R-2, C-1..C-5 and W3 killed; `claim_label.py` 100% (both), `claim.py` and `issue.py` 99%, every added line run |

## Panel, one delta pass over the diff `9e52239..9b0d08a`

- security: CLEAN (0 A, 0 B, 0 C).
- best-practice: 0 A, 0 B; BPV-C1 (GitLab's create looks up ancestor-group titles) applied to design D1.
- test-architect: B1 (GitHub start refusals did not check that the holder is named) and C2 (no GitHub re-read naming
  another claimer) fixed in rework 1; C1 closed by the CI capture above.
- standards: B1 (`json.dumps` positional) fixed; B2 (an 84-character commit subject on the pushed branch) rejected,
  DL-023; C1 (GitLab raises pass the message positionally, package-wide) is a findings-ledger row; D1 needs no change.
- devops: B1 (a resumed session would release with its own run id) fixed by defining the run id as the claiming run's
  at every text site and in design D2; C1 (GitLab start refusal names no retire command) fixed in `_retire_hint`.

## Local checks

`run_checks.py --group lint --group types --group security` on `75d72e8`: 5 passed, 0 failed (ruff check, ruff format,
mypy, bandit, detect-secrets). The whole-suite verdict for the final head is the CI run of the push that carries this
report, quoted in the issue's closing comment.
