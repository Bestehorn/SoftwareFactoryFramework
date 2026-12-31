# Design review — iteration 02 (delta 4563211..95e4337), aggregated (issue 209)

Lanes: spec-review (0 A, 1 B, 3 C), test-architect (0 A, 1 B, 1 C, 1 D; 32 COVERED, 1 GAP), standards (CLEAN,
2 C, 2 D), best-practice (0 A, 1 B, 2 C), security (CLEAN, 2 C), devops (CLEAN, 3 C). Every iteration-01 finding is
resolved, as all six lanes confirm. After merging duplicates: 0 A, 2 B. Verdict: NOT-READY. Every finding below is
accepted, and the fix is the lane's Proposed-edit unless a line says otherwise. The iteration-01 aggregate is in git
at 95e4337.

## B (must be fixed)

| ID | Lanes | Finding | Fix |
|---|---|---|---|
| R2-B1 | test B1, best-practice B1, spec C3 | git does not apply a `GIT_CEILING_DIRECTORIES` entry equal to its start directory. With the ceiling at `tmp_path`, an "outside git" row run in `tmp_path` finds the enclosing checkout (scoped temp), and a subdirectory of a repository at `tmp_path` finds no work tree | the ceiling is `tmp_path.parent` (best-practice B1, probed); spec C3 is satisfied by the same edit |
| R2-B2 | spec B1 | The new no-`.githooks` step contradicts AC-2.1, which has no `.githooks` precondition, and step 4 cites AC-2.2 | spec B1: AC-2.1 gains "that holds `.githooks`", as AC-1.3 has it; step 4 cites UB-8; the no-`.githooks` example moves from AC-2.2 to UB-8; `test_gate_git_hooks.py` joins the UB-7/UB-8 mapping row |

## C and D (applied in the same pass)

- R2-C1 (security C2, standards S2-C2, best-practice C2, devops C1): C4 step 1 compares
  `Path(<--show-toplevel answer, stripped>).resolve() == ctx.project_dir.resolve()`, as `resolves` does.
- R2-C2 (security C1): `session_start` step 1 also returns status 3 when the top level is not the child's working
  directory, so the gate and the child judge the same tree.
- R2-C3 (standards S2-C1, spec C2): `GitAnswer(Protocol)` declares `returncode`, `output` and `errors` as read-only
  properties, which a frozen `GitResult` satisfies under mypy.
- R2-C4 (test C1): the UB-11 subdirectory row states that the enclosing work tree's value is unset, and asserts that
  its `<common>/config` bytes are unchanged.
- R2-C5 (spec C1): `resolves` is False when `<top>/.githooks` is not a directory.
- R2-C6 (best-practice C1): the UB-2 row fails on `BrokenPipeError` or `OSError` from that write (Windows raises EINVAL).
- R2-C7 (devops C2): the Residuals bullet for the promotion run names the deferred `docs/forLLMConsumption.md` line.
- R2-C8 (devops C3): the AC-4.3 property unsets the local value the checkout's `install` wrote, and confirms that no
  local entry is left, before it runs step 3's command.
- R2-D1 (standards, test D1): remove the stray blank line that splits "Existing tests that change".
- R2-D2 (standards): `_affirms` names its module, `test_install_mode_texts.py`.

## Coverage (test-architect, iteration 02)

32 COVERED, 1 GAP: UB-11 (R2-B1). The full table is in `review/test-architect/iteration-02.md` § Coverage.
Combined A+B: 2, down from 11.

## Rejected or downgraded

None.
