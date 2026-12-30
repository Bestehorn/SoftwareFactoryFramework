# Standards review — design iteration 01 — issue #104

### B1 — `phase_is_parked` re-implements `_phase_is_parked` instead of composing with it
Severity: B
Location: design.md § D3 — the `phase_is_parked` bullet
Defect: D3 adds `phase_is_parked(value)` ("the whole value, any case, in the existing `PARKED_PHASES`") and keeps
`hooklib._phase_is_parked(fields)` "as it is", whose body (`fields.get(STATE_PHASE, "").strip().upper() in
PARKED_PHASES`) is the same test, so the PARKED test the Stop gates apply and the one `live_unparked_runs` applies
become two bodies of one rule.
Material-because: unmaintainable-by-rule design-principles.md §2 (prefer composition; reuse before adding new
abstractions) — an edit to either body (a normalisation, a new spelling) splits what the gates release from what the
contract-change HOLD counts as parked (UB-6).
Proposed-edit: replace "`_phase_is_parked(fields)` stays as it is for `live_unparked_runs` (UB-6)" with
"`_phase_is_parked(fields)` returns `phase_is_parked(value=fields.get(STATE_PHASE, ""))`, the same answer for every
input, so `live_unparked_runs` is unchanged (UB-6)".

### B2 — the new `supervisor.judge` arguments read a field by string literal and call positionally
Severity: B
Location: design.md § D6 — the `supervisor.judge` bullet
Defect: The prescribed arguments are `parked_on=states.field(state, "PARKED_ON")` — a positional call with a literal
where D3 defines `STATE_PARKED_ON` — and `session=str(request.get("session_id") or "")`, which reads a field of the
resume-request JSON by a string literal.
Material-because: unmaintainable-by-rule coding-standards.md §1 (JSON field access via constants) and §4 (named
parameters at all call sites); the literal duplicates a constant this design itself introduces.
Proposed-edit: in D6 replace the two arguments with "`parked_on=states.field(path=state, name=lib.STATE_PARKED_ON)`,
`session=str(request.get(lib.RESUME_REQUEST_SESSION_ID) or "")`", and in D7 add after the `resume_requests_dir`
bullet: "`RESUME_REQUEST_SESSION_ID = "session_id"`, beside `RESUME_REQUESTS_DIRNAME`: the resume request's session
key, the one `gate_stop_failure.run` writes."

### C1 — the `CONTRACT_VERSION` call departs from the hook runtime's documented procedure without naming it
Severity: C
Location: design.md § Operability — the Compatibility bullet
Defect: `src/hooks/MIGRATION.md` §3 (property 3) says "A release that changes the contract (state fields, gate
vocabulary) bumps `CONTRACT_VERSION`"; this change adds the `PARKED_ON` field and the PARKED release to
`run-identity.md` §5, and the design keeps the version on another ground ("no text the brake hands out changes")
without naming the procedure it departs from.
Proposed-edit: replace "`CONTRACT_VERSION` is unchanged: no text the brake hands out changes." with
"`CONTRACT_VERSION` is unchanged, a recorded departure from `src/hooks/MIGRATION.md` §3's bump for a new state field
or release value: no live run can be a fleet leg before K1 (#107) writes an ownership record, so no live run's stop
changes, and `gate_issue_loop.CONTRACT_TEXT` does not change." The choice between bumping and not bumping is a
design choice between alternatives, so it is owed a decision-log entry (agent-state-convention.md §2, rule 4).

### C2 — the host-root fallback is written twice
Severity: C
Location: design.md § D1 (Injection) and § D6 (`scan`)
Defect: `Context.host_root` and the new `supervisor._host_root()` each turn `default_host_root()`'s
`HostRootUnavailableError` into `None`, so one fallback has two copies in two modules.
Proposed-edit: in D1 add "`host_root_or_none() -> Optional[Path]` — `default_host_root()`, or `None` when it raises
`HostRootUnavailableError`; `Context.host_root` answers it when no root is injected"; in D6 replace "`_host_root()`, a
new private helper answering `lib.default_host_root()`, or `None` when it raises `HostRootUnavailableError`" with
"`lib.host_root_or_none()`".

### D1 — positional notation in the predicate listings
Severity: D
Location: design.md § D3 (`mode_is_fleet`, `owned_parked_leg`) and § D4 (rungs 1 to 4)
Defect: The predicates are written positionally (`status_is_idle(status)`, `phase_is_handoff(phase) and
mode_is_single_issue(mode)`, `phase_is_parked(phase) and mode_is_fleet(mode) …`), while the code names every argument
(coding-standards.md §4).
Proposed-edit: write them `status_is_idle(status=status)`, `is_substantive_escalation(value=awaiting)`,
`phase_is_terminal(value=phase) or phase_is_terminal(value=status)`, `phase_is_handoff(value=phase) and
mode_is_single_issue(mode=mode)`, and `phase_is_parked(value=phase) and mode_is_fleet(mode=mode) and
parked_on_is_valid(value=parked_on)`.

NOT-CLEAN (0 A, 2 B) — NOT-READY
