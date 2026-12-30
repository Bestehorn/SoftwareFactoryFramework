# Tasks — issue #104: release a parked fleet leg only while a live keeper owns it; define the fleet's host paths in hooklib

Tier: M. Inputs: `requirements.md`, `design.md` (approved at design iteration 03, `review/review-latest.md`). A TEST
task writes the rows design § Testing Strategy gives its file, with the oracles of § Correctness Properties; every
fleet test passes its own host root under `tmp_path`.

Every wave:

- **Product files only.** No task edits `.claude/` outside this spec directory, `scripts/`, `CLAUDE.md`, `.githooks/`
  or `.github/workflows/` (`project-specific.md`).
- **Red for the right reason** (test-architect iteration-01 C8). Every name the design adds exists from Wave 0 as a
  stub, so a red run fails on an assertion, never on an import, a missing attribute or an unknown keyword. The stubs
  are Wave 0, not part of a TEST task: `hooklib.py`, `hooks.py` and `supervisor.py` are written again by IMPL tasks
  of waves 1 to 3, and the files of one wave stay disjoint. Rows that pin today's behaviour or a constant Wave 0 sets
  pass in a valid red run.
- **Captures.** Red: `python scripts/run_tests.py <the wave's TEST files>`. Green: `python scripts/run_tests.py
  src/hooks/tests` and the wave's `test/` file, since every gate imports `hooklib`. Wave 0 has a green run only.
- `selftest` stays the last definition of `hooklib.py`; `mypy src` stays clean. One commit per wave.

## Wave 0 — stubs

- [ ] 0.1 STUB: every name the design adds, with a placeholder body; no existing body changes. In `hooklib.py`,
  before `selftest`: the constants of D1 to D4 and D7 with their design values (`FLEET_TICK_DEADLINE_SECONDS`: the
  Tick deadline of `docs/reports/fleet-keeper-design-2026-12-04.md` §2); `FleetError`,
  `HostRootUnavailableError`, `FleetSessionIdError` and `FleetOwnership`; `default_host_root`, `host_root_or_none`,
  `fleet_heartbeat_path`, `fleet_record_path`, `fleet_stop_path`, `fleet_ownership`, `mode_is_fleet`,
  `parked_on_is_valid`, `phase_is_parked`, `owned_parked_leg`, `release_kind`, `session_run_id`, `agent_state_dir`
  and `resume_requests_dir`, each returning a placeholder of its declared type (`None`, `False`, `""`, `Path()`,
  `FleetOwnership(owned=False, reason="")`); `Context.host_root` and `Context.release_of` returning `None`,
  `Context.owned_parked_leg` returning `False`. The new keyword parameters of `Context.__init__`, `run_is_released`,
  `hooks.dispatch` and `supervisor.judge`, accepted and unused. — Files: `src/hooks/hooklib.py`, `src/hooks/hooks.py`,
  `src/hooks/supervisor.py` — Validates: UB-1 (the existing hook suites stay green)

## Wave 1 — the host root, the fleet paths and the run-id function (D1, D7)

- [ ] 1.1 TEST: the hooklib-unit rows for `session_run_id`; for the three paths and `FleetSessionIdError`,
  `default_host_root` with `Path.home` raising `RuntimeError` and then `KeyError`, `host_root_or_none`,
  `Context.host_root` and `Context(host_root=X)`; with `Path.home` replaced by a function returning `tmp_path`,
  `host_root_or_none()` and the `host_root` of a `Context` given none both equal `tmp_path / ".sff"`; Routing, with
  the `session_run_id` marker and whole-value assertions (the seeded lines `RUN_ID: <marker>` and
  `STATE_DIR: runs/<marker>`; the registry's `run_id` `<marker>` and `state_dir` `runs/<marker>/`, the trailing slash
  `gate_session_register._upsert_registry` writes today kept; design § Testing Strategy's `state_dir` `runs/<marker>`
  is the seeded line); the source pin, a string constant matching only when
  its value equals `"agent-state"` or `".resume-requests"`, docstrings excluded as `test_framework_follow.py`
  `claude_literals` excludes them; the environment pin. — Files: `src/hooks/tests/test_hook_state_lib.py` —
  Validates: AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-3.5, UB-5, UB-10
