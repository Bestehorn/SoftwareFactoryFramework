# Test architect - VERIFY iteration 01, issue #104 (diff dc8e255..50d4fcb)

### B1 - no test drives the no-idle-wait gate's PARKED rule with a non-fleet MODE or a placeholder PARKED_ON
Severity: B
Location: src/hooks/tests/test_no_idle_wait.py § the parked fleet leg rows; requirements.md § AC-2.1
Defect: Every fleet row of the file seeds `PARKED_LEG_STATE` unchanged (`FleetLeg.register_run`), so MODE is
`SINGLE_ISSUE_FLEET` and PARKED_ON `ci 123` in every row that reaches the gate's `ctx.owned_parked_leg` branch, and no
dispatcher row of `test_session_verdict.py` reaches that branch, because each last text carries a `SESSION:` line and
`VERDICT_RE` allows first. A gate that released on `phase_is_parked` and `fleet_ownership(...).owned` alone passes every
committed test.
Material-because: AC-2.1 says the no-idle-wait gate refuses a waiting text when MODE is not fleet mode or PARKED_ON
is a placeholder, and no test can fail on either cause for this gate.
Proposed-edit: In `test_no_idle_wait.py`, give `FleetLeg.__init__` and `register_run` a `state: str = PARKED_LEG_STATE`
parameter, and add `test_a_parked_run_outside_the_fleet_rule_is_refused_its_wait`, parametrised over `PARKED_LEG_STATE`
with one line replaced (`MODE: SINGLE_ISSUE`, `MODE: SINGLE_ISSUE_574`, `PARKED_ON: none`, `PARKED_ON: ci <run>`). On
the `WAITING` transcript under the valid host root, it asserts `_ownership(ctx=ctx).reason == lib.OWNERSHIP_OWNED` and
`gate_no_idle_wait.run(ctx=ctx).exit_code == 2`.

### C1 - the direct issue-loop and spec-stop rows omit the same two causes
Severity: C
Location: src/hooks/tests/test_stop_gates.py § `NOT_OWNED_CAUSES`
Defect: The direct rows cover only design D2's record and heartbeat causes. The two field causes reach the issue-loop
gate only through the dispatcher's AC-5.4 rows and its bold or fenced MODE rows (`BRAKE_REFUSAL` asserted). They reach
the spec-stop gate only through the UB-9 recorder (`ownership_calls.calls == []`). Both are COVERED below for that reason.
Proposed-edit: Give `FleetArena.seed_leg` `mode` and `parked_on` parameters, and add B1's four state rows to
`test_loop_fleet_not_owned_parked_leg_blocks` and `test_spec_fleet_not_owned_parked_leg_blocks`. Each row asserts the
ownership reason `owned` and exit 2.

### Wave captures

| Wave | Red (assertions or `DID NOT RAISE` only; no import, attribute or type error) | Green |
|---|---|---|
| 0 | none due | wave-0-suite: 1 failed, 1466 passed. The failure is task 1.2's red row, collected early (DL-006) |
| 1 | wave-1-red: 30 failed (1.1, 1.2) | wave-1-green: src/hooks/tests 1501 passed |
| 2 | wave-2-red-contract 12 failed (2.2); wave-2-red-hooklib 112 failed (2.1) | wave-2-green: 1662 passed |
| 3 | wave-3-red-gates 6 failed (3.1, 3.3, 3.4); wave-3-red-verdict 37 failed (3.2) | wave-3-green: 1779 passed |

Fresh run of the six files at 50d4fcb, on a clean extraction of the commit, because the worktree holds a verifier's
uncommitted mutant of `gate_session_register.py`: `616 passed in 85.09s`. The test diff adds no skip and no xfail. Its
removed lines are only helper signatures and imports, so no assertion was weakened.

### Coverage

