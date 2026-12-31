# Test architect - design iteration 03 (delta, commit af6efb5) - issue #107

### B1 — P-4.1's read-only double passes the in-place rewrite that DL-025 rejects
Severity: B
Location: design.md § Correctness Properties P-4.1 (Test); § D10 step 6
Defect: The `events-unreadable` double refuses only opening for reading. So a rebuild that truncates and rewrites `events.jsonl` in place writes the one record and passes every P-4.1 oracle. DL-025 rejects exactly that alternative: "a write-only or mode-0 log keeps its cause". A log that refuses every open (POSIX mode 0, or another account's 0600 file) makes that rewrite raise on every tick, while D10's temporary file and `os.replace` need only the directory to be writable.
Material-because: AC-4.1 "append a rebuild record to the event log" is not met for such a log: the in-place keeper appends nothing, the project fails its stage on every tick, AC-3.1 counts each of those ticks, and no test fails on it (wrong-behaviour).
Proposed-edit: in P-4.1 Test, replace "a double that makes opening that `events.jsonl` for reading raise `PermissionError` on the first tick only" with "a double that makes every opening of that `events.jsonl`, for reading or for writing, raise `PermissionError` on the first tick only, as a mode-0 file does on POSIX". The Oracle stays as written: the in-place rewrite then leaves the test's lines and no `rebuilt` record.

### C
- C1: All three P-5.2 cases leave out `supervisor.py` and never `hooklib.py`. A loader whose "holds both" check tests only for `supervisor.py` therefore passes. Run the fall-through case once more, with a `.claude/hooks` that lacks `hooklib.py`.
- C2: The fixtures put `src/hooks` on `sys.path`, and the core modules and P-2.4 import `hooklib` from it. In P-5.2's in-process success cases, `importlib.import_module` then returns that cached module, and a correct D3 loader reports it as foreign: a red run with no defect. Those cases remove `hooklib` and `supervisor` from `sys.modules` and restore `sys.modules` and `sys.path` through `monkeypatch`, or they run `fleet.py` as a real process.

## Iteration-02 findings, re-judged
- B1 resolved.
  - A runner that ignores `tick.expired`, or a main thread that never sets it, runs the second stage on the abandoned tick once that tick is released. The scripted release joins `Keeper.abandoned` before the assertion, so the recorded call fails "the second stage has recorded no call for the abandoned tick".
  - A skipped tick that leaves `last_tick_started` unset makes `next_tick` due on every pass. The loop then reads `monotonic` and never calls `wait`, so `FakeClock` raises at its bound. The release never runs, so "the first tick after the release runs both stages" fails. The `finally` frees the blocked thread, so nothing hangs.
  - A keeper that keeps skipping after the release, or writes no heartbeat then, fails the last clause.
  - `beat_at` now comes from `clock.utc_stamp()` (DL-024), so a skipped tick that writes the heartbeat changes its bytes.
  - The first-call-only block (DL-028) removes the contradiction with "runs both stages".
- B2 resolved as named.
  - The appending keeper (DL-020) leaves the test's lines beside the record, so it fails "exactly the one `rebuilt` record".
  - A keeper that ignores the refused read makes no `FakeForge` call on a tick that is not a forge pass.
  - The double behaves the same on Windows, so no false red comes from `os.chmod`.
  - The mechanism that DL-025 added in the same pass is B1 above.
- B3 resolved.
  - A loader that stops at the first existing candidate fails the fall-through case: it reports `.claude/hooks` instead of loading `.kiro/hooks-bin`.
  - A loader that reads the candidates in the other order returns `.kiro/hooks-bin` for "both complete".
  - A loader that names only the existing directory fails "naming every candidate".
- C1 to C5 are applied. P-3.2 (DL-026) is sound: `os.replace` raises when its target is a non-empty directory, `hooklib.write_json_atomic` returns False on `OSError`, and the status write beside the heartbeat still succeeds. A wake event that is never cleared now trips the `FakeClock` bound, because `wait` returns at once without moving time.
- DL-024 and DL-027 introduce no gap.
  - The e2e test catches a wrong `SystemClock.utc_stamp` format: step 4 expects the keeper `running`, and `snapshot.liveness` parses `beat_at` with `hooklib.HEARTBEAT_FORMAT`.
  - D9's restated outage sentence adds no criterion.
  - AC-2.7's restatement matches P-2.7, which reads the projects from the snapshot the test writes.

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
| AC-2.6 | P-2.6 | COVERED |
| AC-2.7 | P-2.7, e2e | COVERED |
| AC-2.8 | P-2.8, e2e | COVERED |
| AC-2.9 | P-2.9 | COVERED |
| AC-3.1 | P-3.1/3.3, P-3.2 | COVERED |
| AC-3.2 | P-3.2 | COVERED |
| AC-3.3 | P-3.1/3.3 | COVERED |
| AC-3.4 | P-3.4 | COVERED |
| AC-4.1 | P-4.1 | GAP B1 |
| AC-4.2 | P-4.2, P-5.5 | COVERED |
| AC-4.3 | P-4.3 | COVERED |
| AC-4.4 | P-4.4 | COVERED |
| AC-5.1 | P-5.1 | COVERED |
| AC-5.2 | P-5.2 | COVERED |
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

Counts: 0 A, 1 B, 2 C, 0 D; 35 COVERED, 1 GAP.
Verdict: NOT-READY