- [ ] 1.2 TEST: `supervisor.requests_dir` equals today's literal path; with `hooklib.resume_requests_dir` replaced by
  a function returning a marker directory, `gate_stop_failure.run` on an unreleased claimed run writes its request
  under it and `supervisor.requests_dir(project)` returns it. — Files: `src/hooks/tests/test_delivery_gates.py` —
  Validates: AC-3.5, UB-11
- [ ] 1.3 IMPL: D1's functions and injection in hooklib (`Context(host_root=...)`, `Context.host_root` computed
  once); D7's `session_run_id`, `agent_state_dir` (`Context.state_base` built through it) and `resume_requests_dir`;
  D7's `resolve_run_dir`, `counter_path` and `_registered_runs_holding` rows; the `runs/<sid8>` docstrings name
  `session_run_id`. — Files: `src/hooks/hooklib.py` — Validates: AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-3.5, UB-5,
  UB-11
- [ ] 1.4 IMPL: D7's `gate_session_register.run` and `gate_issue_loop._broken_message` rows; the `run=` log details
  and the brake's and the cap's texts keep their own slices. — Files: `src/hooks/gate_session_register.py`,
  `src/hooks/gate_issue_loop.py` — Validates: AC-3.4, UB-5, UB-10
- [ ] 1.5 IMPL: D7's `hooks._selftest_checks` and `hooks._selftest_session_verdict` rows; `_degraded_stop` keeps its
  own slice. — Files: `src/hooks/hooks.py` — Validates: AC-3.4, AC-3.5, UB-10
- [ ] 1.6 IMPL: D6's `supervisor.requests_dir` bullet and D7's `gate_stop_failure.run` row. — Files:
  `src/hooks/gate_stop_failure.py`, `src/hooks/supervisor.py` — Validates: AC-3.5, UB-11

## Wave 2 — the ownership check, the PARKED rule and §5 (D2, D3, D4, D8)

- [ ] 2.1 TEST: the hooklib-unit rows for `mode_is_fleet` (the exhaustive product); the `parked_on_is_valid` table;
  `fleet_ownership`, one seeded host root per D2 row, with the newline id, the NUL `project`, `pathlib.Path.resolve`
  raising `ValueError`, `Path.is_file` raising `PermissionError` and check 9 at and past the bound either way;
  `FLEET_HEARTBEAT_STALE_SECONDS` equals `2 * FLEET_TICK_DEADLINE_SECONDS`; `release_kind` precedence; P-UB2 in
  both passes; UB-7's three predicates on `SINGLE_ISSUE_FLEET`. UB-6 is held by the unchanged PARKED cases of
  `test_framework_follow.py` and `test_framework_follow_e2e.py` in the green run. — Files:
  `src/hooks/tests/test_hook_state_lib.py` — Validates: AC-1.6, AC-2.2, AC-2.3, AC-5.1, AC-5.2, AC-5.3, AC-5.4, UB-2,
  UB-3, UB-6, UB-7
- [ ] 2.2 TEST: `test/test_run_identity_parked.py` (new), the Contract text rows, hooklib loaded by path as
  `test/test_framework_root_agreement.py` `load_hooklib` does. — Files: `test/test_run_identity_parked.py` —
  Validates: AC-4.1, AC-4.2, AC-4.3
