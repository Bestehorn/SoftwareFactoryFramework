# Design review, devops lane, iteration 02 (delta 4b7dc21..3a1c830)

## Prior findings

- B1 resolved. D2 now states `fleet_ownership` never raises: an `OSError`, `ValueError` or `RuntimeError` in any
  check fails that check, and a `PermissionError` from `Path.is_file` answers `no record` at check 4 and `no
  heartbeat` at check 8. Those three classes cover every exception the read path can raise. `PermissionError` is an
  `OSError`. `JSONDecodeError` is a `ValueError` and `RecursionError` a `RuntimeError`. The NUL character that
  `Path.resolve` rejects at check 7 raises `ValueError`. `hooklib._heartbeat_time` returns `None` for a non-string
  `beat_at` and catches the `ValueError` from `strptime`, so check 8 cannot raise a `TypeError`. The fleet path never
  reaches the `except Exception` branch of `hooks.dispatch`, which writes `lib.decision_log(..., "ABORTED", ...)`, so
  the "bounded by each gate's block counter" sentence in the Fail-direction bullet is now true. The unit row and the
  dispatcher row in Testing Strategy, and the AC-2.1 oracle "no `ABORTED` line under `PermissionError`", test it
  through the real dispatcher, which CI's `verify (tests)` job runs, with no human step. `gate_stop_failure` and
  `supervisor.judge` share the same non-raising function, and `scan` uses `lib.host_root_or_none()`. So the claim that
  the request is queued and judged as unreleased holds.
- C2: the reasoning is accurate. `src/hooks/MIGRATION.md` §3 says to bump "A release that changes the contract (state
  fields, gate vocabulary)", and a bump makes each live run's ack filename stop matching, so the run is blocked once
  (exit 2). `gate_issue_loop.CONTRACT_TEXT` names no release value. §3 and §3b hold FOLLOW on a `CONTRACT_VERSION`
  change while another registered run of the clone is live and not parked. DL-004 records the decision.
- C1 is routed. Residuals sends `FleetOwnership.reason` and the record's `keeper_id` in the gates' decision log to
  K1 #107, and the Operability "Logs" text did not change.

No new A or B finding. The delta adds no IaC and no deploy step, and no new runtime side effect beyond the read-only
checks it already had. Rollback stays a revert, and the e2e check stays the CI-run dispatcher suite.

CLEAN

READY (0 A, 0 B)
