# Test-architect lane — tasks iteration 01 (commit e0fc6fe)

## Findings

Every criterion has a TEST task that writes its Correctness Properties row, and an IMPL task or a stated reason for
none. In each wave the TEST tasks come before the IMPL tasks. The files in each wave do not overlap (W1: F | L, G, E |
fake | `ci.yml`, `forge-suite.md`; W2: F | E | scenario | fake | conftest | verifier, `aws-runner.md`, map; W3: F |
fake). The rows that pass in a red run are only the pins the preamble names. F.1 names the `e2e` job,
`run_checks.py --group e2e`, `wait-run` and `get-run`. No A and no B.

### C1 — Wave 2's green run leaves out the tests that read the map 2.6 rewrites
Severity: C
Location: tasks.md § Every wave "Captures"; § 2.6
Defect: 2.6 rewrites `docs/forLLMConsumption.md` and has to keep "the map under its cap". Wave 2's green run covers
only F, E and 1.5's guards, so the map's readers first run in CI: `test/test_instruction_corpus_budget.py` (the cap),
L `test_the_map_names_the_forge_suite` and G `test_the_map_names_the_gitlab_forge_suite`.
Proposed-edit: append to "Captures": "Wave 2's green also runs `test/test_forge_suite_layout.py`,
`test/test_forge_gitlab_layout.py` and `test/test_instruction_corpus_budget.py`, which read the map 2.6 edits."

### C2 — 0.1 does not give the stub dataclasses their fields
Severity: C
Location: tasks.md § 0.1
Defect: The text says "`Arguments`, … with a placeholder body" and that `parse_arguments` returns "a placeholder of its
declared type". That allows an `Arguments` stub without D1's six fields. 1.1's property reads those fields off the
result, so Wave 1's red run would fail on an `AttributeError`, which the preamble's red rule forbids.
Proposed-edit: replace "`Arguments`, `Script`, `Step`, `HookEntry`, `HookOutcome`, `HookRunner` and `Session`" with
"`Arguments`, `HookEntry` and `HookOutcome` as frozen dataclasses with the fields D1 and D4 give them, and `Script`,
`Step`, `HookRunner` and `Session`".

### C3 — UB-1's guarded load can reuse modules other code already loaded
Severity: C
Location: tasks.md § 2.2
Defect: D8's conftest reuses a `sys.modules` entry that was loaded from the same file. In the default run,
`test/client_contract/conftest.py` has already put `fleet_installed_clone` and `forge_ephemeral` there. A load under
`offline_guard` and `_no_process_start` that does not remove them first therefore runs their bodies outside the
guard. `test/test_client_contract_layout.py` `_load_conftest_offline` removes them first.
Proposed-edit: replace "the conftest's load under `offline_guard` and `_no_process_start` (UB-1)" with "the
conftest's load under `offline_guard` and `_no_process_start`, with `fake_claude`, `fleet_installed_clone` and
`forge_ephemeral` first taken off `sys.modules` as `_load_conftest_offline` does (UB-1)".

### C4 — AC-4.2's collection check already passes on today's tree
Severity: C
Location: tasks.md § 2.2
Defect: The row identifies the verifier only by its new file name. Today the group collects the verifier's test from
`e2e_runner_deployed.py`, and the check still holds: the collected pairs equal the AST set and include nothing from
`verify_deployed_runner.py`. So Wave 2's red run of `test_the_e2e_group_collects_one_test_per_entry` fails only on
AC-4.3's part, and a copy of the verifier left under an `e2e_*.py` name would also pass AC-4.2's part.
Proposed-edit: in 2.2, replace "with AC-4.2's and AC-4.3's collection oracles" with "with AC-4.2's and AC-4.3's
collection oracles, AC-4.2's also requiring that no test the group collects is
`test_the_deployed_runner_matches_the_settings`".

### C5 — Pushing the branch alone starts no run for F.1 to wait on
Severity: C
Location: tasks.md § F.1
Defect: `ci.yml` runs on `pull_request`, on push to `main` and on `workflow_dispatch`. A push of the issue branch
alone starts no run, so `wait-run` has nothing to wait on.
Proposed-edit: replace "After one push, the run is awaited" with "After one push, the pull request's `ci` run on the
pushed SHA is awaited".

