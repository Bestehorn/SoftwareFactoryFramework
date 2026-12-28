# Decision Log

## DL-001 — 2026-12-27T15:45:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier L, kept as one issue; the three work-item groups are the split order if it outgrows L.
**Driver:** The ask is a new subsystem (engine, lock, bare cache) across the update run, the CI templates and both clients; `proportionality.md` tier L row.
**Alternatives considered:** Split now into three issues (lock and verify; plan and apply; install) — rejected: the issue itself names one deliverable and the split only as a fallback.
**Evidence:** issue #168 body, "Tier:" line and "Work items"; `.claude/rules/proportionality.md` tiers table.
**Supersedes:** none
**Artifacts touched:** prompt.md, qa_log.md, prompts.md

## DL-002 — 2026-12-27T16:20:00Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Before the design review opens, restate AC-5.2 and Requirements 6 and 8 so a path `apply` left `changed since install` is recorded in the lock as left to the update run's merge: `verify --offline` lists it apart and does not count it as drift, and `plan` keeps naming it `changed since install` while it differs from the recorded release content.
**Driver:** requirements.md residual 1 and the author's report: with AC-5.2 recording the target release's digest for every file, a merged file differs after the update run's merge (UB-3), so `verify --offline` (AC-6.1) fails the update PR's own CI (AC-8.2) — wrong behaviour for every update with a conflict.
**Alternatives considered:** record the merged content's digest (the next `plan` would name the path `replace` and drop the project's customisation); leave CI non-failing on drift until #170 (contradicts the issue's AC-4 intent that drift is caught).
**Evidence:** requirements.md § Requirement 5 AC-5.2, § Requirement 6 AC-6.1, § Requirement 8 AC-8.2, § Residuals; `prompts/update.txt` `## Task` step 5.
**Supersedes:** none
**Artifacts touched:** requirements.md (via spec-author), design.md

