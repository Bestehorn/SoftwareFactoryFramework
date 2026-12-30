# Test architect - design iteration 01, issue #104

### B1 — The fleet fixture does not exclude today's releases
Severity: B
Location: design.md § Testing Strategy (gates called directly)
Defect: No fixture fields are stated; `hooklib.status_is_idle` is true for an empty Status, so the AC-1.1 exit 0 and AC-1.2 prose exit 2 hold today via IDLE.
Material-because: AC-1.1, AC-1.2 pass without the PARKED release.
Proposed-edit: Add to the Testing Strategy's first paragraph: "A fleet arena records `Status: IN_PROGRESS`, `AWAITING_USER: none`, `CURRENT_ISSUE: 104`, the fleet MODE, `Phase: PARKED`, `PARKED_ON: ci 123`, a live heartbeat and a valid record. Each positive case is asserted beside the same arena without its record; each negative case differs from it only in what it names."

### B2 — The unresolvable-root cause has no gate test off the real home
Severity: B
Location: design.md § Testing Strategy (gates called directly)
Defect: `Context(host_root=...)` cannot express an unresolvable root, and `host_root=None` falls back to `default_host_root()`, the real `~/.sff`.
Material-because: AC-2.1's host-root cause is untested at every gate.
Proposed-edit: Append to the issue-loop and no-idle-wait bullets: "The unresolvable-root cause passes no host root, makes `pathlib.Path.home` raise `RuntimeError`, and asserts `ctx.host_root is None`."

### B3 — Fleet-mode normalisation is tested on its negative side only
Severity: B
Location: design.md § Testing Strategy (`mode_is_fleet`); § Correctness Properties AC-2.2
Defect: Only `SINGLE_ISSUE`, `SINGLE_ISSUE_574`, `SINGLE_ISSUE_FLEET_2` are listed, so `mode == FLEET_MODE` with no trim, hyphen or case handling passes every planned test.
Material-because: AC-1.1 to AC-1.6 rest on the glossary's normalised fleet mode; AC-2.2 quantifies over "any other value that only starts with SINGLE_ISSUE".
Proposed-edit: Replace the `mode_is_fleet` bullet with: "`mode_is_fleet`, an exhaustive product as P-UB2 (no hook-suite module imports Hypothesis): every case x `_`/`-` per separator x padding of `SINGLE_ISSUE_FLEET` is true; `SINGLE_ISSUE` + each of `""`, `_574`, `_FLEET_2`, `FLEET`, `_FLEE` is false."

### B4 — The staleness bound is tested in one direction
Severity: B
Location: design.md § Testing Strategy (`fleet_ownership`); § Correctness Properties AC-5.2
Defect: One root per D2 row gives check 9 one stale beat; a one-sided `now - beat <= bound` passes it and releases a future beat.
Material-because: AC-5.2 with the glossary's "Live keeper ... in either direction".
Proposed-edit: Append to the `fleet_ownership` bullet: "Check 9 runs with `now` at `beat` minus and plus `FLEET_HEARTBEAT_STALE_SECONDS + 1`, both `stale heartbeat`, and at exactly the bound, both `owned`."

### B5 — The `runs/` rung marker case passes through the SESSION_ID rung
Severity: B
Location: design.md § Testing Strategy (Routing, AC-3.4)
Defect: `find_run_dir_by_session` finds `runs/<marker>/` by its `SESSION_ID:` line (as `seed_run` writes it), so an unrouted rung still yields the marker.
Material-because: AC-3.4 - the `resolve_run_dir` site goes untested.
Proposed-edit: Append to the Routing bullet: "The `runs/` rung's state has no `SESSION_ID:` line and no registry entry. Each assertion compares whole values (`RUN_ID: <marker>`, `state_dir` `runs/<marker>/`)."

### B6 — Nothing shows `gate_stop_failure` takes its directory from hooklib
Severity: B
Location: design.md § Testing Strategy (source pin); § Correctness Properties AC-3.5
Defect: The pin skips `gate_stop_failure.py`, and `requests_dir == resume_requests_dir(agent_state_dir(p))` holds for today's hand-built path too.
Material-because: AC-3.5 passes unrouted.
Proposed-edit: Replace the AC-3.5 oracle with: "with `hooklib.resume_requests_dir` returning a marker directory, `gate_stop_failure.run` on an unreleased claimed run writes under it and `supervisor.requests_dir(p)` returns it."

### B7 — AC-3.1's no-environment-variable clause has no test
Severity: B
Location: design.md § Testing Strategy (hooklib units)
Defect: No planned test fails if the host-root lookup consults an environment variable.
Material-because: AC-3.1 ("no code of this change SHALL read or set an environment variable for it").
Proposed-edit: Append: "An `ast` pin finds no `environ`, `getenv` or `putenv` name or attribute in `default_host_root`, `Context.host_root` or `supervisor._host_root`."

