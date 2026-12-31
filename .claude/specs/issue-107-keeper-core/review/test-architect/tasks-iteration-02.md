# Test architect - tasks iteration 02 (a4a4837) - issue #107

## Iteration-01 findings
- B1 resolved. 4.1 `test_a_rebuild_caches_the_runs_and_the_answer` reads the `issues.json` the stage writes. A stage
  that writes `runs: []`, keeps both runs, or keeps other issue fields fails it. 4.1 `Validates:` is AC-4.1 to
  AC-4.4, and Coverage AC-4.3 is `3.1, 4.1 | 3.3, 4.3`.
- B2 resolved. Without `scripts/framework_settings.py`, `hooklib._settings_module` answers None and
  `delivery_settings` answers `DELIVERY_DEFAULTS` (`host` ""). `project_wrapper` then answers the first existing of
  `gitlab_wrapper.py` and `github_wrapper.py`, which is the stub. With no root record, `hooklib.framework_root`
  answers the checkout. D11 accepts `[]`. D10 step 3's `missing` cause makes step 5 write `issues.json` and step 6
  create `events.jsonl`, so the file-set oracle now sees project-side writes.
- C1 resolved. 5.3 `Validates:` carries AC-5.1 and owns the earlier-wave files the scan refuses. No other wave-5
  task owns a keeper module, so the wave's files stay disjoint.
- C2, C3 and D1 are applied as proposed.

## Renumbering: no gating defect
- Every wave lists its TEST tasks before its IMPL tasks.
- In every wave, the union of the IMPL tasks' `Validates:` equals the union of its TEST tasks' `Validates:`.
- Wave 3's two red failures are both assertions:
  - 3.2 fails on `sorted(paths) == sorted(SUITE_PATHS)` in `test_the_workflow_runs_on_suite_pull_requests_and_weekly_only`.
  - `test_layout.py` `FRAMEWORK_PATH` fails on `src/payload/scripts/fleet.py` until 3.3 creates it.
  - `fleet_keeper/**` resolves by glob from wave 1 on.
- `FRAMEWORK_PATH` cannot match `scripts/fleet.py` (2.1 `stub_copy`, D6), so wave 2 can go green.
- `release.copy_of(*, root)` takes a path, so 2.4 needs nothing from 2.6's `registry.py`.
- `stage.py`'s project entry (3.3) needs `registry.Project` from 2.6, an earlier wave.

### C1 — the Layered bar names one later-wave path, but the same `test_layout.py` rule bars all of them
Severity: C
Location: tasks.md § Every wave, "Layered"
Defect: the bullet bars only `src/payload/scripts/fleet.py`. A module docstring of waves 1 to 3 that describes the
  package by a `src/payload/scripts/fleet_keeper/...` path of a later wave fails
  `test_every_framework_path_named_in_a_live_file_exists` in that wave's green run in the same way. The likely case
  is 1.2's `__init__.py` naming `commands/` or `stages/`.
Material-because: no criterion breaks. A correct implementation need not name such a path, and the failure is
  visible before the commit.
Proposed-edit: replace "No file of waves 1 and 2 names the path `src/payload/scripts/fleet.py`, which 3.3 creates" with
  "No file names a `src/payload/` path that a later wave creates: no file of waves 1 and 2 names
  `src/payload/scripts/fleet.py`, which 3.3 creates, and no docstring names a later wave's `fleet_keeper` module by
  its `src/payload/scripts/` path".

### C2 — the new 4.1 row leaves the run files' location and the issues' order to the test author
Severity: C
Location: tasks.md § Wave 4, 4.1 `test_a_rebuild_caches_the_runs_and_the_answer`
Defect: D10 step 2 reads `<agent-state>/issue-work-orchestrator/runs/*/resume_state.md`, while `write_run` writes
  `runs/<id>/` under the `base` it is given. A row that passes the fleet state directory or the agent-state directory
  as `base` fails a correct stage on `runs`. "Exactly the four fields of `FakeForge`'s answer" also leaves out D10's
  sorting of issues, labels and assignees, which 3.1's row states.
