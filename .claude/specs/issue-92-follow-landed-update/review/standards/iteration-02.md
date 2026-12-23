# Standards review — issue #92 design, iteration 02 (delta)

## Iteration-01 findings

- ST1-1 (B) — RESOLVED. The design.md § D1 bullet "Breaking change (design-principles.md 3)" names the `ValueError` on unpacking and both callers. § Operability "Rollback" carries the project-gate sentence. Both callers unpack the pair today: `gate_issue_loop.run` (`ref, trunk_version = stale`) and `gate_reinject.run` (`ref, version = stale`).
- ST1-2 (B) — RESOLVED. AC-3.3 and D4 "Live" no longer read the registry `status`, and `REGISTRY_ACTIVE` is gone. AC-3.4 and D4 "Parked" go through `hooklib.run_is_released(status, phase, awaiting, mode)`, whose parameter names match the D4 call. The seed in `gate_session_register.py` writes `Status: NOT_STARTED`. `status_is_idle` (`IDLE_STATUSES`) releases that value, so a seeded chat session reads as parked. § Correctness Properties AC-3.2 to AC-3.5 covers `starting` with `IN_PROGRESS` (holds), `NOT_STARTED` (does not hold), and loop versus single-issue `HANDED_OFF`.
- ST1-3 (C) — RESOLVED. D1 step 3 adds `_git_bytes` ("`_git` and its signature are unchanged"), and D3 sends every verdict call through it.
- ST1-4 (C) — RESOLVED. D8 "Value" makes every key and value field name, including `marker`, `key` and `result`, a module constant.
- ST1-5 (C) — RESOLVED. D1 step 2 and D6 steps 1 and 3 pass arguments by name. D6's `ctx.log(HOOK, ...)` stays positional, as does every `ctx.log` call in `gate_issue_loop.py` and `gate_reinject.py`, so it follows the established form.
- ST1-6 (C) — RESOLVED. D4 "Live" states that it departs from run-identity.md §1 for this check only, and that lock reclaim keeps §1. D4 "Parked" ties `PARKED` to #104 and to run-identity.md §5.
- ST1-7 (C) — RESOLVED as to the sentinel. A failed verdict call now gives the explicit `UNCHECKED` verdict instead of an empty `paths`. How it was resolved raises ST2-1.
- ST1-8 (C) — RESOLVED. D4 "State files" and § Files: `declared_run_dir(*, state_dir)` holds `resolve_run_dir`'s rule (`RUNS_RELATIVE_RE`, no `..`, trailing `/` removed, else `""`), and `resolve_run_dir` calls it.
- ST1-9 (D) — OPEN, does not gate. In DL-005 to DL-009, each `Decision` field is still two or three sentences (agent-state-convention.md §2, entry schema).
- ST1-10 (D) — RESOLVED. The D3 and D4 code blocks hold one constant per line.

## New findings

### ST2-1 — UNCHECKED, a fifth verdict that refuses no stop, has no decision record, and the texts still say four verdicts
Severity: B
Location: design.md § D3 (the `UNCHECKED` constant and the paragraph after the four checks); § Overview; § D10, table row `src/hooks/MIGRATION.md` §3b; decisions/decision-log.md
Defect: The revision replaces iteration 1's "If either call fails, the verdict is BLOCKED with no path" with a new `UNCHECKED` verdict that offers no move and refuses no stop. Under AC-2.3, BLOCKED refuses the stop. No entry from DL-005 to DL-010 records this choice: DL-009's driver lists ST1-3, not ST1-7, and no entry names `UNCHECKED`. § Overview ("one of four verdicts") and the D10 §3b row ("the four verdicts") still say there are four, so the shipped `src/hooks/MIGRATION.md` §3b would document four verdicts while the code returns five.
Material-because: unmaintainable-by-rule agent-state-convention.md §2 rule 4 (an entry is owed for "a design choice between alternatives") and post-activity.md 4 (docs must not deviate from the implementation).
Proposed-edit: design.md § Overview: replace "turns a stale answer into one of four verdicts." with "turns a stale answer into one of four verdicts, or UNCHECKED when a verdict git call fails." § D10, row `src/hooks/MIGRATION.md` §3b: replace "the four verdicts, in a main checkout only" with "the four verdicts, and UNCHECKED, which refuses no stop, in a main checkout only". Append DL-011 to decisions/decision-log.md, phase DESIGN. Decision: a verdict git call that fails gives UNCHECKED, which offers no move and refuses no stop. Driver: ST1-7 (C). Alternatives considered: BLOCKED with no path (iteration 1), which refuses a stop over a check that never ran; ST1-7's `checked` field on BLOCKED, which keeps that refusal. Evidence: review/standards/iteration-01.md#ST1-7; design.md § D3. Supersedes: none. Artifacts touched: design.md (D3, D6, D10).

NOT-CLEAN (0 A, 1 B)
