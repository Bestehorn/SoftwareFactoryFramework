# Evidence report — issue #168: the installer engine

Branch `issue-168-installer-engine`, PR #190. Tier L. Spec: `requirements.md`, `design.md`, `tasks.md`; decisions
DL-001..DL-013 (`decisions/decision-log.md`).

## Criterion → test → capture → verdict

Suites: G `test_framework_installer_git.py`, C `…_cache.py`, P `…_paths.py`, K `…_checksums.py`, Y `…_layout.py`,
L `…_lock.py`, R `…_release.py`, J `…_project.py`, N `…_planning.py`, V `…_verifying.py`, M `…_commands.py` (all in
`src/payload/test/`); T `test/test_framework_install_texts.py`, S `test/test_framework_install_layout.py`,
Q `test/test_framework_install_ci_job.py`, X `src/payload/test/test_run_checks.py`; E the end-to-end suite
`test/e2e_installer/e2e_installer.py` (CI job `installer-e2e`, Ubuntu and Windows).

| Criteria | Tests | Captures | Verdict |
|---|---|---|---|
| AC-1.1–1.7 (install, Kiro-only, markers, plan-only, refusals, isolated git) | Y, R, M, S, E | red/wave-2,3,5,6; green/wave-2,3,5,6, wave-6-layout | green |
| AC-2.1–2.4 (lock, checksum file, `sha256sum --check`) | L, P, K, R, E | red/wave-2,3; green/wave-2,3, final-e2e | green |
| AC-3.1–3.5 (bare cache only, fetch only when absent, isolation, determinism) | G, C, R, K, E | red/wave-1,2,3,5; green/wave-1,2,3,5, verify-fixes | green |
| AC-4.1–4.8 (plan) | C, N, M | red/wave-2,4,6; green/wave-2,4,6 | green |
| AC-5.1–5.5 (apply) | J, M, E | red/wave-3,6; green/wave-3,6 | green |
| AC-6.1–6.5, AC-7.1–7.3 (verify, status) | V, M | red/wave-4,5; green/wave-4,5 | green |
| AC-8.1–8.2 (project CI runs `verify --offline`) | X, T | red/wave-1; green/wave-1 | green |
| AC-9.1–9.4 (update.txt, `## UPDATE`) | T | red/wave-1; green/wave-1 | green |
| AC-10.1–10.3 (exit statuses, refusals change nothing) | V, M | red/wave-5,6; green/wave-5,6, verify-fixes | green |
| AC-11.1–11.5 (end-to-end, CI job) | E, Q, `test/test_forge_suite_layout.py`, `test/cdk/test_boundaries.py` | red/final-e2e, final-ci-job; green/final-e2e, final-e2e-dl011, final-ci-job, verify-fixes | green |
| UB-1–UB-3 (unchanged behaviour) | G, T, the toolchain-integrity guard in every capture | all green captures | green |

## CI

- Run 52364002957 on 60fb688 (the implementation push): red, 34 failures across 3 jobs from 3 root causes:
  - R1, the fixtures' `is_link` read `stat.IO_REPARSE_TAG_MOUNT_POINT`, which exists on Windows only (24 unit tests,
    8 end-to-end tests on Ubuntu, one mypy error);
  - R2, GNU `sha256sum --check` quotes a file name holding a space;
  - R3, issue #99's every-job-on-ubuntu-latest guard rejected the `installer-e2e` matrix job (DL-012).
- Run 52373660063 on 0cec7e9 (the one fix push): success, all nine jobs. `verify (tests)` 8083 passed;
  `installer-e2e` 8 passed on Ubuntu and 8 passed on Windows; `forge` 52 passed, `forge-gitlab` 49 passed; `report`
  records `installer-e2e job: success`. CI runs of the change: two pushes, one red with three root causes.

## Verification

- verify-01 panel on 60fb688: test-architect and best-practice CLEAN; security B1 (one shared cache answered a second
  source with the first source's commit), fixed by DL-013 with `C::test_each_source_has_its_own_cache`; standards B1
  (entry-script usage) and D1 fixed; devops B1–B3 were R1–R3; adversarial-verifier REFUTED only on the red CI run
  (23 of 23 mutants killed, no vacuous or dodged test, every red capture red for the right reason). The C-grade notes
  are three findings-ledger rows.
- verify-02 delta on 0cec7e9: security CLEAN (its B1 probe re-run: each source got its own cache and its own
  commit; a bound cache refuses another source before any git call). adversarial-verifier VERIFIED: CI run
  52373660063 success; the DL-013 mutants (constant `cache_key`, no bound-source guard, `ensure` binding no source)
  and the DL-012 mutants (a second job off `ubuntu-latest`, no matrix) were each caught; the `sha256sum` unquoting
  mutant passes on Windows (Git for Windows prints bare names) and is caught on Linux, where run 52364002957 showed
  GNU's quoted name; no vacuous, skipped or deselected test.

## Diff (`git diff --stat 4d451ed..HEAD`, spec excluded)

43 files: the engine (`src/payload/scripts/framework_installer/`, `framework_install.py`), its suites and fixtures,
`run_checks.py` and its test, the CI templates, `prompts/update.txt`, both `## UPDATE` sections, `ci.yml`, the
end-to-end suite, the map and the findings ledger.
