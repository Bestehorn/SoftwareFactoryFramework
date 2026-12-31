# DevOps / IaC review: issue 209, design iteration 03 (delta 95e4337..58c87bd)

Fix sites checked, one line each:

- R2-C1 (devops C1) resolved. C4 step 1 binds `top`, strips it and compares
  `Path(top.strip()).resolve() == ctx.project_dir.resolve()`, the form `resolves` uses. `session_start` step 1 now
  makes the same resolved comparison against its own `cwd` (R2-C2). The gate runs the child from `ctx.project_dir`
  (C4 step 3), so the gate and the child judge one tree, and AC-5.2's Clone B passes both checks.
- R2-C7 (devops C2) resolved. The promotion-run bullet of § Residuals names the once-per-clone line of
  `docs/forLLMConsumption.md`, which C6 defers.
- R2-C8 (devops C3) resolved. The AC-4.3 property unsets the local value that the checkout's `install` wrote, confirms
  that the listing holds no `local` entry, and only then runs step 3's command.

The delta contradicts nothing that passed:

- `resolves` is now False when `<top>/.githooks` is not a directory. `enable` raises at its step 3 before it compares
  anything. In `session_start`, a missing `.githooks` now reaches step 4's NOT ENABLED line instead of being read as
  already resolved. The lock migration (update step 3 in a worktree that holds the old bash `.githooks`), the rollback
  `apply` (the bash files are back in `.githooks`) and AC-5.1/AC-5.2 (both clones hold `.githooks`) all meet the
  directory, so none of them changes outcome.
- AC-2.1's new precondition "that holds `.githooks`" matches `session_start` step 4 and the UB-8 example it moved to.
  Neither touches the e2e sequence or § Operability.
- Only the unit rows set `GIT_CEILING_DIRECTORIES=tmp_path.parent`, through `pytest.MonkeyPatch`. The e2e world, the
  `installer-e2e` command and the workflow are unchanged. The UB-11 `hooks.py selftest` row still holds on a
  developer host: its scratch directory under the scoped temp sits outside `tmp_path.parent`, so git finds the
  enclosing clone, and step 1's top-level check allows.
- The UB-2 `OSError` oracle, the `GitAnswer` read-only properties, the AC-2.2/UB-8 move, the `_affirms` module name
  and the mapping row change tests and wording only. They have no deploy, CI or runtime effect.

Counts: 0 A, 0 B, 0 C, 0 D.

CLEAN
