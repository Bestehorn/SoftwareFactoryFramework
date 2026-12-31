# Test-architect lane — VERIFY iteration 01 (issue #106, PR #214, head 0ec4326)

## Findings

### B1 — F.1's end-to-end evidence is not met: the PR's CI run is red
Severity: B
Location: tasks.md § Final, F.1
Defect: run 52869929623 on head 0ec4326de430 concluded `failure`: `verify (tests)` is `success` (tests/pytest PASS, 10291 passed; tests/hook-suite PASS), but `forge` failed (`test/forge/forge_merge_steward.py::test_a_batch_lands_past_a_failing_pr` errored at setup: `create-pr` got `GitHub API POST .../pulls failed: HTTP 500` from the ephemeral sff-test repository; 56 passed, 1 error) and `report` failed on it, while F.1's oracle is `success` of the tests leg AND of `report` on the head SHA (1 failure across 2 jobs, 1 cause; the diff touches no file under `test/forge/` and no wrapper file).
Material-because: AC-1.3, AC-2.1, AC-3.1, AC-3.2, UB-7 and UB-8 take their end-to-end evidence from F.1 (tasks.md § Coverage); unmaintainable-by-rule `remote-ci-must-pass.md`: the push is not done until the run on the pushed SHA is green.
Proposed-edit: no spec or test text changes. Clear the forge job's failure per `remote-ci-must-pass.md`, add `evidence/ci-verdict.txt` holding the `get-run` and `get-jobs` output of a `ci` run on 0ec4326 whose `verify (tests)` and `report` conclude `success`, then change F.1's `- [ ]` to `- [x]`.

### C1 — three AC-3.3 clauses have no row that isolates them
Severity: C
Location: src/hooks/tests/test_fleet_gates.py § REFUSED_COMMANDS; test/test_gate_fleet_stop_properties.py § POISONS
Defect: an unquoted `)` appears only after an unquoted `(` (`subshell`, poison ` (x)`) and every unquoted `{` before an unquoted `}` (the brace rows, poisons ` {-f,x}`, ` {a,b}`), which the scanner refuses first or later, and every open-quote row leaves a `"` open, so a scanner without `)` or `{` in `FORBIDDEN_UNQUOTED`, or one that checks only an open double quote, passes the suite; the gate at 0ec4326 refuses all three (`FORBIDDEN_UNQUOTED`, `_CommandScanner.finish`).
Proposed-edit: add `RefusedCommand(case_id="lone-paren", command="git add x )")`, `RefusedCommand(case_id="lone-open-brace", command="git add x {")` and `RefusedCommand(case_id="commit-open-single-quote", command="git commit -m 'open")` to `REFUSED_COMMANDS`, and `" )"`, `" {"` and `" 'open"` to `POISONS`.

### C2 — AC-1.1's notice withholding rests on the notice's current wording
Severity: C
Location: src/hooks/tests/test_reinject.py § test_a_live_leg_is_given_no_desktop_instruction
Defect: the leg's stdout is checked for desktop instructions only, which catches the revision notice because today's `REVISION_NOTICE.md` names `CronCreate` and `wait-landed`; a release notice without them leaves "SHALL withhold the revision notice" with no failing oracle.
Proposed-edit: after `out = ...`, add `notice = lib.revision_notice(hooks_dir=HOOKS, today=pinned_clock)` and `assert notice is not None and notice not in out, "a live fleet leg was given the revision notice (AC-1.1)"`.

### C3 — the wave-1 commit carries wave 2's TEST rows, deselected in its green capture
Severity: C
Location: evidence/wave-1-green.txt; tasks.md § Every wave, Captures
Defect: commit a85a6a0 holds task 2.1's tests in `test_fleet_gates.py`, and the wave-1 green capture deselects the three that fail on the stub gate; test-first still holds (evidence/wave-2-red.txt fails them on `assert 0 == 2` before IMPL commit 467915f).
Proposed-edit: append to § Every wave, Captures: "A green capture that runs a file holding a later wave's TEST rows deselects each by name."

## Checked, no finding