## DL-003 — 2026-12-27T16:28:30Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Q1: the lock is two new files, `config/framework-lock.json` and `config/framework-lock.sha256`; the engine never reads or writes `config/toolchain.json`, and `scripts/toolchain_manifest.py` stays this repository's promotion tool.
**Driver:** UB-4 (this repository's promotion, integrity test and `gate_toolchain_paths._manifest` read `config/toolchain.json`); a shared file would make this repository's CI verify a manifest without digests. Correction for the record: DL-002's timestamp should read 2026-12-27T15:55Z, not 16:20Z.
**Alternatives considered:** extend `config/toolchain.json` (November report 5.2) — rejected: couples this repository's manifest to every project's lock.
**Evidence:** design.md § Decisions D1; `scripts/toolchain_manifest.py` `string_section`, `derive`; `test/test_toolchain_integrity.py`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-004 — 2026-12-27T16:28:30Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Q2: `apply` accepts `framework-update-<tag>` (tag equal to `--release`) and the hand-run `framework-update-<YYYYMMDD>[-N]`; Q3: no `RELEASE` file, the marker's third field carries the tag.
**Driver:** AC-9.1 sends every update run of a project with a lock, hand runs included, to `apply`; UB-2 marker format.
**Alternatives considered:** only `framework-update-<tag>` (would make a hand run unable to use the engine).
**Evidence:** design.md § Decisions D2, D3; `prompts/update.txt` `## Task` step 3; `framework_update_check.installed_tag`, `marker_text_tag`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-005 — 2026-12-27T16:28:30Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The release file set ships as data in each release (`src/payload/scripts/framework_installer/layout.json`, read from the target release in the cache), and project CI runs `verify --offline` as the `framework-verify` check of the `lint` group of `run_checks.py`, so no workflow file or setup PART 7 text changes.
**Driver:** an installed, older engine plans a newer release (update.txt steps 4–5); every PART 7 job runs one `run_checks.py --group` command.
**Alternatives considered:** layout compiled into the engine (an old engine would plan with an old file set); a new CI job per project (PART 7 and every project workflow change).
**Evidence:** design.md § Decisions D5, D6, D13; `src/payload/scripts/run_checks.py` `CHECKS`, `hook_suite_argv`; `prompts/setup-claude.txt` PART 7.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-006 — 2026-12-27T16:28:54Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept D7 (`kiro_hooks.py` installs into `.claude/hooks/`) and D9 (the engine's own stdin-capable git runner and batch parser; `framework_settings.py` unchanged).
**Driver:** `test_kiro_host_follows_through_kiro_hooks` runs it from the installed hooks directory; `GitRunner` fixes stdin to DEVNULL, `_next_answer` splits headers on spaces, `common_git_dir` lacks `-c credential.helper=` (AC-3.4).
**Alternatives considered:** follow setup-claude Part 12.1 ("not kiro_hooks.py"); fix `_next_answer` in place (touches every settings caller).
**Evidence:** design.md § Decisions D7, D9; research/R2-git-bare-cache.md §2, §6.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-007 — 2026-12-27T16:28:54Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Read AC-9.1 narrowly (`plan` replaces step 4's inventory only for paths the lock records; CLAUDE.md, settings, CI and steering are still inventoried as today) and accept the author's restatement of AC-2.3 ("no framework file is missing or differs") made for DL-002.
**Driver:** paths the lock does not record would otherwise drop out of the update; AC-2.3 as written contradicted DL-002's left-to-merge paths.
**Alternatives considered:** none
**Evidence:** requirements.md § Requirement 2 AC-2.3, § Requirement 9 AC-9.1; design.md § D14.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-008 — 2026-12-27T17:31:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Exit the design review loop at iteration 03 of 6 and approve the design; apply iteration 03's C/D items in one author pass with no further round, the Windows-junction test example included as an example of the existing refusal, not a new requirement.
**Driver:** all six lanes CLEAN at b1c8cb4, test-architect TEST-READY (55 OK, 0 GAP).
**Alternatives considered:** a fourth round over the C/D pass (the loop rule applies C/D without a round).
**Evidence:** review/review-latest.md (iteration 03); review/test-architect/iteration-03.md verdict line.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md, decisions/decision-log.md

## DL-009 — 2026-12-27T19:50:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `release.read_release` raises `ReleaseError` for every refusal of a release's content (links, a path `checked_path` refuses, a doubled install path, CR LF, a missing source, an empty prefix), so wave 5 maps release defects to one exit status; DL-008's timestamp was written as 17:31:00Z, the entry was made at about 17:24:30Z.
**Driver:** design § "Links in a release" names `ReleaseError` for links only; test_framework_installer_release.py accepts any `InstallerError` for the rest.
**Alternatives considered:** let `checked_path`'s `RefusedError` pass through (a release defect would then exit as a refused command).
**Evidence:** src/payload/test/test_framework_installer_release.py module docstring; design.md D10.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, src/payload/scripts/framework_installer/release.py

## DL-010 — 2026-12-27T20:28:10Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Map engine errors to D10 per verb: `NoLockError` 21 for verify/status and 22 for install/plan/apply; `RefusedError` and `ReleaseError` 22 for install/plan/apply; every other `InstallerError` (corrupt lock, `GitCallError`, `WriteError`) 1; for verify any non-no-lock error 1, drift 20; a write failure after the first write re-raised as `WriteError(details=written)`.
**Driver:** D10 fixes the statuses and their verbs but not the exception classes; AC-10.2 (corrupt lock → 1); DL-009 (one class for release defects).
**Alternatives considered:** `ReleaseError` → 1 for install (a defective release would then look like an engine failure, not a refusal).
**Evidence:** design.md D10; src/payload/test/test_framework_installer_commands.py module docstring; lock.py `read_lock` docstring.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, src/payload/scripts/framework_installer/cli.py, src/payload/scripts/framework_installer/commands.py

## DL-011 — 2026-12-28T18:52:46Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Move the installer's end-to-end check to its own suite `test/e2e_installer/` (own `pytest.ini`) and run it in a CI job `installer-e2e` with `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`, amending D15, AC-11.1, AC-11.4 and F.1 to F.3 by path and name only.
**Driver:** the rebase onto origin/main brought issue #99's `test/e2e/` (the deployed runner's check, which needs AWS access CI does not hold); `test/test_e2e_layout.py::test_the_e2e_group_collects_one_test_per_entry` failed with the installer module beside it, and `--group e2e` in CI would have run the AWS check.
**Alternatives considered:** keep `test/e2e/` and widen `test_e2e_layout.py`'s expectation (the CI job would still run the AWS check); filter the group with `-k` in CI (two suites behind one name).
**Evidence:** test/test_e2e_layout.py::test_the_e2e_group_collects_one_test_per_entry; test/e2e/e2e_runner_deployed.py module docstring; scripts/run_checks.py e2e_argv; the merge report in .claude/agent-state/code-merge-reviewer/decision-log.md (DL-010, DL-011).
**Supersedes:** none
**Artifacts touched:** test/e2e_installer/e2e_installer.py, test/e2e_installer/pytest.ini, .github/workflows/ci.yml, test/test_framework_install_ci_job.py, test/test_forge_suite_layout.py, docs/forLLMConsumption.md, design.md, requirements.md, tasks.md

## DL-012 — 2026-12-28T19:44:03Z — issue-work-orchestrator — phase:FIX

**Decision:** Exempt the `installer-e2e` job from issue #99's every-job-on-ubuntu-latest guard by name (`MATRIX_RUNNER_JOBS`), because AC-11.4 requires it on Ubuntu and Windows through `${{ matrix.os }}`; every other job stays pinned.
**Driver:** CI run 52364002957, job "verify tests": `test/cdk/test_boundaries.py::test_every_ci_job_runs_on_ubuntu_latest` failed on `installer-e2e: ${{ matrix.os }}`.
**Alternatives considered:** split the job in two fixed-runner jobs (duplicates the step list the CI-job test pins); drop Windows (breaks AC-11.4).
**Evidence:** test/cdk/test_boundaries.py::test_every_ci_job_runs_on_ubuntu_latest; test/test_framework_install_ci_job.py matrix assertion; requirements.md AC-11.4.
**Supersedes:** none
**Artifacts touched:** test/cdk/test_boundaries.py

## DL-013 — 2026-12-28T19:44:03Z — issue-work-orchestrator — phase:FIX

**Decision:** One bare cache per framework source, `<git common dir>/framework-cache/<key>.git` with `<key>` the first 16 hex digits of the SHA-256 of the source as git is given it; a cache bound to one source refuses another with `InstallerError` before any git call; amends D8 "Cache".
**Driver:** security-reviewer verify-01 B1: with one shared cache a second source that tags the same release on another commit was answered with the first source's commit (no fetch, the tag was cached).
**Alternatives considered:** record the source in the cache and refuse a different one (an install may pass the origin URL while update.txt passes a local clone, so a legitimate update would be refused); fetch on every call (network on every read, breaks AC-3.3).
**Evidence:** review/security-reviewer/verify-01.md#B1; src/payload/test/test_framework_installer_cache.py::test_each_source_has_its_own_cache.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/framework_installer/git.py, src/payload/scripts/framework_installer/commands.py, src/payload/test/framework_installer_fixtures.py, the cache/release/verifying/git suites, test/e2e_installer/e2e_installer.py, design.md, tasks.md
