# Tasks — issue #106: the gates' fleet branches and the cooperative fleet stop gate

Tier M. The inputs are `requirements.md` and `design.md`, approved at design iteration 03 (`review/review-latest.md`).
A TEST task writes the tests design § Testing Strategy names, in the file it names, with the oracles of § Correctness
Properties; an IMPL task builds the design sections it names, with their symbols.

Every wave:

- **Product files only.** No task edits `CLAUDE.md`, `.claude/` outside this spec directory, `.githooks/`, the
  installed `scripts/`, `.github/workflows/` or a file `config/toolchain.json` lists. `docs/findings-ledger.md` is
  written only by `python scripts/memory_compile.py ledger add`.
- **Red for the right reason.** Every name a test calls or reads exists from Wave 0, so a red run never fails on an
  import, a missing attribute or an unknown keyword. A Wave 0 function that raises `NotImplementedError` fails its
  caller on that error. Rows that pin today's behaviour, or read a constant Wave 0 gives its design value, pass in a
  valid red run.
- **Test rules.** Every new test in `src/hooks/tests/` follows § Testing Strategy's opening paragraph: an injected
  host root under `tmp_path` seeded as `test_stop_gates.FleetArena` does, `environ={}`, its eight not-owned causes,
  `DESKTOP_INSTRUCTIONS`, and the check that the host root holds only the seeded files (UB-5).
- **Captures.** Red: `python scripts/run_tests.py <the wave's TEST files>`. Green: the same files and 0.6's guard
  files; Waves 0 and 1 also every `test/` module that loads `src/hooks/hooklib.py` or scans `src/hooks/*.py`;
  Wave 2's also every `test/` module that names a file 2.4 edits. Wave 0 has a green run only, of those files.
- One commit per wave.

## Wave 0 — stubs

- [x] 0.1 STUB: in `src/hooks/hooklib.py`, `FLEET_FOLLOW_LINES` beside `FOLLOW_MOVE` with its D6 value;
  `self._live_fleet_leg: Optional[bool] = None` in `Context.__init__`; `Context.live_fleet_leg(self) -> bool` after
  `Context.owned_parked_leg`, raising `NotImplementedError`. — Files: `src/hooks/hooklib.py` — Validates: UB-2, UB-4
  (0.6 stays green)
- [x] 0.2 STUB: `src/hooks/gate_fleet_stop.py` (new), in the form of `gate_no_sleep.py`: its docstring,
  `import hooklib as lib`, every D5 constant (`HOOK`, `EVENT`, `ORDER`, the tool sets, the payload, grammar and
  decision-log names) and D6's `PARK_NOW` and `STOP_*` texts with their design values; `FleetStopError(lib.FleetError)`
  and `NotDrainCommandError(FleetStopError)`; `stop_requested`, `is_state_write`, `simple_commands`,
  `is_drain_invocation` and `stop_message`, keyword-only with D5's signatures, raising `NotImplementedError`;
  `is_drain_command` returning `False` (2.2 fails on its assertion); `run(ctx)` returning `lib.allow()`, since a
  raising gate puts a skip note on every shell and write call (UB-7). — Files: `src/hooks/gate_fleet_stop.py`
  — Validates: UB-6, UB-7
- [x] 0.3 STUB: in `src/hooks/gate_reinject.py`, `CONTRACT_WAITS_START`, `FLEET_CONTRACT_WAITS`, `FLEET_CONTRACT` and
  `LOG_FLEET` with their D2 and D6 values; `CONTRACT` untouched. — Files: `src/hooks/gate_reinject.py` — Validates:
  UB-1
- [x] 0.4 STUB: in `src/hooks/gate_issue_loop.py`, `CONTRACT_WAITS_START`, `CONTRACT_END_START`,
  `FLEET_CONTRACT_WAITS_TEXT`, `FLEET_CONTRACT_TEXT`, `FLEET_QUEUED_LINES`, `FLEET_FINISH_LINES`,
  `FLEET_PARKED_WAY_OUT`, `FLEET_HANDOFF_LANDING` and `FLEET_FRAMEWORK_VERDICT` with their D3 and D6 values; the
  keyword `fleet: bool = False` on `_contract_message`, `_handoff_message` and `_brake_message`, ignored, so each
  returns today's text; `_fleet_freshness_message(run_dir, stale)` raising `NotImplementedError`. — Files:
  `src/hooks/gate_issue_loop.py` — Validates: UB-1
- [x] 0.5 STUB: in `src/hooks/gate_stop_failure.py`, `KEEPER_OWNS` with its D4 value. — Files:
  `src/hooks/gate_stop_failure.py` — Validates: UB-8
