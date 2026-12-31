# Iteration 03 brief: issue #107, the changes made since iteration 02

Scope is frozen. Every change restates text or tightens an oracle. Decision-log entries: DL-024 to DL-028.

## test-architect

- B1: P-2.6 Oracle adds that after the scripted release joins `Keeper.abandoned`, the second stage has recorded no
  call for the abandoned tick, and the first tick after the release runs both stages and writes the heartbeat. The
  blocking stage blocks on its first call only. Testing Strategy: `FakeClock` raises once a test-set number of
  `monotonic` reads and `wait` calls pass without its time moving. This is corrected from the proposal (DL-028).
- B2: P-4.1 Test makes `events-unreadable` with a double that raises `PermissionError` on the first tick only
  (`refuse_reading`), not `os.chmod`, on every platform. Oracle: `events.jsonl` then holds exactly the one `rebuilt`
  record. D10 step 6 replaces the log (DL-025).
- B3: P-5.2 now lists the candidate order. `.claude/hooks` lacking `supervisor.py` falls through to
  `.kiro/hooks-bin`; with both complete, `.claude/hooks` loads; with none complete, exit 1 naming every candidate.
  Oracle adds `InstalledHooks.directory`.
- C1: P-2.2 in-tick case: the fake stage completes a `NullProcess` and waits until its exit is queued.
- C2: P-2.5 `conditions` is exactly that condition. P-2.7 reports the condition files as well. Its test writes a
  condition file the snapshot does not name, and the conditions output is exactly that file's.
- C3: P-3.2 makes `heartbeat.json` a non-empty directory, citing the `os.replace` documentation. This is corrected
  from "a directory" (DL-026).
- C4: Testing Strategy: `FakeClock.wait` answers True at once, without moving time, when `event` is already set,
  citing `threading.Event.wait`.
- C5: P-2.6 sets the blocking `threading.Event` in a `finally`.

## spec-review

- C1: D7 `beat_at` is `clock.utc_stamp()`, which `SystemClock` answers with `hooklib.utc_stamp()`, in
  `HEARTBEAT_FORMAT` (DL-024).
- C2: as test-architect C1 (P-2.2).
- C3: D10 step 6: whenever `events.jsonl` cannot be opened for reading, whatever the cause, the rebuild replaces it
  through a temporary file and `os.replace` with a log holding the one record (DL-025, superseding DL-020).
- C4: Testing Strategy: each real-process test, and every test that runs `keep` or `tick` start-up, runs with its
  working directory under `tmp_path`. "which is not a checkout" is dropped, because P-1.3's checkout lies under
  `tmp_path`.
- C5: D9's last paragraph is restated as proposed, but it names the issue cache or the event log, not the cache
  alone. This is corrected because an `events-*` rebuild also calls the forge (DL-027).
- C6: as test-architect B3 (P-5.2). A foreign `hooklib` still names its directory, per D3.
- D1: requirements.md AC-2.7 now reads "the state of each project its last tick recorded".

## Unchanged

All other sections are unchanged: the requirements apart from AC-2.7, the ACs, the Components, D1 to D6, D8, D11 to
D16, the e2e steps and the Residuals.
