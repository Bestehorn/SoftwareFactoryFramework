# Adversarial verification, issue 168 (installer engine), iteration 01

Subject: branch `issue-168-installer-engine`, head `60fb68825c364548f1096752bdb6958fb2ecb4a4`, PR 190. 2026-12-28.
Every result below was regenerated in this run.

## Claims

| Id | Claim | Command | Result |
|---|---|---|---|
| C1 | Whole suite green on the pushed SHA | `github_wrapper.py wait-run 52364002957 --timeout-seconds 540`, `get-run`, `get-logs --failed-only` | REFUTED |
| C2 | Each wave's tests kill a mutant of its behaviour | `run_tests.py <wave tests>`, section 2 | FAILED-TO-REFUTE (23 of 23) |
| C3 | No vacuous, skipped, xfailed or deselected test; no mock of the unit under test | Grep and AST scan | FAILED-TO-REFUTE |
| C4 | Red captures failed on an assertion, not a load error | `.claude/hooks/red_for_right_reason.py` on all 9 | FAILED-TO-REFUTE |
| C5 | Changed lines are exercised | `run_tests.py --coverage <15 installer test files>` plus mutants | FAILED-TO-REFUTE |
| C6 | Installer e2e green | `run_tests.py --workers 1 test/e2e_installer -o addopts=` (Windows, restored tree) | FAILED-TO-REFUTE: `8 passed in 54.08s` |

## 1. Whole-suite verdict (C1): REFUTED

- `wait-run`: `{"run_id": 52364002957, "status": "completed", "conclusion": "failure", ...}`, exit 10.
- `get-run`: head_sha `60fb68825c364548f1096752bdb6958fb2ecb4a4` (equals HEAD), pull_request, run_number 243.
- Jobs that succeeded: installer-e2e (windows-latest), forge, forge-gitlab, verify (lint), verify (security).
- Jobs that failed:
  - installer-e2e (ubuntu-latest)
  - verify (tests): `25 failed, 8057 passed`
  - verify (types)
  - report

34 failures across 3 jobs come from 3 root causes:

- **R1: 32 failures (23 unit tests, all 8 Ubuntu e2e tests, 1 mypy error).**
  - Cause: `src/payload/test/framework_installer_fixtures.py` `is_link` reads `stat.IO_REPARSE_TAG_MOUNT_POINT`. Linux Python has no such constant, so `collect` and `snapshot` raise AttributeError.
  - What CI shows:
    - The e2e reports "the end-to-end world could not be built: AttributeError".
    - mypy: `framework_installer_fixtures.py:518: error: Module has no attribute "IO_REPARSE_TAG_MOUNT_POINT"`.
  - The engine's `paths.py` guards the constant with `sys.platform == "win32"`; the fixture does not.
  - AC-3.5 (POSIX) and AC-11.4 (the Ubuntu job) have no green evidence.
- **R2: 1 failure.**
  - The test `test_framework_installer_commands.py::test_sha256sum_check_reports_ok` expects `.claude/rules/house rules.md: OK`. GNU sha256sum on Ubuntu printed `'.claude/rules/house rules.md': OK`, quoting a name with a space.
  - The line does report OK, so the test's expected output only matches Windows.
  - AC-2.3 has no green test on Linux.
- **R3: 1 failure.**
  - The existing test `test/cdk/test_boundaries.py::test_every_ci_job_runs_on_ubuntu_latest` asserts every job runs on `ubuntu-latest`. The new `installer-e2e` job uses `runs-on: ${{ matrix.os }}`.
  - AC-11.4 requires a Windows runner, and the change left the existing boundary test unreconciled, so a guarded behaviour is now red.

## 2. Mutants (C2): all killed

There was one mutation per run. The wave's tests ran through `run_tests.py`, then `git checkout -- <file>` and `git status` re-checked the tree.

