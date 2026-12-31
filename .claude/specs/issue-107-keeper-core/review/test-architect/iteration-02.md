# Test architect - design iteration 02 (delta, commit 3efbb6d) - issue #107

### B1 - Two of P-2.6's clauses cannot fail as an assertion
Severity: B
Location: design.md § Correctness Properties P-2.6; § Testing Strategy (`FakeClock`)
Defect: The abandoned tick's snapshot is written before the blocked stage returns, and no later snapshot carries that tick, so a runner that ignores `tick.expired` and runs the next stage after the release still shows it `not-started` (P-2.8 exercises only the stop flag); and a skipped tick that does not set `last_tick_started` makes `next_tick` due on every pass, so the loop never calls `FakeClock.wait`, no scripted action runs and the test hangs instead of failing (`pyproject.toml` has no `pytest-timeout`).
Material-because: AC-2.6 "start none of its remaining stages", and one skipped tick per interval (D8, AC-2.6, AC-3.1), are not falsified by an assertion.
Proposed-edit: P-2.6 oracle adds "after the scripted release joins `Keeper.abandoned`, the second fake stage recorded no call, and the first tick after the release runs its stages and writes the heartbeat"; Testing Strategy adds "`FakeClock` raises once a test-set number of `monotonic` reads and `wait` calls pass without its time moving, so a loop that stops waiting fails instead of hanging."

### B2 - P-4.1's `events-unreadable` case is platform-dependent, and its oracle passes the rejected append
Severity: B
Location: design.md § P-4.1; § D10 steps 3 and 6
Defect: The row leaves to the test how `events.jsonl` refuses opening; on Windows `os.chmod` "can only set the file's read-only flag ... All other bits are ignored" (docs.python.org/3.9/library/os.html `os.chmod`), so a real unreadable file exists only on POSIX, and the cross-platform double the suites use (`src/hooks/tests/test_framework_root.py` `refuse_reading`) leaves the file readable on disk, so "the tick after it rebuilds nothing" passes the append DL-020 rejected.
Material-because: AC-4.1 "append a rebuild record to the event log" for an unreadable log: an append to a log that refuses opening fails on every tick (DL-020), no named oracle sees the rewrite, and a chmod-based test fails a correct keeper on Windows (regression).
Proposed-edit: P-4.1 Test adds "`events-unreadable` by a double that makes opening that `events.jsonl` for reading raise `PermissionError` on the first tick only (precedent `refuse_reading`), on every platform"; Oracle adds "after the `events-unreadable` rebuild, `events.jsonl` holds exactly the one `rebuilt` record and none of the lines the test wrote".

### B3 - The restated AC-5.2 candidate order has no test
Severity: B
Location: design.md § P-5.2; requirements.md AC-5.2 (restated, DL-023)
Defect: AC-5.2 now loads from "the first hooks directory ... that holds both", but P-5.2 builds only a copy whose single hooks directory lacks `supervisor.py`, so a loader that stops at the first existing candidate, or reads the candidates in another order, passes.
Material-because: AC-5.2 "the first hooks directory of its own copy that holds both (design D3's order)".
Proposed-edit: P-5.2 adds "a copy whose `.claude/hooks` lacks `supervisor.py` and whose `.kiro/hooks-bin` holds both loads from `.kiro/hooks-bin`; with both complete, from `.claude/hooks`; with neither, exit 1 naming both"; Oracle adds "`InstalledHooks.directory`".

### C
- C1: P-2.2's in-tick case: the fake stage completes the `NullProcess` and waits until its exit is queued (the scripted action's helper); a stage that returns first races the watcher thread, and `FakeClock.wait` then moves to the interval (a red run with no defect).
- C2: P-2.5 and P-2.7: `conditions` equals exactly the condition written; P-2.7's test also writes a condition file the snapshot does not name, because D14's `status` reads the files while the oracle names only the heartbeat and the snapshot.
- C3: P-3.2: make `heartbeat.json` a directory instead of making its parent a file. A file at `fleet/host` also fails the status write (`hooklib.write_json_atomic`, `mkdir`), so a keeper that ignores the heartbeat failure but counts the status failure in that tick passes.
- C4: `FakeClock.wait` answers at once, without moving time, when `event` is already set (as `threading.Event.wait` does), so D7's "clears the wake event" can be observed: an uncleared event trips the B1 bound.
- C5: P-2.6 releases the test-held Event in a `finally`, so a failing assertion leaves no blocked thread.