Material-because: no criterion breaks. The oracle is right, and the clarification keeps the row from failing a
  correct stage.
Proposed-edit: replace "the project holds one `write_run` in fleet `MODE` and one not" with "the project holds, with
  `base` = `hooklib.agent_state_dir(directory=<checkout>) / hooklib.ORCHESTRATOR_DIRNAME` (where D10 step 2 reads),
  one `write_run` whose `MODE` is `hooklib.FLEET_MODE` and one whose `MODE` is not". Replace "exactly the four fields
  of `FakeForge`'s answer" with "exactly the four fields of `FakeForge`'s answer, sorted as D10 states".

## Coverage
| Criterion | TEST | IMPL | Status |
|---|---|---|---|
| AC-1.1 | 2.1, 5.1 | 2.3, 5.3 | COVERED |
| AC-1.2 | 2.1, 5.1 | 2.3, 5.3 | COVERED |
| AC-1.3 | 1.1, 2.1, 5.1 | 1.5, 2.6, 5.3 | COVERED |
| AC-1.4 | 2.1, 5.1 | 2.4, 5.3 | COVERED |
| AC-1.5 | 2.1, 5.1 | 2.4, 5.3 | COVERED |
| AC-2.1 | 1.1, 4.1 | 1.4, 4.2 | COVERED |
| AC-2.2 | 2.1, 4.1 | 2.5, 4.2 | COVERED |
| AC-2.3 | 1.1, 4.1 | 1.4, 4.2 | COVERED |
| AC-2.4 | 4.1 | 4.2 | COVERED |
| AC-2.5 | 3.1, 4.1 | 3.3, 4.2 | COVERED |
| AC-2.6 | 4.1 | 4.2 | COVERED |
| AC-2.7 | 2.1, 3.1 | 2.7, 3.3 | COVERED |
| AC-2.8 | 4.1, 5.1 | 4.2, 5.3 | COVERED |
| AC-2.9 | 5.1 | 5.3 | COVERED |
| AC-3.1 | 1.1, 4.1 | 1.4, 4.2 | COVERED |
| AC-3.2 | 3.1, 4.1 | 3.3, 4.2 | COVERED |
| AC-3.3 | 1.1 | 1.4 | COVERED |
| AC-3.4 | 2.1, 5.1 | 2.2, 5.3 | COVERED |
| AC-4.1 | 3.1, 4.1 | 3.3, 4.3 | COVERED |
| AC-4.2 | 2.1, 3.1, 4.1 | 2.6, 3.3, 4.3 | COVERED |
| AC-4.3 | 3.1, 4.1 | 3.3, 4.3 | COVERED |
| AC-4.4 | 2.1, 4.1 | 2.6, 4.3 | COVERED |
| AC-5.1 | 5.1 | 5.3 (refused earlier files included) | COVERED |
| AC-5.2 | 1.1, 3.1 | 1.2, 3.3 | COVERED |
| AC-5.3 | 1.1, 2.1, 3.1, 4.1 | 1.3, 2.5, 2.6, 3.3, 4.2 | COVERED |
| AC-5.4 | 2.1 | 2.5 | COVERED |
| AC-5.5 | 1.1, 2.1 | 1.5, 2.6 | COVERED |
| AC-5.6 | 2.1 | 2.5 | COVERED |
| AC-5.7 | 5.2 (`e2e` job of ci.yml); F.1 | 5.3, 5.4 | COVERED |
| AC-5.8 | 3.2; F.1 | 3.4 | COVERED |
| UB-1 | F.1 (diff; `src/hooks/tests/` in CI) | none | COVERED |
| UB-2 | F.1 (diff; wrapper and settings suites) | none | COVERED |
| UB-3 | F.1 (diff; layout and toolchain suites) | none | COVERED |
| UB-4 | 5.2 (`test_e2e_layout.py`); F.1 | none | COVERED |
| UB-5 | 1.1, 5.1 | 1.5, 5.3 | COVERED |
| UB-6 | 3.2 (pins) | 3.4 | COVERED |

Counts: 0 A, 0 B, 2 C, 0 D; 36 COVERED, 0 GAP.
Verdict: READY
