# Test-architect lane — tasks iteration 01 — issue #106

No A or B finding. Every AC, UB and P-AC3 has a TEST task that names the tests and files § Testing Strategy names. In
each wave the TEST tasks come before the IMPL tasks, and the tasks of a wave own disjoint files. F.1 can run as
written: `ci.yml` runs on `pull_request`, its `verify` matrix has a `tests` leg running `run_checks.py --group tests`,
and `pyproject.toml` `testpaths` holds `src/hooks/tests` and `test`. The wrapper has `wait-run`, `get-run` and
`get-jobs`.

Red under the Wave 0 stubs, checked against today's code. Nothing a test calls is missing in Wave 0:
`hooks.dispatch(host_root=)`, `Context(host_root=)`, `FleetArena`, `FLEET_MODE_VALUE`, `lib.FollowVerdict`, `lib.FOLLOW`
and `lib.WATCHDOG_PROMPT` exist. 0.3 and 0.4 add the new constants, and 0.4 adds the `fleet` keyword. Wave 0's gates
never call `live_fleet_leg`, so no test meets its `NotImplementedError`.

- Issue-loop texts. With `fleet` ignored, `_brake_message` at QUEUED, `_handoff_message` and `_contract_message` still
  return `wait-landed`, so the AC-1.2 tests fail on their assertion. The QUEUED, hand-off and FIX refusals lack
  `PARKED_ON: landing #1540` and `'Phase: PARKED'`, and the contract refusal lacks `no run watchdog`: AC-1.3 to AC-1.5
  fail. Today `no run watchdog` appears only in the brake's watchdog block (`gate_issue_loop.py` `_brake_message`),
  which a contract refusal never carries.
- AC-4.1 and AC-4.2. Wave 0's `framework_report` and the freshness block both call `lib.framework_follow_verdict`.
  Both tests replace that function with one that fails the test, so they fail red.
- AC-2.1. Today's recorder writes the request, so `queues_no_resume` and the dispatcher test fail.
- Stop gate. `run` returns `lib.allow()`, so `refused_with_park_now`, `not_a_drain_command_is_refused` and
  `through_the_dispatcher` fail on exit 0 against 2. Both P-AC3 properties fail on `NotImplementedError`, which
  Hypothesis reports as a falsifying example.
- `red_for_right_reason.judge` reads the whole capture and accepts any `FAILED …::` line, so each wave's red capture
  passes it.

## C / D (same pass, no scope)