- [ ] 2.3 IMPL: D2's `fleet_ownership`, its ten checks in order, never raising; D3's `mode_is_fleet`,
  `parked_on_is_valid`, `phase_is_parked` (`_phase_is_parked` delegating to it, the `PARKED_PHASES` comment
  restated) and `owned_parked_leg`, the ownership check only after the three field tests; D4's `release_kind` and
  `run_is_released` as its boolean; `_fields_released` unchanged. — Files: `src/hooks/hooklib.py` — Validates:
  AC-1.6, AC-2.2, AC-2.3, AC-5.1, AC-5.2, AC-5.3, AC-5.4, UB-2, UB-3, UB-6, UB-7
- [ ] 2.4 IMPL: D8 in §5: the `Phase` PARKED row and the `PARKED_ON` row after the HANDED_OFF row, "Six
  consequences" made "Seven" with the new consequence, the HANDED_OFF row's `QUEUED` clause kept. — Files:
  `clients/claude/docs/run-identity.md` — Validates: AC-4.1, AC-4.2, AC-4.3

## Wave 3 — the Stop gates, stop failure and the supervisor (D4's `Context` methods, D1's injection, D5, D6)

- [ ] 3.1 TEST: `Arena.ctx` passes `host_root`. Issue loop: the owned parked leg exits 0 with empty stderr and no
  `NO_VERDICT` line, its record-less twin exits 2; each not-owned cause exits 2 with the brake's `UNFINISHED`
  refusal; `Phase: QUEUED` in the fleet mode with a valid record exits 2. Spec stop: the owned parked leg at
  `Phase: IMPLEMENT` without `tasks.md`, and one without `workflow_state.md`, exit 0 and their record-less twins
  exit 2; each not-owned cause exits 2. The unresolvable-root cause. Every existing row, with
  `test_fail_closed_missing_library_blocks`, unchanged. — Files: `src/hooks/tests/test_stop_gates.py` — Validates:
  AC-1.1, AC-1.3, AC-2.1, UB-1, UB-3, UB-4, UB-10
- [ ] 3.2 TEST: `context` passes `host_root`. Direct: the owned parked leg ending in prose exits 2 and with
  `SESSION_TEMPLATE` exits 0; each not-owned cause exits 0 with `not released` logged; the unresolvable-root cause.
  Dispatcher level, `hooks.dispatch(..., host_root=host)`: AC-1.5 with and without a preceding waiting sentence; one
  case per AC-5.1 to AC-5.6 defect, the NUL `project` included, each with its exit-0 control; the `PermissionError`
  arena exiting 2, it and the NUL case with no `ABORTED` line; the UB-9 recorder; the host root holding only the
  seeded files after every case. Existing rows unchanged. — Files: `src/hooks/tests/test_session_verdict.py` —
  Validates: AC-1.2, AC-1.5, AC-2.1, AC-3.1, AC-5.1, AC-5.2, AC-5.3, AC-5.4, AC-5.5, AC-5.6, UB-1, UB-8, UB-9
- [ ] 3.3 TEST: `decide` passes `host_root`. The owned parked leg's waiting text exits 0; each not-owned cause exits
  2; the unresolvable-root cause. Existing rows unchanged. — Files: `src/hooks/tests/test_no_idle_wait.py` —
  Validates: AC-1.4, AC-2.1, UB-1
- [ ] 3.4 TEST: `fail` and `stop` pass `host_root`. No resume request for the owned parked leg, one for a not-owned
  one; `judge` answers `finished` with the new arguments and its pre-change verdict without them; the
  unresolvable-root cause. Existing rows unchanged. — Files: `src/hooks/tests/test_delivery_gates.py` — Validates:
  AC-1.6, AC-2.1, AC-2.3, UB-1
- [ ] 3.5 IMPL: D4's `Context.release_of` and `Context.owned_parked_leg`. — Files: `src/hooks/hooklib.py` —
  Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.6
- [ ] 3.6 IMPL: D5's `gate_issue_loop.run`: one `ctx.release_of` call and the dispatch on its kind, the four
  branches moved unchanged, the PARKED branch calling no wrapper verb. — Files: `src/hooks/gate_issue_loop.py` —
  Validates: AC-1.1, AC-2.1, UB-3, UB-4
