# Spec review — issue #103 tasks, iteration 01 (commit e0fc6fe)

## A — Execution blockers

None.

## B — User-intent deviations

None.

## C — Clarifications / risks

### C1 — F.1 waits for a run that a branch push does not start
Severity: C
Location: tasks.md § Final, F.1
Defect: "After one push, the run is awaited" names no pull request, while `.github/workflows/ci.yml` `on:` starts a
push run only for `main` (`push: branches: [main]`, pinned by `test/test_forge_suite_layout.py` `EXPECTED_TRIGGERS`),
so the branch's run exists only once the pull request is open.
Material-because: not gating; issue-work-orchestrator § PR step 4 opens the pull request after the push, and the
precedent `.claude/specs/issue-99-client-contract-suite/tasks.md` F.1 says "one push and the pull request".
Proposed-edit: replace "After one push, the run is awaited" with "After one push and the pull request (`ci.yml` runs a
branch only on `pull_request`), the pull request's run is awaited".

### C2 — `get-run` does not print the job conclusions F.1 takes as its evidence
Severity: C
Location: tasks.md § Final, F.1
Defect: F.1 reads "`success` of its `e2e` and `report` jobs" with `get-run`, but `cmd_get_run`
(`src/payload/scripts/github_api/commands/ci.py`) prints the run object (its `conclusion`, `head_sha`), not its jobs;
`get-jobs <id>` (`cmd_get_jobs`) and `get-pr-checks` print each job's conclusion.
Material-because: not gating; the run's `conclusion` is `success` only if `report`, which fails unless `e2e` succeeded
(D11), succeeded.
Proposed-edit: replace "and read with `python scripts/github_wrapper.py get-run`;" with "and read with
`python scripts/github_wrapper.py get-run` (conclusion and head SHA) and `get-jobs` (each job's conclusion);".

### C3 — Wave 2's green capture holds no reader of the map that 2.6 edits
Severity: C
Location: tasks.md § Every wave "Captures"; task 2.6
Defect: 2.6 rewrites the `test/e2e/` and `test/e2e_installer/` entries of `docs/forLLMConsumption.md` "the map under
its cap", but Wave 2's green run is `test/test_fake_claude.py`, `test/test_e2e_layout.py` and 1.5's guards; the map's
readers are `test/test_forge_suite_layout.py` `test_the_map_names_the_forge_suite`, `test/test_forge_gitlab_layout.py`
`test_the_map_names_the_gitlab_forge_suite` and `test/test_instruction_corpus_budget.py` (the cap).
Material-because: `post-activity.md` item 1 (run the affected tests); CI's full suite still runs them, so not gating.
Proposed-edit: append to the "Captures" bullet: "Wave 2's green run adds the map's readers for 2.6:
`test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py` and `test/test_instruction_corpus_budget.py`."

## D — Minor nits

### D1 — The Wave 1 heading omits D10, part of which 1.4 builds
Severity: D
Location: tasks.md § Wave 1 heading
Defect: 1.4 writes D10's `ci.yml` header line and its `docs/forge-suite.md` sentences; the heading lists D1, D2, D3's
validation, D11 and D12 only.
Proposed-edit: heading "(D1, D2, D3's validation, D10's `ci.yml` header and `docs/forge-suite.md`, D11, D12)".

### D2 — 1.1's by-path loads leave out L, which AC-1.8's row reads
Severity: D
Location: tasks.md § Wave 1, 1.1
Defect: design § Correctness Properties AC-1.8 checks the fake with L's `string_constants`
(`test/test_forge_suite_layout.py`), but 1.1 lists the loads as the fake, `stream_reader.py`, `session_builder.py`,
`hooklib.py` and `offline_guard`'s module only.
Proposed-edit: after "then `hooklib.py`)" insert "; L inside the AC-1.8 body for `string_constants`, as
`test/test_framework_install_ci_job.py` `_layout` does".

### D3 — 1.5 is labelled TEST but writes no file and follows the IMPL it guards
Severity: D
Location: tasks.md § Wave 1, 1.5; § Coverage row "UB-2, UB-3"
Defect: 1.5 is a guard run that is green before and after 1.4, listed after 1.3 and 1.4, while the other TEST tasks
precede their IMPL tasks; the label reads as a red-first test.
Proposed-edit: replace "1.5 TEST: the unchanged-behaviour guards" with "1.5 GUARD (no red run): the
unchanged-behaviour guards".

## Checks that passed

Every design element is built by a task: D1, D2 and D3's validation by 1.3; D3's loop, D4 to D6 by 2.4; D3's other
endings, D4's and D5's StopFailure parts and D7 by 3.2; D8 by 2.5; D9 by 2.3; D10 by 1.4 and 2.6; D11 by 1.4; D12 by
1.2 and 2.2; every path in design § Files is in a task's Files. Within each wave the Files are disjoint (Wave 1: 1.1,
1.2, 1.3, 1.4; Wave 2: 2.1 to 2.6; Wave 3: 3.1, 3.2), and no task reads output of a later wave. Wave 0 stubs every
name the TEST tasks call; the files and jobs they read are asserted present first (`job_named`, `is_file`). Every
task names Files and Validates. No task's Files holds a toolchain file: `config/toolchain.json` lists none of them, and
its `templates/ci/*` note makes `.github/workflows/ci.yml` the project's own. F.1 is CI's `e2e` job, read through
`scripts/github_wrapper.py`, with no human step. tasks.md is under the tier-M cap and holds no line number, byte count
or duration. Every AC and UB id has a TEST and an IMPL row in § Coverage; no task adds a requirement. 1.4 keeps each
`docs/forge-suite.md` credential section passing `says_only_local_machines_need_it`, whose words ("only", "machine",
"locally") the D10 rewrite has to keep.

Verdict: READY
