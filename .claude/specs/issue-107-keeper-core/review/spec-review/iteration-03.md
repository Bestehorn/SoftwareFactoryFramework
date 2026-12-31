# Spec review - design iteration 03 (delta 3efbb6d..af6efb5) - issue #107 (lane spec-review)

Iteration-02 findings, re-judged against af6efb5:
- C1 applied: D7 `beat_at` is `clock.utc_stamp()`, answered by `hooklib.utc_stamp()` in `SystemClock`. This agrees
  with D7's `SystemClock` sentence, and P-2.6's heartbeat-bytes oracle can now fail (DL-024).
- C2 applied to P-2.2. C3 applied to D10 step 6 (DL-025 supersedes DL-020). C4 applied to the Testing Strategy.
- C5 applied, widened to the event log (DL-027). This is correct: D10 step 4 calls the forge on every rebuild, and
  a failed call stops the project before steps 5 and 6.
- C6 applied: P-5.2 matches D3's candidate order and its "directory / every candidate" message. D1 applied.
- None of the changes adds an AC id or a requirement.

Code and documentation claims checked:
- `hooklib.utc_stamp()` takes no argument and formats with `HEARTBEAT_FORMAT`.
- `hooklib.write_json_atomic` writes a `NamedTemporaryFile` beside the path, calls `os.replace`, removes the
  temporary file on failure and answers False on `OSError`. So P-3.2's non-empty `heartbeat.json` directory makes it
  answer False. Note: it dumps with `indent=2` (see C2).
- `test_framework_root.refuse_reading` exists and patches `Path.read_bytes` for one path.
- These quotes are verbatim: `os.replace` "If dst is a non-empty directory, OSError will be raised", and
  `Event.wait` "If the internal flag is true on entry, return immediately".
- D14 `status` reads the three condition files, so P-2.7's "conditions exactly that file's" holds.
- D3 has `InstalledHooks(directory, ...)`.

### C1 - P-2.6's new post-release oracle fails under the safe mode its own ticks enter
Severity: C
Location: design.md § Correctness Properties P-2.6
Defect: The abandoned tick and the skipped ticks are all failing (D9). P-2.6 needs at least two skipped ticks to
show "one interval apart", so the failing streak reaches the default `enter_after` of three (D4) before the
release. D9 then holds `act` and `admit` stages. The new oracle "the first tick after the release runs both stages"
therefore holds only if both fake stages are `observe`, and P-2.6 does not say so.
Material-because: a test built with `act` fake stages and the default config goes red against a correct keeper, so
P-2.6 cannot serve as AC-2.6's test as written.
Proposed-edit: append to P-2.6's property: "both fake stages are `observe` stages, so the safe mode that the
abandoned and skipped ticks reach at the default `enter_after` holds neither (D9)".

### C2 - D10 step 6's "as `hooklib.write_json_atomic` writes" points at a function that writes indented JSON
Severity: C
Location: design.md § D10 step 6
Defect: `write_json_atomic` calls `json.dump(..., indent=2)`. If the replacement calls it, the one record spans
several lines. A JSON Lines reader skips every one of those lines ("a reader skips a line that is not a JSON
object"), and the step's own "as one line" no longer holds.
Material-because: wrong-behaviour. The replaced log would hold no readable `rebuilt` record. P-4.1's
exactly-one-record oracle catches this only after the implementation is written.
Proposed-edit: replace "(as `hooklib.write_json_atomic` writes) with a log holding that one record" with "(the
temporary-file technique of `hooklib.write_json_atomic`, not the function, which writes indented JSON) with a log
holding that one record as one line".

### D
- D1: design.md § D9, last paragraph: "With every cache and log present" leaves out the unreadable case that the
  previous sentence names. Restate as "With every cache and log present and readable".

### Residuals
- Iteration 01's residual about promotion mapping `test_fleet_keeper.py` stands, unchanged.

Counts: 0 A, 0 B, 2 C, 1 D.
Verdict: READY
