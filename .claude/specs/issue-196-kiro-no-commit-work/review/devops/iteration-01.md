# Design review — devops / IaC lane — iteration 01 (issue #196)

Subject: `design.md`, against `requirements.md` and DL-001 to DL-015. The change touches no CDK app, IAM policy, AWS
resource or deploy stage, so the CDK, IAM, account/region and post-deploy checks do not apply. Its operational surface
is the `installer-e2e` job and the run-state records of the new failure modes.

## Checked, no finding

- Collection. The job command becomes `python -m pytest -ra --tb=short --continue-on-collection-errors
  test/e2e_installer -o addopts=` (`scripts/run_tests.py` `build_command`, `REPORT_ARGS`). pytest takes
  `test/e2e_installer/pytest.ini` as its configfile, and its `python_files = e2e_*.py` collects
  `e2e_kiro_worktree_install.py`. The directory holds no `__init__.py` and no other module of that basename, so the
  default `prepend` import mode imports it without a collision. KT13 pins the pattern and
  `test/test_framework_install_ci_job.py` `E2E_COMMAND`, as `test/test_worktree_install_texts.py` T7 does for #178.
- The unit and pin modules. The `verify` job's `tests` leg runs `run_tests.py` over the pyproject `testpaths`
  (`src/payload/test`, `test`), and `hypothesis` is in the dev extras. `framework_installer/layout.json` ships payload
  tests only by explicit row, and the design adds none.
- No toolchain hand edit. No file of the design's Files list is in `config/toolchain.json`, and `.github/workflows/`
  is unchanged (AC-7.2).
- No human step. KE1 to KE4 assert over recorded child outcomes. The launch is the shipped descriptor's `execute_bash`
  `preToolUse` command (`kiro_hooks.KIRO_LAUNCHER`, single quotes only, so `shlex.split` yields one `-c` argument on
  both runners), and `gate_tdd.SHELL_TOOLS` holds `execute_bash`.
- Rollback. KE4's plain `git worktree remove` runs after the post-step launch, so it removes a worktree the dispatcher
  has written into. The Kiro host writes only under `.kiro/agent-state/` (`kiro_hooks.py` docstring,
  `hooklib` `.hook-decisions`) and `__pycache__/`, both excluded (`e2e_kiro_no_commit.SETUP_ENTRIES`). The change is
  additive: `--client` defaults to `claude` (AC-1.5, KU7), and a revert restores the Claude-only step.
- Observability. The refusal is a logged `worktree-install:` line with exit 1 (AC-1.2). PREPARE quotes its standard
  error in the run's `AWAITING_USER` (AC-2.5). The disclosure stop and each CI-blocked row carry an `AWAITING_USER` line
  naming the branch, the worktree or the pull request (AC-5.2, AC-5.5). There is no deployed service to alarm. In the
  real flow the step is a shell call that the main checkout's dispatcher judges. `gate_framework_paths.TOOLS` holds
  write tools only, and KT5 pins that `gate_claim.WORKTREE_ADD_RE` does not match the step.

## Findings

### C1 — The end-to-end sequence does not name the runner of its children
Severity: C
Location: design.md § Testing strategy › End to end — "The sequence"; § Resolution 1 — "The launch"
Defect: The design fixes the launches' argv, working directory and environment. It does not say that the launches,
  `get` and the step run through a bounded runner. The `installer-e2e` job sets no `timeout-minutes`, so a hung child
  would hold both runners until the platform's job limit.
Proposed-edit: after "Every outcome is recorded in a module-scoped lazy world." add "Every child runs through the
  loaded module's `run_step` (`run_bounded`: bounded, with `child_environment()`, which drops `KIRO_PROJECT_DIR`), and
  every git call runs through its `FixtureGit`."

### C2 — The fixture's recorded problems are not carried into the check's report
Severity: C
Location: design.md § Testing strategy › End to end — "The world"
Defect: `e2e_kiro_no_commit.build_world` does not raise when a fixture part fails: `NoCommitSequence.run_all` appends
  the failure to `World.problems`. The design does not say that those problems reach the new world. A failed `exclude`
  or copy in CI would then show as a KE2 or KE4 mismatch that names no cause.
Proposed-edit: in "The world", after "its `build_world` builds T", add "; that `World.problems` opens the new world's
  problems, and each row's failure names them, as `e2e_kiro_no_commit.stopped` does".

## Residuals

None from this lane.

Verdict: READY (0 A, 0 B, 2 C, 0 D)

CLEAN
