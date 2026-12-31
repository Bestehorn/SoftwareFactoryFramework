# Test-architect lane — design iteration 01 — issue #106

### A1 — P-AC3's drain generator emits `$(`
Severity: A
Location: design.md § Correctness Properties, P-AC3 `MESSAGE`
Defect: `MESSAGE`'s alphabet holds `$` and `(`, so `DRAIN` yields `git commit -m "…$(…"`, which the Glossary and D5 `FORBIDDEN_ANYWHERE` refuse inside quotes too; `test_drain_commands_are_allowed` fails on a correct gate.
Material-because: AC-3.2 — its property cannot pass as written.
Proposed-edit: `MESSAGE = st.text(alphabet=string.ascii_letters + " ;&|<>()#'", min_size=1, max_size=20)  # quoted: inert; no $`

### A2 — the session-start control cannot print `merge --ff-only`
Severity: A
Location: design.md § Testing Strategy, `test_a_live_leg_is_given_no_desktop_instruction`, `test_session_start_without_a_live_leg_is_today_s`
Defect: the record-less control runs the real `hooklib.framework_follow_verdict`; its `git merge-base` in a `tmp_path` arena that is no repository exits 128 (UNCHECKED) or reads an enclosing one (`test_reinject.py` docstring), and `framework_follow_lines` prints `FOLLOW_MOVE` for FOLLOW only — the control's `merge --ff-only`/FOLLOW assertions fail on a correct gate and the leg rows' absence cannot fail.
Material-because: AC-1.1, AC-5.1.
Proposed-edit: after "`lib.is_main_checkout` to answer true" read "and `lib.framework_follow_verdict` to answer `lib.FollowVerdict(verdict=lib.FOLLOW, paths=(), more=0, runs=())`" in both tests.

### B1 — the Hypothesis property sits in a suite shipped to every project
Severity: B
Location: design.md § Testing Strategy (P-AC3 in `src/hooks/tests/test_fleet_gates.py`), § Files
Defect: `src/hooks/tests/*.py` is installed and run by `python -m pytest .claude/hooks/tests` at setup ("must report zero failures", `prompts/setup-claude.txt`) and update (`prompts/update.txt` step 8) with only pytest promised (`tech-stack.md`); no `src/hooks/tests/` module imports Hypothesis, and `test_gate_framework_paths.py`'s docstring keeps its property in unshipped `test/` for this reason.
Material-because: regression — a project without Hypothesis gets a collection error in its hook suite.
Proposed-edit: "P-AC3's two tests live in the unshipped `test/test_gate_fleet_stop_properties.py`, loading the gate as `test_gate_framework_paths_contract._loaded_gate` does; `test_fleet_gates.py` imports pytest and the standard library only." Add it to § Files, New.

### B2 — AC-5.2 and UB-4 are tested at the brake only
Severity: B
Location: design.md § Testing Strategy, `test_loop_outside_the_fleet_mode_reads_no_host_root`
Defect: D3 calls `fleet_leg()` at four sites (contract, freshness, `checked_release`, brake); the test drives QUEUED, the brake, so a site asking `ctx.live_fleet_leg()` without `mode_is_fleet` gives a SINGLE_ISSUE run with a valid record fleet texts and a host-root read, and no listed test fails.
Material-because: AC-5.2, UB-4.
Proposed-edit: "MODE `SINGLE_ISSUE`, valid record, live keeper, `lib.fleet_ownership` a recorder, at each refusal of `test_loop_live_leg_texts_name_no_desktop_instruction` and at the `Freshness` stale framework: each equals (exit, stderr) the record-less arena's, QUEUED holds `wait-landed`, the recorder holds no call."

### B3 — fleet-text clauses asserted through their own constants
Severity: B
Location: design.md § Testing Strategy — `test_a_live_leg_is_told_to_park`, `…_stale_framework_is_told_the_keeper_moves_it`, `test_loop_live_leg_is_told_to_park`, `test_loop_live_leg_stale_framework_names_the_keeper`
Defect: "holds `FLEET_CONTRACT_WAITS(_TEXT)` / `FLEET_FOLLOW_LINES` / `FLEET_PARKED_WAY_OUT`" passes whatever they say: AC-1.3's "arm no watchdog" (and the loop contract's park), AC-1.5's way out and AC-4.x's keeper sentences cannot fail on wrong text; AC-4.2's lag is not asserted.
Material-because: AC-1.3, AC-1.5, AC-4.1, AC-4.2.
Proposed-edit: the module's own literals (as `test_gate_framework_paths.py`): AC-1.3 both gates `Phase: PARKED`, `PARKED_ON:`, `no run watchdog` (any case); AC-1.5 `'Phase: PARKED'`, `'PARKED_ON:'` after `THE WAYS OUT`; AC-4.x `the fleet keeper, not this leg, fast-forwards the checkout`, `park`; AC-4.2 `FRAMEWORK REVISION {NEW_FRAMEWORK}`.

