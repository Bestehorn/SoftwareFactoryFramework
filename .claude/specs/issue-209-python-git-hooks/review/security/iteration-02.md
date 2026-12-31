# Security review — design iteration 02 (delta 4563211..95e4337)

Lens: the programs the hooks and the gate start, the framework-root record, the gate's local config write,
`gate_tdd`'s refusals, the E2E's environment, and what gets printed. The scope is the delta and the fix sites.

## Iteration-01 findings

- **B1: resolved.** C2 `session_start` step 4 returns status 1 with
  `GIT HOOKS NOT ENABLED: <top>/.githooks is not a directory. Run: <setup command>` and writes nothing. It runs before
  the write, which is now step 5. The sentence "It does not check `.githooks`" is gone, the `--session-start` row of
  the lines table carries the new failure form, and the AC-2.2 property now has the no-`.githooks` row, with config
  bytes and listing unchanged. Step 3 (the value already resolves, so the gate stays silent) still comes first. That
  path writes nothing, so it replaces no foreign tool, and it is the order the iteration-01 edit asked for.
- **C1: resolved.** `LocalGit`'s environment is the process environment without `framework_settings.GIT_LOCAL_ENV`
  and without the `GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*` pairs. That is the filter `framework_settings.isolated_git_env`
  applies. `GIT_LOCAL_ENV` holds `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, `GIT_CONFIG_PARAMETERS` and
  `GIT_CONFIG_COUNT` (`framework_settings.py` § Git). `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` pass through, so the
  global foreign value of the e2e check still reaches the step that AC-5.2 judges.
- **C2: resolved.** The "Children" bullet in Security Considerations now names `<framework root>/scripts/setup_hooks.py`,
  the issue-182 grammar of `Context.framework_root`, and the launcher precedent. It also says that a foreign value is
  only compared and printed and never becomes an argument.
- **D1: resolved.** C1 "Framework root (UB-5)" prints the parenthetical only for a value that matched the grammar.

## New text in the delta

These changes open no exposure. They are recorded here so that the verdict has its basis:

- The gate's step 1 now allows when the top level is not `ctx.project_dir`. In that case nothing is written, and the
  change closes the case where a session in a subdirectory of an enclosing repository wrote to that repository's local
  config.
- `no_commit` accepts only `install_mode.MODES`. Anything else takes the status-1 path, writes nothing and prints the
  record's name, not its content.
- `line_buffering=True` changes only when lines are flushed.
- The e2e foreign value is now an absolute path outside both clones. It reaches the children only through their
  mappings.
- The unit rows set `GIT_CONFIG_*` and `GIT_CEILING_DIRECTORIES` through `pytest.MonkeyPatch`. These are scoped to the
  test and restored afterwards, so they are not shell variables (`no-environment-vars.md`), and they keep the host's
  system value out of the rows.
- `gate_tdd` is untouched by the delta.

### C1 — The guard that step 1 adds runs in an environment that the child's git calls do not share
Severity: C
Location: design.md § C4 `run(ctx)` step 1, with § C2 `session_start` step 1
Defect: The gate's top-level check goes through `hooklib._git`, which passes no `env=` (`hooklib.py` `_git`), so it
inherits `GIT_DIR` and `GIT_WORK_TREE`. The child's `LocalGit` drops both (this delta). `session_start` step 1 checks
only that a work tree exists. With those variables set in the session's environment, the gate can accept
`ctx.project_dir` as the top level while the child finds the enclosing repository from `cwd` and writes there. The
guard that the delta added would then not hold.
Proposed-edit: In C2 `session_start` step 1, replace "When there is no work tree, it returns status 3" with "When
there is no work tree, or its top level is not `cwd`, it returns status 3". The check that decides the write then runs
under the same environment as the write.

### C2 — Step 1 does not say how "a directory other than `ctx.project_dir`" is compared
Severity: C
Location: design.md § C4 `run(ctx)` step 1
Defect: Git prints the top level with forward slashes on Windows. `git rev-parse --show-toplevel` in this worktree
printed `D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-209`. A text comparison with
`ctx.project_dir` would therefore always differ there, and the gate would always allow. That fails open (no write, no
repair), so it is no exposure, but the fix site does not say which comparison it means.
Proposed-edit: After "names a directory other than `ctx.project_dir`", add "(compared as
`Path(top).resolve() == ctx.project_dir.resolve()`, the comparison `resolves` uses)".

Counts: A 0, B 0, C 2, D 0.

CLEAN
