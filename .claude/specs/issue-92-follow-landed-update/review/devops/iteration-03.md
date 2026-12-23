# DevOps / operability review — issue #92 design, iteration 03

## Iteration-2 finding

- **DO2-1 (B) — RESOLVED.** requirements.md § AC-3.4 now parks a registered run only when `run_is_released` holds
  for each of its state files that exists, `resume_state.md` and `workflow_state.md`, or when either records
  `Phase: PARKED` (DL-012). design.md § D4 "Parked" reads the `Status` and `Phase` of `workflow_state.md` with the
  `AWAITING_USER` and `MODE` of `resume_state.md`, as `gate_spec_stop.run` does. § AC-3.4's second sentence and
  § D4 "Single-run spec state" (DL-013) make the single-run file hold as `spec-conductor`. That file is the one
  `hooklib.resolve_owned_state_file` falls back to. § Correctness Properties AC-3.2 to AC-3.5 has a spec run, with
  a seeded `resume_state.md`, that holds at `IN_PROGRESS`/`IMPLEMENT` and is released at `Status: COMPLETED`. The
  same section has five single-run cases. A handed-off run is still released: work-issue.md, `wait-landed` exit 0,
  appends `Phase: DONE` and `Status: COMPLETED` to `workflow_state.md`, and `hooklib.TERMINAL_PHASES` holds both.

## Can the single-run spec state hold a contract change forever? Confirmed: no, only within the live window

- § AC-3.4 and § D4 let the single-run file hold only while `abs(now - st_mtime) <= LIVE_WINDOW_SECONDS`. Only an
  agent that writes its spec state moves that mtime:
  - No hook writes the file. In `src/hooks`, the only gate that writes state files is `gate_session_register.run`.
    It seeds `runs/<run_id>/resume_state.md` and `runs/<run_id>/workflow_state.md` and nothing else.
    `gate_reinject.run` only reads the single-run file, through `resolve_owned_state_file` and `ctx.field`.
    `gate_spec_stop.run` and `gate_tdd` only resolve it, through `ctx.owned_state_file()`.
  - git never touches the file. It lies under `Context.state_base` (`<config dir>/agent-state`), and `.gitignore`
    names both `.claude/agent-state/` and `.kiro/agent-state/`. So the printed fast-forward neither writes the file
    nor removes it.
  - The `abs()` also bounds a file whose mtime is in the future.
- So an abandoned single-run file left at `Status: IN_PROGRESS` holds for at most one window after its last write.
  The hold then clears at the next session start or Stop: D6 HOLD writes no acknowledgement, so the verdict is
  computed again each time. A hold that lasts longer requires a spec-conductor that keeps writing the file, and
  then the hold is correct.
- One bounded side effect, which DL-013 chose: spec-conductor.md never says to write `SESSION_ID` into the
  single-run file, and the file has no such line. Under AC-3.5 ("one without a `SESSION_ID` line is judged by
  AC-3.4"), the session that owns the file therefore holds its own contract change. That hold ends when the run
  completes, parks, or writes nothing for one window. It stays within the live window, so it is not an A or B.
- Registered runs are bounded the same way. Only `gate_session_register._upsert_registry` writes `last_heartbeat`,
  at the run's own session start, and a run's state mtimes move only when its own agent writes them.

## Other changed text

- D10 and DL-012 put every prescribed fast-forward in D5's form, and CI stays green:
  - `test/test_framework_settings_texts.py` pins step 9 by `STEP_9_FAST_FORWARD = "merge --ff-only"`, a substring
    that D5's form keeps.
  - `test/test_setup_prompts_hook_interpreter.py` `STEP_9` pins the opening words, which D10 keeps.
  - The one expectation of the exact old command, `"merge --ff-only origin/main"` in `test_stop_gates.py`, is
    restated in § D6.
- The single-run path in § D4, `<project_dir>/<h.config_dir>/agent-state/spec-conductor/workflow_state.md`, is the
  path that `Context.state_base` with `hooklib.SINGLETON_DIRNAME` and `STATE_FILENAME` gives for each host.

## New findings

None.

Verdict: READY. No A or B is open.

CLEAN
