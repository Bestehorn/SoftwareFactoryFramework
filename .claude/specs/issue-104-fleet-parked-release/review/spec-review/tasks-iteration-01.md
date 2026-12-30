# Tasks review iteration 01 — spec-review lane — issue #104 (tier M)

Reviewed: `tasks.md` at 33f36c8 against the frozen `requirements.md`, `design.md` and
`.claude/specs/_workflow/phases/spec-phase-tasks.md`.

## A — Execution blockers

None.

## B — Untested criteria or failing waves

None.

## C — Clarifications / risks

### C1 — The source pin's string-constant check meets `supervisor.py`'s module docstring
Severity: C
Location: tasks.md § Wave 1, task 1.1 ("the source pin"), with task 1.6
Defect: The module docstring of `src/hooks/supervisor.py` contains the text
`<agent root>/.resume-requests/<run-id>.json`. If the pin checks for that text inside every `ast.Constant`,
it hits the docstring, which is how `test_framework_follow.py` `claude_literals` matches but without that
helper's docstring exclusion. Task 1.6 does not touch the docstring, so Wave 1's green run fails on text that
no task edits.
Material-because: wrong-behaviour (a Wave 1 green failure that no IMPL task's text resolves).
Proposed-edit: in 1.1 replace "the source pin;" with "the source pin, string constants matched with
docstrings excluded as `test_framework_follow.py` `claude_literals` excludes them;".

### C2 — The value of `FLEET_TICK_DEADLINE_SECONDS` has no named source
Severity: C
Location: tasks.md § Wave 0, task 0.1 ("the constants of D1 to D4 and D7 with their design values")
Defect: design D2 defines `FLEET_TICK_DEADLINE_SECONDS` only as "the tick deadline of the design report
(§2, Tick)". Neither design.md nor requirements.md names the report file; only `prompt.md` does. No test
pins the value, because every AC-5.2 row uses `FLEET_HEARTBEAT_STALE_SECONDS` symbolically. A wrong value
would pass every wave and change the staleness bound the keeper (K1 #107) imports.
Material-because: wrong-behaviour (the live-keeper bound of the Glossary would be set unchecked).
Proposed-edit: in 0.1, after "with their design values" insert "(`FLEET_TICK_DEADLINE_SECONDS`: the Tick
deadline of `docs/reports/fleet-keeper-design-2026-12-04.md` §2)".

### C3 — No TEST task's `Validates` traces AC-3.1's `hooks.dispatch` clause
Severity: C
Location: tasks.md § Wave 3, task 3.2 `Validates`; § Coverage row AC-3.1
Defect: AC-3.1 requires `hooks.dispatch` to accept a host root that replaces the default. Task 1.1 is the only
TEST task that names AC-3.1, and it tests `Context` only. The dispatch clause is exercised by the
`hooks.dispatch(..., host_root=host)` rows of 3.2, but 3.2's `Validates` leaves AC-3.1 out. As a result the
Coverage row credits IMPL 3.11 with no TEST task of its own wave for AC-3.1.
Material-because: traceability (the coverage table misstates where AC-3.1's dispatch clause is tested).
Proposed-edit: in 3.2 `Validates` insert "AC-3.1," after "AC-2.1,". Change the Coverage row
"| AC-3.1 | 1.1 | 1.3, 3.11 |" to "| AC-3.1 | 1.1, 3.2 | 1.3, 3.11 |".

## D — Minor nits

### D1 — Task 1.3 builds what AC-3.5 and UB-11 need but traces neither
Severity: D
Location: tasks.md § Wave 1, task 1.3 `Validates`; § Coverage rows AC-3.5 and UB-11
Defect: 1.3 implements `agent_state_dir` and `resume_requests_dir`, the hooklib functions that AC-3.5 names.
The literal-path row of 1.2 (UB-11) passes only through them. Yet 1.3's `Validates` lists neither id, and the
Coverage rows name only 1.5 and 1.6 (AC-3.5) and 1.6 (UB-11) as IMPL.
Proposed-edit: append ", AC-3.5, UB-11" to 1.3's `Validates`. Change "| AC-3.5 | 1.1, 1.2 | 1.5, 1.6 |" to
"| AC-3.5 | 1.1, 1.2 | 1.3, 1.5, 1.6 |". Change "| UB-11 | 1.2 | 1.6 |" to "| UB-11 | 1.2 | 1.3, 1.6 |".

Verdict: READY — CLEAN (0 A, 0 B; 3 C, 1 D)
