# Tasks review — iteration 01 (spec-review-agent, tier L, commit 52d5de6)

### A1 — Waves 1 and 2 cannot go green: `test/test_layout.py` fails on `src/payload/scripts/fleet.py`, named before 3.4 creates it
Severity: A
Location: tasks.md § Wave 1, tasks 1.2 and 1.7; the green commands of waves 1 and 2
Defect: 1.2 writes `src/payload/scripts/fleet.py` into `SUITE_PATHS` of `test/test_client_contract_layout.py`, and 1.7 writes it into `client-contract.yml` `on.pull_request.paths`. `test/test_layout.py` `test_every_framework_path_named_in_a_live_file_exists` scans both files: `live_text_files()` holds both, untracked files included through `tracked()`, and `FRAMEWORK_PATH` matches `src/payload/...`. Its `resolves` answers False for that path until `fleet.py` exists, and 3.4 creates it in wave 3. So the `test/test_layout.py` run in the green list of wave 1 and of wave 2 fails. Measured at 52d5de6 by loading `test/test_layout.py`: `resolves("src/payload/scripts/fleet.py")` is False, and both files are live.
Material-because: regression. `test/test_layout.py` is red at waves 1 and 2, and the tasks require both waves' green captures and one commit on green per wave.
Proposed-edit: Move 1.2 and 1.7 to wave 3 as a TEST/IMPL pair, with their Files and Validates unchanged. Wave 1's Red line drops "1.2's row on the workflow's paths". Wave 3's Red line adds "1.2's row on the workflow's paths, and `test/test_layout.py` `test_every_framework_path_named_in_a_live_file_exists` on `src/payload/scripts/fleet.py`". The Coverage rows AC-5.8 and UB-6 cite the new task numbers. The Every-wave list adds "No file of waves 1 and 2 names the path `src/payload/scripts/fleet.py`."

### B1 — No task defines the per-project entry of `TickContext.projects` that the parallel tasks 4.2 and 4.3 share
Severity: B
Location: tasks.md § Wave 4, tasks 4.2 and 4.3; task 3.2 ("D7 `TickContext`")
Defect: `stages/project_state.py` (4.3) fills each entry of `tick.projects`: its cache (design D10, "later stages read `tick.projects[...].cache`") and D15's project fields `forge`, `state`, `open_issues`, `fleet_runs` and `reason`. `loop.py` (4.2) writes those fields into `status.json` after each tick (D15, written by the main thread; stage `run` returns `None`, D2). `registry.Project` (D4: `directory`, `framework_root`, `available`) holds none of these fields, and no D-section or task names the entry type. So two tasks of one wave depend on an interface that neither of them, nor any earlier task, owns.
Material-because: unmaintainable-by-rule `.claude/rules/parallel-by-default.md` ("tasks in a wave own disjoint files and depend only on earlier waves"), which tasks.md "Layered" restates.
Proposed-edit: In 3.2, replace "D7 `TickContext`" with "D7 `TickContext` and the entry of its `projects`: the D4 `Project`, D10's `cache` and D15's `projects` fields, which 4.3 fills and 4.2 writes to the snapshot". Move 3.3's `state.py` into task 3.2, because the entry's `cache` is a `state.IssueCache`; its Files and Validates move with it.

### C1 — Two more references cross tasks within one wave
Severity: C
Location: tasks.md § Wave 2, tasks 2.2 and 2.6; § Wave 3, tasks 3.2 and 3.4
Defect: `commands/status.py` (3.4) reads the three condition files. Their names exist only as `stage.CONDITION_STOP`, `CONDITION_DRAIN` and `CONDITION_PAUSE` (D9), in `stage.py` (3.2). `forge.select_forge(*, discovered, project)` (2.6) reads `project.framework_root`, and `forges/github.py` runs with `cwd=project.directory` (D11). Both are fields of the `registry.Project` of 2.2 (D4). Each is a dependency on another task of the same wave that the Layered rule excludes. An implementer can avoid the import (literal names, or a Protocol), so the dependency is not forced.
Material-because: a risk of divergent parallel implementations. It is not forced, so it does not gate.
Proposed-edit: Merge 3.4's files into 3.2, so that with B1 one wave-3 IMPL task owns `stage.py`, `state.py`, `cli.py`, `commands/__init__.py`, `commands/status.py` and `fleet.py`. Move `registry.py` from 2.2 to 2.6, with its Validates (AC-1.3, AC-4.4).

### C2 — F.1 names no verb that shows the e2e test's outcome or finds the client-contract run
Severity: C
Location: tasks.md § Final, F.1 second bullet
Defect: `get-jobs` answers job conclusions, so it cannot show that `test_the_keeper_starts_ticks_reports_and_stops` "passed, none skipped". That is in the run's log, which `get-logs <run-id>` fetches. The `client-contract` run's id comes only from `list-runs --workflow client-contract.yml`, whose `get-run` JSON carries the run's head SHA. Evidence: `scripts/github_api/commands/ci.py` `CMD_GET_LOGS`, `CMD_LIST_RUNS`, `OPTION_WORKFLOW`, `cmd_get_run`.
Material-because: a clarification of where the end-to-end evidence is read (`always-test-e2e.md`: the verdict is a quoted run).
Proposed-edit: Replace "`e2e` (reporting ... the end-to-end evidence)" with "`e2e`, whose log from `get-logs <id>` reports `test_the_keeper_starts_ticks_reports_and_stops` passed, none skipped (the end-to-end evidence)". Replace "the `client-contract` run its new paths start on the same SHA" with "the `client-contract` run of the head SHA, found with `list-runs --workflow client-contract.yml` and confirmed with `get-run`,".

## Checked and clean (no finding)

- Completeness: every path in design § Files and every D-section from D1 to D16 has a task. No task does work the design does not call for. F.1's findings-ledger row is requirements § Residuals.
- No module imports a module of a later wave (DL-031). Red runs fail on assertions: `load_package` / `Package.module` / `is_file()`, and keep exits `EXIT_USAGE` in 5.2. The green lists name the suites each wave touches. Every wave does `git add` before its green run and makes one commit.
- DL-032 holds. `config/toolchain.json` `files` has no `.github/` key. Its `not_installed` `templates/ci/*` calls `ci.yml` the project's own. `templates/ci/` has no client-contract source. `gate_toolchain_paths.py` refuses only `files` keys. `client-contract.yml` itself came from an issue commit (053498d).
- The end-to-end check runs in CI. The `e2e` job of `ci.yml` runs on `pull_request` with `run_checks.py --group e2e`, which is `run_tests.py test/e2e -o addopts=`. `test/e2e/pytest.ini` (`python_files = e2e_*.py`) collects the check, and `report` needs `e2e`. The wrapper has `wait-run` (exit 0/10/11), `create-pr` and `comment-issue --body-file`. `memory_compile.py` has `ledger add` and `search`.
- tasks.md is 26,735 B, under the 30,000 B cap. It holds no line number and no measurement.

Counts: 1 A, 1 B, 2 C, 0 D — NOT-CLEAN (1 A, 1 B)

Verdict: NOT-READY
