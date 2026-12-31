# DevOps / IaC review — issue #106 design, iteration 02 (delta)

### B1 (iteration 01) — Hypothesis property in the shipped hook suite: RESOLVED
- P-AC3 now sits in `test/test_gate_fleet_stop_properties.py` (design.md § Testing Strategy, § Correctness Properties,
  § Files "New", § Acceptance Criteria Mapping row AC-3.1 to AC-3.4).
- `test/` is never installed. `src/payload/scripts/framework_installer/layout.json` copies `src/hooks/` only to
  `.claude/hooks/` and `.kiro/hooks-bin/`, and no entry has `test/` as its source.
- CI collects the module:
  - `pyproject.toml` `[tool.pytest.ini_options]` `testpaths` holds `"test"`.
  - The `tests` group's `pytest` check in `scripts/run_checks.py` (`CHECKS`) calls `scripts/run_tests.py` with no
    path. `run_tests.build_command` adds none either, so the testpaths apply.
  - `.github/workflows/ci.yml` job `verify`, matrix `group: tests`, runs `pip install -e ".[dev]"`, and
    `[project.optional-dependencies] dev` lists `hypothesis`.
- Loading the gate by path follows `test/test_gate_framework_paths_contract.py` `_loaded_gate`. `test_fleet_gates.py` is
  now stated to import pytest, the standard library and the hook modules only. That matches the precedent
  `src/hooks/tests/test_gate_framework_paths.py`, which imports `hooklib`.

### B2 (iteration 01) — E2E line overclaimed dispatch: RESOLVED
- The E2E paragraph names exactly four tests, one per event. Each test's row states its `hooks.dispatch(...)` call with
  `host_root`:
  - `test_reinject.py::test_a_live_leg_is_told_to_park`: `"session-start"`. The module's `dispatch` helper gains
    `host_root`.
  - `test_stop_gates.py::test_loop_live_leg_is_told_to_park`: `"stop"`, with `hooks_dir=HOOKS_DIR` and
    `cwd=fleet.root`.
  - `test_fleet_gates.py::test_the_stop_gate_through_the_dispatcher`: `"pre-tool-use"`.
  - `test_fleet_gates.py::test_stop_failure_through_the_dispatcher`: `"stop-failure"`.
- The calls can be written as stated:
  - `hooks.dispatch` takes the keyword-only `host_root`.
  - All four names are in `hooks.EVENTS`.
  - `test_stop_gates.py` defines `HOOKS_DIR`, `Arena.root` and `FleetArena.host_root`.
  - `test_reinject.py` defines `HOOKS`, and its `dispatch` helper is today's call without `host_root`.
- The Stop test's "holds" oracles survive the other Stop gates. `hooks.dispatch` breaks at the first block only for
  `pre-tool-use`, and it joins every Stop gate's stderr, so the issue-loop gate's refusal text always reaches the
  assertion.
- The job is named correctly: the `tests` leg of `verify` (`python scripts/run_checks.py --group tests`). In this
  repository that leg's `pytest` check collects `src/hooks/tests`, while its `hook-suite` check runs the installed
  release's `.claude/hooks/tests`. `requirements.md` § Residuals agrees: "the dispatcher-level suite in CI's `verify`
  job". No step is a person's.

### Applied C1 (iteration 01) — rollback levers: verified
- `hooks.dispatch` calls `disabled_gates(directory)` on every call and drops a gate whose `HOOK` name is listed. The
  name comes from `discover_gates`, which reads `getattr(module, "HOOK", ...)`, and D5 fixes `HOOK = "fleet-stop"`. So
  "switches the stop gate off from the next tool call" is correct.
- The Kiro path is the layout's `.kiro/hooks-bin/` target.
- The fallback is correct too: `hooklib.fleet_ownership` returns `OWNERSHIP_NO_HEARTBEAT` / `OWNERSHIP_STALE` once the
  beat is absent or older than `FLEET_HEARTBEAT_STALE_SECONDS`. Every fleet branch keys on ownership, so a stopped
  keeper returns all gates to today's path (AC-5.1).

### Observability (iteration-01 C2) — verified
- D5 steps 6 to 8 log `<who>` = `run=<run directory's name, else sid[:8]> tool=<tool name>`.
- § Operability "Logs" says the same, and steps 1 to 5 still log nothing (AC-3.4, AC-5.1).
- Leaving the command text out is DL-011, decided against security C2. Each line still identifies the leg and the tool,
  which was the operational gap, so this needs no further finding.

### C1 — While the off switch is set, the shipped dispatcher test fails in that tree's hook suite
Severity: C
Location: design.md § Operability, "Rollback"
Defect: `test_fleet_gates.py::test_the_stop_gate_through_the_dispatcher` ships to `.claude/hooks/tests/` and dispatches
with `hooks_dir=HOOKS_DIR`, which is the installed `.claude/hooks/`. `hooks.dispatch` reads that directory's
`hooks.config.json`, so with `fleet-stop` disabled its `ls` exits 0, not 2. As a result `run_checks.py`
`hook_suite_argv` (`python -m pytest .claude/hooks/tests`) fails in any tree that carries the switch. The switch already
behaves this way for other gates: `test_no_sleep.py::test_the_dispatcher_blocks_a_foreground_poll_and_leaves_a_write_tool_alone`
fails the same way for a disabled `no-foreground-sleep`. The Rollback text names the switch without that cost.
Proposed-edit: After "switches the stop gate off from the next tool call (`hooks.disabled_gates`)" insert "; while the
file names `fleet-stop`, the `hook-suite` check of that tree fails
`test_fleet_gates.py::test_the_stop_gate_through_the_dispatcher`, as it fails `test_no_sleep.py`'s dispatcher test for a
disabled `no-foreground-sleep`, so the switch bridges only until the revert is promoted".

No new A or B. The revision changed only text, and none of the changed text touches deployment, CI collection or
rollback in a way that breaks them.

CLEAN

Verdict: READY — 0 A + 0 B