### B8 — UB-9 covers one gate, two of three conditions, no write
Severity: B
Location: design.md § Testing Strategy (`test_no_idle_wait.py`); § Correctness Properties UB-9
Defect: Only no-idle-wait is checked, no case has fleet mode and a valid PARKED_ON at a non-PARKED Phase, and nothing checks the host root stays as seeded.
Material-because: UB-9.
Proposed-edit: Replace the UB-9 sentence with: "Through `hooks.dispatch`, `fleet_ownership` replaced by a recorder (a raising one cannot fail: `dispatch` turns a gate exception into exit 2), runs failing one field test each - `SINGLE_ISSUE`/`PARKED`/`ci 1`, fleet/`FIX`/`ci 1`, fleet/`PARKED`/`none` - leave it empty. After every dispatcher case the host root holds only the test's files."

### B9 — AC-4.2's oracle contradicts the regex
Severity: B
Location: design.md § Correctness Properties AC-4.2
Defect: "the six forms, each matched by `PARKED_ON_RE`" cannot pass: §5 writes `ci <run>`, which D3 refuses by construction (AC-5.4).
Material-because: AC-4.2 - red for a reason the change cannot remove.
Proposed-edit: Replace the AC-4.2 oracle with: "§5's PARKED_ON row holds the six forms verbatim; each, `<run>` and `<PR>` replaced by `12`, matches `PARKED_ON_RE`; the four numbered forms as written do not."

### C (never gating)
- C1 AC-1.3: add the leg without `workflow_state.md` exiting 0 (pins placement before `owned_workflow_missing`).
- C2 P-UB2 second pass: every input, oracle "pre-change formula, or true for PARKED + fleet + `ci 1`".
- C3 Glossary "exactly `ci <n>`" vs the table's varied inner spacing: restate one.
- C4 UB-10 oracle: `test_fail_closed_missing_library_blocks` and the pin's exclusions.
- C5 UB-7: add `CLAIMING_MODE_RE.match("SINGLE_ISSUE_FLEET")`.
- C6 Name the helpers gaining `host_root`: `Arena.ctx`, `context`, `decide`, `fail`, `stop`.
- C7 AC-2.1: spec-stop and session-verdict over all causes, not one.
- C8 Tasks: stub new names before red; `red_for_right_reason.judge` accepts an `AttributeError` red.

### Coverage
| Criterion | Planned test | Kind | Status |
|---|---|---|---|
| AC-1.1 | issue loop | example | GAP B1 |
| AC-1.2 | session verdict | example | GAP B1 |
| AC-1.3 | spec stop + twin | example | OK |
| AC-1.4 | no idle wait | example | OK |
| AC-1.5 | `hooks.dispatch` | dispatcher | OK |
| AC-1.6 | stop failure, `judge` | example | OK |
| AC-2.1 | causes per gate | example | GAP B2 |
| AC-2.2 | `mode_is_fleet` | example | GAP B3 |
| AC-2.3 | P-UB2, `judge` | exhaustive | OK |
| AC-3.1 | injection | example | GAP B7 |
| AC-3.2 | layout, raise | example | OK |
| AC-3.3 | `session_run_id` | example | OK |
| AC-3.4 | marker, pin | marker | GAP B5 |
| AC-3.5 | equality, pin | example | GAP B6 |
| AC-4.1 | §5 text | text | OK |
| AC-4.2 | §5 text | text | GAP B9 |
| AC-4.3 | §5 text | text | OK |
| AC-5.1 | dispatch, D2 | dispatcher | OK |
| AC-5.2 | dispatch, D2 | dispatcher | GAP B4 |
| AC-5.3 | dispatch, D2 | dispatcher | OK |
| AC-5.4 | dispatch, table | dispatcher | OK |
| AC-5.5 | dispatch | dispatcher | OK |
| AC-5.6 | dispatch | dispatcher | OK |
| UB-1 | existing | existing | OK |
| UB-2 | P-UB2 | exhaustive | OK |
| UB-3 | precedence | example | OK |
| UB-4 | QUEUED fleet | example | OK |
| UB-5 | existing, marker | example | OK |
| UB-6 | follow_e2e | existing | OK |
| UB-7 | mode predicates | example | OK |
| UB-8 | AC-5.5, AC-5.6 | dispatcher | OK |
| UB-9 | no idle wait | example | GAP B8 |
| UB-10 | source | source | OK |
| UB-11 | literal paths | example | OK |

24 OK, 10 GAP.

NOT-TEST-READY (0 A, 9 B)
