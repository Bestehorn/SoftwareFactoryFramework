# Verify iteration 01 — issue #106, PR #214, head 0ec4326

Tree: worktree `issue-106` at `0ec4326de430ca1d7fc1d2067259fa7bc2cfe0e3`, which is the CI run's `head_sha`. Tests ran
through `python scripts/run_tests.py --workers 1 …`. Probes T = the tests of `test_fleet_gates.py` +
`test/test_gate_fleet_stop_properties.py` (106); R = `test_reinject.py -k "live_leg or without_a_live_leg"`; L =
`test_stop_gates.py test_session_verdict.py -k "live_leg or loop_without or loop_outside or desktop_texts or
never_reaches"`; F = `test_fleet_gates.py test_delivery_gates.py -k "api_error or stop_failure"`.

## Claims

| Claim | Command | Result |
|---|---|---|
| 1 Whole suite green on the head | `wait-run 52869929623` (exit 10), `get-jobs`, `get-logs --failed-only` | REFUTED |
| 2a Wave 1 tests need wave 1 | `git checkout b13d0c4 --` the 4 wave-1 product files; wave-1 files | FAILED-TO-REFUTE: 58 failed (all 44 wave-1 rows + 14 wave-2 rows that reach the stub) |
| 2b Wave 2 tests need wave 2 | `git checkout b13d0c4 -- src/hooks/gate_fleet_stop.py`; T | FAILED-TO-REFUTE: 48 failed, 58 passed |
| 2c One mutant per line of behaviour | 59 mutants below | REFUTED: 15 AC survivors |
| 3 No vacuous test | skip/xfail scan of the 5 test files; V01 | FAILED-TO-REFUTE |
| 4 Red for the right reason | `evidence/wave-1-red.txt`, `wave-2-red.txt` | FAILED-TO-REFUTE |
| 5 Every new line is exercised | CI coverage table, job `verify (tests)` | REFUTED: `gate_fleet_stop.py` 134, 142, 145, 148, 153-154, 267, 270, 303 |

**1.** Run 52869929623: `conclusion: failure`. `forge` failed: `ERROR at setup of
test/forge/forge_merge_steward.py::test_a_batch_lands_past_a_failing_pr`, `create-pr` -> `GitHub API POST …/pulls
failed: HTTP 500`, `56 passed, 1 error`. Then `report` failed: `CHECK SUMMARY - 7 passed, 0 failed` followed by `forge
job: failure`. `verify (tests)` passed: `10291 passed`, hook-suite `1273 passed`. The diff touches no file under
`test/forge/` or `src/payload/`. F.1 requires `report` to succeed on the head SHA, and it did not.

**3.** No `skip`, `xfail`, `importorskip` or `skipif` appears. One assertion was removed:
`test_session_verdict.py` `assert ownership_calls.calls == []`, restated as design § Testing Strategy specifies. V01
replaces `owned_parked_leg`'s field test with `if False:`, and all 3 rows fail with `['owned_parked_leg', …]`, so the
restated assertion is not vacuous.

**4.** wave-1-red: 44 failed, 332 passed. Each failure is an `AssertionError` or the test's own `Failed:` stand-in,
which reports that a follow verdict was computed. None is a NotImplementedError, ImportError, AttributeError or
TypeError. wave-2-red: 48 failed, 47 passed, 11 deselected, all `AssertionError`.

## Mutants killed (K)

| Id | Mutation | Tests | Killed by |
|---|---|---|---|
| W0a | reinject `CONTRACT_WAITS_START` -> other text | R | 16 failed (`a_live_leg_is_given_no_desktop_instruction`, `…_told_to_park`) |
| W0b | issue-loop `CONTRACT_END_START` -> other text | L | `test_desktop_texts_are_today_s` |
| W0c | `TOOLS` gains `"Read"` | T | `…judges_only_tools_the_matcher_routes_today` |
| S04-S14, S17-S19, S22, S24-S27 | drop `}` / `<` / `#` from FORBIDDEN_UNQUOTED; drop `\n` / `&` / `\|` from SEPARATORS; drop backtick; any quote closes; no open-quote raise; empty commands kept; quote opens no word; no option check; no `HEAD:` refspec; `status` drains; relative target not joined; `.exists()`; no OSError catch; no `host_root is None` step; no live-leg step | T | one or more AC-3.2/3.3/3.4 rows or the P-AC3 properties each |
| R01-R06 | notice shown to the leg; watchdog asked for; `fleet=leg` dropped; follow verdict computed; FLEET_FOLLOW_LINES dropped; `CONTRACT` used | R | 6 to 24 failed each |
| L01, L02, L05-L14 | `fleet_leg` without the MODE test / without the live test; notice in the leg's contract; `CONTRACT_TEXT` used; parked way-out dropped; watchdog block for the leg; hand-off `fleet=False`; FINISH / QUEUED fleet branches off; keeper lines dropped; brake `fleet=False`; verdict computed | L | 1 to 16 failed each |
| F01, H01 | no keeper-owned test in stop-failure; a stale heartbeat counts as owned | F; F+`loop_without` | 3 and 7 failed |

