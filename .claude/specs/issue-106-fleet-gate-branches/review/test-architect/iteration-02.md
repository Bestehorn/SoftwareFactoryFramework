# Test-architect lane — design iteration 02 (delta) — issue #106

## Iteration-01 findings

- A1 RESOLVED. `MESSAGE` holds none of `FORBIDDEN_ANYWHERE` (`\`, backtick, `$`). Its `;&|<>()#'` sit inside `-m "…"`, which the Double state reads as one word. `WORD`'s `-_./:` are in neither forbidden set. So every `DRAIN` the generator makes is allowed. Each `POISON` is refused: `$(id)`, `${ id; }` and `$x` by `$`; the backtick and `\x` by the scan of the whole command; `> < ( ) # { } *` because they stand unquoted; `"open` as an open quote; `rm`, `git status`, `OTHER_BRANCH` and `--force` by `is_drain_invocation`.
- A2 RESOLVED. Both session-start tests now replace `lib.framework_follow_verdict` with `FollowVerdict(verdict=FOLLOW, paths=(), more=0, runs=())`. The fields match `hooklib.FollowVerdict`. `gate_reinject.framework_report` calls `lib.is_main_checkout` and `lib.framework_follow_verdict` through the module, so the replacement takes effect. `hooklib.framework_follow_lines` prints `git -C "…" {FOLLOW_MOVE}` for FOLLOW, so the control holds `merge --ff-only`.
- B1 RESOLVED. P-AC3 now lives in the unshipped `test/test_gate_fleet_stop_properties.py`. `hypothesis` is in `pyproject.toml`'s dev extras, and `test/test_gate_framework_paths_contract._loaded_gate` is the existing load-by-path model. `test_fleet_gates.py` imports no Hypothesis and no sibling test module.
- B2 RESOLVED. MODE `SINGLE_ISSUE` is now tested at the contract handshake, the brake, the hand-off refusal (`checked_release`) and the `Freshness` block. These are D3's four `fleet_leg()` sites. The recorder on `lib.fleet_ownership` catches a call through `Context.live_fleet_leg`. The equality check covers (exit, stderr, decisions).
- B3 RESOLVED. Every literal can fail on wrong text. `gate_reinject.py` holds no `PARKED`, `park` or `no run watchdog` in any case. Today's `gate_issue_loop._contract_message`/`CONTRACT_TEXT` holds no `Phase: PARKED`, `PARKED_ON:` or `no run watchdog`. `no run watchdog` appears only in `_brake_message`'s watchdog block, and the contract refusal is a separate message. Today's `THE WAYS OUT` lists no `'Phase: PARKED'`. `FRAMEWORK REVISION {NEW_FRAMEWORK}` is today's lag line (`test_stop_gates.py`), and the keeper literal is `FLEET_FOLLOW_LINES`' first clause. Through `hooks.dispatch("stop")`, the stderr of every Stop gate is combined (`hooks.dispatch` has no break off `pre-tool-use`). No other Stop gate's text holds these literals (grep of `src/hooks/gate_*.py`).
- B4 RESOLVED. The three "today's" tests now compare decision-log decisions (`FleetArena.loop_decisions` exists) and the files written. The stop gate also asserts that no `fleet-stop` line is written. Stop failure compares `stop_failure.json`, the request and the `HOOK` decisions. `FleetArena.root` and `host_root` are sibling directories of `tmp_path`, so the project-tree comparison is well defined.

## New in this revision

### B5 — the no-state refusal contradicts AC-3.1 as restated, and its row omits AC-3.1's oracles
Severity: B
Location: requirements.md § AC-3.1; design.md § Testing Strategy, `test_a_stopped_leg_is_refused_with_park_now` (the new no-state row); § D6 Variants
Defect: The restated AC-3.1 makes only the naming of the state file conditional. It still requires every refusal to tell the leg to append `Phase: PARKED` and `PARKED_ON: drain`, but D6's no-state tail is only `End the turn with the SESSION verdict. …`. The new row asserts `park now` and the no-state bullet, but not the stop path or `SESSION verdict`, which AC-3.1 requires in every refusal. A test faithful to AC-3.1 therefore fails on the design, and the row cannot fail for a no-state refusal that leaves out the stop file.
Material-because: AC-3.1.
Proposed-edit: requirements.md AC-3.1 — replace "names the stop file and, when the gates name one, the state file, and tells the leg to append `Phase: PARKED` and `PARKED_ON: drain` and end the turn with the SESSION verdict" with "names the stop file; when the gates name a state file, names it and tells the leg to append `Phase: PARKED` and `PARKED_ON: drain` to it; and tells the leg to end the turn with the SESSION verdict". design.md row — replace "Bash `ls` exits 2 with `park now` and the no-state bullet" with "Bash `ls` exits 2; the stderr holds `park now`, the stop path, the no-state bullet and `SESSION verdict`".

### C (same pass, no scope)
- C1 AC-4.1/AC-4.2 `park`: read case-insensitively, `park` matches the fleet contract's `PARKS`, so the "parks at its next wait" clause could not fail. Assert `next wait and park` instead (from `FLEET_FOLLOW_LINES`).
- C2 `test_fleet_gates.py` "imports pytest and the standard library only": read literally, this bars `hooks`, `hooklib` and `gate_stop_failure`, which its tests call. Say "pytest, the standard library and the `src/hooks/` modules only".
- C3 `test_the_stop_gate_allows_without_a_stopped_live_leg` "files under the arena": say "under the project tree, the host root outside it" (the dispatcher row's `cwd=arena`, `host_root=host`). A host root inside the arena would make the seeded run and the empty-root run differ on a correct gate.

## Coverage

| Criterion | Test(s) | Oracle | Status |
|---|---|---|---|
| AC-1.1 | live_leg_is_given_no_desktop_instruction | absent; FOLLOW-pinned control present | COVERED |
| AC-1.2 | loop_live_leg_texts…, …message_functions… | absent in every stderr | COVERED |
| AC-1.3 | (loop_)live_leg_is_told_to_park, dispatch | literals; no `WATCHDOG_PROMPT` | COVERED |
| AC-1.4 | loop_live_leg_is_told_to_park | `landing #1540`, `#<PR>` | COVERED |
| AC-1.5 | loop_live_leg_is_told_to_park | `'Phase: PARKED'` after `THE WAYS OUT` | COVERED |
| AC-2.1 | api_error_of_a_live_leg…, dispatcher | no request, silent 0 | COVERED |
| AC-3.1 | stopped_leg_is_refused…, dispatcher | exit 2 + literals; no-state row partial | GAP B5 |
| AC-3.2 | may_write…, may_commit_and_push…, P-AC3 | exit 0; generator inside the grammar | COVERED |
| AC-3.3 | not_a_drain_command…, P-AC3 poison | exit 2 per clause and expansion | COVERED |
| AC-3.4 | stop_gate_allows_without… | silent 0, no `fleet-stop` line | COVERED |
| AC-4.1 | …told_the_keeper_moves_it | lag, keeper literal; verdict fails | COVERED |
| AC-4.2 | loop_live_leg_stale_framework… | `FRAMEWORK REVISION`, keeper literal, ack | COVERED |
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

COVERED 21, GAP 1.

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B), A+B = 1
