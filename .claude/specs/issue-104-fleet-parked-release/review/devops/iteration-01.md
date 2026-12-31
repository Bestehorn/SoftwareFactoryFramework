# Design review, devops lane, iteration 01

### B1 — An unreadable host-root directory aborts every Stop gate, uncounted, instead of leaving PARKED unreleased
Severity: B
Location: design.md § D2 (the read sentence; checks 4 and 8), § Security Considerations "Fail direction"
Defect: D2 reads the record and the heartbeat "as `_registry_entries` does", whose `Path.is_file()` call is
unguarded, and `Path.is_file` propagates permission errors ("other errors (such as permission errors) are
propagated", docs.python.org/3.9/library/pathlib.html, `Path.is_file`). A `PermissionError` under
`<host root>/fleet/` therefore escapes `fleet_ownership`, `release_kind` and each Stop gate, and `hooks.dispatch`
answers `ABORTED` for every gate that reaches the check (the `except Exception` branch of `dispatch`) before any
gate bumps its block counter, so the at-cap escape never arrives.
Material-because: AC-2.1 — for an ownership record that is not valid the session-verdict gate must leave the run to
the brake and the spec-stop gate apply its own rules, whereas the abort refuses in every gate with no counter, so a
headless leg (§6.1 proven) can wedge; the design's own "bounded by each gate's block counter" is false as written.
Proposed-edit: in D2 replace "a `ValueError` (its `JSONDecodeError`, docs.python.org/3.9/library/json.html) or
`RecursionError` reads as no file, as `_registry_entries` does." with "a `ValueError` (its `JSONDecodeError`,
docs.python.org/3.9/library/json.html) or `RecursionError` reads as no file. `Path.is_file` propagates permission
errors (docs.python.org/3.9/library/pathlib.html, `Path.is_file`), so every presence test under the host root catches
`OSError`, as `_mtime` does: check 4 then answers `no record` and check 8 `no heartbeat`. `fleet_ownership` raises
nothing, so a fleet leg never reaches the dispatcher's uncounted `ABORTED` refusal." In Testing Strategy, the
`fleet_ownership` bullet, append: "; with `Path.is_file` replaced by one raising `PermissionError` for paths under the
host root, the reason is `no record`, and the AC-5.3 dispatcher arena under the same replacement exits 2 with no
`ABORTED` line in its decision log."

### C1 — The ownership reason reaches no log
Severity: C
Location: design.md § D2 (`FleetOwnership.reason`), § D5 (the `None` row), § Operability "Logs"
Defect: `FleetOwnership.reason` is read only by the unit tests: a fleet-mode PARKED run refused for `no host root`,
`malformed record`, `stale heartbeat`, `other keeper` or `other project` is logged exactly like any unreleased run,
and the PARKED `ALLOW` line names no `keeper_id`, so the decision log cannot tell which check failed or correlate a
gate's release with the keeper that owned the leg.
Proposed-edit: in Operability "Logs" replace "a PARKED that does not release is logged as that gate's decision for an
unreleased run." with "a PARKED whose three field tests hold but whose ownership fails is logged as that gate's
decision for an unreleased run with ` fleet=<reason>` appended to its detail; the PARKED `ALLOW` also names the
record's `keeper_id`." If the conductor reads this as a new mechanism, it is a Residual for K1 #107.

### C2 — The CONTRACT_VERSION decision does not answer MIGRATION.md §3
Severity: C
Location: design.md § Operability "Compatibility"
Defect: `src/hooks/MIGRATION.md` §3 says "A release that changes the contract (state fields, gate vocabulary) bumps
`CONTRACT_VERSION`", and this change adds a state field (`PARKED_ON`) and a release value; the design's reason ("no
text the brake hands out changes") is true (`gate_issue_loop.CONTRACT_TEXT` names no release value) but does not say
why that clause does not apply, which the promoting release's notes will need.
Proposed-edit: replace "`CONTRACT_VERSION` is unchanged: no text the brake hands out changes." with
"`CONTRACT_VERSION` is unchanged: the handshake re-delivers `gate_issue_loop.CONTRACT_TEXT`, which names no release
value and does not change, and the new field and release apply only to a fleet leg, which no live run is before
K1 #107 starts one; a bump would refuse every live run once and hold FOLLOW (`MIGRATION.md` §3, §3b) for no new
text."

NOT-CLEAN (0 A, 1 B)

NOT-READY (0 A, 1 B)