### D1 — The "Red" command reads as if it runs 2.3's live file
Severity: D
Location: tasks.md § Every wave "Captures"
Proposed-edit: replace "Red: `python scripts/run_tests.py <the wave's TEST files>`" with "Red:
`python scripts/run_tests.py <the wave's TEST files but 2.3's>`".

### D2 — The coverage table leaves F.1 out of the AC-5.1 and AC-5.2 rows
Severity: D
Location: tasks.md § Coverage
Proposed-edit: replace "| AC-5.1, AC-5.2, AC-5.3, AC-5.4 | 1.2 | 1.4 |" with "| AC-5.1, AC-5.2, AC-5.3, AC-5.4 | 1.2;
AC-5.1 and AC-5.2 also live F.1 | 1.4 |", matching F.1's `Validates:`.

Residuals: none.

## Coverage

F = `test/test_fake_claude.py`, E = `test/test_e2e_layout.py`, L = `test/test_forge_suite_layout.py`,
G = `test/test_forge_gitlab_layout.py`.

| Criterion | TEST task(s) | IMPL task(s) | Status |
|---|---|---|---|
| AC-1.1 | 1.1 (property, refusals, AST), 2.1 (four plan shapes) | 1.3, 2.4 | COVERED |
| AC-1.2 | 2.1, 3.1 (StopFailure under the flag) | 2.4, 3.2 | COVERED |
| AC-1.3 | 2.1; live 2.3 | 2.4 | COVERED |
| AC-1.4 | 2.1, 3.1 (StopFailure payload); live 2.3 | 2.4, 3.2 | COVERED |
| AC-1.5 | 2.1 | 2.4 | COVERED |
| AC-1.6 | 2.1 | 2.4 | COVERED |
| AC-1.7 | 2.1 (cap a literal of the test) | 2.4 | COVERED |
| AC-1.8 | 1.1 | 1.3 | COVERED |
| AC-2.1 | 1.1 | 1.3 | COVERED |
| AC-2.2 | 2.1; live 2.3 | 2.4 | COVERED |
| AC-2.3 | 3.1 | 3.2 | COVERED |
| AC-2.4 | 3.1 | 3.2 | COVERED |
| AC-2.5 | 3.1 | 3.2 | COVERED |
| AC-2.6 | 3.1 (parametrized) | 3.2 | COVERED |
| AC-2.7 | 3.1 | 3.2 | COVERED |
| AC-3.1 | 2.2; live 2.3 | 2.5 | COVERED |
| AC-3.2 | 1.5 (`test_installed_clone.py`), 2.2; live 2.3 | 2.5 | COVERED |
| AC-4.1 | 2.2 | none: the names 0.1, 2.3, 2.6 give | COVERED |
| AC-4.2 | 2.2 | 2.5, 2.6 | COVERED |
| AC-4.3 | 2.2 | 2.6 | COVERED |
| AC-4.4 | 2.2 | 2.5, 2.6 | COVERED |
| AC-4.5 | 2.2 | 2.5, 2.6 | COVERED |
| AC-5.1 | 1.2 (E); live F.1 | 1.4 | COVERED |
| AC-5.2 | 1.2 (E); live F.1 | 1.4 | COVERED |
| AC-5.3 | 1.2 (E) | 1.4 | COVERED |
| AC-5.4 | 1.2 (L, G, altered copies) | 1.4 | COVERED |
| UB-1 | 2.2 | 0.1, 2.5 | COVERED |
| UB-2 | 1.5 (guards, `ci.yml` diff) | 1.4 | COVERED |
| UB-3 | 1.5 (`test/cdk/test_boundaries.py`) | 1.4 | COVERED |
| UB-4 | 1.5 (`test_installed_clone.py`, diff) | none: no task edits the files | COVERED |
| UB-5 | 1.5 (`test_toolchain_integrity.py`, diff) | none: no task edits the files | COVERED |
| UB-6 | 1.2, 2.2 | 1.4 | COVERED |
| E2E | live 2.3; F.1 (job `e2e`, read through the wrapper) | 1.4, 2.4, 2.5 | COVERED |

All 33 rows are COVERED; none is a GAP.

A: 0, B: 0, C: 5, D: 2

CLEAN

Verdict: READY