- [ ] 0.6 TEST (guard, no red run, no file written): the existing suites § Testing Strategy lists as unchanged
  (`src/hooks/tests/` and `test/test_framework_entries.py`), green with their existing tests untouched in every run
  from this wave on. Before the push, `git diff --name-only origin/main` lists no key (installed path) of
  `config/toolchain.json` `files` and none of `src/hooks/gate_claim.py`, `src/hooks/supervisor.py`,
  `clients/claude/commands/supervise.md` and `templates/framework-entries/settings.json.template`;
  `git diff origin/main -- src/hooks/hooks.py` touches only its module docstring. — Files: none — Validates: AC-5.1,
  UB-1, UB-2, UB-3, UB-6, UB-7, UB-8

## Wave 1 — the predicate and the existing gates' fleet branches (D1 to D4, their D6 texts)

- [x] 1.1 TEST: `src/hooks/tests/test_reinject.py`, with `pinned_clock` and its `dispatch` helper gaining `host_root`:
  `test_a_live_leg_is_given_no_desktop_instruction` (with its record-less control), `test_a_live_leg_is_told_to_park`,
  `test_a_live_leg_with_a_stale_framework_is_told_the_keeper_moves_it` and
  `test_session_start_without_a_live_leg_is_today_s`, each as § Testing Strategy writes it. — Files:
  `src/hooks/tests/test_reinject.py` — Validates: AC-1.1, AC-1.3, AC-4.1, AC-5.1, UB-1, UB-2, UB-5
- [x] 1.2 TEST: `src/hooks/tests/test_stop_gates.py`, `FleetArena`'s state gaining `BRANCH` and `PR: 1540` and
  `Freshness.run` an optional `host_root`: `test_loop_live_leg_texts_name_no_desktop_instruction`,
  `test_loop_live_leg_message_functions_name_no_desktop_instruction`, `test_loop_live_leg_is_told_to_park`,
  `test_loop_live_leg_stale_framework_names_the_keeper` (real git), `test_loop_without_a_live_leg_is_today_s`,
  `test_loop_outside_the_fleet_mode_reads_no_host_root` and `test_desktop_texts_are_today_s`, each as § Testing
  Strategy writes it; the stale-framework test asserts its other texts before reaching `_fleet_freshness_message`.
  — Files: `src/hooks/tests/test_stop_gates.py` — Validates: AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-4.2, AC-5.1, AC-5.2,
  UB-1, UB-4, UB-5
- [x] 1.3 TEST: `src/hooks/tests/test_session_verdict.py`:
  `test_a_run_failing_one_field_test_never_reaches_the_ownership_check` restated as § Testing Strategy writes it (the
  recorder keeps each call's caller in its own list, not in `OwnershipCall`; no call from `owned_parked_leg`; none
  at all in the `not-the-fleet-mode` row).
  It passes in the red run and keeps passing once 1.7 lets the fleet-mode rows reach `live_fleet_leg`. — Files:
  `src/hooks/tests/test_session_verdict.py` — Validates: UB-4
- [x] 1.4 TEST: `src/hooks/tests/test_fleet_gates.py` (new), importing pytest, the standard library and `src/hooks/`
  modules only, with its own not-owned causes, decision-log reader and `StoppedLeg` arena (§ Testing Strategy):
  `test_an_api_error_of_a_live_leg_queues_no_resume` (MODE `SINGLE_ISSUE_FLEET` and `SINGLE_ISSUE`),
  `test_an_api_error_without_a_live_leg_queues_today_s_request` (`lib.utc_stamp` pinned) and
  `test_stop_failure_through_the_dispatcher`. — Files: `src/hooks/tests/test_fleet_gates.py` — Validates: AC-2.1,
  AC-5.1, UB-5, UB-8
- [x] 1.5 IMPL: D1: `Context.live_fleet_leg`, `fleet_ownership(...).owned` for the context's host root, session and
  project directory, computed on the first call and kept in `_live_fleet_leg`; nothing else in hooklib changes.
  — Files: `src/hooks/hooklib.py` — Validates: AC-5.1, UB-2, UB-4
