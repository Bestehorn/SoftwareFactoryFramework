# Change: the fleet keeper's tick runs the framework update check and, on available, `file`

Tier: S. Kind: FEATURE. E2E: `test/e2e/e2e_keeper_update.py` (Tests).

## User Prompts

> /auto-work

Operator, 2026-12-30: the run that selected issue #167 (`prompts.md`).

> use the issue intake agent to file the issues that are open and not on the backlog

Operator, 2026-12-27: the prompt that filed #167.

## Ask

> Add a tick stage to K1's keeper (#107) that runs the check for each project and, on "available", the `file` step,
> so the update issue exists without any model session. Out of scope: the check itself, the update run, and the
> admission order (#112 AC-1 already puts an open framework-update issue first).

## Acceptance criteria

The stage is `fleet_keeper/stages/framework_update.py`: `STAGE` `framework-update`, `CLASS` `act`, `ORDER` above
`project_state.ORDER`. A step runs `[sys.executable, *interpreter.marker_options(), <framework root>/scripts/<script>,
*arguments]` in the project's directory: no standard input, both streams captured as bytes, decoded as UTF-8 with
`errors="replace"`, `check=False`, no `env`, no shell.

- AC-1: WHEN a tick runs the stage, the keeper SHALL run the check step (`framework_update_check.py`, no argument)
  once for each entry of `tick.projects`, in order, that is available and whose framework root holds that script, on
  every tick, forge pass or not, keeping no stamp, cadence or record of its own; any other entry gets no process and
  no outcome. Safe mode and an earlier failing stage of the tick hold the stage (`stage.runnable`).
- AC-2: WHEN the check step exits `EXIT_AVAILABLE` (10), the keeper SHALL run the `file` step
  (`framework_update_issue.py file`) for that project in the same tick, and after any other exit none. The stage
  SHALL start no leg and no model session.
- AC-3: IF a step exits with any status, cannot be started (`OSError`) or outlives the stage's time limit, THEN the
  stage SHALL record its outcome, serve the next project and raise nothing for it, so the step leaves the tick
  `healthy`. The time limit is `TIME_SHARE` of `tick.remaining()` at the stage's start, on `tick.monotonic`; each
  step's `timeout` is what is left of it; no step starts once it is spent or `tick.expired` is set, and a project left
  without a step has no outcome. A step that printed no line is logged at WARNING naming the project, the step, its
  exit status or cause, and its standard error.
- AC-4: WHILE `update.mode` at the project's framework root is `off`, the check step exits `EXIT_OFF` (13) before any
  listing (its contract), and the keeper SHALL run no `file` step for that project.
- AC-5: The keeper SHALL record each served project's outcome as `ProjectEntry.update_check`, its members `step` (the
  last, `check` or `file`), `exit_status` (null without one), `line` (the first line of the step's standard
  output, else the stage's text naming the exit status or cause; never standard error) and `at` (the tick's
  `started_at`). `snapshot_entry()` SHALL write it as `update_check` (null for an entry not served that tick), and
  `fleet.py status` SHALL write after the `project` line of each entry holding one an `update` line naming the
  directory and each member.

## Unchanged behaviour

- UB-1: The session callers SHALL CONTINUE TO run the check and `file`, with and without a keeper (Remote Sync,
  `/continue-work`, `/close-session`; their texts unedited).
- UB-2: Admission SHALL CONTINUE TO be decided outside this stage (the orchestrator's SELECT, #112's order once
  it lands); the stage admits, claims and takes nothing.
- UB-3: `framework_update_check.py`, `framework_update_issue.py` and the contract in `docs/framework-update-check.md`
  SHALL CONTINUE TO be as today; its "Cadence" only gains the stage's name.
