# Test architect - design iteration 01 - issue #107

### B1 - The lock-order clauses of AC-3.4 and AC-1.4 have oracles that cannot fail
Severity: B
Location: design.md § Correctness Properties P-3.4, P-1.4
Defect: "lock free" after the exit holds even if the lock was taken first (exit releases it), and the stub records only argv and exit code, so moving `HostLock` ahead of `load_config` or of the delegation in `_start` passes both.
Material-because: AC-3.4 "before taking the host lock" and AC-1.4 "take no lock itself" are untested.
Proposed-edit: P-3.4 oracle: "with a helper process holding the host lock, each invalid shape exits 1, not 75, naming the file and member"; P-1.4 oracle adds "the stub's own `suite_semaphore.try_lock` on the host lock file, recorded True".

### B2 - Nothing asserts what the status reports
Severity: B
Location: design.md § Correctness Properties P-2.5, P-2.7
Defect: P-2.5 tests only the pure `runnable`, P-2.7 only the unchanged tree and `liveness`; a keeper that never reads the condition files, or a `status` printing nothing, passes.
Material-because: AC-2.5 "report the condition in its status" and AC-2.7's printed items are untested.
Proposed-edit: P-2.5 adds "example: with each of STOP, DRAIN, PAUSE under the host root, a tick records a fake `admit` stage `held`, a fake `observe` stage `ran`, and `status.json` `conditions` names it"; P-2.7 oracle adds "for a heartbeat and snapshot the test writes, the plain lines (keeper, mode, conditions, last tick, idle, each project) and `--json`'s four keys carry those values".

### B3 - The deadline tests have no deterministic clock contract
Severity: B
Location: design.md § D8; § Testing Strategy (FakeClock)
Defect: D8 does not say which clock the deadline join reads: through FakeClock's `wait` the loop passes the deadline before a fast real stage thread runs (a healthy tick `abandoned`); through `Thread.join` fake time never reaches a blocked stage's deadline; nothing scripted releases the blocked stage or stops the loop.
Material-because: AC-2.6 has no deterministic, sleep-free test (regression: red CI with no defect).
Proposed-edit: D8: "joins the thread with `Thread.join(timeout=WAIT_SLICE_SECONDS)` until it ends or `clock.monotonic()` is `deadline_seconds` past the tick's start". Testing Strategy: "FakeClock's time moves only in `wait` between ticks and in `advance`; `wait` runs the scripted actions due by its new time (complete a NullProcess and wait until its exit is queued; release a blocked stage and join `Keeper.abandoned`; `request_stop`). A stage that must outlive the deadline calls `advance` past it, then blocks on a test-held Event."

### B4 - P-2.2 and P-2.6 cannot see the timing their criteria state
Severity: B
Location: design.md § Correctness Properties P-2.2, P-2.6
Defect: A loop ignoring the wake event still hands the exit to the next interval tick as a forge pass, which "recorded TickContext" accepts; no exit arrives during a running tick; "heartbeat mtime" need not move between writes (its resolution depends on the file system, docs.python.org/3.9/library/os.html `stat_result`).
Material-because: AC-2.2 "at once, or as soon as the running tick ends" and AC-2.6 "start no further tick" are not falsified.
Proposed-edit: P-2.2: "an exit while idle, and one while a fake stage blocks, make the next tick start at the exit's fake time or the running tick's end, before the interval, as a forge pass whose `leg_exits` holds it"; P-2.6 oracle: "snapshot; heartbeat bytes unchanged over the skipped ticks while FakeClock's stamp moved".

### B5 - AC-2.8's "start no further stage" is untested
Severity: B
Location: design.md § Correctness Properties P-2.8
Defect: P-2.8 stops between ticks; D14 step 9's `expired` on a running tick has no test, so a stop that runs the remaining stages passes.
Material-because: AC-2.8 "start no further stage".
Proposed-edit: P-2.8 adds "`request_stop` from the first of two fake stages leaves the second `not-started`; `run()` returns 0".

### B6 - AC-4.1's causes are tested as one case, on a forge pass
Severity: B
Location: design.md § D10 step 3; P-4.1
Defect: P-4.1 deletes the whole state or corrupts `issues.json`, so dropping the `events-missing` check, or rebuilding only on a forge pass (DL-010 rejected it), passes; D10 gives an unreadable `events.jsonl` no cause.
Material-because: AC-4.1 "issue cache or event log is missing or unreadable ... the next tick".
Proposed-edit: D10 step 3: "a missing `events.jsonl`, or one that cannot be opened for reading, is a rebuild too (`events-missing`, `events-unreadable`)"; P-4.1: "each cause alone, before a tick that is not a forge pass, makes that tick rebuild with its cause".

