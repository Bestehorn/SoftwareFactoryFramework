# Issue 91 — evidence report

The framework settings change: one committed file, a shipped schema and one accessor. Tier L. PR 151, branch
`issue-91-framework-settings`, base de87cc6.

## What was built

- `src/payload/scripts/framework_settings.py`, the accessor. It holds the schema of every `delivery.*` and `gitlab.*`
  key with today's defaults, and the commands `schema`, `get`, `list`, `set`, `check` and `migrate`.
  - `--trunk` reads the trunk's committed file through one `git cat-file --batch`.
  - `gitlab_token` serves `credentials/gitlab-pat.txt`, or a legacy `config/gitlab.json` only while git ignores it.
  - Writes go through `mkstemp`, `fsync` and `os.replace`. A refused replace is retried with a growing pause
    (DL-014).
- The readers go through the accessor:
  - `src/hooks/hooklib.py` `delivery_settings` loads it by path, unregistered, and fails open;
  - the merge-steward and claim gates, both wrappers, `gitlab_api/transport.py` and `merge_steward.py`.
- For one release the old files `config/delivery.json` and an ignored `config/gitlab.json` still answer where the new
  files are absent. `migrate` moves them, verifies the result, then deletes them.
- `templates/config/framework.json.template` replaces the two old templates.
- The texts:
  - `prompts/update.txt` gains its `## Settings` migration, run in the update worktree and in the main checkout;
  - the setup prompts install the accessor;
  - the client texts run `get delivery.merge`;
  - the CI templates change in comments only.

## Test-first captures (`evidence/`)

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1, accessor | T1, T2 | `red/wave-1.txt`: 95 failed, each on the missing accessor | `green/wave-1.txt`: 95 passed |
| 2, readers | T3 to T6 | `red/wave-2.txt`: 1131 failed, 3859 passed | `green/wave-2.txt`: 4990 passed; `green/wave-2-scans.txt`: 85 passed |
| 3, texts | T7 to T10 | `red/wave-3.txt`: 34 failed, 1591 passed | `green/wave-3.txt`: 1625 passed |
| VERIFY rework | DL-014 | `red/verify-rework.txt`: 3 failed against 42f3a58 | `green/verify-rework.txt`: 847 passed |
| VERIFY refutations | DL-015 | each new test fails under its mutant (`verify/verifier-report-2.md`) | `green/verify-refutations.txt`: 432 passed |
| VERIFY R12 | DL-016 | `red/verify-r12.txt`: 2 failed with the pause removed from `_replace` | `green/verify-r12.txt`: 110 passed |

Each red failure is for the right reason:
- wave 1: the accessor is absent;
- wave 2: the old readers parse the old files;
- wave 3: the texts and templates are not yet written, and `test_layout` names the new template before it exists;
- rework: one replace attempt where five were expected, a transient refusal surfaced as an error, and an escaped
  `ValueError`;
- R12: no pause recorded where two and four were expected.

## Whole-suite verdict (CI)

- Run 51345209261 (`ci`, pull_request) on 42f3a58: success, 7 of 7 jobs green.
  - The tests leg shows `6452 passed` and `1055 passed` (hooks), with 0 skipped.
  - forge and forge-gitlab show 34 passed each.
  - The E2E module ran at 99% line coverage.
- The run for the final head, which adds the VERIFY rework and its tests, is quoted in the closing note on #91.

## End-to-end check

`src/payload/test/test_framework_settings_e2e.py` (design § End-to-end check):
- the CLI against a checkout with a bare remote: `get`, `check`, `set` refused before `migrate`, `migrate`, `--trunk`
  before and after the push, the machine file, a misspelt key, a wrong layer, another remote;
- `merge_steward.py deploy-guard` reading the trunk and remote from `config/framework.json`, and again from a legacy
  `config/delivery.json`.

It runs in CI's `verify` job, tests leg, with no rows skipped.

## Verification

The adversarial verifier ran three passes:
- **Report 1** (`verify/verifier-report.md`): REFUTED R1–R11; 11 of 40 mutants stayed green.
  - Each survivor got a test that tells the mutant apart, in 709e69b (DL-015).
  - No production code changed: each survivor's code already met its criterion.
- **Report 2** (`verify/verifier-report-2.md`, on 709e69b):
  - each of R1–R11 is killed by its new test, and 7 of 8 mutants of the rework are killed;
  - REFUTED R12: the pause between retries in `_replace` was untested.
  - Fixed in 3a502ce (DL-016): the retry tests now record each pause and assert the growing sequence.
- **Report 3** (`verify/verifier-report-3.md`, on 3a502ce): VERIFIED.
  - Each of three mutants fails both retry tests, on the pause assertion: the pause removed, a constant pause,
    and a zero pause.
  - The runs before and after give 110 passed.
- No vacuous test was found: no skip, xfail or deselect, and no test or assertion removed.

The VERIFY review lanes (`review/<lane>/iteration-04.md`):

| Lane | Verdict | Findings and outcome |
|---|---|---|
| devops | READY | none |
| standards | READY | ST4-C1: D1 restated to name `TokenMissingError` |
| test-architect | READY | TA4-C1: delivery-gates row for a non-string legacy value, added |
| security | NOT-READY, then fixed | SE4-B1: the `config/gitlab.json` copy is one shell `cp`. SE4-C1: token-file wording |
| best-practice | NOT-READY, then fixed | BP4-B1: retry of a refused `os.replace`. BP4-C1: conversion errors are settings errors |

The best-practice residual is a ledger row: the same single replace in `hooklib.write_json_atomic` and
`gate_scoped_temp`, outside this diff.

## Checks

- `run_checks.py --group lint --group types --group security`: 5 passed, 0 failed, at 42f3a58, after the rework
  and at 3a502ce.
- The toolchain diff against origin/main is empty.
- `templates/ci/` differs in comment lines only.

## Residuals

Design § Residuals is posted on #91. The removal of the fallback is #92, and `set` opening a PR is #95.
