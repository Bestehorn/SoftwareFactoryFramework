# Test architect - tasks iteration 01 (52d5de6) - issue #107

### B1 — P-4.3's stage part is written by no TEST task, so the keeper's cache can drop the fleet runs unseen
Severity: B
Location: tasks.md § Wave 4, 4.1 and 4.3 `Validates:`; § Coverage, row AC-4.3
Defect: P-4.3's oracle (the cache's `runs` holds exactly the fleet-`MODE` run's `SESSION_ID`, `CURRENT_ISSUE`, `PHASE`, `PARKED_ON`) is placed only in 3.1, on `state.fleet_runs` and on `write_cache` of a cache the test builds. No row of 4.1 reads the `issues.json` that `stages/project_state.py` writes, so a stage that never calls `fleet_runs` and writes `runs: []` passes every listed row: P-4.1 checks the FakeForge calls, the files and the `cause`, and P-4.2 checks byte-equal run files. 4.3 claims AC-4.3, but neither 4.1's `Validates:` nor the Coverage row lists it.
Material-because: AC-4.3 (per fleet run, its session, issue, phase and parked-on value) and AC-4.1 ("rebuild the issue cache from the project's tracker and run files") are untested for the cache the keeper writes.
Proposed-edit: in 4.1, replace "`test_each_cause_rebuilds_once` (P-4.1, one case per cause)" with "`test_each_cause_rebuilds_once` (P-4.1, one case per cause; P-4.3's stage part: the project holds one `write_run` in fleet `MODE` and one not, and each rebuilt `issues.json` holds in `runs` exactly the first's `SESSION_ID`, `CURRENT_ISSUE`, `PHASE`, `PARKED_ON`, and in `issues` exactly the four fields of FakeForge's answer)". In 4.1 `Validates:`, change "AC-4.1, AC-4.2" to "AC-4.1 to AC-4.3". Change the Coverage row "| AC-4.3 | 3.1 | 3.3 |" to "| AC-4.3 | 3.1, 4.1 | 3.3, 4.3 |".

