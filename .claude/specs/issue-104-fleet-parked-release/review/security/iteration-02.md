# Security review — design iteration 02 (delta 4b7dc21..3a1c830) — issue #104

## Iteration-01 findings

- B1 resolved. D2 now says `fleet_ownership` never raises, and the Fail-direction bullet is restated as proposed. Each
  check is raise-free as written:
  - `hooklib.read_text` catches `OSError` and decodes with `errors="replace"`.
  - `RecursionError` is a `RuntimeError` and `UnicodeDecodeError` is a `ValueError` (venv check).
  - `_heartbeat_time` returns `None` for a non-string or unparseable `beat_at`.
  - Check 7's `ValueError`, `OSError` and `RuntimeError` are caught.
  - The dispatcher case asserts that no `ABORTED` line appears under `PermissionError` or a NUL `project`.
- C1 resolved. `gate_issue_loop.run` releases on `status_is_idle` and `is_substantive_escalation` with no outside
  check, so the new comparison is accurate.
- C2 resolved, with the sentence as proposed.
- C3 resolved: `fullmatch` is now used in D1, D2 check 3 and AC-3.2, and the path functions are tested with a
  newline-ended id. "Matches it in full (`Payload.session_id`)" is accurate, because `Payload.session_id` strips the
  value before `SESSION_ID_RE.match`.

No change opens a self-release path:
- AC-2.1 only narrows its premise to the releases that exist today.
- UB-3 now places PARKED before the no-claim release. Both allow, and the order matches D5.
- The P-UB2 oracle now pins that, with a valid record, the only release beyond the pre-change formula is PARKED with
  the fleet mode and a valid PARKED_ON.
- The delegation in `_phase_is_parked` changes no answer, and it feeds `live_unparked_runs`, not a Stop gate.
- `RESUME_REQUEST_SESSION_ID` is today's key.
- `host_root_or_none` has the dropped `_host_root`'s semantics.

### C1 — The `no session` row does not pin `fullmatch` at check 3, and check 4's no-raise guarantee depends on it
Severity: C
Location: design.md § Testing Strategy, hooklib units, the `fleet_ownership` row; § D2, check 3
Defect: The newline case is tested only at the path functions.
- Check 4 calls `fleet_record_path`. That function raises `FleetSessionIdError`, a `FleetError` outside the
  `OSError`, `ValueError` and `RuntimeError` that D2 catches. `fleet_ownership` therefore stays raise-free only while
  check 3 refuses every id the path function refuses.
- `SESSION_ID_RE.match` is today's idiom (`Payload.session_id`), and it accepts `"<id>\n"` (venv check: `match` true,
  `fullmatch` false).
- If check 3 were written with `match`, it would pass the unstripped id that `supervisor.judge` reads from a resume
  request. The resulting raise would end `supervisor.scan`, which has no handler (iteration 01, B1).
Proposed-edit: in the `fleet_ownership` row, after "asserting its reason (AC-5.1 to AC-5.3);" insert "the
`no session` row includes an id ending in a newline;".

### C2 — The `PermissionError` unit row reaches check 4 only, so check 8's `no heartbeat` is stated but not tested
Severity: C
Location: design.md § Testing Strategy, hooklib units, the `fleet_ownership` row; § D2, the paragraph after the table
Defect: D2 says a `PermissionError` answers `no heartbeat` at check 8, but neither test reaches check 8 under that
fault.
- The unit row "with `Path.is_file` raising `PermissionError` under the host root the reason is `no record`" stops at
  check 4, so the heartbeat's `is_file` is never called under the fault.
- The dispatcher `PermissionError` case also stops at check 4.
- A missing handler at check 8 would escape as the iteration-01 B1 raise. The heartbeat is shared by the whole host,
  so it would hit every parked leg there.
Proposed-edit: replace "with `Path.is_file` raising `PermissionError` under the host root the reason is `no record`;"
with "with `Path.is_file` raising `PermissionError` under the host root the reason is `no record`, and with it
raising only for the heartbeat's path, `no heartbeat`;".

Verdict: CLEAN (0 A, 0 B) — READY