### B4 — AC-5.1 oracles omit the decision log and files written
Severity: B
Location: design.md § Testing Strategy — `test_loop_without_a_live_leg_is_today_s`, `test_the_stop_gate_allows_without_a_stopped_live_leg`, `test_an_api_error_without_a_live_leg_queues_today_s_request`
Defect: AC-5.1 names exit, stdout, stderr, files written and decision-log decisions; these compare (exit, stderr), the `Decision` or the request file, so a stop gate logging `ALLOW` on every desktop tool call (a file under `state_base`) passes.
Material-because: AC-5.1.
Proposed-edit: each also asserts the gate's decision-log decisions equal the empty-root run's (`FleetArena.loop_decisions`; the same reader on `gate_fleet_stop.HOOK`, `gate_stop_failure.HOOK`), no `fleet-stop` line at all, and for stop failure `stop_failure.json` equal and the request present.

### C (same pass, no scope)
- C1 Load `gate_fleet_stop` by path in each test body (as `test_gate_framework_paths.py`): a collection error is a red `red_for_right_reason` refuses.
- C2 No `src/hooks/tests/` module imports a sibling (`conftest.py` adds only `src/hooks` to `sys.path`): reuse `FleetArena`, `NOT_OWNED_CAUSES`, `_seed_not_owned`, `loop_decisions`, `fw` in place; copy `install_wrapper`, `is_file_refusing_under`, `host_files`, `log_entries`, or share them as `conftest.py` fixtures.
- C3 UB-5's host-root check also in the AC-1.1, AC-1.2, AC-2.1 tests.
- C4 Rows: `git push origin <B>:main`, `… <B> main`, `… HEAD:main` (Security §); a write of another run's state; `file_path` `src/x.py` with `path` the state.
- C5 D6's no-state variant (unregistered leg) gets one `park now` row.
- C6 D3 says AC-1.2 tests cover `_broken_message` and counter-unwritable; none does — name cap and NO_VERDICT only.
- C7 E2E names SessionStart and Stop dispatch, but those #106 tests are gate-direct: restate to PreToolUse and StopFailure, or make one AC-1.1 and one AC-1.2 row a `hooks.dispatch` call. Runner confirmed (`ci.yml` `verify` `tests`).

## Coverage

| Criterion | Test(s) | Oracle | Status |
|---|---|---|---|
| AC-1.1 | live_leg_is_given_no_desktop_instruction | absent; control present | GAP A2 |
| AC-1.2 | loop_live_leg_texts…, …message_functions… | absent in every stderr | COVERED |
| AC-1.3 | (loop_)live_leg_is_told_to_park | constant | GAP B3 |
| AC-1.4 | loop_live_leg_is_told_to_park | `landing #1540`, `#<PR>` | COVERED |
| AC-1.5 | loop_live_leg_is_told_to_park | constant | GAP B3 |
| AC-2.1 | api_error_of_a_live_leg…, dispatcher | no request, silent 0 | COVERED |
| AC-3.1 | stopped_leg_is_refused…, dispatcher | exit 2 + literals | COVERED |
| AC-3.2 | may_write…, may_commit_and_push…, P-AC3 | exit 0 | GAP A1 |
| AC-3.3 | not_a_drain_command…, P-AC3 poison | exit 2 per clause | COVERED |
| AC-3.4 | stop_gate_allows_without… | silent 0 = empty root | COVERED |
| AC-4.1 | …told_the_keeper_moves_it | constant; verdict fails | GAP B3 |
| AC-4.2 | loop_live_leg_stale_framework… | constant, ack | GAP B3 |
| AC-5.1 | three *_today_s; existing suites | partial | GAP A2 B4 |
| AC-5.2 | loop_outside_the_fleet_mode… | brake only | GAP B2 |
| UB-1 | desktop_texts_are_today_s | desktop strings | COVERED |
| UB-2 | test_framework_follow*.py | FOLLOW lines | COVERED |
| UB-3 | test_delivery_gates.py | unchanged | COVERED |
| UB-4 | restated #104 test; AC-5.2 test | caller-named recorder | GAP B2 |
| UB-5 | stop-gate tests | host root = seeded | COVERED |
| UB-6 | judges_only_tools…; test_framework_entries.py | TOOLS ⊆ union | COVERED |
| UB-7 | stop_gate_through_the_dispatcher | `--no-verify` refused | COVERED |
| UB-8 | stop_failure dispatcher; supervisor suites | silent 0 | COVERED |

COVERED 13, GAP 9.

Verdict: NOT-READY — NOT-CLEAN (2 A, 4 B), A+B = 6
