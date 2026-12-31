# Test-architect lane — VERIFY iteration 02 (issue #106, PR #214, head 8e03fe7, delta from 0ec4326)

## Findings

### B1 — F.1's end-to-end evidence is still not met: the run on head 8e03fe7 is red
Severity: B
Location: tasks.md § Final, F.1; evidence/ci-verdict.txt
Defect: run 52879081738 (`pull_request`, head_sha 8e03fe74597f, attempt 1) concluded `failure`: `verify (tests)` is `success` (`report`'s CHECK SUMMARY 7 passed, 0 failed, tests/pytest and tests/hook-suite PASS), but `forge` failed (1 failed, 46 passed, 10 errors: `forge_claim_race.py::test_concurrent_claimers_leave_one_holder` and ten `forge_issue_search.py` setups, each a `create-issue` answered `GitHub API POST .../issues failed: HTTP 500` by the ephemeral sff-test repository) and `report` failed on `forge job: failure` alone; 11 failures across 2 jobs, 1 cause, and the diff 0ec4326..8e03fe7 touches no file under `test/forge/` or `src/payload/`. `evidence/ci-verdict.txt` records only 0ec4326's runs, which predate this commit's gate and test changes.
Material-because: AC-1.3, AC-2.1, AC-3.1, AC-3.2, UB-7 and UB-8 take their end-to-end evidence from F.1, whose oracle is `success` of the tests leg AND of `report` on the head SHA; unmaintainable-by-rule `remote-ci-must-pass.md`: the push is not done until the run on the pushed SHA is green.
Proposed-edit: no spec or test text changes. Clear the forge job's failure on 8e03fe7 per `remote-ci-must-pass.md` (as `rerun 52869929623 --failed-only` cleared 0ec4326's), append to `evidence/ci-verdict.txt` the `get-run` and `get-jobs` output of a `ci` run on 8e03fe7 whose `verify (tests)` and `report` conclude `success`, then change F.1's `- [ ]` to `- [x]`.

