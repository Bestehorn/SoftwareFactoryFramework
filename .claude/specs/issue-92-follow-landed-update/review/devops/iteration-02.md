# DevOps / operability review — issue #92 design, iteration 02

## Iteration-1 findings

- **DO1-1 (A) — RESOLVED.** requirements.md § AC-3.3 now says the registry `status` "SHALL NOT be read". design.md
  § D4 "Live" judges by the heartbeat and the state mtimes only, and names the `starting` seed
  (`gate_session_register._upsert_registry`). § Correctness Properties AC-3.2 to AC-3.5 sets the other run's
  `status` to `starting`. § End-to-end check scenario 2 writes the entry "as the seed writes one
  (`status: starting`, …)". DL-007.
- **DO1-2 (B) — RESOLVED.** requirements.md § Glossary "Checkout" is the main checkout (`.git` a directory). design.md
  § D3 computes the verdict "only for a stale main checkout". § D6 `gate_reinject` prints only the head in a linked
  worktree, and `gate_issue_loop` acts "in a main checkout only". § Correctness Properties "Checkout (DL-008)" tests
  a `git worktree add` checkout. DL-008.
- **DO1-3 (B) — RESOLVED.** design.md § Operability "Rollback" now says a bad release is rolled back by a newer
  release, and that a trunk revert names an older tag and reaches no machine.
- **DO1-4 (C) — RESOLVED.** design.md § D2, third bullet, bumps `src/hooks/CONTRACT_VERSION`, and § Files lists it.
  DL-006. The hook suites read that file at run time (`test_unpinned_fixes.DEPLOYED_VERSION`,
  `test_stop_gates.py`, `test_gate_overblock.py`), so the bump breaks no test.
- **DO1-5 (C) — PARTLY RESOLVED.** design.md § Operability "Cost" now says that every Stop of a held run computes
  the verdict again. The Residuals sentence about a long HOLD was not added. This is grade C and does not gate.
- **DO1-6 (C) — RESOLVED.** design.md § D6 `gate_reinject`, third bullet: the existing log line carries
  `framework=<verdict> trunk=<key>`.
- **DO1-7 (C) — RESOLVED.** design.md § D10, opening paragraph: "P2 is the verdict the hooks print (D6) … Where the
  checkout's hooks predate this change and print no verdict, P1 alone applies."
- **DO1-8 (D) — RESOLVED.** design.md § D4 "Live": `abs(now - newest) <= LIVE_WINDOW_SECONDS`.

## New findings

### DO2-1 — A running spec workflow counts as parked, so a contract change moves the checkout under it
Severity: B
Location: requirements.md § AC-3.3, § AC-3.4; design.md § D4 "Parked", "Result"; § Correctness Properties AC-3.2
to AC-3.5
Defect: D4 decides "parked" from `resume_state.md` alone. A spec workflow, however, records its working `Status` and
`Phase` in a `workflow_state.md`. spec-conductor.md § The phase state machine says "Persist `Phase:` to
`workflow_state.md` … resume if `Status: IN_PROGRESS`". `gate_spec_stop.run` judges that file through
`ctx.owned_state_file()`, which is the run's own file or the single-run `spec-conductor/workflow_state.md` that
`hooklib.resolve_owned_state_file` falls back to. Meanwhile the run's `resume_state.md` stays as
`gate_session_register.run` seeds it, `Status: NOT_STARTED`, and `hooklib.run_is_released` treats that as released
(`status_is_idle`). So AC-3.4 calls such a run parked even at IMPLEMENT. The `workflow_state.md` mtime that this
revision added to AC-3.3 can make the run live, but it can never make it hold.
Material-because: This breaks the ask's AC-3 ("only while no registered run on the machine is active, or all are
parked"). run-identity.md's opening paragraph names "a spec workflow" as a registered run. This is wrong-behaviour:
the checkout, with its hooks and rules, moves under a live spec run, which is the harm D4 "The window" names ("a
live run read as dead lets the checkout move under it").
Proposed-edit: requirements.md AC-3.4 → "A registered run SHALL be parked when `hooklib.run_is_released` holds both
for the `Status`, `Phase`, `AWAITING_USER` and `MODE` of its `resume_state.md` and for the `Status` and `Phase` of
its own `workflow_state.md` with that `AWAITING_USER` and `MODE`, or its `resume_state.md` `Phase` is `PARKED`. The
single-run `spec-conductor/workflow_state.md` SHALL hold as the run `spec-conductor` while `run_is_released` does
not hold for its `Status` and `Phase` and its modification time lies within `LIVE_WINDOW_SECONDS`." design.md D4
"Parked" and "Result": the same words. § Correctness Properties AC-3.2 to AC-3.5, "Holding": add "a seeded
`resume_state.md` beside a `workflow_state.md` at `Status: IN_PROGRESS`, `Phase: IMPLEMENT`; the same state in the
single-run file". The work-issue hand-off already writes `Status: COMPLETED` to `workflow_state.md`
(work-issue.md, "MERGE, RECORD, HAND OFF"), so a handed-off run stays parked. If the conductor rules that the
single-run file is outside the ask, keep the first sentence and add to § Residuals: "A spec workflow that keeps its
state only in the single-run `spec-conductor/workflow_state.md` holds nothing."

NOT-CLEAN (0 A, 1 B)
