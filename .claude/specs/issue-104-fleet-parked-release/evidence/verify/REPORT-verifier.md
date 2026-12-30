# Adversarial verification — issue #104 (PR #212)

Subject: `git diff dc8e255 50d4fcb`, plus the orchestrator's uncommitted `hooklib.default_host_root` non-absolute-home
guard and `test_a_relative_home_leaves_no_host_root` (declared part of the change mid-run). Every local run:
`python scripts/run_tests.py --workers 1 <files>` from the worktree; captures here, `evidence/verify/`.

| Id | Claim | Command / mutant | Result | Capture |
|---|---|---|---|---|
| V1 | Whole suite green on the pushed SHA | `github_wrapper.py wait-run 52822722932`, `get-jobs` (head_sha 50d4fcb = HEAD) | FAILED-TO-REFUTE: completed/success, 9 of 9 jobs success | full-suite.txt |
| V2 | W1: run ids route through `session_run_id` (AC-3.4) | M1: `gate_session_register.run` `run_id = sid.split("-")[0]` (same value, evades the `[:8]` pin) | FAILED-TO-REFUTE: killed, 1 failed (`test_session_register_seeds_the_run_id_function_s_answer`) | mutant-wave-1.txt |
| V3 | W1: `hooks._selftest_checks` follows the function (pin-only in the design) | higher-order: A `session_run_id` -> `[:7]`; B A + `_selftest_checks` bypass | FAILED-TO-REFUTE: A 1 passed; B 1 failed, two self-test lines FAIL | mutant-wave-1-selftest-control.txt, -bypass.txt |
| V4 | W2: the staleness bound holds either direction (AC-5.2) | M2: `abs(clock - beat)` -> `clock - beat` | FAILED-TO-REFUTE: killed, 2 failed | mutant-wave-2.txt |
| V5 | W2: a relative `project` is refused (AC-5.1) | M2b: drop `recorded.is_absolute() and` | FAILED-TO-REFUTE: killed, 1 failed | mutant-wave-2b.txt |
| V6 | Uncommitted hunk: a relative home yields no host root (AC-3.1) | MH: `if False and not home.is_absolute():` | FAILED-TO-REFUTE: killed, 3 failed | mutant-relative-home.txt |
| V7 | W3: issue-loop releases only an owned leg (AC-1.1, AC-2.1, AC-5.x) | M3: PARKED branch also on any `phase_is_parked` | FAILED-TO-REFUTE: killed, 42 failed | mutant-wave-3.txt |
| V8 | W3: the PARKED release asks no wrapper verb (AC-1.1) | M3VERB: PARKED branch returns `checked_release(...)` | FAILED-TO-REFUTE: killed, 1 failed (`test_loop_fleet_owned_parked_leg_allows`) | mutant-wave-3-wrapper-verb.txt |
| V9 | W3: no-idle-wait, spec-stop, session-verdict, stop-failure, `judge` release an owned leg (AC-1.2..1.4, AC-1.6) | M3S: the five releases stubbed / reverted to pre-change | FAILED-TO-REFUTE: killed, 6 failed, each site by its own direct row | mutant-wave-3-under-release.txt |
| V10 | W3: the same five keep a not-owned PARKED unreleased (AC-2.1, AC-2.3) | M3O: the five release any PARKED | FAILED-TO-REFUTE: killed, 63 failed, each site by its direct not-owned rows | mutant-wave-3-over-release.txt |
| V11 | W3: `hooks.dispatch` injects `host_root` (AC-1.5, AC-3.1) | M3DISPATCH: `host_root` not passed to `Context` | FAILED-TO-REFUTE: killed, 36 failed | mutant-wave-3-dispatch.txt |
| V12 | Task 3.10: `supervisor.scan` passes `project` and `host_root_or_none()` to `judge` (AC-1.6) | M3SCAN: `judge(request=request, now=now)` | REFUTED: survived, `132 passed`, exit 0 | mutant-wave-3-supervisor-scan.txt |
| V13 | Vacuity | Grep of the 6 test files for skip/xfail/importorskip/deselect/constant asserts; `git diff --stat` of conftest/pytest.ini/pyproject; AST walk of the 80 new tests | FAILED-TO-REFUTE: none; no config change, no test removed; 79 assert or raise directly, the 80th through `_assert_seeded_identity` (killed by M1) | this report |
| V14 | Red for the right reason | Grep of wave-1-red, wave-2-red-hooklib, wave-2-red-contract, wave-3-red-gates, wave-3-red-verdict | FAILED-TO-REFUTE: 30/112/12/6/37 failed, every `E` line an `AssertionError` or `DID NOT RAISE`; no import, attribute, type, name or collection error | evidence/wave-*-red*.txt |