- UB-4: The keeper SHALL CONTINUE TO write only under `<host root>/fleet/` and the projects' fleet state directories
  (#107 UB-5); the stage writes no file, and the steps' files are theirs.
- UB-5: The existing members of a snapshot's project entry, the existing plain `status` lines, `status --json`'s four
  members, `loop.judged` and `stage.runnable` SHALL CONTINUE TO be as today.

## Files

- `src/payload/scripts/fleet_keeper/`: `stages/framework_update.py` (new); `stages/__init__.py` (docstring);
  `stage.py` (the outcome dataclass, `ProjectEntry.update_check`, `snapshot_entry`); `commands/status.py`.
- `src/payload/test/test_fleet_framework_update.py` (new); `src/payload/test/test_fleet_keeper.py`
  (`DESIGN_KEEPER_MODULES` and `SUBPROCESS_MODULES` gain the stage module).
- `test/e2e/e2e_keeper_update.py` (new); `docs/framework-update-check.md` "Cadence"; `docs/forLLMConsumption.md`.

## Tests

Rows of `test_fleet_framework_update.py` (`fx` fixtures, `loop.Keeper` with a `NullAdapter`, a `subprocess.run` double):

- AC-1: entries unavailable, available without the script, and with it: one call, for the last, with exactly the
  argv, cwd, `stdin`, captured streams as bytes and no `env`; two ticks, one a forge pass: one call each;
  `check_stage_module` accepts the module and its `ORDER` exceeds `project_state.ORDER`; after a failing fake stage,
  and in safe mode, it is `held`, with no call; a script whose `is_file` raises `OSError`: no call, no outcome.
- AC-2: check 10: a `file` call in the same tick, the outcome `file`'s; each of 0, 1, 2, 11 to 14: no second call;
  `NullAdapter.calls` empty. A row pins its 10 to `framework_update_check.EXIT_AVAILABLE`.
- AC-3: check 1 with no line and a non-UTF-8 standard error, 12, 14; `file` 1, 12, 14; the double raising `OSError`,
  then `TimeoutExpired`; the clock past the limit during the first of two projects; `tick.expired` set: `run` raises
  nothing, `run_one` is `healthy`, each outcome as stated, the WARNING records (`caplog`); every `timeout` is at most
  `TIME_SHARE` of the time left at the stage's start, also after an earlier stage spent some; a check exiting 0 that
  spends the limit: the next project has no call and no outcome.
- AC-4: check 13 with its off line: no `file` call, the outcome that line and 13.
- AC-5: the snapshot entries hold `update_check` as stated, null for the unserved; plain `status` writes one `update`
  line after that project's line naming its directory, line, step, exit status and time, none for an entry without it;
  blank first lines: the line is the first holding more than white space (DL-013).
- UB-1, UB-3: the `test_framework_update_*` modules of `src/payload/test/` and `test/` unedited and green. UB-2:
  the AC-2 rows. UB-4: a tick answered 10 then 0 changes `tmp_path` only under the host root's `fleet/`
  and the fleet state directory; the stage alone changes no file. UB-5: `test_fleet_keeper.py` unedited but its two
  module lists and the text naming them.

E2E (CI's `e2e` job; no human step), on the `installed_clone` fixture: the keeper as
`e2e_keeper.py` installs it, plus the check and the steps; trunk and clone pinned to a release tag, `delivery.host`
`github`, `update.minimum_release_age_days` 0, `update.source_url` a local bare repository with a newer annotated
release tag; git authenticated as `forge_framework_update.py`'s machines. (1) `update.mode` `off` in the clone:
`fleet.py tick` under `-X sff_test_marker` exits 0, `update_check` is `check`, 13 and the off line, no open issue
carries `framework-update`. (2) `auto` in clone and trunk: `tick` exits 0; exactly one open `framework-update` issue,
`Framework update to <tag>` (re-listed, bounded); the plain `status` `update` line names the
clone, the `in-progress <tag>` line, `file`, 0 and the tick's `started_at`.

## Residuals

- #183 (unmerged) adds `file` exit 19, recorded as any other (AC-3); the board (#109) can show the outcome as a row.
- A held tick shows no `update` line; keeping the outcome across it needs a stored outcome.
- A failed listing writes no stamp, so an unlistable source is listed every tick; bounding that is the check's (#90).