| Id | Committed tests | Status |
|---|---|---|
| AC-1.1 | `test_loop_fleet_owned_parked_leg_allows` (exit 0, empty stderr, no `NO_VERDICT`); record-less twin exits 2 | COVERED |
| AC-1.2 | `test_an_owned_parked_leg_must_end_with_its_session_verdict`; record-less twin left to the brake | COVERED |
| AC-1.3 | `test_spec_fleet_owned_parked_leg_allows`, both shapes; record-less twins exit 2 | COVERED |
| AC-1.4 | `test_a_parked_fleet_leg_its_live_keeper_owns_may_end_its_turn_on_a_wait`; twin exits 2 | COVERED |
| AC-1.5 | `test_an_owned_parked_leg_ends_its_turn_through_the_dispatcher`, with and without a waiting sentence; twin. F.1's CI verdict is due at the push | COVERED |
| AC-1.6 | P-UB2 pass 2; `release_kind[parked]`; `test_an_api_error_on_an_owned_parked_leg_queues_no_resume`; `test_the_supervisor_finishes_a_parked_leg_its_live_keeper_owns` | COVERED |
| AC-2.1 | issue loop and spec stop: see C1. Session verdict: every cause. No idle wait: D2 causes and the unresolvable root only. Stop failure: no record, stale, root | GAP (B1) |
| AC-2.2 | `mode_is_fleet` exhaustive product; near-miss rows | COVERED |
| AC-2.3 | P-UB2, both passes; stop failure no-record and stale rows; `test_without_the_fleet_arguments_the_supervisor_judges_as_before` | COVERED |
| AC-3.1 | `Path.home` raising `RuntimeError` and `KeyError`; injection; computed once; environment pin; recorder names the injected root | COVERED |
| AC-3.2 | layout literals; four invalid ids for both session-keyed functions | COVERED |
| AC-3.3 | `test_session_run_id_is_the_first_eight_characters` | COVERED |
| AC-3.4 | marker rows (runs rung, BROKEN, counter, `live_unparked_runs`, register, broken text, verdict self-test); slice pin | COVERED |
| AC-3.5 | `test_the_resume_request_directory_comes_from_hooklib`; literal pin | COVERED |
| AC-4.1 | PARKED row, its phases, row order, the consequence (`test_run_identity_parked.py`) | COVERED |
| AC-4.2 | PARKED_ON row; each form against `PARKED_ON_RE` | COVERED |
| AC-4.3 | HANDED_OFF row keeps `QUEUED`; consequence | COVERED |
| AC-5.1 | dispatcher: forged rows, each with an exit-0 control; units for D2 checks 5 to 7, the NUL row and a `resolve` that raises | COVERED |
| AC-5.2 | dispatcher: stale rows with controls; units for checks 8 to 10, the bound exceeded either way and met exactly | COVERED |
| AC-5.3 | dispatcher: no record, only another session's record; check 4 units | COVERED |
| AC-5.4 | dispatcher placeholder rows; `parked_on_is_valid` table | COVERED |
| AC-5.5 | dispatcher `bold-mode`, `bold-phase`, `bold-parked-on` | COVERED |
| AC-5.6 | dispatcher `fenced-mode`, `fenced-phase`, `fenced-parked-on` | COVERED |
| UB-1 | wave-3-green, all of src/hooks/tests; no existing assertion changed | COVERED |
| UB-2 | P-UB2 pass 1 against the formula written out | COVERED |
| UB-3 | `release_kind` precedence pairs; existing issue-loop and delivery rows | COVERED |
| UB-4 | `test_loop_fleet_queued_with_valid_record_blocks`; `release_kind[queued-in-the-fleet-mode]` | COVERED |
| UB-5 | `test_the_run_id_and_the_seeded_identity_are_today_s`; `REQUEST_NAME` | COVERED |
| UB-6 | `_phase_is_parked` delegation row; follow suites green | COVERED |
| UB-7 | `test_the_fleet_mode_stays_a_single_issue_work_run_and_claiming_mode` | COVERED |
| UB-8 | AC-5.5 and AC-5.6 rows | COVERED |
| UB-9 | recorder: a call for the fleet arena, none for three single failures; host-root snapshot and decoy home checked after every dispatcher row | COVERED |
| UB-10 | `test_the_sites_kept_out_still_slice_the_session_id` | COVERED |
| UB-11 | `test_the_supervisor_reads_requests_from_todays_directory`; `test_the_stop_failure_gate_writes_requests_in_todays_directory` | COVERED |

33 COVERED, 1 GAP. NOT-CLEAN (0 A, 1 B).

Verdict: NOT-READY
