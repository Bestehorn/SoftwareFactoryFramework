# Spec review — issue #92, iteration 03 (spec-review-agent: completeness and consistency, delta)

## Disposition of iteration 02

| Finding | State | Evidence |
|---|---|---|
| SR2-1 | RESOLVED | requirements.md AC-3.4, second sentence: each host's `<config dir>/agent-state/spec-conductor/workflow_state.md` holds as one run, `spec-conductor`, while it is unreleased, not at `Phase: PARKED`, and fresh. AC-3.5 adds the `SESSION_ID` exemption. design.md § D4 "Single-run spec state" and "Result"; § Correctness Properties AC-3.2 to AC-3.5, the single-run bullet; DL-013 supersedes DL-012's residual, which § Residuals no longer carries. The path is `hooklib.SINGLETON_DIRNAME` / `STATE_FILENAME`, the fallback of `resolve_owned_state_file`, and for Kiro `clients/kiro/agents/spec-conductor.md` "State:" (`.kiro/agent-state/spec-conductor/`). AC-3.4's first sentence and § D4 "Parked" close the registered-run half (DO2-1). `gate_session_register.run` seeds both run-dir files at `NOT_STARTED`, so a spec run whose run-dir `workflow_state.md` is at `IN_PROGRESS` is not parked. The orchestrator's HAND_OFF step 3 appends `Phase: DONE` + `Status: COMPLETED` to `workflow_state.md`, so a handed-off single-issue run still parks under the AND rule. |

## New findings

There is no A or B in the delta (DL-011 UNCHECKED; DL-012 parked over both files, and the D5 form in every D10 text; DL-013 single-run spec state).

These were checked against the code and found consistent:
- `run_is_released` treats `COMPLETED` as terminal through `phase_is_terminal(status)`, as the "Not holding" cases assume.
- D4 "Parked" reads `AWAITING_USER` as `gate_spec_stop.run` does (resume first, else the state file).
- UNCHECKED is absent from AC-2.3's refusing verdicts. It is logged and falls through ahead of the cap in D6 step 3, and the AC-2.2 "for each verdict" case covers `could not be read`.
- Every pre-change `merge --ff-only` in a framework text sits in a section AC-2.4 lists: `keep-git-clean.md` "The one sanctioned move"; `setup-kiro.txt` 8.29; both orchestrators' Remote Sync 1b; MIGRATION.md §3b; `setup-claude.txt` Part 12.1; `update.txt` step 9. So the D10 phrase test reaches each one.
- `test/test_framework_settings_texts.py` `STEP_9_FAST_FORWARD = "merge --ff-only"` is still a substring of the D5 form.

Note, not a finding: `clients/claude/agents/spec-conductor.md` never prescribes a `SESSION_ID` line in the single-run file. So in practice that file also holds its own session's contract change. This is DL-013's recorded choice ("a file without `SESSION_ID` holds"). HOLD never refuses a stop (D6 step 3), so that session cannot wedge.

### SR3-1 — AC-3.2 and the HOLD sentence name only registered runs
Severity: C
Location: requirements.md § AC-3.2; design.md § D6 "HOLD"
Defect: AC-3.2 conditions HOLD on "another registered run", and the D6 HOLD line reads "registered runs `<runs>`". But AC-3.4 and § D4 "Result" also make the single-run spec state hold, as `spec-conductor`, and the Glossary's "Registered run" does not cover it. D3 step 3 and the tests already implement this; only the wording lags.
Material-because: wording only; neither A nor B.
Proposed-edit: AC-3.2: "WHILE the release is a contract change and another registered run of the clone, or a single-run spec state (AC-3.4), is live and not parked, …". D6 HOLD: "…, and runs `<runs>` of this clone are live and not parked."

### SR3-2 — The single-run spec state's `Phase: PARKED` clause has no case
Severity: C
Location: design.md § Correctness Properties AC-3.2 to AC-3.5, the single-run bullet
Defect: Two places release the single-run spec state on `Phase: PARKED`: AC-3.4 ("it does not record `Phase: PARKED`") and § D4 "Single-run spec state" (`PARKED_PHASES`). But the bullet's "does not hold" list has only three cases: its `SESSION_ID` is the current session's, it is at `Status: COMPLETED`, or its mtime is outside the window.
Material-because: a coverage gap that fails safe. A missed check delays the move by at most one window (§ D4 "The window").
Proposed-edit: "It does not hold when its `SESSION_ID` is the current session's, at `Status: COMPLETED`, at `Phase: PARKED`, or with its mtime outside the window."

CLEAN
