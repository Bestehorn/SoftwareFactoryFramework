# Evidence report — issue #173: the release workflow, its notes, and the contract line in the update issue

Tier M.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the contract line and the crossed releases' notes in the update issue | T1–T3 | `red/wave-1.txt`: 20 failed, 233 passed, every failure an `AssertionError` | `green/wave-1.txt`: 458 passed |
| 2 — `scripts/framework_release.py` and its forge module | T4–T6 | `red/wave-2.txt`: 39 failed on assertions, 13 passed | `green/wave-2.txt`: 529 passed |
| 3 — `.github/workflows/release.yml`, its pins, `docs/releasing.md` | T7–T9 | `red/wave-3.txt`: 5 failed (`the release workflow .github/workflows/release.yml does not exist`), 3 passed | `green/wave-3.txt`: 848 passed |
| Rework 1 — verify-01's F1 to F4, test rows only (DL-028) | — | `red/rework-1.txt`: the four mutants (previous-tag refspec dropped, trunk refspec dropped, `sys.exit(main())` → `main()`, the `RefusedTagMissingError` raise deleted) each killed by an `AssertionError` in its new row | `green/rework-1.txt`: 65 passed |

The rows that hold on today's code passed in every red capture (UB-2, UB-4 in wave 1; UB-5, UB-6 in wave 3). The forge
modules of T2 and T5 are not run locally against a forge; CI's `forge` and `forge-gitlab` jobs run them.

## CI and verification

- Run 52553548777 on 685d782: `forge` 3 failed, 54 passed; every other job green (`verify (tests)` 8546 passed).
  The one cause: `repos/list-releases` listed no release about two seconds after the create call answered its URL.
  The forge module's fixture now re-reads the listing, bounded, until it shows the release (DL-027); no assertion
  changed.
- `verifier-report.md` (verify-01): REFUTED F1 to F4, four surviving mutants and no code defect; 55 of 58 mutants
  killed, no dodged test, every red capture failed for the right reason. Rework 1 adds a row for each (DL-028).
- Run 52568642797 on df5045c concluded `success`, all nine jobs: `forge` 57 passed (the four
  `forge_framework_release.py` tests and the five `forge_framework_update.py` tests among them), `forge-gitlab`
  50 passed (`forge_framework_update.py` among them), `verify (tests)` 8551 passed with nothing skipped
  (`test_framework_release.py`, `test_release_workflow.py`, `test_framework_update_issue.py` among them),
  `installer-e2e` on both runners, lint, types and security green.
- `verifier-report-02.md` (verify-02, on df5045c): **VERIFIED**. 9 mutants (F1 to F4 and five variants) all killed;
  the new rows are not vacuous, and the command-line row reaches no network and needs no credential.

## T10 verify

- `run_checks.py --group lint --group types --group security`: `CHECK SUMMARY - 5 passed, 0 failed, 0 skipped`.
- `git diff origin/main --stat` names the files of T1 to T9, this spec directory, `docs/findings-ledger.md`, and one
  file outside the plan: `test/test_forge_suite_layout.py`. Its `WorkflowReader` named `.github/workflows/ci.yml` in
  every parse error, also when T7's test reads `release.yml` with it; it now takes the file's name (default
  `ci.yml`, so its own tests are unchanged) and `test_release_workflow.py` passes `release.yml`. A fix of two lines,
  made here rather than filed (`issue-filing-discipline.md` branch 2). The four modules that use the reader:
  33 passed.
- No `src/payload/scripts/framework_update_check.py`, no `.github/workflows/ci.yml`, no `files` entry of
  `config/toolchain.json` in the diff (UB-1, UB-5, UB-6).
- Findings-ledger rows, open: the window between the re-read and the create call; the job token's create call first
  running at the first real release; the Node 20 majors of `actions/checkout` and `actions/setup-python`.
- Docs against the implementation: the commands and options `docs/releasing.md` names (`notes --tag --commit`,
  `publish --tag --token-stdin`, the wrapper's `list-runs --workflow`) are the ones `framework_release.py` `_parser`
  and `github_api/commands/ci.py` define; the workflow's triggers, permissions and step are pinned by
  `test_release_workflow.py` (wave 3 green).