## Surviving mutants (N): each passes every test named and changes behaviour a criterion states

| Id | Exact mutation (`src/hooks/gate_fleet_stop.py` unless named) | Test that should kill it | AC |
|---|---|---|---|
| N1 | `STATE_WRITE_TOOLS = WRITE_TOOLS` | `test_a_stopped_leg_is_refused_with_park_now[NotebookEdit-state]` puts the state in `notebook_path`, which is never read; a NotebookEdit row with `file_path` = state is needed | AC-3.1 |
| N2 | `frozenset("<>()#}*?[")` (no `{`) | `…not_a_drain_command_is_refused`: `git add x {` | AC-3.3 |
| N3 | `frozenset("<>)#{}*?[")` (no `(`) | same: `git add x (`; each `(` row also holds `)` | AC-3.3 |
| N4 | `frozenset("<>(#{}*?[")` (no `)`) | same: `git add x )` | AC-3.3 |
| N5 | `while index < len(words) and words[index] == GIT_DIR_OPTION:` -> `if …` | `…may_commit_and_push_its_branch`: `git -C a -C b add -A` | AC-3.2 |
| N6 | `if len(refs) != 2 or lib.is_placeholder(branch):` -> `if len(refs) != 2:` | `[push-without-a-branch]` pushes LEG_BRANCH; it needs `git push origin none` with BRANCH `none` | AC-3.3 |
| N7 | `if tool in SHELL_TOOLS and is_drain_command(…)` -> `if is_drain_command(…)` | `…refused_with_park_now`: `fs_write` `{command: "git add -A", path: src/x.py}` | AC-3.1 |
| N8 | step 1 `if tool not in TOOLS: return lib.allow()` deleted (line 303 is not executed) | `…allows_without_a_stopped_live_leg`: a stopped leg's call with no `tool_name` | UB-6 |
| N9 | `if state is None: return True` (142) | `…refused_with_park_now[*-unregistered]`: a Write of `src/x.py` | AC-3.1 |
| N10 | non-object `tool_input` -> `return True` (145) | a Write whose `tool_input` is a list | AC-3.1 |
| N11 | `if target is None: return True` (148) | a Write with no `file_path` or `path` | AC-3.1 |
| N12 | `except (OSError, ValueError, RuntimeError): return True` (153-154) | an Edit whose `file_path` holds a NUL | AC-3.1 |
| N13 | `if index + 1 >= len(words): return True` (267) | `git -C` | AC-3.1 |
| N14 | `if index >= len(words): return True` (270) | `git` | AC-3.1 |
| N15 | `gate_issue_loop.py` `elif at_cap():` -> `elif at_cap() and follow is not None:` | `test_loop_live_leg_stale_framework_names_the_keeper` has no row at the cap. Under N15 a capped leg is blocked on every stop: no auto-ack, no fall-through, and `block_or_stand_down` never stands down | AC-4.2 |

## Surviving mutants with no criterion (design text only, reported)

S20 drops `bool(commands) and`, so a `""` command is allowed (D5; the glossary's "each of whose simple commands"
holds for none). S23 takes an empty `file_path` as the target (D5 "first non-empty"). S28 deletes the `BLOCK` and
`ALLOW_DRAIN` log lines (D5 table). S29 forces `STOP_GIT_LINES`, and S30 forces `STOP_TAIL` (D6 variants). L04 logs
`framework=FOLLOW` for a leg (D3). F02 runs the keeper test before the dismissals (D4 "its log reason is today's").
Two mutants were not run because they behave identically: `bool(sid) and` in `gate_reinject.run`, where
`fleet_ownership` answers no-session before any read, and the `_live_fleet_leg` cache.

## Restore

Each mutation was restored byte for byte in a `finally` block, and each revert with `git checkout HEAD --`. Afterwards
`git diff --stat HEAD` was empty and `git status --porcelain` listed only other lanes' untracked files
(`evidence/ci-verdict.txt`, `review/{security,standards,test-architect}/verify-iteration-01.md`). The change's 5 test
files then gave `471 passed in 103.65s`. `tmp/` is empty. Nothing under `.kiro/` was touched.

Verdict: REFUTED F.1 AC-3.1 AC-3.2 AC-3.3 AC-4.2 UB-6
