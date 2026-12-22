# Evidence report — issue #97, hidden comment marker (tier M)

Verdict: VERIFIED (adversarial verifier, round 1: `review/adversarial-verifier/verify-01.md`).

## Captures

| Step | Capture | Result |
|---|---|---|
| Wave 1 red (tasks 1.1–1.3) | `red/wave-1.txt` | `142 failed, 88 passed`; every failure an `AssertionError`; `red_for_right_reason.py`: OK |
| Wave 1 green (tasks 1.1–1.5) | `green/wave-1.txt` | `230 passed` |
| Wave 2 red (tasks 2.1–2.3) | `red/wave-2.txt` | `41 failed, 984 passed`; every failure an `AssertionError`; `red_for_right_reason.py`: OK |
| Wave 2 green (tasks 2.1–2.5) | `green/wave-2.txt` | `1025 passed` (incl. the unchanged `call` refusal suites, UB-4) |
| Wave 3 + F.1, the end-to-end check | `ci/pr-146-run-51176154050.txt` | CI run 51176154050 on PR #146 head `6f9d55d`, `success`: `forge` 30 passed, `forge-gitlab` 30 passed, `verify (tests)` 5703 passed |
| Mutation and audit | `verify/mutant-wave-1.txt`, `verify/mutant-wave-2.txt`, `verify/full-suite.txt` | 27 mutants: 26 killed, 1 equivalent (marking before `_check_names`, O-1) |
| Rework 1 (standards ST-B1) | `green/rework-1.txt` | the steward suite after naming the arguments of the new call sites |

## Panel, one delta pass over the diff `a90e595..6f9d55d`

- security, devops, best-practice, test-architect: CLEAN (0 A, 0 B).
- standards: one B (ST-B1, positional arguments at eleven call sites the change added to `test_merge_steward.py`),
  fixed in rework 1 with no behaviour change; ST-D1 (wording) needs no change.
- test-architect C1 (forge tasks unticked before the CI verdict) is closed by the CI capture above.

## Local checks

`run_checks.py --group lint --group types --group security`: 5 passed, 0 failed (ruff check, ruff format, mypy over
267 source files, bandit, detect-secrets).
