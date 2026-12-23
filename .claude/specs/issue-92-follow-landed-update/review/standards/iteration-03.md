# Standards review — issue #92 design, iteration 03 (delta)

## Iteration-02 finding

- ST2-1 (B) — RESOLVED.
  - design.md § Overview now reads "one of five verdicts, UNCHECKED being the one a failed git call gives (DL-011)". requirements.md § Overview lists UNCHECKED among the verdicts "when git cannot tell".
  - The § D10 row `src/hooks/MIGRATION.md` §3b now reads "the five verdicts, UNCHECKED refusing no stop, in a main checkout only". The shipped §3b will therefore match D3 (the `UNCHECKED` constant and its paragraph) and D6 (the UNCHECKED line, and the "HOLD or UNCHECKED" fall-through), which satisfies post-activity.md 4.
  - Neither design.md nor requirements.md still contains the phrase "four verdicts".
  - DL-011 records the choice in the agent-state-convention.md §2 entry schema. It has phase DESIGN, Driver ST1-7 and ST2-1, the alternative "BLOCKED on a failed call", Evidence citing review/standards/iteration-01.md#ST1-7 and iteration-02.md#ST2-1, and Supersedes and Artifacts touched. Rule 4 is met.

## New findings in the changed text

No A or B finding. These were checked against the rules and the code:

- D4 "Single-run spec state" reuses the existing `hooklib.SINGLETON_DIRNAME` ("spec-conductor") and `STATE_FILENAME` ("workflow_state.md") and adds no new literal or constant. `hooklib.resolve_owned_state_file` builds the same fixed path from the same pair. This follows design-principles.md 2 (reuse first).
- D4 "Parked" takes `AWAITING_USER` from `resume_state.md`, else from `workflow_state.md`. That is the read `gate_spec_stop.run` already uses (`ctx.field(resume, "AWAITING_USER") or ctx.field(state_file, "AWAITING_USER")`).
- The sentence "Released means …" in D4 restates every branch of `hooklib.run_is_released`: idle status, terminal status or phase, a hand-off phase under a single-issue mode, and a substantive escalation. The D4 call passes all four parameters by name (coding-standards.md 4).
- DL-013 skips the current session by its `SESSION_ID`. That reads a documented field: `SESSION_ID` is a seeded `workflow_state.md` field in the run-identity.md §3 table.
- DL-011 to DL-013 have monotonic ids and the fixed field set. Each Supersedes field names the part it replaces: DL-012 replaces DL-007's parked test only, and DL-013 replaces DL-012's residual only. This satisfies agent-state-convention.md §2 rules 1 and 2.
- DL-013's addition to AC-3.4 and AC-3.5 stays inside issue AC-3: "only while no registered run on the machine is active, or all are parked" (prompt.md § Acceptance criteria). The single-run spec state is where a registered spec-conductor session keeps its `Status` and `Phase` (review/spec-review-agent/iteration-02.md#SR2-1). The addition restates the ask and adds no requirement (proportionality.md § Scope freeze).
- The registry JSON fields read by the new code remain module constants (`REGISTRY_HEARTBEAT`, `REGISTRY_STATE_DIR`, `REGISTRY_RUN_ID`), which satisfies coding-standards.md 1. State-file fields are read by name through `parse_state`, as the existing gates read them.

No A or B finding is open, so this lane is READY.

CLEAN
