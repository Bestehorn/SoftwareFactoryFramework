# DevOps / IaC review — design, iteration 04 (issue #171, tier M, delta mode)

## Iteration-03 findings

- C1 (the outlasting post-commit case would hold a CI worker for the 600-second hooked bound): RESOLVED by the
  stand-in the aggregate chose, which test-architect C11 also proposed. AC-3.3 now provokes the case with the one
  `subprocess.run` stand-in. It runs the real `commit` and then raises `subprocess.TimeoutExpired`, so no hook runs
  for the length of the bound and no worker of the tests job waits on `COMMIT_TIMEOUT_SECONDS`. The code agrees with
  that mechanism. `IsolatedGit._spawned` calls `subprocess.run` through the module attribute, so a stand-in patched
  onto that attribute reaches it. `IsolatedGit.run` turns `except subprocess.TimeoutExpired` into `GitCallError`.
  `fx.git_call_of` skips the `-c` value pairs of the engine's `ISOLATION_PREFIX`, because `GIT_VALUE_OPTIONS` holds
  `COMMAND_FLAG`, so the stand-in finds `commit` and `add` behind the prefix. Decision log entry: "`COMMIT_TIMEOUT_SECONDS` is
  not lowered".
- C2 (the rollback tests' own git config omitted `core.hooksPath`): RESOLVED, merged into TA-B7. The
  `test_framework_installer_commands.py` bullet now writes the values of `fx.GitFixture.identity` into the project's
  config. Those values include `core.hooksPath={self.hooks.as_posix()}`, the empty `NO_HOOKS_DIR_NAME` directory. The
  refusing-hook case gets a hooks directory of its own. With that, no host setting decides the engine's hooks,
  identity, signing or line endings.

The delta changes no IaC, deploy or pipeline file. It edits `design.md` and one Residuals line in `requirements.md`.
The `COMMIT_ID_RE` / `MESSAGE_NOT_COMMIT` move, the guarded-reading callers and the `previous_release()` wording
have no deploy or runtime-operation effect.

## New findings

None.

Verdict: CLEAN (0 A, 0 B)