## Iteration-01 findings, re-judged
- B1 resolved. If `HostLock` moves before `load_config`, the helper's lock makes P-3.4 exit 75, not 1. If the parent locks before it delegates, the stub's `try_lock` records False (P-1.4).
- B2 resolved. A keeper that does not read the files runs the fake `admit` (`ran`, not `held`). A `status` that prints nothing misses the values the test wrote.
- B3 resolved. D8 checks the deadline against `clock.monotonic()` between real `Thread.join` slices. A fast stage ends the join before fake time moves. A blocked stage has already advanced past the deadline. The outcome does not depend on scheduling, and no test sleeps (each abandoned tick costs one real join slice).
- B4 resolved. A loop that ignores the wake starts at the interval rather than at the exit's fake time, so `started_at` differs. A skipped tick that writes the heartbeat changes `beat_at`.
- B5 resolved. A runner that ignores the stop flag records the second stage `ran`, and that tick's snapshot shows it before the stop path runs.
- B6 partly resolved. `missing`, `unreadable` and `events-missing`, each alone, now fail on a non-forge-pass tick, and so does a forge-pass-only rebuild. `events-unreadable` is still open: see B2.
- B7 resolved. Keeping the non-fleet run gives two `runs`, and a swapped field gives a value the test did not write.
- B8 resolved. Reading `credentials/` needs a string constant, and `hooklib`, `supervisor` and `suite_semaphore` define none that names it (grep).
- B9 resolved. An edit to `hooklib.py` or to a UB-2 or UB-3 file shows up in the diff.
- C1 to C5 were applied in P-3.2, P-5.1, P-5.3, P-2.4 and P-1.4.

## Coverage

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | P-1.1 | COVERED |
| AC-1.2 | P-1.2, P-2.8 | COVERED |
| AC-1.3 | P-1.3 | COVERED |
| AC-1.4 | P-1.4 | COVERED |
| AC-1.5 | P-1.4, P-1.5 | COVERED |
| AC-2.1 | P-2.1 | COVERED |
| AC-2.2 | P-2.2 | COVERED |
| AC-2.3 | P-2.3 | COVERED |
| AC-2.4 | P-2.4 | COVERED |
| AC-2.5 | P-2.5 | COVERED |
| AC-2.6 | P-2.6 | GAP B1 |
| AC-2.7 | P-2.7, e2e | COVERED |
| AC-2.8 | P-2.8, e2e | COVERED |
| AC-2.9 | P-2.9 | COVERED |
| AC-3.1 | P-3.1/3.3, P-3.2 | COVERED |
| AC-3.2 | P-3.2 | COVERED |
| AC-3.3 | P-3.1/3.3 | COVERED |
| AC-3.4 | P-3.4 | COVERED |
| AC-4.1 | P-4.1 | GAP B2 |
| AC-4.2 | P-4.2, P-5.5 | COVERED |
| AC-4.3 | P-4.3 | COVERED |
| AC-4.4 | P-4.4 | COVERED |
| AC-5.1 | P-5.1 | COVERED |
| AC-5.2 | P-5.2 | GAP B3 |
| AC-5.3 | P-5.3 | COVERED |
| AC-5.4 | P-5.4 | COVERED |
| AC-5.5 | P-5.5, P-5.1 | COVERED |
| AC-5.6 | P-5.6 | COVERED |
| AC-5.7 | `e2e_keeper.py`, ci.yml job `e2e` | COVERED |
| AC-5.8 | P-5.8 | COVERED |
| UB-1 | P-UB-1..3 | COVERED |
| UB-2 | P-UB-1..3 | COVERED |
| UB-3 | P-UB-1..3 | COVERED |
| UB-4 | P-UB-4 | COVERED |
| UB-5 | P-UB-5 | COVERED |
| UB-6 | P-UB-6 | COVERED |

Counts: 0 A, 3 B, 5 C, 0 D; 33 COVERED, 3 GAP.
Verdict: NOT-READY
