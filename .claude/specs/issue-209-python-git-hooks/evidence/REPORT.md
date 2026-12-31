# Evidence report — issue #209 (PR #218)

## The change

The tracked git hooks are one Python program: `templates/githooks/pre-commit` and `pre-push` are the same file, and it
picks its stage from its own name. The setup step `src/payload/scripts/setup_hooks.py`, installed as
`scripts/setup_hooks.py`, points the local `core.hooksPath` at `.githooks` when git would not choose the tracked hooks.
It runs from:
- `framework_install.py install` and `apply`, after their last write;
- the setup prompts' Part 2.3;
- `prompts/update.txt` step 3, as the staged copy;
- the `git-hooks-path` session-start gate, `src/hooks/gate_git_hooks.py`.

`templates/setup-hooks.sh.template` and its layout row are gone.

## Test-first, per wave

| Wave | Red (right reason) | Green |
|---|---|---|
| 1 — setup step, resolver `names`, stubs | red/wave-1.txt: 70 failed, 6 passed | green/wave-1.txt: 77 passed |
| 2 — hook program, gate, installer calls | red/wave-2.txt: 53 failed, 199 passed | green/wave-2.txt: 252 passed |
| 3 — layout row, prompts, README, E2E | red/wave-3.txt: 13 + 2 failed | green/wave-3.txt: 1003 passed + 4 E2E passed |

`.claude/hooks/red_for_right_reason.py` judged every red capture an assertion failure. The verifier's audit agrees.

## Whole suite and the end-to-end check

- Head fee74db (`origin/main` 678a13c merged in 74f165c, merge fixes in 257b650): run 52954935867 succeeded on 10 of 10
  jobs. `verify (tests)` ran 10809 tests, all passed. `installer-e2e` passed on ubuntu-latest and windows-latest, 28 tests
  each, including `e2e_git_hooks.py ....` (regress/ci-52954935867-fee74db.txt; task F.1).
- The merge found two interactions with issue 170:
  - its `own` verb wrote the lock through `write_all`, and now writes it directly (DL-023);
  - its ownership-classes E2E fixture had no `.githooks/`, and now ships the row every release has (DL-024).

## Verification (iteration 01, diff `678a13c..fee74db`)

- adversarial: REFUTED R1. 19 mutants were all caught, but the gate's own failure paths never ran in a test.
- spec conformance: READY.
- test-architect: TEST-READY, 33 of 33 criteria covered.
- security: CLEAN.
- best-practice: CLEAN.
- devops: CLEAN.
- standards: NOT-CLEAN on V-B1, three commit subjects over 72 characters. It was downgraded to a residual, because
  the fix is a force-push of the pushed branch (DL-026).
- The fix batch for R1 (DL-025) adds rows to `src/hooks/tests/test_gate_git_hooks.py` for the gate's failure paths.
  Each row is shown red against a mutated gate (verify-fix-green.txt). The C items are applied: F.1 is ticked, and
  design deviation 5 names the gate's and the setup step's copied constants.
- Iteration 02 (`fee74db..09ec236`), adversarial: VERIFIED. All 11 mutants of the paths R1 named are caught by the new
  rows, and each restore is clean. The gate's coverage went from 19 missed lines to 1, which is a line no criterion
  covers. No test was weakened.

## Operator note for the release

Until the interpreter question on the issue is answered, the hooks start on `python`. On a Linux or macOS host without
a `python` command, every commit fails, and the session-start gate says so at session start.

## Residuals

These are findings-ledger rows of 2026-12-30 and 2026-12-31 on the git hooks:
- chaining to a system hooks tool;
- Git 2.54 config hooks;
- `gate_tdd` and `include.path`;
- the wording of `file-organization.md` rule 3;
- the concurrent NOT ENABLED message;
- Windows unit coverage of the hook program;
- the Windows pipe encoding;
- the hooks' static checks;
- execute bits on a symlink;
- the setup step's crash line;
- the copied constants;
- the commit subject cap.
