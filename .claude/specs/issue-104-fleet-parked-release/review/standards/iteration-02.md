# Standards review — design iteration 02 (delta, 4b7dc21..3a1c830) — issue #104

## Iteration-01 findings

- B1 resolved: D3 has `_phase_is_parked(fields)` return `phase_is_parked(value=fields.get(STATE_PHASE, ""))`, so the
  Stop gates and `live_unparked_runs` share one body.
- B2 resolved: D6 passes `states.field(path=state, name=lib.STATE_PARKED_ON)` and
  `request.get(lib.RESUME_REQUEST_SESSION_ID)`, and D7 defines the constant. `hooklib.StateCache.field(self, path, name)`
  takes those names and upper-cases `name`, so `STATE_PARKED_ON = "PARKED_ON"` reads the field.
- C1 resolved: the Operability bullet names `src/hooks/MIGRATION.md` §3 (property 3) and gives the reason, its §3b HOLD
  citation matches that file, and DL-004 records the choice and the refused alternative.
- C2 resolved: D1 defines `host_root_or_none()`, `Context.host_root` and `supervisor.scan` both use it, and no
  `_host_root` remains.
- D1 resolved: rungs 1 to 4 and `owned_parked_leg` name every argument, and each name matches its signature
  (`status_is_idle(status)`, `is_substantive_escalation(value)`, `phase_is_terminal(value)`, `phase_is_handoff(value)`,
  `mode_is_single_issue(mode)` in `src/hooks/hooklib.py`; `mode_is_fleet(mode)`, `phase_is_parked(value)`,
  `parked_on_is_valid(value)` in D3).

No other change in the delta breaks a project rule.

### C3 — `phase_is_parked` does not say it strips, but the B1 fix claims the same answer for every input
Severity: C
Location: design.md § D3 — the `phase_is_parked` bullet
Defect: Today's `_phase_is_parked` strips (`fields.get(STATE_PHASE, "").strip().upper() in PARKED_PHASES`), and so do
its siblings `phase_is_terminal` and `phase_is_handoff`. D3 writes `phase_is_parked` as "the whole value, any case", with
no strip, while the next bullet's `parked_on_is_valid` "matches the stripped value". So "the same answer for every
input" holds only if the implementer adds the strip unprompted. No state-file input differs today, because
`parse_state` strips every value.
Proposed-edit: replace "the whole value, any case, in the existing `PARKED_PHASES`" with "`(value or "").strip()
.upper() in PARKED_PHASES`, the form of `phase_is_terminal`".

### C4 — `RESUME_REQUEST_SESSION_ID` has one reader, while the key's writer and another reader keep the literal
Severity: C
Location: design.md § D6 — the `gate_stop_failure.run` and `supervisor.judge` bullets
Defect: After the change, `gate_stop_failure.run` still writes the resume request's `"session_id": sid`, and
`supervisor.judge` still reads `request.get("session_id")` for its returned row. Both functions are ones D6 edits, so
one key of the resume request is spelled two ways, and only one of them uses the constant (coding-standards.md §1).
Proposed-edit: in the `gate_stop_failure.run` bullet, replace "Every other line is unchanged." with "The request's
session key is written as `lib.RESUME_REQUEST_SESSION_ID`; every other line is unchanged."; in the `supervisor.judge`
bullet, after "by name.", add "Its returned row reads `request.get(lib.RESUME_REQUEST_SESSION_ID)` too."

CLEAN (0 A, 0 B) — READY
