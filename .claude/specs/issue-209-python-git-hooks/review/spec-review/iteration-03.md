# Spec review, iteration 03 (delta 95e4337..58c87bd): issue 209 (completeness and internal consistency)

Iteration-02 findings, checked at their fix sites:

- B1 (R2-B2) is resolved. AC-2.1 now carries "that holds `.githooks`", as AC-1.3 does. `session_start` step 4 cites
  UB-8 only. The no-`.githooks` example sits under UB-8, and `test_gate_git_hooks.py` is in the "UB-7, UB-8" mapping
  row. AC-2.2's trigger, the write failing or not taking effect, no longer has to cover a case in which no write ran.
- C1 (R2-C5) is resolved. `resolves` is False when `<top>/.githooks` is not a directory. A local `.githooks` value with
  no directory therefore reaches step 4, which agrees with the glossary entry "Resolves to `.githooks`" and with UB-8.
  `enable` is unaffected, because its step 3 has already raised `NoHooksDirectoryError`. Every AC-2.3, AC-2.1 and
  AC-1.3 row runs in a tree that holds `.githooks`.
- C2 (R2-C3) is resolved. The `GitAnswer` members are read-only properties, so the frozen
  `framework_installer.git.GitResult`, which `IsolatedGit.run` returns, satisfies it under mypy.
- C3 (R2-B1) is resolved. The ceiling is `tmp_path.parent`, so git can step up into `tmp_path` from below it and never
  goes above it (git-scm git, `GIT_CEILING_DIRECTORIES`). `framework_settings.GIT_LOCAL_ENV` does not list
  `GIT_CEILING_DIRECTORIES`, so the copy that `LocalGit` strips keeps the ceiling for the gate's child.

Other changed regions, checked against the text that passed earlier:

- `session_start` step 1's new top-level clause matches C4 step 1 and UB-11. The gate runs its child from
  `ctx.project_dir`, so `cwd` names the same tree.
- In C4 step 1, `top.strip()` is needed because `hooklib._git` returns git's raw standard output.
- AC-4.3's explicit order (install and commit, then unset) holds. The fixtures commit with `-c core.hooksPath=<empty
  hooks dir>` (`framework_installer_fixtures.py`), so no bash hook runs at that commit.
- The UB-2, UB-11, AC-1.5 and Residuals edits contradict no requirement.

None of the changes contradicts text that passed in iterations 01 and 02.

Residuals: none.

A 0, B 0, C 0, D 0
CLEAN
