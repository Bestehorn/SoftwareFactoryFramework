# Iteration 02 brief — where each iteration-01 B finding was fixed

- spec-review B1: D8, a skipped tick sets `last_tick_started` and leaves exits queued (`exit_pending` false while
  `Keeper.abandoned` lives); D7, the loop clears the wake event when it wakes; P-2.6 asserts one skipped tick per
  interval.
- test-architect B1: P-3.4 oracle, with a helper holding the host lock, each invalid shape exits 1, not 75; P-1.4
  oracle, the stub's own `try_lock` on the host lock file is True.
- B2: P-2.5, an example per STOP/DRAIN/PAUSE (`admit` held, `observe` ran, `conditions` names it); P-2.7, the plain
  lines and the `--json` keys carry the values the test wrote.
- B3: D8, `Thread.join(timeout=WAIT_SLICE_SECONDS)` until `clock.monotonic()` passes the deadline; Testing Strategy,
  the `FakeClock` contract (time moves only in `wait`/`advance`, scripted actions, a stage that advances past the
  deadline and blocks on an Event).
- B4: P-2.2, an exit while idle and one during a tick start the next tick at once, as a forge pass with
  `leg_exits`; P-2.6, heartbeat bytes unchanged while `FakeClock`'s stamp moved (no mtime).
- B5: D8, the runner returns before each stage when the stop flag is set; D7, `request_stop` only sets that flag;
  P-2.8, a stop from the first of two stages leaves the second `not-started`, `run()` returns 0.
- B6: D10 step 3, causes `missing`, `unreadable`, `events-missing`, `events-unreadable`, decided on every tick;
  step 6, an `events-unreadable` rebuild writes the log anew; P-4.1, each cause alone on a non-forge-pass tick,
  and the next tick rebuilds nothing.
- B7: P-4.3, an example with one fleet and one non-fleet `resume_state.md`; `runs` holds exactly the first's fields.
- B8: P-5.1, no string constant but a docstring names `credentials` (the rule `credential_string_lines` applies
  to the e2e scenarios, restated for `fleet.py` and `fleet_keeper`).
- B9: P-UB-1..3 oracle, CI and `git diff --name-only origin/main...HEAD` lists no `src/hooks/` path and no UB-2 or
  UB-3 file.

No criterion was added. AC-2.7 and AC-5.2 were restated (spec-review C2, C3; DL-023).