- [ ] 3.7 IMPL: D5's `gate_session_verdict.run` release test through `ctx.release_of`. — Files:
  `src/hooks/gate_session_verdict.py` — Validates: AC-1.2, AC-2.1
- [ ] 3.8 IMPL: D5's `gate_spec_stop.run` PARKED release, right after the BROKEN check, on the run's own
  `resume_state.md`. — Files: `src/hooks/gate_spec_stop.py` — Validates: AC-1.3, AC-2.1
- [ ] 3.9 IMPL: D5's `gate_no_idle_wait.run` PARKED release, on its blocking path only. — Files:
  `src/hooks/gate_no_idle_wait.py` — Validates: AC-1.4, AC-2.1
- [ ] 3.10 IMPL: D6: `gate_stop_failure.run` released through `ctx.release_of`, its session key written as
  `lib.RESUME_REQUEST_SESSION_ID`; `supervisor.judge` passing the fleet arguments by name, its row read through
  `lib.RESUME_REQUEST_SESSION_ID`; `scan` passing `project` and `lib.host_root_or_none()`. — Files:
  `src/hooks/gate_stop_failure.py`, `src/hooks/supervisor.py` — Validates: AC-1.6, AC-2.3
- [ ] 3.11 IMPL: D1's injection in `hooks.dispatch`: its `host_root` passed to `Context`. — Files:
  `src/hooks/hooks.py` — Validates: AC-1.5, AC-3.1

## Final

- [ ] F.1 E2E: the dispatcher-level rows of 3.2, run by CI's `verify (tests)` job (`.github/workflows/ci.yml` job
  `verify`, `python scripts/run_checks.py --group tests`) on the pushed SHA; that run's verdict, read through
  `scripts/github_wrapper.py`, is the end-to-end evidence, and no step is a person's. K4 #113's harness scenario is a
  residual. — Files: `src/hooks/tests/test_session_verdict.py` (written in 3.2) — Validates: AC-1.5, AC-5.1, AC-5.2,
  AC-5.3, AC-5.4, AC-5.5, AC-5.6, UB-8, UB-9

## Coverage

| Id | TEST tasks | IMPL tasks |
|---|---|---|
| AC-1.1, AC-1.3 | 3.1 | 3.5, 3.6, 3.8 |
| AC-1.2 | 3.2 | 3.5, 3.7 |
| AC-1.5 | 3.2 | 3.5 to 3.9, 3.11 |
| AC-1.4 | 3.3 | 3.5, 3.9 |
| AC-1.6 | 2.1, 3.4 | 2.3, 3.5, 3.10 |
| AC-2.1 | 3.1, 3.2, 3.3, 3.4 | 3.6 to 3.9 |
| AC-2.2, UB-2, UB-6, UB-7 | 2.1 | 2.3 |
| AC-2.3 | 2.1, 3.4 | 2.3, 3.10 |
| AC-3.1 | 1.1, 3.2 | 1.3, 3.11 |
| AC-3.2, AC-3.3 | 1.1 | 1.3 |
| AC-3.4, UB-5 | 1.1 | 1.3, 1.4, 1.5 |
| AC-3.5 | 1.1, 1.2 | 1.3, 1.5, 1.6 |
| AC-4.1, AC-4.2, AC-4.3 | 2.2 | 2.4 |
| AC-5.1 to AC-5.4 | 2.1, 3.2 | 2.3, 3.5 to 3.9, 3.11 |
| AC-5.5, AC-5.6, UB-8, UB-9 | 3.2 | 2.3, 3.5 to 3.9, 3.11 |
| UB-1 | 3.1 to 3.4 | 0.1 |
| UB-3 | 2.1, 3.1 | 2.3, 3.6 |
| UB-4 | 3.1 | 3.6 |
| UB-10 | 1.1, 3.1 | 1.4, 1.5 |
| UB-11 | 1.2 | 1.3, 1.6 |
