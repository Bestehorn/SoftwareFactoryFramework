# Spec review — issue #104 — design iteration 01 (spec-review lane, report-only)

### B1 — AC-2.1 overrides today's releases for every non-owned PARKED run
Severity: B
Location: requirements.md § Requirement 2, AC-2.1
Defect: AC-2.1 tells every Stop gate to decide "as it does for an unreleased run" for any PARKED run that is not an owned parked fleet leg. It lacks AC-1.1's qualifier "to which none of today's releases applies", so it contradicts UB-1 and D4/D5 for a PARKED run that also records an idle Status, a terminal Status or a substantive AWAITING_USER.
Material-because: regression. The design report's leg that "records `AWAITING_USER`, keeps claim and branch, and parks on `answer`" (`docs/reports/fleet-keeper-design-2026-12-04.md` §3), when no keeper is live, is released today by the escalation branch of `gate_issue_loop.run` and judged as released by `gate_session_verdict.run` (`hooklib.run_is_released`). AC-2.1 as written demands that the brake refuse it and that the verdict gate leave it to the brake, and a test written from AC-2.1 fails against the design.
Proposed-edit: in AC-2.1, replace "IF the run fields hold `Phase: PARKED` and the run is not an owned parked fleet leg —" with "IF the run fields hold `Phase: PARKED`, none of today's releases applies, and the run is not an owned parked fleet leg —".

### B2 — AC-4.2's only oracle contradicts the PARKED_ON grammar
Severity: B
Location: design.md § Correctness Properties, row AC-4.2; § Testing Strategy, "Contract text"
Defect: the oracle says each of the six PARKED_ON forms in §5 is matched by `PARKED_ON_RE`. Four of them are written in §5 as templates (`ci <run>`, `landing #<PR>`, `trunk <run>`, `approval #<PR>`, as D8 and AC-4.2 require). D3 states that `ci <run>` and any `<…>` template fail `PARKED_ON_RE` by construction, and AC-5.4 requires `ci <run>` to be refused.
Material-because: AC-4.2 is not tested. The one test named for it cannot pass as written for four of the six forms.
Proposed-edit: change the AC-4.2 row's oracle to "§5's PARKED_ON row holds the six forms; each, with `<run>` and `<PR>` written as `1`, is matched by `PARKED_ON_RE`". In "Contract text", replace "agree with them" with "agree with them, `PARKED_ON_RE` matching each §5 form with `<run>` and `<PR>` written as `1`".

### C1 — UB-3 and D5 order the PARKED release differently
Severity: C
Location: requirements.md § Unchanged behaviour, UB-3; design.md § D5, `gate_issue_loop.run`
Defect: UB-3 puts PARKED after the no-claim release ("and then the no-claim release; the PARKED release applies only where none of them does"). D5 puts it before the claim test. No decision differs: `CLAIMING_MODE_RE` matches the fleet mode by prefix, so a fleet leg always claims. The texts still disagree.
Proposed-edit: in UB-3, change "— and then the no-claim release; the PARKED release applies only where none of them does" to "; then the PARKED release, only where none of these four applies; then the no-claim release".

### C2 — D2's prose and its check table give different reasons for a parse failure
Severity: C
Location: design.md § D2, the paragraph before the field table, and the `fleet_ownership` check table
Defect: the prose says a `ValueError` or `RecursionError` "reads as no file". The table names a record that does not parse `malformed record` (check 5) and a heartbeat that does not parse `no heartbeat` (check 8), and the unit test asserts one reason per row.
Proposed-edit: replace "reads as no file, as `_registry_entries` does" with "fails check 5 for the record and check 8 for the heartbeat, caught as `_registry_entries` catches it".

### C3 — AC-1.6 leaves PARKED_ON out of the arguments
Severity: C
Location: requirements.md § Requirement 1, AC-1.6
Defect: AC-1.6 says `run_is_released` "is given the session, the project directory and the host root". When `parked_on` keeps its default `""`, rung 5 is false (D4), so a test written from this sentence expects true and gets false.
Proposed-edit: change "is given the session, the project directory and the host root of an owned parked fleet leg" to "is given the run fields of an owned parked fleet leg, its PARKED_ON included, with the session, the project directory and the host root".

### C4 — P-UB2's fleet-argument pass leaves out every PARKED input
Severity: C
Location: design.md § Testing Strategy, P-UB2; § Correctness Properties, row AC-2.3
Defect: AC-2.3 ("whatever arguments they are given") maps only to P-UB2, and P-UB2's pass with the fleet arguments skips every `Phase: PARKED` input. So `run_is_released` with a valid record for a PARKED run with `MODE: SINGLE_ISSUE`, or with `PARKED_ON: none`, has no unit oracle. Only the gate tests reach it, through `Context.release_of`.
Proposed-edit: replace "and again with them and a valid record for every input whose Phase is not PARKED" with "and again with them and a valid record for every input, the oracle being the pre-change formula or-ed with Phase `PARKED`, MODE `SINGLE_ISSUE_FLEET` and PARKED_ON `ci 1`".

### C5 — D7 leaves the self-test's `.hook-decisions` path off its list
Severity: C
Location: design.md § D7, the table row for `hooks._selftest_checks`
Defect: the source pin forbids any `"agent-state"` string constant in the two self-tests. `hooks._selftest_checks` also builds `.claude/agent-state/<orchestrator>/.hook-decisions` by hand for its decision-log check, but the D7 row lists only the run directory and the resume-request file.
Proposed-edit: add "and the `.hook-decisions` directory" to the row's Today cell, and "the `.hook-decisions` directory under `lib.agent_state_dir(directory=project)`" to its After cell.

### D1 — "the one place … sliced to name a run" overstates
Severity: D
Location: design.md § D7, `session_run_id` bullet
Defect: the texts that UB-10 keeps (`_brake_message`, `allow_at_cap`, and the `run=` log details) still slice the session id to name the run.
Proposed-edit: change "the one place in the hook runtime where a session id is sliced to name a run" to "the one place a session id is sliced to derive a run directory, a counter path, a registry entry or the repair text".

### D2 — "exactly" disagrees with the regex's spacing
Severity: D
Location: requirements.md § Glossary, Valid PARKED_ON
Defect: the glossary says "exactly one of `ci <n>` …", but `PARKED_ON_RE` takes `\s+` and the unit table varies the inner spacing.
Proposed-edit: append ", the word and its number separated by any run of whitespace".

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
