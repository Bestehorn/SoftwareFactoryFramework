# DevOps / IaC review — issue #106 design, iteration 01

### B1 — The Hypothesis property P-AC3 is placed in the hooks suite, which ships to every project
Severity: B
Location: design.md § Testing Strategy (`src/hooks/tests/test_fleet_gates.py`: `test_drain_commands_are_allowed`,
`test_one_poison_refuses_a_drain_command`); § Correctness Properties (P-AC3); § Files
Defect: The installer copies `src/hooks/` to `.claude/hooks/` and `.kiro/hooks-bin/`, excluding only `ruff.toml`
(and `MIGRATION.md` for Kiro) (`src/payload/scripts/framework_installer/layout.json`), and every project's CI runs that
copy (`src/payload/scripts/run_checks.py` `hook_suite_argv`: `python -m pytest .claude/hooks/tests`). No module under
`src/hooks/tests/` imports Hypothesis today, so `test_fleet_gates.py` would be the first. Its collection fails in a
project whose dev dependencies lack Hypothesis: `prompts/setup-claude.txt` Part 4 requires only `pytest-xdist` and
`detect-secrets`.
Material-because: regression — promoting the release turns that project's `hook-suite` check red; also
unmaintainable-by-rule `tech-stack.md` (shipped test suites need only pytest), the split #170 set:
`src/hooks/tests/test_gate_framework_paths.py` ("This file ships to every project: pytest and the standard library
only") and `test/test_gate_framework_paths_contract.py` ("Hypothesis is a dev dependency, so this module lives in
`test/` and is never installed into a project").
Proposed-edit: Under `test_fleet_gates.py` delete the row "`test_drain_commands_are_allowed` and
`test_one_poison_refuses_a_drain_command` (AC-3.2, AC-3.3): P-AC3 below, on `gate_fleet_stop.is_drain_command`." and
add after that list: "`test/test_fleet_stop_drain_property.py` (new, never installed; loads `src/hooks/gate_fleet_stop.py`
by path as `test/test_gate_framework_paths_contract.py` loads its gate): `test_drain_commands_are_allowed` and
`test_one_poison_refuses_a_drain_command`, P-AC3 (AC-3.2, AC-3.3). `test_fleet_gates.py` ships to every project and
imports only pytest and the standard library." In § Files "New" add `test/test_fleet_stop_drain_property.py`. In §
Acceptance Criteria Mapping, the AC-3.1 to AC-3.4 row's tests read "`test_fleet_gates.py`;
`test/test_fleet_stop_drain_property.py` (P-AC3)".

### B2 — The E2E line names dispatcher checks for SessionStart and Stop that the test plan does not contain
Severity: B
Location: design.md § Testing Strategy, the "E2E:" paragraph and the `test_reinject.py` / `test_stop_gates.py` rows
Defect: The E2E paragraph says the real gates run "through `hooks.dispatch` on the SessionStart, PreToolUse, Stop and
StopFailure events with an injected host root". Only PreToolUse (`test_the_stop_gate_through_the_dispatcher`) and
StopFailure (`test_stop_failure_through_the_dispatcher`) have such a test:
- `test_reinject.py`'s `dispatch` helper passes no `host_root`, and the new reinject rows name no entry point.
- The `test_stop_gates.py` rows call `gate_issue_loop.run` directly (`FleetArena.loop_on_host`).
- #104's dispatcher suite predates every fleet text this change adds.
So the changed SessionStart and Stop behaviour (AC-1.1 to AC-1.5, AC-4.1, AC-4.2) is never checked through the
dispatcher.
Material-because: unmaintainable-by-rule `.claude/rules/always-test-e2e.md` — the spec's test plan must name the
end-to-end check of a runtime change and the job that runs it, and two of the four event checks named here do not
exist.
Proposed-edit: Restate `test_a_live_leg_is_told_to_park` (AC-1.3) as running "through `hooks.dispatch("session-start",
..., environ={}, cwd=arena, hooks_dir=HOOKS, host_root=host)` (the module's `dispatch` helper gains `host_root`)".
Restate `test_loop_live_leg_is_told_to_park` (AC-1.3, AC-1.4, AC-1.5) as running "through `hooks.dispatch("stop", ...,
environ={}, cwd=fleet.root, hooks_dir=HOOKS_DIR, host_root=fleet.host_root)`". Both keep their "holds" oracles, which
other gates' output does not affect. Restate the E2E parenthesis as "(`test_reinject.py`
`test_a_live_leg_is_told_to_park`, `test_stop_gates.py` `test_loop_live_leg_is_told_to_park`, `test_fleet_gates.py`
`test_the_stop_gate_through_the_dispatcher` and `test_stop_failure_through_the_dispatcher`)".

### C1 — Rollback names only a revert; the immediate off switch exists and goes unnamed
Severity: C
Location: design.md § Operability, "Rollback"
Defect: A revert reaches an installed project only after a new release is tagged and promoted. Two faster levers exist
today and the design names neither:
- The dispatcher switches a gate off per project: `hooks.disabled_gates` reads `{"disabled_gates": [...]}` from
  `.claude/hooks/hooks.config.json`, which `prompts/update.txt` never overwrites.
- The fleet branches go inert once the keeper's heartbeat is absent or stale (#104's `no heartbeat` and
  `stale heartbeat` causes).
Proposed-edit: Append to "Rollback": "On a host where the stop gate misfires, `{"disabled_gates": ["fleet-stop"]}` in
the project's `.claude/hooks/hooks.config.json` (`.kiro/hooks-bin/hooks.config.json` under Kiro) switches it off from
the next tool call. Stopping the keeper, so that its heartbeat goes stale, returns every gate to today's path
(AC-5.1)."

### C2 — The stop gate's decision-log lines carry no correlation id
Severity: C
Location: design.md § D5 `run(ctx)` steps 6 to 8; § Operability "Logs"
Defect: `Context.log` writes only the stamp, hook, decision and detail (`hooklib.decision_log`). It writes them to one
`.hook-decisions/<date>.log` under `Context.state_base`, which is per framework root, so all legs of a project share
it. D5 gives `ALLOW_DRAIN` the detail `state file` or `drain command` and gives `BLOCK` none. An operator therefore
cannot tell which leg was refused, or for what. By contrast, `gate_stop_failure` (`run=`), the D3 freshness line
(`run=`) and `gate_merge_steward` (`command=…[:160]!r`) record both.
Proposed-edit: D5 step 6 logs "`ALLOW_DRAIN` `run=<run> tool=<tool> state file`"; step 7 logs "`ALLOW_DRAIN`
`run=<run> tool=<tool> drain command`"; step 8 logs "`BLOCK` `run=<run> tool=<tool> command=<command[:160]!r>`".
`<run>` is the run directory's name, else `session=<sid[:8]>`; `command=` appears for a shell tool only.

### D1 — Two setup-prompt passages the change makes stale are not named
Severity: D
Location: design.md § Files (`prompts/setup-claude.txt`)
Defect: Part 6's StopFailure paragraph in `prompts/setup-claude.txt` says the recorder "leaves a resume request for
`/supervise`" with no exception. `prompts/setup-kiro.txt`'s `preToolUse` paragraph lists every gate that runs on Kiro,
and D5 says this gate runs there too. § Files names only "the hook inventory".
Proposed-edit: "`prompts/setup-claude.txt` (the hook inventory and Part 6's StopFailure paragraph: …)", and add
"`prompts/setup-kiro.txt` (the `preToolUse` paragraph: the fleet stop gate, inert unless a keeper's stop file names
the session)".

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