- Test-first order: wave-1-red is 44 failed / 332 passed, every failure an `AssertionError` or the stand-in's `Failed` (follow verdict computed), none an import, attribute or `NotImplementedError`; wave-2-red is 48 failed / 47 passed, all on `assert 0 == 2` or the property's assertion; each IMPL commit follows its red capture.
- P-AC3: `WORD`, `MESSAGE`, `INVOCATION` (add, quoted commit, the two pushes of `BRANCH`, `git -C <word> add -A`), `DRAIN` (1 to 4 invocations, one of `&&`, `;`, line break, `||`) and the 17 `POISONS` are design § Correctness Properties' strategies verbatim; the property quantifies over the domain P-AC3 states and loads the product gate by path, failing on the assertion when it is absent.
- No skip, xfail or deselect enters any test file or `pyproject.toml` (`git diff -G`); the one relaxed assertion (`test_a_run_failing_one_field_test_never_reaches_the_ownership_check`, fleet-mode rows) is design § Testing Strategy's restatement, and its caller check is falsifiable because `hooklib.owned_parked_leg` calls `fleet_ownership` directly.
- Local, on the worktree as it stood: the five files, 471 passed; CI's run on 0ec4326 is authoritative. The four E2E dispatcher tests run in its `verify (tests)` (`test_fleet_gates.py` 100 % executed).

## Coverage

| Criterion | Test(s) (task) | Status |
|---|---|---|
| AC-1.1 | test_reinject `test_a_live_leg_is_given_no_desktop_instruction` (1.1) | COVERED (C2) |
| AC-1.2 | test_stop_gates `test_loop_live_leg_texts_name_no_desktop_instruction`, `..._message_functions_...` (1.2) | COVERED |
| AC-1.3 | test_reinject `test_a_live_leg_is_told_to_park`; test_stop_gates `test_loop_live_leg_is_told_to_park[contract]` (1.1, 1.2; F.1) | COVERED |
| AC-1.4 | `test_loop_live_leg_is_told_to_park[queued, queued-without-pr, handoff-refused, handoff-refused-without-pr]` (1.2) | COVERED |
| AC-1.5 | `test_loop_live_leg_is_told_to_park[fix]` (1.2) | COVERED |
| AC-2.1 | test_fleet_gates `test_an_api_error_of_a_live_leg_queues_no_resume`, `test_stop_failure_through_the_dispatcher` (1.4; F.1) | COVERED |
| AC-3.1 | `test_a_stopped_leg_is_refused_with_park_now`, `test_the_stop_gate_through_the_dispatcher` (2.1; F.1) | COVERED |
| AC-3.2 | `test_a_stopped_leg_may_write_its_state_file`, `..._may_commit_and_push_its_branch`; `test_drain_commands_are_allowed` (2.1, 2.2) | COVERED |
| AC-3.3 | `test_a_command_that_is_not_a_drain_command_is_refused`; `test_one_poison_refuses_a_drain_command` (2.1, 2.2) | COVERED (C1) |
| AC-3.4 | `test_the_stop_gate_allows_without_a_stopped_live_leg` (2.1) | COVERED |
| AC-4.1 | test_reinject `test_a_live_leg_with_a_stale_framework_is_told_the_keeper_moves_it` (1.1) | COVERED |
| AC-4.2 | test_stop_gates `test_loop_live_leg_stale_framework_names_the_keeper` (1.2, real git) | COVERED |
| AC-5.1 | the four `..._without_a_live_leg_...` / `..._allows_without_...` tests; existing suites unchanged (0.6, 1.1, 1.2, 1.4, 2.1) | COVERED |
| AC-5.2 | `test_loop_outside_the_fleet_mode_reads_no_host_root` (1.2) | COVERED |
| UB-1 | `test_desktop_texts_are_today_s`; `FLEET_CONTRACT` head check; existing suites (0.6, 1.1, 1.2) | COVERED |
| UB-2 | `test_session_start_without_a_live_leg_is_today_s` (FOLLOW lines); follow suites unchanged (0.6, 1.1) | COVERED |
| UB-3 | test_delivery_gates unchanged; `gate_claim.py` not in the diff (0.6) | COVERED |
| UB-4 | `test_loop_outside_the_fleet_mode_reads_no_host_root`; restated session-verdict test (1.2, 1.3) | COVERED |
| UB-5 | host-root equality after every new test (1.1, 1.2, 1.4, 2.1) | COVERED |
| UB-6 | `test_the_stop_gate_judges_only_tools_the_matcher_routes_today`; test_framework_entries and the template unchanged (0.6, 2.1) | COVERED |
| UB-7 | `test_the_stop_gate_through_the_dispatcher` (`--no-verify` refused by spec-tdd-gate); test_dispatcher unchanged (0.6, 2.1; F.1) | COVERED |
| UB-8 | silent exit 0 in 1.4's tests; `supervisor.py`, `supervise.md` not in the diff (0.6, 1.4; F.1) | COVERED |

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B); 22 COVERED, 0 GAP.
