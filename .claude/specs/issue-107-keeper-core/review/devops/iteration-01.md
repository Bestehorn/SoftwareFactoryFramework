# DevOps / IaC review — issue #107 design, iteration 01

Lens: CI wiring of the new checks, operability of a running keeper, rollback. Spec at 7cf23f8.

IaC/CDK: CLEAN. Nothing under `cdk/` changes. The new `pull_request.paths` need no runner change: the CodeBuild
webhook's one filter group matches `WORKFLOW_NAME` `^client-contract$` (`cdk/settings.py`) and has no file-path filter.

Rollback: CLEAN. K1 ships to no project (UB-3). No gate reads what a removed keeper leaves under `<host root>/fleet/`:
`hooklib.fleet_ownership` answers `no record` before `_heartbeat_ownership` reads the heartbeat, and K1 writes no leg
record. Per-project state lies under the gitignored `.claude/agent-state/`.

Checked, no finding: `test/e2e/pytest.ini` (`python_files = e2e_*.py`) collects the scenario. The `ci.yml` job `e2e`
runs it on every pull request (that trigger has no path filter), and the `report` job gates the result. The unit tests
lie under `testpaths` `src/payload/test` (job `verify`, group `tests`), and the dev extra includes `hypothesis`. No step
needs a human. AC-5.8's trigger matches X1's plan ("every PR touching test/client_contract/ or the keeper package").
When a keeper dies, the kernel releases its lock (`suite_semaphore` module docstring, `selftest` death-release), so no
stale-lock recovery is needed. Its heartbeat ages past `FLEET_HEARTBEAT_STALE_SECONDS` and `status` reports `stale`. A
hung keeper keeps the lock; `keep` then exits 75 and names the lock file, and `status --json` shows the hung keeper's
`pid`. Restarting it is a residual of the autostart. For K1, `events.jsonl` with no retention bound is acceptable (C6).

## Findings

### C1 — The Windows branch of the e2e scenario runs in no pipeline job
Severity: C
Location: design.md § Testing Strategy, End-to-end check, steps 2 and 5
Defect: Steps 2 and 5 have a Windows branch (`CREATE_NEW_PROCESS_GROUP`, `CTRL_BREAK_EVENT`). The only job that runs
the scenario is `ci.yml` `e2e` (`runs-on: ubuntu-latest`), and UB-4 keeps `ci.yml` unchanged. In the pipeline, the
SIGBREAK stop of AC-2.8 is covered only by P-2.8's fake `signal` module.
Proposed-edit: after "run by F6's `e2e` job in `.github/workflows/ci.yml` (...)" add "on `ubuntu-latest`; the Windows
branch of steps 2 and 5 runs only in a local `--group e2e` run on Windows", and add a Residuals line: "a Windows e2e
job: A1 #111".

### C2 — A red e2e run loses the keeper's log
Severity: C
Location: design.md § Testing Strategy, step 2 and "Problems are collected and asserted once"
Defect: Step 2 sends the keeper's output to a file in the workspace, and `provision`'s `finally` removes the workspace.
The design does not say that the single assertion's message includes that file. The cited precedent's message does
(`e2e_session_hooks.py`: "the stream, the fake's standard error and the decision-log lines"). So a red CI run would
show the problems but not why the keeper produced them.
Proposed-edit: "Problems are collected and asserted once; the message carries the keeper's log file, the last
`status.json` and the `status --json` output (precedent `e2e_session_hooks.py`)".

### C3 — Steps 3 and 4 depend on the second tick not having ended
Severity: C
Location: design.md § Testing Strategy, steps 3 and 4
Defect: `last_tick` and `projects[].state` in `status.json` describe the last tick only (D15). The second tick starts
one minute after the first started (D7). It is not a forge pass, it reads the cache, and it reports `ok` (D10 step 4).
So `forge_pass` true (step 3) and state `rebuilt` (step 4) hold only while the scenario reads before tick 2 ends.
Proposed-edit: step 3 "wait, bounded, for `status.json` to hold `last_forge_pass_at` and a healthy `last_tick`"; step 4
"... one project, the clone, with no open issue and state `rebuilt` or `ok`; the clone's `issues.json` exists and its
`events.jsonl` holds one `rebuilt` record; ...".

### C4 — No log level is set, and safe-mode transitions are never logged
Severity: C
Location: design.md § D1 ("configures `logging` to standard error"); § Operability, Logs
Defect: D1 sets no level. At `logging`'s default (WARNING), the "start and stop at INFO" lines of Operability never
print. Entering and leaving safe mode (AC-3.1, AC-3.3) shows only in `status.json` `mode`, in no log line. No line
carries `keeper_id`, which would link standard error to the snapshot.
Proposed-edit: D1 "configures `logging` at INFO to standard error"; Logs "start and stop at INFO; every failing tick,
safe-mode entry and exit, discovery failure, busy lock and delegation at WARNING; each line names `keeper_id`".

### C5 — A forge outage on its own never reaches the failing streak
Severity: C
Location: design.md § D9 (failing tick) against requirements.md Requirement 3 user story
Defect: The forge is called only on a forge pass or a rebuild (D10 step 4). An outage therefore fails only the forge
passes, one tick in five. The ticks in between read the cache and are healthy, so the streak resets before it reaches
the default three (D4), and safe mode is never entered. Yet the Requirement 3 user story names "a forge outage". K1
has no `act` or `admit` stage, so nothing in this change behaves wrongly.
Proposed-edit: D9 add "A forge outage fails the forge-pass ticks only, so on its own it does not reach `enter_after`;
a stage that acts on `tick.projects[...].cache` judges its `read_at`."; Residuals add "safe mode on a forge outage:
X3 #119 with the thresholds".

### C6 — The `events.jsonl` residual holds only while every rebuild cause clears itself
Severity: C
Location: design.md § D10 step 3; § Residuals
Defect: The residual is acceptable because the only append is a rebuild, and the rebuild's own writes clear each cause
D10 names (missing or unreadable cache, missing log). The log therefore grows one line per loss an operator causes.
AC-4.1 also names an unreadable event log, which D10 step 3 leaves out. If an implementer adds that case by appending
to the unreadable file, the cause never clears, and every tick rebuilds: one line and one forge call per tick per
project. Whether D10 covers AC-4.1 is for the spec and test lanes to decide.
Proposed-edit: D10 step 3 "...; a missing `events.jsonl`, or one AC-4.1 calls unreadable (named here), is a rebuild
too, and that rebuild leaves a readable log, so its cause clears in one tick."

## Verdict

Counts: 0 A, 0 B, 6 C, 0 D. CLEAN

Verdict: READY