### C1 — Residual: GitHub answered HTTP 500 to a forge-suite create in both PR runs
Severity: C
Location: § Residuals (outside the ask)
Defect: run 52869929623 (`create-pr`, POST .../pulls) and run 52879081738 (`create-issue`, POST .../issues) each lost the `forge` job to one HTTP 500 at fixture setup; `python scripts/memory_compile.py search "HTTP 500"` answers "no hits".
Proposed-edit: one `python scripts/memory_compile.py ledger add` row (subject: forge suite; finding: a GitHub 500 to a create POST at setup fails the forge job, two runs of PR #214; evidence: the two run ids), committed with this change.

## Checked, no finding

- Iteration-01 C1 closed: `REFUSED_COMMANDS` gains `lone-paren` (`git add x )`), `lone-open-brace` (`git add x {`), `lone-open-paren` and `commit-open-single-quote` (`git commit -m 'open`); `POISONS` gains `" )"`, `" {"`, `" 'open"`. Each example row is a `git add`/`git commit` invocation once the clause is removed, so a scanner without `)` or `{` in `FORBIDDEN_UNQUOTED`, or a `finish` that checks only `"`, allows it and the row fails (`gate_fleet_stop._CommandScanner._plain`, `finish`).
- Iteration-01 C2 closed: `test_a_live_leg_is_given_no_desktop_instruction` computes `lib.revision_notice(hooks_dir=HOOKS, today=pinned_clock)`, asserts it non-None, present in the record-less control, and absent (whole and by heading) from the leg's stdout; the oracle no longer rests on the notice's wording.
- Restated Glossary "State-file write" and D5 `is_state_write`, each clause with a failing row: at least one target (`Write-no-target`, `Write-input-list` refused); every target the state file (`Edit-file-path-src-path-state`, and both Kiro tools with `file_path` the state and `path` `src/x.py`, refused — the 0ec4326 first-field rule allows the latter); an empty field is no target (`fs_write-file-path-empty-path-state` allowed); both fields the state (`Edit-file-path-state-path-state` allowed); a `~` first component (`fs_write-home-detour-state` refused, which joined to the project resolves to the state file); `OSError`, `ValueError`, `RuntimeError` answer false (`test_a_state_target_that_cannot_be_resolved_is_refused`, `Path.resolve` raising for the target alone; without the `except` the gate raises and the test fails).
- Stronger oracles, none weaker: every removed assertion of the five files moved into `refused`, `drain_allowed` or `_stale_live_leg` unchanged or tightened (`PARK_NOW_TEXT in stderr` became the full present/absent fragment sets plus one `BLOCK` or `ALLOW_DRAIN` decision-log line); `git diff -G` adds no skip, xfail, deselect or `importorskip`, and `pyproject.toml` is not in the diff.
- New oracles match the design: `empty`, `git`, `git -C` refused (D5 `is_drain_command` "at least one", `is_drain_invocation` "none left is false"); `two-dir-options` allowed; `push-of-the-placeholder` refused (`lib.is_placeholder`); `fs_write-drain-command` refused (step 7, `SHELL_TOOLS`); a call naming no tool allowed and unlogged (step 1); the dismissal rows log today's reason (D4); the cap row logs `FRAMEWORK_AUTO_ACK` then `ALLOW_AT_CAP`, the block row `framework=FLEET` (D3); the leg's reinject line ends ` fleet=leg trunk=<key>` with no ` framework=` (D2).
- Local: `evidence/verify-fix-green.txt`, seven files, 565 passed; CI's `verify (tests)` on 8e03fe7 is `success`.

## Coverage

| Criterion | Test(s) (task) | Status |
|---|---|---|
| AC-1.1 | test_reinject `test_a_live_leg_is_given_no_desktop_instruction`, notice asserted absent (1.1) | COVERED |
| AC-1.2 | test_stop_gates `test_loop_live_leg_texts_name_no_desktop_instruction`, `..._message_functions_...` (1.2) | COVERED |
| AC-1.3 | `test_a_live_leg_is_told_to_park`; `test_loop_live_leg_is_told_to_park[contract]` (1.1, 1.2; F.1) | COVERED |
| AC-1.4 | `test_loop_live_leg_is_told_to_park[queued…, handoff-refused…]` (1.2) | COVERED |
| AC-1.5 | `test_loop_live_leg_is_told_to_park[fix]` (1.2) | COVERED |
| AC-2.1 | `test_an_api_error_of_a_live_leg_queues_no_resume`, `test_stop_failure_through_the_dispatcher` (1.4; F.1) | COVERED |
| AC-3.1 | `test_a_stopped_leg_is_refused_with_park_now`, `test_a_state_target_that_cannot_be_resolved_is_refused`, `test_the_stop_gate_through_the_dispatcher` (2.1; F.1) | COVERED |
| AC-3.2 | `..._may_write_its_state_file`, `..._named_in_both_fields`, `..._may_commit_and_push_its_branch`; `test_drain_commands_are_allowed` (2.1, 2.2) | COVERED |
| AC-3.3 | `test_a_command_that_is_not_a_drain_command_is_refused`; `test_one_poison_refuses_a_drain_command` (2.1, 2.2) | COVERED |
| AC-3.4 | `test_the_stop_gate_allows_without_a_stopped_live_leg`, `..._allows_a_call_that_names_no_tool` (2.1) | COVERED |
| AC-4.1 | `test_a_live_leg_with_a_stale_framework_is_told_the_keeper_moves_it` (1.1) | COVERED |
| AC-4.2 | `test_loop_live_leg_stale_framework_names_the_keeper`, `..._at_the_cap_falls_through_to_the_brake`, `..._logs_the_fleet_verdict` (1.2) | COVERED |
| AC-5.1 | the `..._without_a_live_leg_...` tests; `test_a_live_leg_failure_that_today_s_test_dismisses_logs_today_s_reason`; existing suites (0.6, 1.1, 1.2, 1.4, 2.1) | COVERED |
| AC-5.2 | `test_loop_outside_the_fleet_mode_reads_no_host_root` (1.2) | COVERED |
| UB-1 | `test_desktop_texts_are_today_s`; `FLEET_CONTRACT` head check; existing suites (0.6, 1.1, 1.2) | COVERED |
| UB-2 | `test_session_start_without_a_live_leg_is_today_s`; follow suites unchanged (0.6, 1.1) | COVERED |
| UB-3 | test_delivery_gates unchanged; `gate_claim.py` not in the diff (0.6) | COVERED |
| UB-4 | `test_loop_outside_the_fleet_mode_reads_no_host_root`; restated session-verdict test (1.2, 1.3) | COVERED |
| UB-5 | host-root equality after every new test (1.1, 1.2, 1.4, 2.1) | COVERED |
| UB-6 | `test_the_stop_gate_judges_only_tools_the_matcher_routes_today`, `..._allows_a_call_that_names_no_tool`; test_framework_entries unchanged (0.6, 2.1) | COVERED |
| UB-7 | `test_the_stop_gate_through_the_dispatcher` (`--no-verify` refused by spec-tdd-gate); test_dispatcher unchanged (0.6, 2.1; F.1) | COVERED |
| UB-8 | silent exit 0 in 1.4's tests and the dismissal rows; `supervisor.py`, `supervise.md` not in the diff (0.6, 1.4; F.1) | COVERED |

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B); 22 COVERED, 0 GAP.
