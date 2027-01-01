# DevOps / IaC review — issue #194 implemented diff, iteration 01 (origin/main...cc99e45)

## What was checked

- No IaC in this diff, and no toolchain file. `git diff --name-only origin/main...HEAD` over `.github`, `config`,
  `.claude/hooks`, `.claude/rules`, `.claude/agents`, `.claude/docs`, `scripts`, `.githooks` and `CLAUDE.md` prints
  nothing. Of the changed product paths, `config/toolchain.json` names only `templates/README.md`, and it names it under
  `not_installed`. No `scripts/install_mode.py` exists in the worktree.
- Where the end-to-end check runs: `test/e2e_installer/pytest.ini` (`python_files = e2e_*.py`) collects the new module.
  The `installer-e2e` job runs it on `ubuntu-latest` and `windows-latest` (`fail-fast: false`) with
  `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`. This is the command in the module's
  docstring, and `report` fails unless `needs.installer-e2e.result` is `success` (`.github/workflows/ci.yml`). Run
  53134528370 on a89a33f: `ci grep` finds `e2e_kiro_no_commit.py ......` and `59 passed` in both legs
  (windows-latest job 164538294402, ubuntu-latest job 164538294447). It finds `12064 passed` in `verify (tests)`, whose
  `testpaths` (`pyproject.toml`) hold `test/` and `src/payload/test/`, so the text pins and UNIT-1 to UNIT-6 ran there.
- No human step: the module runs every command as a `sys.executable` child in a fixture repository that it creates
  under `tmp_path_factory` and proves to be its own repository (`FixtureGit.assert_own_repository`). It uses no network,
  no token and no environment variable, and the check stops at the file system (DL-003).
- Observability of a failing install path: `marker --client kiro` refuses a malformed line or a tracked marker before
  any write. It logs one line per problem on standard error and exits 1; a client outside `CLIENTS` is argparse's exit 2
  (`_command_marker`, `_parser`). These paths are pinned by `test_a_tracked_kiro_marker_is_refused_before_any_write` and
  `test_marker_takes_no_other_client`. In the end-to-end module, every child's exit status, stdout and stderr are kept
  (`Step.described`). A failed fixture part is recorded in `World.problems` and named by each row, so a red
  `installer-e2e` leg names the step that failed.
- Runtime effect on existing installs: `read_mode` now reads `.kiro/FRAMEWORK_COMMIT` as `committed`. Every caller
  outside the setup prompts compares the answer with `MODE_NO_COMMIT` only: `run_checks.py`, `run_tests.py`,
  `github_wrapper.py`, `gitlab_wrapper.py` and `install_mode.py`'s `_refuse_mode` and `_mode_problem`. So a target's CI
  behaves as before. `marker` without `--client` defaults to `claude`, which is the same behaviour as before (UB-4). The
  removed `install_mode.MARKER_ENTRY` has no importer: every other `MARKER_ENTRY` is a module's own constant.
- Rollback: a revert of the change. Nothing reaches a target until a release is tagged and promoted.

### C1 — The CI verdict on record covers a89a33f; the reviewed head cc99e45 has not been pushed
Severity: C
Location: evidence/regress/ci-53134528370-a89a33f.txt
Defect: `origin/issue-194-kiro-no-commit-setup` is at a89a33f, and HEAD is cc99e45, one commit ahead. That commit adds
`RULE_6_STAGING_TEXT`, `MODE_SCRIPT_BULLET_TEXT` and two `REVIEWED_TEXTS` rows to `test/test_kiro_no_commit_texts.py`.
The end-to-end module loads that file by path when it is imported, on both `installer-e2e` legs. The rows are built
from callables, so the new lines read no prompt text at import. Locally only the text module ran on cc99e45
(`evidence/green/proof-gate-1.txt`: 53 passed). The push of cc99e45 still needs its own green run before the merge
(`remote-ci-must-pass.md`), recorded the same way as a89a33f.
Proposed-edit: none to the change; record the run on cc99e45 as the regress evidence after the push.

CLEAN

Verdict: READY