- [x] 1.6 IMPL: D2: `run` with `sid` first and `fleet = bool(sid) and ctx.live_fleet_leg()`, and the table's fleet
  column (`FLEET_CONTRACT`, no `revision_notice` call, no watchdog request, `LOG_FLEET` before `framework.log`);
  `framework_report(ctx, fleet: bool = False)`, whose fleet path gives `STALE_HEAD` (with `CONTRACT_LAG` on a contract
  change) and `lib.FLEET_FOLLOW_LINES`, logs `LOG_TRUNK` only and calls neither `is_main_checkout` nor
  `framework_follow_verdict`. — Files: `src/hooks/gate_reinject.py` — Validates: AC-1.1, AC-1.3, AC-4.1, AC-5.1,
  UB-1, UB-2
- [x] 1.7 IMPL: D3: the local `fleet_leg()` in `run`, called only by `checked_release`'s hand-off refusal, the
  contract handshake, the freshness block and the brake; the `fleet` bodies of `_contract_message`,
  `_handoff_message` and `_brake_message`; `_fleet_freshness_message` (D6); the freshness block's fleet path (no
  `framework_follow_verdict` call, the auto-acknowledgement at the cap, else `block_or_stand_down` with the
  `framework=FLEET…` detail and `FRAMEWORK_BLOCK_REASON`). `_landed_message`, `_broken_message` and the other texts
  are not edited. — Files: `src/hooks/gate_issue_loop.py` — Validates: AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-4.2, AC-5.1,
  AC-5.2, UB-1, UB-4
- [x] 1.8 IMPL: D4: after today's `NOT_RESUMABLE`, claimed and released test, a `ctx.live_fleet_leg()` that holds logs
  `RECORDED` with `run=<run> error=<error> (KEEPER_OWNS)` and returns `lib.allow()`, writing no request;
  `stop_failure.json` is written before both tests, as today. — Files: `src/hooks/gate_stop_failure.py` — Validates:
  AC-2.1, AC-5.1, UB-8

## Wave 2 — the cooperative fleet stop gate (D5, its D6 texts), the texts that name it, the ledger rows

- [x] 2.1 TEST: `src/hooks/tests/test_fleet_gates.py`, on 1.4's arena, causes and reader, each body loading
  `gate_fleet_stop` by path as `test_gate_framework_paths.load_gate` does: `test_a_stopped_leg_is_refused_with_park_now`
  (with and without a registry entry), `test_a_stopped_leg_may_write_its_state_file`,
  `test_a_stopped_leg_may_commit_and_push_its_branch`, `test_a_command_that_is_not_a_drain_command_is_refused` (every
  shape § Testing Strategy lists), `test_the_stop_gate_allows_without_a_stopped_live_leg`,
  `test_the_stop_gate_judges_only_tools_the_matcher_routes_today` and `test_the_stop_gate_through_the_dispatcher`.
  In the red run `may_write…`, `may_commit…`, `allows_without…` and `judges_only…` pass (stub allow, Wave 0
  constants); the other three fail on exit 0 against 2.
  — Files: `src/hooks/tests/test_fleet_gates.py` — Validates: AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-5.1, UB-5, UB-6,
  UB-7
- [x] 2.2 TEST: `test/test_gate_fleet_stop_properties.py` (new, unshipped), loading `src/hooks/gate_fleet_stop.py` by
  path as `test/test_gate_framework_paths_contract.py` loads its gate: P-AC3's `test_drain_commands_are_allowed` and
  `test_one_poison_refuses_a_drain_command`, with the `WORD`, `MESSAGE`, `INVOCATION`, `DRAIN` and `POISON`
  strategies of § Correctness Properties and the module's own `BRANCH` and `OTHER_BRANCH`. — Files:
  `test/test_gate_fleet_stop_properties.py` — Validates: AC-3.2, AC-3.3 (P-AC3)
- [x] 2.3 IMPL: D5: `run`'s steps 1 to 8 in order, `ctx.resolve()` before step 6 for `state` and `branch`, the
  `<who>` detail with no command text, no log line in steps 1 to 5; `stop_requested`, `is_state_write`,
  `simple_commands` (the three-state scanner), `is_drain_invocation`, `is_drain_command`, and `stop_message` with D6's
  text and its no-state and no-branch variants. — Files: `src/hooks/gate_fleet_stop.py` — Validates: AC-3.1, AC-3.2,
  AC-3.3, AC-3.4, AC-5.1, UB-5, UB-6, UB-7
- [x] 2.4 IMPL: design § Files' texts: the PreToolUse list of `src/hooks/hooks.py`'s module docstring names the fleet
  stop gate; `clients/claude/docs/run-identity.md`'s stop-failure paragraph says no resume request is written while
  the fleet keeper owns the session; `prompts/setup-claude.txt` gains a hook-inventory entry for `gate_fleet_stop.py`,
  that clause in the `gate_stop_failure.py` entry and in Part 6's StopFailure paragraph, and the gate in the
  PreToolUse gate list; `prompts/setup-kiro.txt`'s `preToolUse` bullet names the fleet stop gate. — Files:
  `src/hooks/hooks.py`, `clients/claude/docs/run-identity.md`, `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`
  — Validates: AC-2.1, AC-3.1
