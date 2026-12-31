# Verify — devops lane — iteration 02 (issue #179, head 9f54de8, delta from 2bcea0b)

No CDK or AWS resource is touched, so there is nothing to synth or diff. The `.github/workflows/ci.yml` file is
unchanged in the delta.

B1 of verify-01 is resolved:

- **Code.** `PrePushHook.full_checks` builds `checks_environment()` once and passes it as `env=` to both `run_child`
  calls (`run_checks.py` with the three groups, and `run_tests.py`). The mapping is `os.environ` less `GIT_LOCAL_ENV`
  and the `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` pairs. `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM`, `PATH` and the
  rest pass through. `GitHook.chain` passes no `env`, so the chained hook still gets git's environment (AC-2.1).
  `PrePushHook.run_suite` (UB-1) has no `env`, as the ledger row "outage suite GIT_DIR" records (DL-025).
  `templates/githooks/pre-push` is byte-identical to `pre-commit` (`git diff` of the two blobs at 9f54de8 is empty,
  and `evidence/green/rework-1.txt` shows both as `99a2b14`).
- **List.** The template's `GIT_LOCAL_ENV` and `GIT_CONFIG_PAIR_PREFIXES` equal `setup_hooks`' constants of the same
  names, and `test_the_copied_environment_constants_equal_their_sources` holds them equal. On this host,
  `git rev-parse --local-env-vars` (git 2.53.0.windows.1) prints 15 names. All 15 are in the list, which also has
  `GIT_INTERNAL_SUPER_PREFIX` and `GIT_NAMESPACE`.
- **Test.** `test_a_linked_worktree_push_runs_the_full_checks_without_gits_repository_variables` first runs a
  reference push with git itself and asserts that git gives the hook a non-empty `GIT_DIR`, so the row cannot pass
  vacuously on a platform where git gives none. Then it asserts four things: the chained pre-push keeps that
  `GIT_DIR` and the sentinel; the two full checks run from the main checkout's venv with the linked top as `cwd`;
  and neither check records a repository variable. The recorder's `ENV|` lines carry the names only, never the
  values. `test/test_framework_root_agreement.py` reads only the `STUB|` and `ARG|` lines, so it skips them.
- **Red, then green.** In `evidence/red/rework-1.txt` (win32) the row fails with `[('run_checks.py',
  ['GIT_CONFIG_PARAMETERS', 'GIT_DIR', 'GIT_PREFIX']), ('run_tests.py', [...same...])]`. In
  `evidence/green/rework-1.txt` 460 rows pass and the e2e passes 6.
- **CI, run 53021998196** (head_sha 9f54de8…, `get-run`; `get-jobs` read once, not waited for): these jobs
  completed `success`: `verify (lint)`, `verify (types)`, `e2e` and `installer-e2e (ubuntu-latest)`. These were
  `in_progress`: `verify (tests)`, `verify (security)`, `installer-e2e (windows-latest)`, `forge` and `forge-gitlab`.

The rest of the delta (the operability view):

- **`git_argv`.** On Windows the hook now starts git by the absolute path that `path_lookup` finds, and raises
  `GitQueryError` with `GIT_NOT_ON_PATH` when it finds none. Git prepends its exec path to a hook's `PATH`. On this
  host that directory holds `C:\Program Files\Git\mingw64\libexec\git-core\git.exe` (Glob), so a hook that git
  starts finds the git that started it. The win32 green capture runs real commits and pushes through the hooks: 460
  rows and 6 e2e rows pass. Outside Windows the bare name stays, unchanged. The `installer-e2e (windows-latest)` leg
  is the CI run that starts this branch through real processes, and its verdict was pending when this review read
  the run.
- **The MSYS2 command line.** `chain` gives `run_child` a `str` command line with `executable=argv[0]`. It does this
  only on Windows, and only when `is_msys2_shell` matches. It passes no `env` and no `retry_argv`. A failed start
  still raises `ChildStartError`, which `child_name` names.

### C1 — On CI, the delta's real-process Windows rows run only in the windows-latest e2e leg (Residual)
Severity: C
Location: design.md § Testing Strategy, "End to end"; `.github/workflows/ci.yml` `verify`
Defect: `verify (tests)` runs `test/test_git_hooks.py` on `ubuntu-latest` only. There the real rows of V-A1 (the
`git.exe` stand-in at the work tree's top) and of best-practice B1 (a chained `#!/bin/sh` hook through `usr/bin/sh.exe`)
"hold by construction", in the module docstring's words. Their Windows behaviour is proved by the local win32
capture, and in CI only by `installer-e2e (windows-latest)`. The seam rows run on every OS.
Proposed-edit: no edit to this change. Adding a Windows leg to `verify (tests)` would add scope, so this goes to a
findings-ledger row: "verify(tests) is ubuntu-only; #179's Windows-only real rows pass vacuously in CI and are proved
by the win32 capture and installer-e2e (windows-latest)".

CLEAN