## F1 — REFUTED AC-1.6 (`supervisor.scan`, task 3.10)

The change adds `host_root = lib.host_root_or_none()` to `supervisor.scan` and makes it call
`judge(..., project_dir=project, host_root=host_root)`. `scan` is the production caller of `judge` (`/supervise`).
Reverting that call to `judge(request=request, now=now)` leaves `test_delivery_gates.py` green, `132 passed`. A
Grep of `src/hooks/tests`, `src/payload/test` and `test/` for `\bscan\b`, `scan(` and `supervisor.main` finds no
test that runs `scan`; the only `supervisor.main` calls are `note` and `message`. No test exercises the new lines.
Under the mutant, a real scan would never judge an owned parked leg `finished`, and the supervisor would resume a leg
its keeper owns. The `judge` half of AC-1.6 is proven (V9, V10). AC-2.3, which task 3.10 also names, is not
refuted: the mutant only removes a release, and the not-owned answers stay today's. A test that closes the gap
calls `supervisor.scan(project, as_json=True)` with `Path.home` replaced by a home that holds an owned leg's record
and a live heartbeat, and asserts the verdict `finished` and the request archived.

## Criteria with an exercising test

AC-1.1 `test_loop_fleet_owned_parked_leg_allows`; AC-1.2 `test_an_owned_parked_leg_must_end_with_its_session_verdict`;
AC-1.3 `test_spec_fleet_owned_parked_leg_allows`; AC-1.4 `test_a_parked_fleet_leg_its_live_keeper_owns_may_end_its_turn_on_a_wait`;
AC-1.5 `test_an_owned_parked_leg_ends_its_turn_through_the_dispatcher`; AC-1.6 `release_kind`/P-UB2 rows,
`test_an_api_error_on_an_owned_parked_leg_queues_no_resume`, `test_the_supervisor_finishes_a_parked_leg_its_live_keeper_owns`
(not `scan`: F1); AC-2.1 the not-owned and unresolvable-root rows of the four gates and stop-failure; AC-2.2
`test_mode_is_fleet_refuses_a_value_that_only_starts_with_single_issue`; AC-2.3 P-UB2 rows,
`test_without_the_fleet_arguments_the_supervisor_judges_as_before`; AC-3.1 to AC-3.5 the host-root, path, marker and
pin rows of `test_hook_state_lib.py`, `test_the_resume_request_directory_comes_from_hooklib`; AC-4.1 to AC-4.3
`test/test_run_identity_parked.py`; AC-5.1 to AC-5.6 `test_a_defect_of_the_fleet_arena_is_refused_through_the_dispatcher`
(record-*, heartbeat-*, beat-*, only-another-sessions-record, parked-on-*, bold-*, fenced-*). UB-1 V1; UB-2
`test_p_ub2_run_is_released_without_the_fleet_arguments_is_the_pre_change_formula`; UB-3 `release_kind` precedence rows;
UB-4 `test_loop_fleet_queued_with_valid_record_blocks`, `test_queued_stays_a_non_release_in_the_fleet_mode`; UB-5
`test_the_run_id_and_the_seeded_identity_are_today_s`; UB-6 `test_phase_is_parked_and_the_parked_test_of_live_unparked_runs_agree`;
UB-7 `test_the_fleet_mode_stays_a_single_issue_work_run_and_claiming_mode`; UB-8 the bold and fenced rows; UB-9
`test_the_fleet_arena_reaches_the_ownership_check_with_its_host_root`, `test_a_run_failing_one_field_test_never_reaches_the_ownership_check`;
UB-10 `test_the_sites_kept_out_still_slice_the_session_id`; UB-11 `test_the_supervisor_reads_requests_from_todays_directory`,
`test_the_stop_failure_gate_writes_requests_in_todays_directory`.

## Scope and tree

- CI run 52822722932 covers 50d4fcb only. The orchestrator's uncommitted hunk passed its paired file
  (`test_hook_state_lib.py`: 250 passed beside M2's 2 failures, mutant-wave-2.txt), and MH kills it. Its whole-suite
  verdict is the next push's CI run.
- Every mutant was reverted with an exact edit; no `git checkout` after the orchestrator's first edit. Restored:
  `git status --porcelain` lists `M src/hooks/hooklib.py` and `M src/hooks/tests/test_hook_state_lib.py` (the
  orchestrator's, and `git diff src/hooks/hooklib.py` holds only the `default_host_root` hunk), `?? evidence/verify/`
  (mine) and three other lanes' `review/*/verify-01.md` (not mine, untouched). Every other product file equals HEAD.

REFUTED F1 (AC-1.6)