### C1 — the stop-gate tests that pass in Wave 2's red run are not named
Severity: C
Location: tasks.md § 2.1
Defect: Under `run` -> `lib.allow()`, four 2.1 tests pass in the red run: `may_write_its_state_file`,
  `may_commit_and_push_its_branch`, `allows_without_a_stopped_live_leg` and `judges_only_tools_the_matcher_routes_today`.
  The "Red for the right reason" bullet allows this (today's allow, or a Wave 0 constant), but 2.1 does not name them.
  AC-3.2's state-file half fails red in no test.
Proposed-edit: append to 2.1: "In the red run `…may_write_its_state_file`, `…may_commit_and_push_its_branch`,
  `…allows_without_a_stopped_live_leg` and `…judges_only_tools…` pass. They pin today's allow, or a Wave 0 constant.
  The allow tests use the `StoppedLeg` arena that `…is_refused_with_park_now` proves is stopped."

### C2 — the message-function test can go red on the stub, not on its assertion
Severity: C
Location: tasks.md § 1.2, `test_loop_live_leg_message_functions_name_no_desktop_instruction`
Defect: If the test calls `_fleet_freshness_message` before it asserts on the brake product, the red run fails on the
  stub's `NotImplementedError`, not on the QUEUED `wait-landed` assertion.
Proposed-edit: add to 1.2: "it asserts the `_brake_message`, `_handoff_message` and `_contract_message` texts before
  it calls `_fleet_freshness_message`".

### C3 — the green runs of Waves 0 and 1 leave out the `test/` modules that name `hooklib.py`
Severity: C
Location: tasks.md § Every wave, Captures
Defect: 0.1 and 1.5 edit `src/hooks/hooklib.py`. Six `test/` modules load or name that file:
  `test_framework_root_agreement.py`, `test_run_identity_parked.py`, `test_setup_prompts_hook_interpreter.py`,
  `test_framework_settings_readers.py`, `test_toolchain_manifest.py` and `test_gate_framework_paths_contract.py`. Only
  Wave 2's rule runs such modules, and only for the files 2.4 edits.
Proposed-edit: "Green: the same files, 0.6's guard files, and every `test/` module that names a file the wave edits."

### C4 — 0.6's toolchain check reads ambiguously
Severity: C
Location: tasks.md § 0.6
Defect: `config/toolchain.json` `files` maps installed paths to product paths. Its values include
  `src/hooks/hooklib.py` and the three gates this change edits, so "no file of … `files`" fails if it is read as values.
Proposed-edit: "lists no key of `config/toolchain.json` `files` (the installed toolchain paths)".

### C5 — 1.3's caller record could break an existing test
Severity: C
Location: tasks.md § 1.3
Defect: `test_session_verdict.py::test_the_fleet_arena_reaches_the_ownership_check_with_its_host_root` compares a set
  of three-field `OwnershipCall`s. If the caller name becomes a new field, that test breaks, and 0.6 keeps it untouched.
Proposed-edit: add "the caller names go in a list of their own on the recorder; `OwnershipCall` keeps its fields".

### D1 — F.1 does not say how the run id is found
Severity: D
Location: tasks.md § F.1
Defect: The step that finds the run id is not named.
Proposed-edit: "the PR's `ci` run id from `list-runs`, then `wait-run`".

## Coverage

| Criterion | Task | Test(s) | Red | Status |
|---|---|---|---|---|
| AC-1.1 | 1.1 | live_leg_is_given_no_desktop_instruction | fails | COVERED |
| AC-1.2 | 1.2 | loop_live_leg_texts…, …message_functions… | fails | COVERED |
| AC-1.3 | 1.1, 1.2, F.1 | live_leg_is_told_to_park (both suites) | fails | COVERED |
| AC-1.4 | 1.2 | loop_live_leg_is_told_to_park | fails | COVERED |
| AC-1.5 | 1.2 | loop_live_leg_is_told_to_park | fails | COVERED |
| AC-2.1 | 1.4, F.1 | api_error_of_a_live_leg…, stop_failure_through_the_dispatcher | fails | COVERED |
| AC-3.1 | 2.1, F.1 | stopped_leg_is_refused…, stop_gate_through_the_dispatcher | fails | COVERED |
| AC-3.2 | 2.1, 2.2, F.1 | may_write…, may_commit_and_push…, P-AC3 allowed | P-AC3 fails | COVERED |
| AC-3.3 | 2.1, 2.2 | not_a_drain_command…, P-AC3 poison | fails | COVERED |
| AC-3.4 | 2.1 | stop_gate_allows_without… | pins today | COVERED |
| AC-4.1 | 1.1 | …told_the_keeper_moves_it | fails | COVERED |
| AC-4.2 | 1.2 | loop_live_leg_stale_framework… | fails | COVERED |
| AC-5.1 | 0.6, 1.1, 1.2, 1.4, 2.1 | the four *_today_s / allows_without; guard suites | pins today | COVERED |
| AC-5.2 | 1.2 | loop_outside_the_fleet_mode… | pins today | COVERED |
| UB-1 | 0.6, 1.1, 1.2 | desktop_texts_are_today_s; session_start…today_s | pins today | COVERED |
| UB-2 | 0.6, 1.1 | session_start…today_s; follow suites | pins today | COVERED |
| UB-3 | 0.6 | test_delivery_gates.py; diff check | pins today | COVERED |
| UB-4 | 1.2, 1.3 | outside_the_fleet_mode…; restated field-test test | pins today | COVERED |
| UB-5 | 1.1, 1.2, 1.4, 2.1 | host root holds only seeded files | pins today | COVERED |
| UB-6 | 0.6, 2.1 | judges_only_tools…; test_framework_entries.py | constant | COVERED |
| UB-7 | 0.6, 2.1, F.1 | stop_gate_through_the_dispatcher (`--no-verify`) | fails (`ls`) | COVERED |
| UB-8 | 0.6, 1.4, F.1 | stop_failure dispatcher; diff check | pins today | COVERED |
| P-AC3 | 2.2 | drain_commands_are_allowed, one_poison_refuses… | fails | COVERED |

COVERED 23, GAP 0.

Verdict: READY (0 A, 0 B)