### B7 - AC-4.3's fleet-run half has no test
Severity: B
Location: design.md § Correctness Properties P-4.3
Defect: P-4.3 quantifies over issue lists only; with no run file written, `fleet_runs` keeping a non-fleet run or mapping a wrong field passes.
Material-because: AC-4.3 "per fleet run ... its session, issue, phase and parked-on value".
Proposed-edit: P-4.3 adds "example: one `resume_state.md` in fleet `MODE`, one not; `runs` holds exactly the first's `SESSION_ID`, `CURRENT_ISSUE`, `PHASE`, `PARKED_ON`".

### B8 - AC-5.5's "read no credential" has no oracle
Severity: B
Location: design.md § Correctness Properties P-5.1, P-5.5
Defect: No oracle looks for a credential read; a module opening `credentials/github-pat.txt` passes.
Material-because: AC-5.5 "read no credential" (security).
Proposed-edit: P-5.1 adds "no non-docstring string constant of `fleet.py` or a `fleet_keeper` module names `credentials` (`test/test_e2e_layout.py` `credential_string_lines`)".

### B9 - UB-1 to UB-3's file clauses are protected by no test
Severity: B
Location: design.md § Correctness Properties P-UB-1..3
Defect: Green existing suites do not fail an edit to `hooklib.py`, a prompt or `layout.json` that keeps them green; P-UB-4 uses the diff, P-UB-1..3 do not.
Material-because: UB-1 to UB-3 ("No file under `src/hooks/` changes", "unchanged") are not protected.
Proposed-edit: P-UB-1..3 oracle: "CI, and `git diff --name-only origin/main...HEAD` lists no path under `src/hooks/` and no UB-2, UB-3 file".

### C
- C1: "heartbeat or status write failed" (failing tick, AC-3.1) has no test; P-3.2 can use a heartbeat path whose parent is a file.
- C2: P-5.1 bounds only `subprocess`; add `os.system`, `os.popen`, `os.exec*`, `os.spawn*`, `os.startfile`, `multiprocessing`, `os.unsetenv`.
- C3: P-5.3's oracle adds the ticks' `outcome` `failing` and one contract miss per package.
- C4: P-2.4 can read the heartbeat through `hooklib.fleet_ownership`.
- C5: P-1.4 lacks an unavailable project (no `.git`) holding the higher copy (AC-1.4).

## Coverage

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | P-1.1 | COVERED |
| AC-1.2 | P-1.2, P-2.8 | COVERED |
| AC-1.3 | P-1.3 | COVERED |
| AC-1.4 | P-1.4 | GAP B1 |
| AC-1.5 | P-1.4, P-1.5 | COVERED |
| AC-2.1 | P-2.1 | COVERED |
| AC-2.2 | P-2.2 | GAP B4 |
| AC-2.3 | P-2.3 | COVERED |
| AC-2.4 | P-2.4 | COVERED |
| AC-2.5 | P-2.5 | GAP B2 |
| AC-2.6 | P-2.6 | GAP B3 B4 |
| AC-2.7 | P-2.7, e2e | GAP B2 |
| AC-2.8 | P-2.8, e2e | GAP B5 |
| AC-2.9 | P-2.9 | COVERED |
| AC-3.1 | P-3.1/3.3, P-3.2 | COVERED |
| AC-3.2 | P-3.2 | COVERED |
| AC-3.3 | P-3.1/3.3 | COVERED |
| AC-3.4 | P-3.4 | GAP B1 |
| AC-4.1 | P-4.1 | GAP B6 |
| AC-4.2 | P-4.2, P-5.5 | COVERED |
| AC-4.3 | P-4.3 | GAP B7 |
| AC-4.4 | P-4.4 | COVERED |
| AC-5.1 | P-5.1 | COVERED |
| AC-5.2 | P-5.2 | COVERED |
| AC-5.3 | P-5.3 | COVERED |
| AC-5.4 | P-5.4 | COVERED |
| AC-5.5 | P-5.5 | GAP B8 |
| AC-5.6 | P-5.6 | COVERED |
| AC-5.7 | `e2e_keeper.py`, ci.yml job `e2e` | COVERED |
| AC-5.8 | P-5.8 | COVERED |
| UB-1 | P-UB-1..3 | GAP B9 |
| UB-2 | P-UB-1..3 | GAP B9 |
| UB-3 | P-UB-1..3 | GAP B9 |
| UB-4 | P-UB-4 | COVERED |
| UB-5 | P-UB-5 | COVERED |
| UB-6 | P-UB-6 | COVERED |

Counts: 0 A, 9 B, 5 C, 0 D; 23 COVERED, 13 GAP.
Verdict: NOT-READY
