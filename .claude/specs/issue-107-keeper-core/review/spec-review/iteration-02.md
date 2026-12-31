# Spec review - design iteration 02 (delta 7cf23f8..3efbb6d) - issue #107 (lane spec-review)

Iteration-01 findings, re-judged against 3efbb6d:
- B1 resolved: D8 now has a skipped tick set `last_tick_started` and keep exits queued while `Keeper.abandoned` lives. The
  loop also clears the wake event when it wakes (D7), so a leg exit during abandonment wakes the loop once and the
  next wait lasts the rest of the interval. Skipped ticks come one per interval, and P-2.6 asserts it.
- C1 (Glossary forge pass), C2 (AC-2.7), C3 (AC-5.2), C5 (P-2.7/P-UB-5 snapshots), D1, D2, D3 (`FORGE_CLIENT` in D2,
  D11) are applied as proposed. C4 is applied for the three real-process tests only (C4 below).
- DL-023: the restated AC-2.7 narrows to the projects the last tick served. The restated AC-5.2 states D3's existing
  order and its existing "every candidate" message. Neither adds a requirement.

New code claims checked: `hooklib.FLEET_HEARTBEAT_FIELDS`, `FLEET_FIELD_KEEPER_ID`, `FLEET_FIELD_BEAT_AT`,
`STATE_MODE`, `STATE_SESSION_ID`, `STATE_PHASE` and `STATE_PARKED_ON` exist, and `hooklib` has no `CURRENT_ISSUE`.
`_heartbeat_ownership` is "Checks 8 to 10", with staleness checked either way. `fleet_ownership(*, ..., now)` takes
an epoch float. `Context.__init__` copies `os.environ` when `environ` is None. `write_json_atomic` calls
`mkdir(parents=True, exist_ok=True)`. `supervisor.judge(request, now, *, project_dir, host_root)` matches.
`_common.print_line` uses `sys.stdout.write`. `test_e2e_layout.credential_string_lines` exists. The signal
docs' "Signals and threads" warning about `threading.Lock` is quoted correctly.

### C1 - The heartbeat stamp source can make P-2.6's new heartbeat oracle unable to fail
Severity: C
Location: design.md § D7 (heartbeat fields); § Correctness Properties P-2.6
Defect: D7 names `hooklib.utc_stamp()` for `beat_at`, while `Clock.utc_stamp()` is the injected source. Suppose the
heartbeat uses `hooklib`. Then a heartbeat wrongly written on a skipped tick has the same bytes (same `keeper_id`,
`pid`, real second), because `FakeClock` does not wait in real time. P-2.6's "heartbeat bytes unchanged while
`FakeClock`'s stamp moved" then passes.
Proposed-edit: D7: "`beat_at` (`clock.utc_stamp()`, which `SystemClock` answers with `hooklib.utc_stamp()`, in
`hooklib.HEARTBEAT_FORMAT`)".

### C2 - P-2.2's in-tick exit races the watcher thread under `FakeClock`
Severity: C
Location: design.md § Correctness Properties P-2.2; § Testing Strategy (`FakeClock`)
Defect: `NullProcess.complete` ends the wait of the `LegTable` watcher, and that thread queues the exit later (D12).
If the tick ends before the exit is queued, `next_tick` answers not due. `FakeClock.wait` then jumps the rest of the
interval at once, so the "at the running tick's end" oracle fails intermittently. The idle case avoids this because its
scripted action waits "until its exit is queued".
Proposed-edit: P-2.2: "one during a tick (a fake stage completes a `NullProcess` and waits until its exit is queued)".

### C3 - "Writes the log anew" does not say how, and skips the unreadable log under another cause
Severity: C
Location: design.md § D10 steps 3 and 6
Defect: Suppose the log is rewritten in place (`open(..., "wb")`). A log mode `0o200` stays unreadable, and one mode
`0o000` refuses the write. Either way the cause never clears, and every tick rebuilds with a forge call. Separately,
a missing `issues.json` together with an unreadable log takes the cause `missing`, so step 6 appends to the
unreadable file.
Proposed-edit: D10 step 6, after "created when absent": "whenever `events.jsonl` cannot be opened for reading,
whatever the cause, the rebuild replaces it through a temporary file and `os.replace` (as `hooklib.write_json_atomic`
writes) with a log holding that one record, so the rebuild leaves a readable log and its cause clears in one tick."

### C4 - The working-directory fix covers only the real-process tests
Severity: C
Location: design.md § Testing Strategy
Defect: An in-process test that runs `commands/_start.py` from a CI main checkout registers this repository (D14 step
3). Two examples are the delegation example of P-1.4 and an in-process `tick`. After promotion, D6 then delegates to
the installed `scripts/fleet.py`, which runs `issue list` on this repository, not on the stub copy.
Proposed-edit: "Each real-process test, and every test that runs `keep` or `tick` start-up, runs with its working
directory under `tmp_path`."

### C5 - D9's outage sentence does not hold when a project's cache is missing
Severity: C
Location: design.md § D9 (last paragraph)
Defect: A rebuild whose forge call fails writes no `issues.json` (D10 steps 4-5), so the cause `missing` stays.
Every tick then rebuilds and fails, and the default `enter_after` of three is reached. This happens, for example,
on a first start during an outage. The sentence "the cache ticks between them are healthy ... only with
`enter_after` at one" is therefore false in that case.
Proposed-edit: D9: "A forge outage fails the ticks that call the forge: forge passes, and every tick while a project's
cache is missing or unreadable, which rebuilds again each tick until a forge call succeeds. With every cache present,
the ticks between forge passes are healthy and reset the failing streak, so the outage enters safe mode only with
`enter_after` at one."

### C6 - P-5.2 does not exercise the order the restated AC-5.2 names
Severity: C
Location: design.md § Correctness Properties P-5.2; requirements.md § AC-5.2
Defect: AC-5.2 now requires "the first hooks directory ... that holds both (D3's order)". P-5.2 tests only a
loading copy, a missing `supervisor.py` (one candidate) and a foreign `hooklib`. A loader that reads only
`.claude/hooks`, or reads `.kiro/hooks-bin` first, passes it. P-5.2 also says "naming the directory" where AC-5.2
says "the directories".
Proposed-edit: P-5.2 property: "...; `.claude/hooks` lacking `supervisor.py` with `.kiro/hooks-bin` holding both loads
from `.kiro/hooks-bin`; both complete loads from `.claude/hooks`; none complete exits 1 naming every candidate";
oracle adds "`InstalledHooks.directory`".

### D
- D1: requirements.md § AC-2.7 "each project that tick served" can be read to exclude projects that AC-4.4 says the
  tick skips, while D14 and D15 print them. Restate as "the state of each project its last tick recorded".

### Residuals
- Iteration 01's residual about promotion mapping `test_fleet_keeper.py` stands, unchanged.

Counts: 0 A, 0 B, 6 C, 1 D.
Verdict: READY
