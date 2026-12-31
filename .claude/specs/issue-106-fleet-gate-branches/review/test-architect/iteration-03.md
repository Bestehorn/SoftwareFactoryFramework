# Test-architect lane — design iteration 03 (delta) — issue #106

## Iteration-02 findings

- B5 RESOLVED. requirements.md § AC-3.1 now says: the reason holds `park now` and names the stop file; only "when the gates name a state file" does it name that file and tell the leg to append `Phase: PARKED` and `PARKED_ON: drain` to it; and every reason tells the leg to end the turn with the SESSION verdict. D6 § Variants matches this. In the no-state variant the head line (`fleet-stop: park now — … its stop file <stop> exists.`) still names the stop file, and `STOP_NO_STATE_TAIL` (`End the turn with the SESSION verdict. …`) holds the verdict. The no-state row in design.md § Testing Strategy (`test_a_stopped_leg_is_refused_with_park_now`) now asserts `park now`, the stop path, the no-state bullet and `SESSION verdict`. That row fails for a no-state refusal that leaves out the head's stop path or drops the tail. The § Correctness Properties AC-3.1 row (`park now`, stop path, `SESSION verdict`; with a state file, its path, `PARKED_ON: drain`) covers the same oracles.
- C1 APPLIED. The AC-4.1 and AC-4.2 rows now assert `next wait and park`. That literal sits on one line of the `hooklib.FLEET_FOLLOW_LINES` fence (D6), and no file under `src/hooks/` holds `next wait` or `the fleet keeper, not this leg` today (grep). So both literals fail on today's text and on a keeper text that drops the park clause.
- C2 APPLIED. `test_fleet_gates.py` "imports pytest, the standard library and the `src/hooks/` modules it tests only — no Hypothesis and no sibling test module". This matches the `hooks`, `hooklib` and `gate_*` calls its rows make, and the `conftest.py` path (`src/hooks` only).
- C3 APPLIED. `test_the_stop_gate_allows_without_a_stopped_live_leg` compares "the files under the project tree (the host root outside it)". This is well defined because `FleetArena.root` and `host_root` are sibling directories.

## New refused row

- `git add x }` (`test_a_stopped_leg_is_not_a_drain_command…` row, AC-3.3 "an unquoted … `}`") can fail. The first three words are `git`, `add` and `x`. The unquoted `}` reaches `simple_commands`' Plain state and raises `NotDrainCommandError`, because `}` is in `FORBIDDEN_UNQUOTED` (design.md § D5 constants). If an implementation left `}` out of that set, `}` would be a plain word, and `is_drain_invocation` is true for `add` "whatever follows". The call would then exit 0 and the row would fail. No other clause refuses this command, so the row isolates the `}` check. Before this row, `}` was reached only after a `{` had already raised (`git push {--delete,origin} <B>`, `git -C {.,-c,…}`).

## Other delta text (checked, no test defect)

- Rollback paragraph in § Operability: "while the file names `fleet-stop`, the `hook-suite` check … fails `test_the_stop_gate_through_the_dispatcher`". The code confirms this. That row calls `hooks.dispatch(..., hooks_dir=HOOKS_DIR)`, where `HOOKS_DIR` is the parent of the tests directory, as in `src/hooks/tests/test_no_sleep.py::HOOKS_DIR`. `hooks.dispatch` filters gates by `disabled_gates(directory)`, `directory = hooks_dir or HERE`, and `load_config` reads `hooks.config.json` from that directory. So a disabled `fleet-stop` turns `ls` from exit 2 to exit 0, and the row fails. `run_checks.hook_suite_argv` runs the installed `<framework>/` hook tests. The `test_no_sleep.py::test_the_dispatcher_blocks_a_foreground_poll_and_leaves_a_write_tool_alone` precedent has the same shape.
- The `!` history-expansion clause in `simple_commands` is rationale only. No criterion lists `!`, so no test is owed.
- The two new Residuals lines and the `docs/findings-ledger.md` line under Files add no criterion and no test.

## C / D (same pass, no scope)

- D1 § Correctness Properties, AC-3.1 row: the test row and AC-3.1 both carry `Phase: PARKED`. Add it for parity: "with a state file, its path, `Phase: PARKED`, `PARKED_ON: drain`".

## Coverage

| Criterion | Test(s) | Oracle | Status |
|---|---|---|---|
| AC-1.1 | live_leg_is_given_no_desktop_instruction | absent; FOLLOW-pinned control present | COVERED |
| AC-1.2 | loop_live_leg_texts…, …message_functions… | absent in every stderr | COVERED |
| AC-1.3 | (loop_)live_leg_is_told_to_park, dispatch | literals; no `WATCHDOG_PROMPT` | COVERED |
| AC-1.4 | loop_live_leg_is_told_to_park | `landing #1540`, `#<PR>` | COVERED |
| AC-1.5 | loop_live_leg_is_told_to_park | `'Phase: PARKED'` after `THE WAYS OUT` | COVERED |
| AC-2.1 | api_error_of_a_live_leg…, dispatcher | no request, silent 0 | COVERED |
| AC-3.1 | stopped_leg_is_refused…, dispatcher | exit 2; stop path + `SESSION verdict` in both variants; state lines when named | COVERED |
| AC-3.2 | may_write…, may_commit_and_push…, P-AC3 | exit 0; generator inside the grammar | COVERED |
| AC-3.3 | not_a_drain_command… (incl. `git add x }`), P-AC3 poison | exit 2 per clause and expansion | COVERED |
| AC-3.4 | stop_gate_allows_without… | silent 0, project-tree files equal, no `fleet-stop` line | COVERED |
| AC-4.1 | …told_the_keeper_moves_it | lag, keeper literal, `next wait and park`; verdict fails | COVERED |
| AC-4.2 | loop_live_leg_stale_framework… | `FRAMEWORK REVISION`, keeper literals, ack | COVERED |
| AC-5.1 | four *_today_s; existing suites | exit, output, decisions, files | COVERED |
| AC-5.2 | loop_outside_the_fleet_mode… | four sites equal; recorder empty | COVERED |
| UB-1 | desktop_texts_are_today_s | desktop strings | COVERED |
| UB-2 | session_start…today_s; follow suites | FOLLOW lines | COVERED |
| UB-3 | test_delivery_gates.py | unchanged | COVERED |
| UB-4 | AC-5.2 test; restated #104 test | caller-named recorder | COVERED |
| UB-5 | every injected-root test | host root = seeded | COVERED |
| UB-6 | judges_only_tools…; test_framework_entries.py | TOOLS ⊆ union | COVERED |
| UB-7 | stop_gate_through_the_dispatcher | `--no-verify` refused | COVERED |
| UB-8 | stop_failure dispatcher; supervisor suites | silent 0 | COVERED |

COVERED 22, GAP 0.

Verdict: READY — CLEAN (0 A, 0 B), A+B = 0
