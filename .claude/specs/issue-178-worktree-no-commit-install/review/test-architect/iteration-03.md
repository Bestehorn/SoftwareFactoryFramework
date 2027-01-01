# Test architect — design review, iteration 03 (delta d045b4b..7aa746d, issue #178)

## Iteration-02 findings

- B3 — CLOSED. U5 now names one example per condition of R5 and R8, and each one reaches its condition in today's
  code:
  - R5 `..` part: `/scripts/../credentials` is kept by `_runtime_roots` (`entry.startswith(prefix)`), and
    `CheckoutWalk.add` walks it: the resolved path lies under `self.base`, so it is not escaped. Only R5's `..`
    condition can refuse it, and U5 now fails if that condition is left out.
  - R5 in-checkout link: `CheckoutWalk.add` follows a directory link (`path.is_dir()`, `iterdir`) and names nothing
    whose resolved path stays under the base. So `.claude/rules/<link>/<file>` is found, and only R5's
    resolved-path comparison refuses it.
  - R5 out-of-checkout link: kept as it was (`escaped`).
  - R8 has four conditions, each with its own example:
    - "anything exists": a destination already present.
    - "no directory": a nearest existing parent that is a file.
    - "not its own path": the out-of-worktree base.
    - `check-ignore`: the tracked `!` line.
  - The `!` example is placed on a `scripts/` file entry, whose parent is not excluded. That matches gitignore(5): a
    file cannot be re-included under an excluded parent (DL-021). So `git check-ignore` leaves it unreported, and
    only R8's `_unignored` call refuses it.

Scope: the delta adds no acceptance-criterion id and no requirement. `requirements.md` is unchanged, and every
AC/UB id in the diff sits on a reflowed line. Each change is a restatement the consolidated review directed:
- `_unignored`: standards C3 = spec-review C1 (DL-020). It factors the existing request and parse; it is no new
  check. R8 already made the `check-ignore` call, recorded in DL-018.
- Behaviour step 2's order: security D1 (DL-022).
- "owner-only on POSIX": best-practice D.
- The Inputs range: standards D3.
- U5's two extra R8 examples (DL-021): test examples for conditions R8 already held.

The fix sites leave every oracle unchanged:
- P-4.1 still covers R1 to R9 through U5 and U6.
- R9 is still judged on the settings file, now after it is read, and its U5 example is unchanged.
- The companion regression line (`test_install_mode_companion.py` `test_bind_refuses`) still pins each reason that
  `ignore_problems` produces through `_unignored`. Five ignore cases plus the negated team token each name their
  path.

## New findings

### C1 — the delta does not say what `ignore_problems` returns when its git run fails
Severity: C
Location: design.md § D1 (the `_unignored` sentence)
Defect: Today `ignore_problems` returns the failed-run line as the single item of its list
(`return [f"companion bind: the ignore rules of {companion} cannot be judged ..."]`). `_unignored` now raises that
line as an error. The text does not say whether `ignore_problems` turns it back into its one reason. No test in
`src/payload/test/` holds "cannot be judged", so the Regression line would not catch a bind that raises from
`_companion_problems` and loses its other collected reasons.
Proposed-edit: replace "`ignore_problems` keeps its probes and its reasons;" with "`ignore_problems` keeps its
probes and its reasons, and returns a failed run's line as its one reason, as today;".

## Coverage

| Criterion | Property | Test | State |
|---|---|---|---|
| AC-1.1 | P-1.1 | T1 (Step 3, PREPARE step 2, both rework sentences) | COVERED |
| AC-1.2 | P-1.1, P-1.2 | U3; T1 | COVERED |
| AC-1.3 | P-1.1 | T1, E3 | COVERED |
| AC-2.1 | P-2.1 | E5 | COVERED |
| AC-2.2 | P-2.2 | U2, E3; U5 (R8 tracked `!` line) | COVERED |
| AC-2.3 | P-2.3 | U1 (property, untracked files only) | COVERED |
| AC-2.4 | P-2.4 | E2 then E6 (Windows: worktree's own file) | COVERED |
| AC-2.5 | P-2.5 | U4 (property), E4 | COVERED |
| AC-3.1 | P-3.1 | E7 | COVERED |
| AC-3.2 | P-3.1 | E7 (status quoted) | COVERED |
| AC-3.3 | P-3.2 | E1, E7 on both runners | COVERED |
| AC-4.1 | P-4.1 | U5 (every condition of R5, R8), U6 (write and read-back) | COVERED |
| AC-4.2 | P-4.2 | T2 (both triggers) | COVERED |
| AC-5.1 | P-2.1 to P-6.2 | `e2e_worktree_install.py` rows | COVERED |
| AC-5.2 | P-5.1 | T7; `test_framework_install_ci_job.py` `E2E_COMMAND` | COVERED |
| AC-6.1 | P-6.1 | U8, E3 | COVERED |
| AC-6.2 | P-6.2 | E3 (directly after the step), U5 (R7; R8 present, parent a file, out of worktree) | COVERED |
| AC-6.3 | P-2.3 | U1; U5 (R5 `..` line, link to `credentials/`) | COVERED |
| AC-6.4 | P-2.3 | U1 | COVERED |
| AC-7.1 | P-1.1, P-4.2, P-7.1 | T1, T2, T3 | COVERED |
| AC-7.2 | P-7.2 | T4; `test_rule_8_keeps_its_text` | COVERED |
| UB-1 | P-1.1, P-7.1, P-8.1 | U5 (R2), T1, T3 | COVERED |
| UB-2 | P-2.4 | E2 | COVERED |
| UB-3 | P-3.2 | U7 (each record), E1, E7 | COVERED |
| UB-4 | P-8.2 | T5 | COVERED |
| UB-5 | P-8.3 | T6 | COVERED |

Verdict: TEST-READY (0 A, 0 B; 26 COVERED, 0 GAP)
