# Test architect - tasks iteration 02 (delta), issue #104

### C1 — design's Routing parenthetical still reads `state_dir` `runs/<marker>`, which 1.1 now contradicts
Severity: C
Location: design.md § Testing Strategy, hooklib units, Routing (the fix site of tasks-iteration-01 B1)
Defect: The design's "each assertion compares whole values (`RUN_ID: <marker>`, `state_dir` `runs/<marker>`)" still
reads as the registry's value, while tasks 1.1 now expects the registry's `state_dir` `runs/<marker>/`, and the tasks
preamble sends every TEST author to that design section.
Proposed-edit: In design.md Routing, replace "(`RUN_ID: <marker>`, `state_dir` `runs/<marker>`)" with "(`RUN_ID:
<marker>`, `STATE_DIR: runs/<marker>`, the registry's `state_dir` `runs/<marker>/`)". If the design is left as it is,
in tasks.md 1.1 after "kept)" insert "; design § Testing Strategy's `state_dir` `runs/<marker>` is the seeded line".

### D1 — the red-run rule names only today's-behaviour rows, and 2.1's new constant row passes in red
Severity: D
Location: tasks.md § Every wave, "Red for the right reason"; § Wave 2, 2.1
Defect: 0.1 sets the constants to their design values, so 2.1's row `FLEET_HEARTBEAT_STALE_SECONDS` equals
`2 * FLEET_TICK_DEADLINE_SECONDS` passes in Wave 2's red run, which the rule's wording does not cover.
Proposed-edit: Replace "Rows that pin today's behaviour pass in a valid red run." with "Rows that pin today's
behaviour or a constant Wave 0 sets pass in a valid red run."

### Closure of iteration 01

| Prior | Status | What makes the row fail |
|---|---|---|
| B1 | CLOSED | `gate_session_register.run` seeds `STATE_DIR: {state_dir}` from `state_dir = f"runs/{run_id}"`, and `_upsert_registry` writes `"state_dir": state_dir + "/"`; 1.1 expects exactly these. Today's `run_id = sid[:8]` ignores the replaced `session_run_id`, so the row is red until 1.4, and a 1.4 that drops the slash turns it red |
| C1 | LANDED | a `host_root_or_none` that always answers `None` (the 0.1 stub) fails the `tmp_path / ".sff"` row |
| C2 | LANDED | any multiplier other than 2 fails the row |
| C3 | LANDED | equality. The row is red today: `hooks._selftest_checks`, `hooks._selftest_session_verdict` and `supervisor.requests_dir` build paths from the constant `"agent-state"`; it goes green after 1.5 and 1.6. The `supervisor.py` module docstring holds `.resume-requests` only inside a longer string, so equality does not match it. `claude_literals` excludes function and class docstrings, not a module's, and under equality that is harmless |
| C4 | LANDED | a `hooks.dispatch` that drops `host_root` leaves `Context` on `host_root_or_none()`, the real home, which lacks the arena's record, so 3.2's AC-1.5 exit-0 case exits 2 |
| D1 | LANDED | both IMPL cells read "2.3, 3.5 to 3.9, 3.11" |
| 0.1 pointer | IN PLACE | `docs/reports/fleet-keeper-design-2026-12-04.md` § 2, the Tick row, states the internal deadline |
| spec-review D1 | LANDED | 1.3 validates AC-3.5 and UB-11. The Coverage IMPL cells for AC-3.5 and UB-11 name 1.3. 1.6's `requests_dir` needs 1.3's `resume_requests_dir` for the UB-11 literal-path row |

### Coverage
| Id | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | 3.1 | COVERED |
| AC-1.2 | 3.2 | COVERED |
| AC-1.3 | 3.1 | COVERED |
| AC-1.4 | 3.3 | COVERED |
| AC-1.5 | 3.2; F.1 | COVERED |
| AC-1.6 | 2.1, 3.4 | COVERED |
| AC-2.1 | 3.1, 3.2, 3.3, 3.4 | COVERED |
| AC-2.2 | 2.1 | COVERED |
| AC-2.3 | 2.1, 3.4 | COVERED |
| AC-3.1 | 1.1, 3.2 | COVERED |
| AC-3.2 | 1.1 | COVERED |
| AC-3.3 | 1.1 | COVERED |
| AC-3.4 | 1.1 | COVERED |
| AC-3.5 | 1.1, 1.2 | COVERED |
| AC-4.1 | 2.2 | COVERED |
| AC-4.2 | 2.2 | COVERED |
| AC-4.3 | 2.2 | COVERED |
| AC-5.1 | 2.1, 3.2; F.1 | COVERED |
| AC-5.2 | 2.1, 3.2; F.1 | COVERED |
| AC-5.3 | 2.1, 3.2; F.1 | COVERED |
| AC-5.4 | 2.1, 3.2; F.1 | COVERED |
| AC-5.5 | 3.2; F.1 | COVERED |
| AC-5.6 | 3.2; F.1 | COVERED |
| UB-1 | 0.1 green run; 3.1 to 3.4 | COVERED |
| UB-2 | 2.1 | COVERED |
| UB-3 | 2.1, 3.1 | COVERED |
| UB-4 | 3.1 | COVERED |
| UB-5 | 1.1 (seeded `STATE_DIR: runs/<marker>`, registry `state_dir` `runs/<marker>/`) | COVERED |
| UB-6 | 2.1: unchanged PARKED cases of `test_framework_follow.py`, `test_framework_follow_e2e.py` in Wave 2's green run | COVERED |
| UB-7 | 2.1 | COVERED |
| UB-8 | 3.2; F.1 | COVERED |
| UB-9 | 3.2; F.1 | COVERED |
| UB-10 | 1.1, 3.1 | COVERED |
| UB-11 | 1.2 | COVERED |

34 COVERED, 0 GAP.

TEST-READY (0 A, 0 B; 1 C, 1 D)
