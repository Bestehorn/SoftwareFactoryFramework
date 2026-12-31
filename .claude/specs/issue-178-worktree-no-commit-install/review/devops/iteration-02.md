# Design review — devops lane — iteration 02 (delta 070620f..d045b4b, issue #178)

This is a delta review. It covers the changed text of `design.md` and `requirements.md` and the fix sites of
iteration 01. No CDK or AWS resource is touched, so there is nothing to synth or diff.

## Iteration-01 findings

- C1: CLOSED. D6 now quotes gitignore(5) PATTERN FORMAT: patterns of `$GIT_COMMON_DIR/info/exclude` "are treated as
  if they are specified at the root of the working tree, i.e. a leading "/" in such patterns anchors the match at the
  root of the repository". The unquoted-behaviour sentence is gone.
- C2: CLOSED. § Residuals holds "Promotion installs `src/payload/test/test_install_mode*.py` in `test/` unless
  `not_installed`: a findings-ledger row."
- C3: CLOSED. § Residuals holds "A refusal the main checkout or the trunk causes recurs for every issue selected next:
  a findings-ledger row."

## The delta's changed end-to-end and CI rows

The `installer-e2e` job still runs them on both runners. It needs no workflow edit and no human step.

- The job did not change. `.github/workflows/ci.yml` `jobs.installer-e2e` has matrix `os: [ubuntu-latest,
  windows-latest]` and `fail-fast: false`, and its last step is
  `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`. `test/test_framework_install_ci_job.py`
  pins that step as `E2E_COMMAND`. `test/e2e_installer/pytest.ini` sets `python_files = e2e_*.py`. The `report` job
  still fails on a non-success `needs.installer-e2e.result`. § Files still writes nothing under `.github/workflows/`
  or `templates/`, and no toolchain path.
- E3 reordering. The AC-6.2 comparison now runs directly after the step, before any other git call. The only git
  calls in between are the step's own: `worktree list`, `rev-parse`, `ls-files` and, new, `check-ignore`.
  `builtin/check-ignore.c` (git/git master) reads the index only through
  `if (!no_index && repo_read_index(the_repository) < 0)` and writes no index, which is DL-018's claim. So the
  comparison is deterministic on both runners. Moving `git status` after the comparison removes the index refresh
  that iteration 01's B4 named.
- E6 on Windows. The step writes `<worktree>/.claude/settings.local.json` when
  `LOCAL_SETTINGS_PER_WORKTREE = os.name == framework_settings.WINDOWS_OS_NAME` holds, which is true on
  `windows-latest`. E4 asserts that file first, and E6 launches its PreToolUse args. On `ubuntu-latest` E6 keeps the
  E2 launch from the target's file, as E2 states ("the worktree's on Windows, the target's elsewhere"). Both runs are
  `sys.executable` children with no operator.
- E7 status record. E7 records the porcelain status and quotes it in the removal's assertion message. If the plain
  removal fails, the CI log then carries its cause, and nobody has to reproduce it by hand. That status call rewrites
  only the worktree's own index under `<common>/worktrees/issue-7/`, which the removal deletes. It changes none of
  the E1 files or UB-3 records that E7 compares afterwards.
- T7 file check. `test/test_worktree_install_texts.py` is collected by the `verify` job's `tests` leg:
  `scripts/run_checks.py` `tests_argv` runs `scripts/run_tests.py` with no path, so `pyproject.toml`
  `testpaths = ["src/hooks/tests", "src/payload/test", "test"]` applies. Its checks (the file exists, it defines each
  named row, `fnmatch` against `python_files`) are static reads that come out the same on any runner.

## Other operational effects of the delta

These were checked and none produces a finding.

- R8's `git check-ignore --stdin -z` reuses `ignore_problems`'s call. `ignore_problems` accepts exit codes
  `GIT_SUCCESS` and `GIT_ANSWER_NO` as answers, so a destination that is not ignored gives the R8 reason and not a
  false git-failure reason.
- D5 writes each file owner-only. `framework_settings.write_atomically` writes through `tempfile.mkstemp`, and its
  docstring says "owner-only where the OS honours a mode". The CI runner's own user still reads the files for E5's
  `selftest`. Deleting a file depends on its directory's permissions, not on the file's mode, so E7's plain removal is
  unaffected. On Windows the mode leaves the file writable, so the file is not read-only. Every carried file under
  `src/hooks/` is a `.py` that an interpreter starts (`hooks.registration_block`) or a data file. No carried file is
  executed directly.
- EXIT CODES keeps codes 0, 1 and 2, and the module docstring now names the failed write or read-back. Each reason is
  still one `worktree-install:` standard-error line that names its path, and D7 quotes it on the issue.
- AC-2.3 and AC-6.2 now say exactly what the design builds. This changes no job, deployment step or rollback path.

## New findings

None.

Verdict: CLEAN (0 A, 0 B)

CLEAN
