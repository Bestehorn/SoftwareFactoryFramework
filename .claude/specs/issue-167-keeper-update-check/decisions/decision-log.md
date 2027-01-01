# Decision Log

## DL-001 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** The stage is `fleet_keeper/stages/framework_update.py`, `STAGE` `framework-update`, `CLASS` `act`, `ORDER` 100 (above `project_state.ORDER` 0, below #109's `board.BOARD_ORDER` 1000).
**Driver:** issue #167 AC-2 (`file` writes the forge); #107 design D9 safe mode is "status only".
**Alternatives considered:** `CLASS` `observe` (never held: files update issues while the keeper is failing); module `update_check.py` (names only one of the two steps).
**Evidence:** `src/payload/scripts/fleet_keeper/stage.py` `HOLDING_CONDITIONS`, `FAILURE_HELD_CLASSES`; `docs/reports/fleet-keeper-design-2026-12-04.md` Tick row "safe mode (status only)"; issue-109 branch `fleet_keeper/board.py` `BOARD_ORDER`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-002 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** Each step is one `subprocess.run` of `[sys.executable, *interpreter.marker_options(), <framework root>/scripts/<script>, ...]` in the project directory, `stdin` DEVNULL, both streams captured as pipes, `check=False`, no `env`, no shell; the module joins `SUBPROCESS_MODULES` and `DESIGN_KEEPER_MODULES`.
**Driver:** issue #167 AC-1, AC-2; P-5.1 bars importing the scripts (`KEEPER_IMPORT_ROOTS`).
**Alternatives considered:** importing the scripts in process (refused by P-5.1); `python` from PATH (the keeper's own interpreter is the forge client's precedent); temporary files instead of pipes as #90 D5 (needs a directory the keeper may write).
**Evidence:** `fleet_keeper/forges/github.py` `GitHubForgeClient.list_output`; `src/payload/test/test_fleet_keeper.py` `KEEPER_IMPORT_ROOTS`, `SUBPROCESS_MODULES`; `framework_update_check.py` `common_git_dir`, `_run_listing`; `framework_update_issue.py` "THE FORGE"; docs.python.org/3/library/subprocess.html `close_fds`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-003 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** The stage's time limit is `TIME_SHARE` = 0.5 of `tick.remaining()` at the stage's start, on `tick.monotonic`; each step's `timeout` is what is left; no step starts once it is spent or `tick.expired` is set.
**Driver:** issue #167 AC-3 (a step past the limit leaves the tick healthy); `loop.Keeper._join_tick` abandons a tick at `deadline_at`, and `judged` makes it failing.
**Alternatives considered:** `timeout=tick.remaining()` as `project_state` does (a step at the deadline abandons the tick); a fixed number of seconds (ignores what `project_state` left).
**Evidence:** `fleet_keeper/loop.py` `_join_tick`, `judged`; `fleet_keeper/stage.py` `TickContext.remaining`; `src/hooks/hooklib.py` `FLEET_TICK_DEADLINE_SECONDS`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-004 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** The last outcome (step, exit status, line, the tick's `started_at`) lives in `ProjectEntry.update_check` and the snapshot entry's `update_check`; `fleet.py status` writes an `update` line after that project's line; no file.
**Driver:** issue #167 AC-5; `commands/status.py` reads only the host root's heartbeat, snapshot and condition files.
**Alternatives considered:** a per-project `update-check.json` (status cannot reach it); an event in `events.jsonl` per tick (grows the log every minute); reusing `ProjectEntry.reason` (the project-state stage's).
**Evidence:** `fleet_keeper/commands/status.py` module docstring, `StatusReport.lines`; `fleet_keeper/loop.py` `Keeper._begin`, `snapshot_document`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-005 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** `file` runs on every tick whose check exits 10, forge pass or not (issue #167 open question 1).
**Driver:** issue #167 draft AC-1 (no throttle of its own) and AC-2 (`file` in the same tick).
**Alternatives considered:** `file` on forge passes only: bounds a failing `file`'s forge calls, but contradicts AC-2.
**Evidence:** `framework_update_check.py` `_answer_from_record`; `framework_update_issue.py` `file_step`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-006 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** `fleet.py status` alone shows the outcome; the fleet-status board does not in this change (issue #167 open question 2).
**Driver:** issue #167 AC-5 names `fleet.py status`; #109 is unmerged.
**Alternatives considered:** a row module in #109's `fleet_keeper.rows` (after #109 lands; residual).
**Evidence:** issue-109 branch `fleet_keeper/stages/board.py` `ROWS_PACKAGE`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-007 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** A project whose framework root holds no `scripts/framework_update_check.py` gets no process and no outcome.
**Driver:** issue #167 AC-1; #107's in-process `tick` rows and `test/e2e/e2e_keeper.py` serve checkouts without the script and must stay unchanged.
**Alternatives considered:** running it anyway and recording Python's own exit 2.
**Evidence:** `framework_update_check.py` docstring "Exit status" 2; `src/payload/test/test_fleet_keeper.py` `test_a_keeper_run_writes_only_fleet_state`; `test/e2e/e2e_keeper.py` `KEEPER_SOURCES`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-008 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** The stage keeps its own constants for exit 10 and the two script names, with a unit test pinning 10 to `framework_update_check.EXIT_AVAILABLE`; any other exit is recorded generically, so #183's exit 19 needs no edit.
**Driver:** P-5.1 bars importing `framework_update_check`; issue #167 AC-3.
**Alternatives considered:** importing the constants (refused by P-5.1).
**Evidence:** `fleet_keeper/interpreter.py` docstring ("a unit test pins the three equal"); `src/payload/test/test_fleet_keeper.py` `KEEPER_IMPORT_ROOTS`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-009 — 2026-12-31T20:24:24Z — spec-author — phase:SPEC

**Decision:** The end-to-end check is a new scenario `test/e2e/e2e_keeper_update.py` in the `e2e` job: one clone, `fleet.py tick` with `update.mode` `off`, then `auto`.
**Driver:** issue #167 "End-to-end check"; `always-test-e2e.md`.
**Alternatives considered:** extending `e2e_keeper.py` (it asserts an idle keeper with no open issue); two scenarios (two ephemeral repositories).
**Evidence:** `test/e2e/e2e_keeper.py` `_report_problems`, `_project_problems`; `.github/workflows/ci.yml` job `e2e`; `test/e2e/pytest.ini`.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-010 — 2026-12-31T20:24:24Z — issue-work-orchestrator — phase:SPEC

**Decision:** The tier stays S although AC-5 edits two #107 core modules (`stage.py` `ProjectEntry`, `commands/status.py`).
**Driver:** issue #167 AC-5 (`fleet.py status` shows the outcome) and `proportionality.md` (only a bigger ask raises the tier; a count of touched files does not).
**Alternatives considered:** re-tier to M (the ask is unchanged); drop AC-5 (the operator's criterion).
**Evidence:** change.md § Files; `fleet_keeper/stages/__init__.py` docstring ("edits no core module").
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-011 — 2026-12-31T20:41:48Z — spec-author — phase:SPEC

**Decision:** A step's two streams are captured as bytes and decoded as UTF-8 with `errors="replace"` (as `forges/github.py` `stream_text` does), not captured as strict UTF-8 text as `GitHubForgeClient.list_output` does.
**Driver:** review iteration-01 C3; issue #167 AC-3 (a step leaves the tick healthy).
**Alternatives considered:** strict `encoding="utf-8"` capture as `list_output` (a non-UTF-8 byte raises `UnicodeDecodeError` out of the stage); the locale encoding (differs between hosts).
**Evidence:** `fleet_keeper/forges/github.py` `stream_text`, `DECODE_ERRORS`, `list_output`; docs.python.org/3/library/sys.html `sys.stdout` (pipes use the ANSI code page on Windows); review/spec-review/iteration-01.md#C3
**Supersedes:** none
**Artifacts touched:** change.md

## DL-012 — 2026-12-31T20:41:48Z — spec-author — phase:SPEC

**Decision:** A project the stage reaches after its time limit is spent, or after `tick.expired` is set, has no outcome (its snapshot `update_check` is null).
**Driver:** review iteration-01 C1; `proportionality.md` scope freeze.
**Alternatives considered:** recording a "time limit spent" outcome for it (a new kind of outcome the frozen criteria do not state).
**Evidence:** change.md AC-1, AC-5; review/spec-review/iteration-01.md#C1
**Supersedes:** none
**Artifacts touched:** change.md

## DL-013 — 2026-12-31T22:03:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The stage carries targeted `# nosec B404` and `# nosec B603` markers with a reason, and its outcome `line` is the first stdout line holding more than whitespace.
**Driver:** bandit's security group flags `import subprocess` and the `subprocess.run` call (both Low) that DL-002's fixed argv without a shell requires; AC-5's "first line" leaves a blank first line open.
**Alternatives considered:** a bandit skip in `pyproject.toml` (rejected: widens the gate for every module); the literal first line, blank included (rejected: the snapshot would carry an empty line and hide the step's answer).
**Evidence:** `src/payload/scripts/fleet_keeper/forges/github.py`, `adapters/posix.py`, `release.py` (the same markers); evidence/green/wave-1.txt (`CHECK SUMMARY - 5 passed, 0 failed, 0 skipped`)
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/fleet_keeper/stages/framework_update.py

## DL-014 — 2026-12-31T23:20:50Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The proof is rejected (verification iteration 01 REFUTED R1-R5); rework adds rows for R1-R3 and R5's `OSError` path and removes the unreachable `first_line` false path and `stream_text` `str` branch.
**Driver:** surviving mutants 6, 10, 42, 47 and the uncovered lines in coverage.txt.
**Alternatives considered:** keep the unreachable branches and accept mutant 42 as equivalent (code that cannot run is untestable).
**Evidence:** review/adversarial-verifier/verify-iteration-01.md#Refutations; evidence/verify/coverage.txt
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-015 — 2027-01-01T00:36:01Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The proof is rejected a second time (verification iteration 02 REFUTED R6-R8); rework 2 adds a two-tick exact-limit row, a timed-out step whose double carries standard error as `subprocess.run` does, and a write-spy row over the stage's own run; the stage is unchanged.
**Driver:** surviving mutants l1 (cached limit), t1 (timeout warning without standard error), w3 and w4 (writes inside the stage).
**Alternatives considered:** none
**Evidence:** review/adversarial-verifier/verify-iteration-02.md#Refutations; evidence/green/rework-2.txt
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_fleet_framework_update.py, decisions/decision-log.md