- [x] 2.5 IMPL (ledger): one `python scripts/memory_compile.py ledger add --subject … --finding … --evidence … --why …`
  per row, each a pointer the tool accepts: `gate_tdd.classify` misses brace expansion (security iteration-01 C5,
  owed by `review/review-latest.md`); a stopped leg may write the `BRANCH` its push is bound to; the push's `<remote>`
  word is unconstrained; tools outside today's PreToolUse matcher are not refused under a stop. `--evidence` names
  `design.md` § Residuals, the last `requirements.md` § Residuals. — Files: `docs/findings-ledger.md` (the tool
  writes it) — Validates: design § Residuals (no criterion)

## Final

The push comes after `python scripts/run_checks.py --group lint --group types --group security`, every failure it
lists fixed in one pass, and after 0.6's diff checks.

- [ ] F.1 E2E: § Testing Strategy's four dispatcher tests, one per event — `test_a_live_leg_is_told_to_park`
  (SessionStart), `test_loop_live_leg_is_told_to_park` (Stop), `test_the_stop_gate_through_the_dispatcher`
  (PreToolUse), `test_stop_failure_through_the_dispatcher` (StopFailure) — run by the `tests` leg of the `verify` job
  in `.github/workflows/ci.yml` (`python scripts/run_checks.py --group tests`) and judged by `report`. After one push
  and the pull request (`ci.yml` runs a branch only on `pull_request`), its `ci` run (`list-runs`) is awaited with
  the wrapper's bounded `wait-run` in the foreground and read with `python scripts/github_wrapper.py get-run`
  (conclusion, head SHA) and `get-jobs` (each job's conclusion); `success` of that leg and of `report` on the head
  SHA is the end-to-end evidence. A red run is read whole, its failures grouped by cause and all fixed before one
  more push. No step is a person's. — Files: those of 1.1, 1.2, 1.4 and 2.1 — Validates: AC-1.3, AC-2.1, AC-3.1,
  AC-3.2, UB-7, UB-8
- [ ] F.2 ROUTE: the two comments the Residuals route — on K2 #110 (tools outside today's PreToolUse matcher are not
  refused; #110 writes the fleet settings template) and on KR3 #133 (the drain scanner reads bash quoting) — each
  with `python scripts/github_wrapper.py comment-issue <n> --body-file <a file under tmp/>`, removed after.
  — Files: none — Validates: `requirements.md` and `design.md` § Residuals (no criterion)

## Coverage

| Id | TEST tasks | IMPL tasks |
|---|---|---|
| AC-1.1, AC-4.1 | 1.1 | 1.5, 1.6 |
| AC-1.2, AC-1.4, AC-1.5, AC-4.2 | 1.2 | 1.5, 1.7 |
| AC-1.3 | 1.1, 1.2; F.1 | 1.5, 1.6, 1.7 |
| AC-2.1 | 1.4; F.1 | 1.5, 1.8; 2.4 (texts) |
| AC-3.1 | 2.1; F.1 | 2.3; 2.4 (texts) |
| AC-3.2, AC-3.3, P-AC3 | 2.1, 2.2; AC-3.2 also F.1 | 2.3 |
| AC-3.4 | 2.1 | 2.3 |
| AC-5.1 | 0.6, 1.1, 1.2, 1.4, 2.1 | 1.5 to 1.8, 2.3 |
| AC-5.2 | 1.2 | 1.7 |
| UB-1 | 0.6, 1.1, 1.2 | 0.3, 0.4 (today's constants kept), 1.6, 1.7 |
| UB-2 | 0.6, 1.1 | 0.1, 1.6 |
| UB-3 | 0.6 | none: no task edits `gate_claim.py` |
| UB-4 | 1.2, 1.3 | 1.5, 1.7 |
| UB-5 | 1.1, 1.2, 1.4, 2.1 | none: no task writes under the host root |
| UB-6 | 0.6, 2.1 | 0.2 (`TOOLS`) |
| UB-7 | 0.6, 2.1; F.1 | 0.2, 2.3 |
| UB-8 | 0.6, 1.4; F.1 | 1.8 |
| E2E | F.1 | 1.6, 1.7, 1.8, 2.3 |
