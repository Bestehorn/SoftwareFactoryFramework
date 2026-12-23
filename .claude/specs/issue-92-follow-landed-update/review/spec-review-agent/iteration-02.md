# Spec review — issue #92, iteration 02 (spec-review-agent: completeness and consistency, delta)

## Disposition of iteration 01

| Finding | State | Evidence |
|---|---|---|
| SR1-1 | RESOLVED | requirements.md AC-3.3 "Its registry `status` SHALL NOT be read"; design.md § D4 "Live"; § Correctness Properties AC-3.2 to AC-3.5 (other run's `status` is `starting`); § End-to-end check scenario 2 (`status: starting`); DL-007. Loop runs such as `d064c438` now hold. The spec-conductor half of its Material-because persists by a different cause, raised as SR2-1. |
| SR1-2 | RESOLVED | § D4 "Where" (each host of `CLAUDE` and `KIRO`); requirements.md § Glossary "Registered run"; the dual-project bullet is gone from § Residuals; § Correctness Properties "a run in the other host's registry". |
| SR1-3 | RESOLVED | AC-3.4 and § D4 "Parked" read `run_is_released` with `MODE` ("A loop run at `HANDED_OFF` is therefore not parked"); Correctness "Holding: a loop-mode `Phase: HANDED_OFF`". |
| SR1-4 | RESOLVED | Closed by `--no-overwrite-ignore` instead of a residual: AC-2.2, § D5 third bullet, DL-009. |
| SR1-5 | RESOLVED | § Correctness Properties AC-2.1 (staged and modified untouched paths, command exits 0, both remain); § D5 last bullet (`git-read-tree` "Two Tree Merge"). |
| SR1-6 | RESOLVED | § D1 step 3: `_git_bytes`, "`_git` and its signature are unchanged". |
| SR1-7 | RESOLVED | § Operability "Cost", last sentence. |
| SR1-8 | RESOLVED | § End-to-end check, fixture bullet "The baseline". |
| SR1-9 | RESOLVED | AC-2.3 "the stop of a run that has claimed unfinished work". |
| SR1-10 | RESOLVED | AC-4.4 "the report SHALL also tell the agent to search …". |
| SR1-11 | RESOLVED | AC-3.6 "one decision-log line per Stop event". |

## New findings

### SR2-1 — A standalone spec-conductor run reads as parked while it works
Severity: B
Location: requirements.md § AC-3.3, AC-3.4; design.md § D4 "State files", "Parked"; § Correctness Properties AC-3.2 to AC-3.5
Defect: Parked reads `run_is_released` over the run directory's `resume_state.md` only, but a spec-conductor run (a main-session run, registered like every session by `gate_session_register`) keeps its `Status` and `Phase` in `<config dir>/agent-state/spec-conductor/workflow_state.md` (`clients/claude/agents/spec-conductor.md` "State:" line and § The phase state machine: "Persist `Phase:` to `workflow_state.md` after every transition; on launch read it and resume if `Status: IN_PROGRESS`"), the file `hooklib.resolve_owned_state_file` falls back to and `gate_spec_stop` judges. Its `resume_state.md` keeps the seeded `Status: NOT_STARTED` (`gate_session_register.run`; run-identity.md §3), which `status_is_idle` releases, so a spec run at IMPLEMENT is parked from its first minute; the `workflow_state.md` whose mtime AC-3.3 counts is the run directory's seeded copy, which that run never writes.
Material-because: issue AC-3 (prompt.md: the fast-forward happens "only while no registered run on the machine is active, or all are parked"; parked per DL-003 = finished, handed off, waiting on the operator, or `Phase: PARKED`) is not met: wrong-behaviour, a contract change gets FOLLOW and the checkout's hooks change under a working spec run, the direction § D4 "The window" itself calls harmful.
Proposed-edit: append to AC-3.4: "The spec workflow's own state, `<config dir>/agent-state/spec-conductor/workflow_state.md` (the fallback of `hooklib.resolve_owned_state_file`), SHALL hold as one run, `spec-conductor`, while `run_is_released` does not hold for its `Status`, `Phase` and `AWAITING_USER` and its modification time lies within `LIVE_WINDOW_SECONDS`; it names no session, so AC-3.5 does not skip it." § D4 gains the same as a bullet "Spec state", read for each host as "Where" is. § Correctness Properties AC-3.2 to AC-3.5: "Holding" gains "a fresh `spec-conductor/workflow_state.md` at `Status: IN_PROGRESS`, `Phase: IMPLEMENT`, beside seeded run states only"; "Not holding" gains "that file outside the window" and "that file at `Status: COMPLETED`". A DL entry records the departure from DL-003's exclusion of the current run for this one file (it ends when the spec reaches `COMPLETED` or falls silent for a window).

No other A or B in the delta. Checked against the code and found consistent: `gate_session_register` seeds `Status: NOT_STARTED`, `MODE: unset` and `status: starting` in `<state_base>/issue-work-orchestrator/` for every session; `Context.state_base` is `<root>/<host.config_dir>/agent-state` for `CLAUDE` and `KIRO`; `run_is_released(status, phase, awaiting, mode)` and `HANDOFF_PHASES` as D4 states; `resolve_run_dir`'s declared-`state_dir` rule as `declared_run_dir` restates it; `framework_ack_file(run_dir, version)`; `gate_issue_loop._wrapper_text` and the "Not landed after 3 hours" brake line; `gate_reinject`'s four log decisions and its `Continuous work is in force` head; `test_stop_gates.Freshness` gives FOLLOW and key `NEW_FRAMEWORK` (HEAD is the parent of the trunk commit, the one touched path `.claude/hooks/CONTRACT_VERSION` is clean, only the current session is registered) and its cache test still reads `first[1]` under the `_git` stub; MIGRATION.md §3 holds §3a and §3b as subsections, so the § D10 phrase checks over §3 find §3b's text.

NOT-CLEAN (0 A, 1 B)
