# Test architect - tasks iteration 01, issue #104

### B1 — task 1.1's whole-value oracle for the registry's `state_dir` contradicts UB-5
Severity: B
Location: tasks.md § Wave 1, 1.1 (Routing), which takes the Routing oracle of design.md § Testing Strategy
Defect: 1.1 takes the design's oracle that compares the registry's `state_dir` whole as `runs/<marker>`, while
`gate_session_register._upsert_registry` writes `state_dir + "/"`, so a 1.4 that keeps today's value leaves the row red,
and the only way to green drops the slash, which no `src/hooks/tests` row pins.
Material-because: UB-5 (the registry entry's `state_dir` SHALL CONTINUE TO be what it is today) — regression.
Proposed-edit: In 1.1, after "whole-value assertions", insert "(the seeded lines `RUN_ID: <marker>` and
`STATE_DIR: runs/<marker>`; the registry's `run_id` `<marker>` and `state_dir` `runs/<marker>/`, today's trailing
slash kept)".

### C1 — no row reads the host root when none is injected
Severity: C
Location: tasks.md § Wave 1, 1.1 (`host_root_or_none`, `Context.host_root`)
Defect: The rows read `host_root_or_none()` and `Context.host_root` only with `Path.home` raising, and every gate row
injects a root, so a `host_root_or_none` that always returns `None` passes every task's rows while no un-injected Stop
dispatch (`kiro_hooks.main`, the command line) and no `supervisor.scan` can ever release PARKED.
Proposed-edit: In 1.1, after "`Context(host_root=X)`", insert "; with `Path.home` replaced by a function returning
`tmp_path`, `host_root_or_none()` and the `host_root` of a `Context` given none both equal `tmp_path / ".sff"`".

### C2 — the staleness bound's definition has no row
Severity: C
Location: tasks.md § Wave 2, 2.1 (`fleet_ownership`, check 9)
Defect: Check 9's rows use `FLEET_HEARTBEAT_STALE_SECONDS` by name and Wave 0 sets its value, so no row ties it to
twice `FLEET_TICK_DEADLINE_SECONDS` (glossary, Live keeper) and a wrong multiplier passes.
Proposed-edit: In 2.1, after "check 9 at and past the bound either way", insert "; `FLEET_HEARTBEAT_STALE_SECONDS`
equals `2 * FLEET_TICK_DEADLINE_SECONDS`".

### C3 — the source pin's string test is unstated, and a containment test cannot go green
Severity: C
Location: tasks.md § Wave 1, 1.1 (the source pin)
Defect: `supervisor.py`'s module docstring holds `<agent root>/.resume-requests/<run-id>.json` and no IMPL task edits
it, so a pin that tests containment instead of equality stays red after 1.6.
Proposed-edit: In 1.1, replace "the source pin;" with "the source pin, its string test an `ast.Constant` whose value
equals `"agent-state"` or `".resume-requests"`;".

### C4 — 3.11's AC-3.1 claim has no TEST task in Wave 3
Severity: C
Location: tasks.md § Wave 3, 3.2 and 3.11; § Coverage, the AC-3.1 row
Defect: 3.11 validates AC-3.1 (`hooks.dispatch` passes its `host_root` to `Context`), and only 3.2's dispatcher rows
fail without it, but 3.2 does not list AC-3.1 and the Coverage row names 1.1 alone.
Proposed-edit: Add AC-3.1 to 3.2's `Validates:`; in § Coverage make the AC-3.1 row's TEST cell "1.1, 3.2".

### D1 — two Coverage IMPL cells omit the gate IMPLs
Severity: D
Location: tasks.md § Coverage, rows "AC-5.1 to AC-5.4" and "AC-5.5, AC-5.6, UB-8, UB-9"
Defect: The exit-0 controls of 3.2's dispatcher rows go green only with 3.5 to 3.9 and 3.11, which both cells omit.
Proposed-edit: Make the IMPL cell of both rows "2.3, 3.5 to 3.9, 3.11".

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
| AC-3.1 | 1.1 (3.2 per C4) | COVERED |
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
| UB-5 | 1.1 (registry oracle per B1) | COVERED |
| UB-6 | 2.1: existing PARKED cases of `test_framework_follow.py`, `test_framework_follow_e2e.py` in Wave 2's green run of `src/hooks/tests` | COVERED |
| UB-7 | 2.1 | COVERED |
| UB-8 | 3.2; F.1 | COVERED |
| UB-9 | 3.2; F.1 | COVERED |
| UB-10 | 1.1, 3.1 | COVERED |
| UB-11 | 1.2 | COVERED |

34 COVERED, 0 GAP.

NOT-TEST-READY (0 A, 1 B)
