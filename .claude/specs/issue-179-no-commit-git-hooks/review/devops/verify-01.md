# Verify — devops lane — iteration 01 (issue #179, head 2bcea0b, diff from f4adca0)

No CDK or AWS resource is touched, so there is nothing to synth or diff.

No finding:

- **E2E wiring.** `.github/workflows/ci.yml` `installer-e2e` is unchanged. It runs `python scripts/run_tests.py
  --workers 1 test/e2e_installer -o addopts=` on `ubuntu-latest` and `windows-latest`, `test/e2e_installer/pytest.ini`
  collects `e2e_*.py`, and `report` needs the job. Run 53005669874 (`get-jobs`): `installer-e2e (ubuntu-latest)` and
  `installer-e2e (windows-latest)` completed `success`. So did `verify` (lint, types, security, tests), `e2e` and
  `forge-gitlab`. `forge` was `in_progress` when this review read the run. `evidence/green/wave-2.txt` (win32) records
  `e2e_no_commit_git_hooks.py ......`, 6 passed.
- **No human step.** Every child is bounded (`run_child`). Git's system and global config reach the children only
  through their own mappings, and the remote is a local path. A judged command carries no `-c` and no `--no-verify`
  (`bypass_failures`). Each row first checks the value read right before its command (`reading_failures`).
- **Failure surfacing.** A hook failure is a `GitHookError` on standard error with exit 1, or the chained hook's own
  status, a signal as 128+n (`run_child`). The setup command line logs its reason on standard error and exits 1.
  `--session-start` prints one `GIT HOOKS NOT ENABLED: <reason>. Run: <setup command> --hook-source
  <staging>/templates/githooks` line and exits 1, and the gate passes that line on. Exit 3 comes only outside the top
  level (`session_start`). `MESSAGE_NO_COMMIT_VENV_REMEDY` matches Rule 8's Part 4 row.
- **Rollback.** The code matches design § Operability "Rollback". The value written is
  `common_dir(...).resolve() / "framework-hooks"` as `as_posix()`. While both copies exist, `_repair_no_commit` writes
  the value back. With either one missing, it raises `NoFrameworkHooksError` before any write.
- **Push-time checks.** `full_checks` runs `run_checks.py` with the three groups, then `run_tests.py` with no
  argument, both always, never with `--workers auto` or the `tests` group. `docs/findings-ledger.md` holds the
  Residuals' rows.

### B1 — From a linked worktree the no-commit push runs the target's suite with the hook's `GIT_DIR`, so its git calls hit the pushed repository
Severity: B
Location: templates/githooks/pre-commit, pre-push § `PrePushHook.full_checks`; design.md § C3 "pre-push" step 5
Defect: Both full-check children inherit the hook's environment, because `run_child` passes no `env`. Git exports
`GIT_DIR` to hooks: git-scm githooks says "Environment variables, such as `GIT_DIR`, `GIT_WORK_TREE`, etc., are
exported", and a hook that runs git in a foreign repository "should clear these environment variables". This was
measured in a disposable clone with git 2.53.0.windows.1. In the main checkout a pre-push hook gets no `GIT_DIR`, and
`git -C <another repository> rev-parse --absolute-git-dir` prints that repository's `.git`. In a linked worktree the
hook gets `GIT_DIR=<git common dir>/worktrees/linked`, and the same call prints `<git common dir>/worktrees/linked`.
Material-because: This contradicts AC-6.1 ("start the full checks of the clone's framework root, as they do in the main
checkout"). It is also data-loss: during a push from a linked worktree, a target test that builds a temporary
repository and runs git in it commits, resets or configures the pushed worktree's repository instead. This
repository's own hook rows strip every `GIT_` variable for exactly this reason (`test/test_git_hooks.py` `environment`:
"a `GIT_DIR` set by a hook that runs the suite would point git elsewhere").
Proposed-edit: design.md § C3 "pre-push" step 5, after "which is the work tree's top (AC-4.1).", insert: "Both get this
program's environment less `GIT_LOCAL_ENV` and the `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` pairs. That list is a
copy of `setup_hooks.GIT_LOCAL_ENV` and `GIT_CONFIG_PAIR_PREFIXES`, which a test holds equal. A git call of the checks
in another repository then finds that repository, as it does in the main checkout and in CI (git-scm githooks). The
chained hook keeps the inherited environment (AC-2.1)." Code: `start_child` and `run_child` gain
`env: Optional[Mapping[str, str]] = None`, and `full_checks` passes the filtered mapping to both calls. Test: a row in
`test/test_git_hooks.py` pushes from a linked worktree (AC-6.1) with a stand-in that records `GIT_DIR`, and asserts
that neither full-check call has it.

### C1 — The committed CI-outage suite has the same exposure (Residual)
Severity: C
Location: design.md § Residuals
Defect: `PrePushHook.run_suite` also starts `run_tests.py` with the inherited environment, so from a linked worktree
it also carries the hook's `GIT_DIR`. UB-1 freezes that path.
Proposed-edit: add to the Residuals' findings-ledger sentence: "from a linked worktree the committed CI-outage suite
runs with the `GIT_DIR` git gives the hook (UB-1)".

### C2 — A missing check script blocks every push with no remedy line
Severity: C
Location: templates/githooks § `MESSAGE_NOT_A_SCRIPT`; design.md § C3 "pre-push", the table of lines
Defect: The no-commit refusal of a missing venv `python` carries a remedy (`MESSAGE_NO_COMMIT_VENV_REMEDY`). A missing
`scripts/run_checks.py` or `scripts/run_tests.py` refuses every push with only "is not a file, so the full checks cannot
run.", although Rule 8's Part 2.2 item 3 row is where those scripts come from.
Proposed-edit: `MissingChecksError` gets the detail line `Copy the check scripts from the release export
(prompts/setup-claude.txt Rule 8, Part 2.2 item 3).`, and the `MissingChecksError` row of the C3 table names it.

NOT-CLEAN (0 A, 1 B)