### B2 — P-UB-5's row runs `tick` in a project the keeper does not serve, so no project-side write is checked
Severity: B
Location: tasks.md § Wave 5, 5.1 `test_a_keeper_run_writes_only_fleet_state`
Defect: `main_checkout` is created by `git init` alone. With no `scripts/*_wrapper.py`, `hooklib.project_wrapper` answers None and `select_forge` makes the project unsupported (D11), so the stage writes nothing in it. The file-set oracle therefore sees only host writes. It cannot fail on a project-side file outside `.claude/agent-state/fleet/`, such as D10 step 6's temporary file.
Material-because: UB-5 (the keeper writes only under `<host root>/fleet/` and the registered projects' fleet state directories) is unprotected for its project half.
Proposed-edit: replace "(P-UB-5: after `tick` in a `main_checkout`, every new file" with "(P-UB-5: after `tick` in a `main_checkout` whose `scripts/github_wrapper.py` is a stub that prints `[]`, so the project is served and its `issues.json` and `events.jsonl` exist afterwards, asserted, every new file".

### C1 — P-5.1 is written after the modules it binds, and the Coverage row names IMPL tasks whose `Validates:` omit AC-5.1
Severity: C
Location: tasks.md § Wave 5, 5.1 `test_keeper_imports_and_calls_only_what_it_may`; § Coverage, row AC-5.1
Defect: the row lists IMPL "1.3 to 5.3", but no IMPL task's `Validates:` names AC-5.1. If the wave-5 scan refuses a file of waves 1 to 4, no wave-5 task owns that file.
Material-because: no criterion breaks; the scan can fail and runs before the push. Traceability only.
Proposed-edit: change the Coverage row to "| AC-5.1 | 5.1 | 5.3; the scan covers every file of 1.3 to 5.3 |" and append to 5.1: "A file of an earlier wave that the scan refuses is fixed under 5.3, which owns it for wave 5."

### C2 — the in-process start-up rows leave the keeper's stop handlers installed in the test process
Severity: C
Location: tasks.md § Wave 5, 5.1 (P-1.3, P-1.4's no-child case, P-1.5, P-2.9 in process, P-UB-5)
Defect: only `test_keep_holds_the_lock_and_stops_cleanly` replaces start-up's `signal`. The other rows reach D14 step 7, which registers `keeper.request_stop` for SIGINT and SIGTERM (and SIGBREAK on Windows). Step 9 restores nothing, so after these rows an interrupt of the pytest process sets a finished keeper's flag instead of raising `KeyboardInterrupt`.
Material-because: no criterion breaks; the defect is test-process hygiene.
Proposed-edit: append to the preamble bullet "No skip, no xfail": "Every in-process row that reaches start-up step 7 replaces start-up's `signal` with the recording double through `monkeypatch`."

### C3 — F.1 attributes the client-contract run to the new paths
Severity: C
Location: tasks.md § Final, F.1
Defect: 1.7 edits `.github/workflows/client-contract.yml`, which `on.pull_request.paths` already lists, so that run starts on this PR whatever the new paths say. AC-5.8's discriminating oracle is 1.2's row (P-5.8).
Material-because: no criterion breaks; the evidence claim overstates what the run proves.
Proposed-edit: change "the `client-contract` run its new paths start on the same SHA (AC-5.8)" to "the `client-contract` run on the same SHA (AC-5.8's oracle is 1.2's row)".

### D1 — the Hypothesis scope sentence
Severity: D
Location: tasks.md § Every wave, "No skip, no xfail"
Defect: "Hypothesis only where design § Testing Strategy names it" excludes 3.1's P-4.3 Hypothesis row, which § Correctness Properties names.
Material-because: wording.
Proposed-edit: "Hypothesis only where design § Testing Strategy or § Correctness Properties names it."

## Coverage
| Criterion | TEST | IMPL | Status |
|---|---|---|---|
| AC-1.1 | 2.1, 5.1 | 2.3, 5.3 | COVERED |
| AC-1.2 | 2.1, 5.1 | 2.3, 5.3 | COVERED |
| AC-1.3 | 1.1, 2.1, 5.1 | 1.6, 2.2, 5.3 | COVERED |
| AC-1.4 | 2.1, 5.1 | 2.4, 5.3 | COVERED |
| AC-1.5 | 2.1, 5.1 | 2.4, 5.3 | COVERED |
| AC-2.1 | 1.1, 4.1 | 1.5, 4.2 | COVERED |
| AC-2.2 | 2.1, 4.1 | 2.5, 4.2 | COVERED |
| AC-2.3 | 1.1, 4.1 | 1.5, 4.2 | COVERED |
| AC-2.4 | 4.1 | 4.2 | COVERED |
| AC-2.5 | 3.1, 4.1 | 3.2, 4.2 | COVERED |
| AC-2.6 | 4.1 | 4.2 | COVERED |
| AC-2.7 | 2.1, 3.1 | 2.7, 3.4 | COVERED |
| AC-2.8 | 4.1, 5.1 | 4.2, 5.3 | COVERED |
| AC-2.9 | 5.1 | 5.3 | COVERED |
| AC-3.1 | 1.1, 4.1 | 1.5, 4.2 | COVERED |
| AC-3.2 | 3.1, 4.1 | 3.2, 4.2 | COVERED |
| AC-3.3 | 1.1 | 1.5 | COVERED |
| AC-3.4 | 2.1, 5.1 | 2.2, 5.3 | COVERED |
| AC-4.1 | 3.1, 4.1 | 3.3, 4.3 | GAP (B1: run-file half) |
| AC-4.2 | 2.1, 3.1, 4.1 | 2.6, 3.3, 4.3 | COVERED |
| AC-4.3 | 3.1 | 3.3 (4.3 claims it) | GAP (B1) |
| AC-4.4 | 2.1, 4.1 | 2.2, 4.3 | COVERED |
| AC-5.1 | 5.1 | every IMPL (C1) | COVERED |
| AC-5.2 | 1.1, 3.1 | 1.3, 3.4 | COVERED |
| AC-5.3 | 1.1, 2.1, 3.1, 4.1 | 1.4, 2.5, 2.6, 3.2, 3.4, 4.2 | COVERED |
| AC-5.4 | 2.1 | 2.5 | COVERED |
| AC-5.5 | 1.1, 2.1 | 1.6, 2.6 | COVERED |
| AC-5.6 | 2.1 | 2.5 | COVERED |
| AC-5.7 | 5.2 (`e2e` job of ci.yml); F.1 | 5.3, 5.4 | COVERED |
| AC-5.8 | 1.2; F.1 | 1.7 | COVERED |
| UB-1 | F.1 (diff; `src/hooks/tests/` in CI) | none | COVERED |
| UB-2 | F.1 (diff; wrapper and settings suites) | none | COVERED |
| UB-3 | F.1 (diff; layout and toolchain suites) | none | COVERED |
| UB-4 | 5.2 (`test_e2e_layout.py`); F.1 | none | COVERED |
| UB-5 | 1.1, 5.1 | 1.6, 5.3 | GAP (B2: project half) |
| UB-6 | 1.2 (pins) | 1.7 | COVERED |

Counts: 0 A, 2 B, 3 C, 1 D; 33 COVERED, 3 GAP.
Verdict: NOT-READY