| Wave | File | Mutation | Tests | Result |
|---|---|---|---|---|
| W1 | `git.py` | `credential.helper=` changed to `credential.useHttpPath=false` | test_framework_installer_git | 2 failed |
| W1 | `run_checks.py` | engine-absent exit 1 changed to 0 | test_run_checks -k framework_verify | 1 failed |
| W1 | `prompts/update.txt` | step 5 "worktree" changed to "checkout" | test_framework_install_texts | 2 failed |
| W2 | `paths.py` | `git~1` dropped from GIT_NAMES | test_framework_installer_paths | 1 failed |
| W2 | `checksums.py` | `normalised` returns its input | test_framework_installer_checksums | 2 failed |
| W2 | `layout.py` | `apply_rewrite` applies only `[:1]` | test_framework_installer_layout | 1 failed |
| W2 | `git.py` | ancestor-of-main check off | test_framework_installer_cache | 1 failed |
| W3 | `lock.py` | `_check_format` off | test_framework_installer_lock | 1 failed |
| W3 | `project.py` | `LOWEST_COUNTER` 2 changed to 1 | test_framework_installer_project | 1 failed |
| W3 | `release.py` | symlink added to FILE_MODES | test_framework_installer_release | 1 failed |
| W4 | `planning.py` | `added_category` always ADD | test_framework_installer_planning | 1 failed |
| W4 | `verifying.py` | WORD_LEFT_TO_MERGE added to DRIFT_WORDS | test_framework_installer_verifying | 1 failed |
| W5 | `cli.py` | NO_LOCK mapped to EXIT_ERROR | commands -k no_lock, statuses_distinct | 3 failed |
| W5 | `commands.py` | offline branch made unconditional | commands -k verify_offline_no_process_no_socket | 1 failed |
| W5 | `commands.py` | no-tree refusal off | commands -k install_refuses_lock_or_no_tree | 1 failed |
| W5 | `commands.py` | `{tag}` dropped from MARKER_LINE | commands -k marker | 2 failed |
| W6 | `commands.py` | clean-tree check off | commands -k apply_refusals | 1 failed |
| W6 | `commands.py` | detached HEAD accepted | commands -k apply_refusals, refusals_change_nothing | 2 failed |
| W6 | `commands.py` | new lock gets `left_to_merge=[]` | commands -k apply_lock_records_target_and_left_to_merge | 1 failed |
| W6 | `commands.py` | `wanted < locked` changed to `<=` | commands -k plan_refuses_older_tag | 1 failed |
| W6 | `layout.json` | `.kiro/hooks-bin/` changed to `.kiro/hooks/` | test_framework_install_layout | 1 failed |
| F.1 | `ci.yml` | `installer-e2e` removed from report `needs` | test_framework_install_ci_job, test_forge_suite_layout | 2 failed |
| F.2 | `commands.py` | `update.source_url` fallback off | test/e2e_installer | 6 failed |

## 3. Vacuity scan (C3): FAILED-TO-REFUTE

- The change's tests and the engine contain no skip, xfail, importorskip, commented-out test or deselection.
- An AST walk found an assertion in every test.
- The monkeypatches are delegating spies, the `write_atomically` failing seam (AC-5.5) and refusing stand-ins. None of them replaces the unit under test.
- The Hypothesis properties run 150 to 400 examples each, the configured counts.

## 4. Red for the right reason (C4): FAILED-TO-REFUTE

- The judge printed OK (exit 0) for all 9 red captures: wave-1 to wave-6, wave-6-layout, final-ci-job and final-e2e.
- A Grep of `evidence/red` for ModuleNotFoundError, ImportError, AttributeError, NameError, SyntaxError and collection errors found 0 hits.
- How the reds fail:
  - Waves 2 to 6 fail on fixture assertions ("<module>.py is not a file: ... not written yet", "commands defines no PlanCommand"). The test-architect's tasks-iteration-01 C1 accepted this shape, and the section 2 mutants prove the tests discriminate behaviour.
  - The other reds fail on behavioural assertions.

## 5. Coverage of the change (C5): FAILED-TO-REFUTE

- Baseline: `131 passed in 324.77s`, exit 0.
- Engine line coverage in process:
  - 100%: cli, errors, verifying
  - planning 98%, release 97%, commands 94%, git 92%, paths 92%, project 90%, lock 87%, layout 85%, checksums 84%
- The AC-serving lines that run only in child processes were proven exercised by the mutants: AC-1.5 no-tree refusal, AC-5.3 detached HEAD, AC-8.2 engine-absent FAIL, and the F.2 source_url fallback.
- The remaining uncovered lines are defensive error branches that no AC clause states: OSError, JSON and UTF-8 errors, shape rules, url refusals.

## Tree restoration

- HEAD is `60fb68825c364548f1096752bdb6958fb2ecb4a4` and `git diff --stat` is empty.
- `.coverage` and `tmp/verify-168/` were deleted.
- The only untracked files are this report and the sibling lanes' `review/*/verify-01.md`, which are not mine.
- `.kiro/` was not touched.

Verdict: REFUTED (C1 CI-52364002957; AC-3.5 and AC-11.4 by R1 and R3; AC-2.3 by R2)
