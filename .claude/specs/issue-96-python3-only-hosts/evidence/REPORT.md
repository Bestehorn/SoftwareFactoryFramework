# Evidence report — issue #96

Tier M, three waves and one rework after VERIFY (DL-008). Design review: 4 iterations, approved as reviewed at the cap
(DL-007); tasks review: 2 iterations.

Shorthand: HI `src/hooks/tests/test_hook_interpreter.py`, DI `src/hooks/tests/test_dispatcher.py`, KC
`test/test_kiro_hook_commands.py`, SP `test/test_setup_prompts_hook_interpreter.py`; (sub) marks a real child process
under a restricted PATH.

| Criterion | Tests | Capture | Verdict |
|---|---|---|---|
| AC-1.1 per-host entries written on a python3 host | DI `test_local_registration_writes_removes_and_preserves`, `test_a_python3_only_path_starts_the_per_host_entry` (sub) | red/wave-2, green/wave-2 | pass |
| AC-1.2 the per-host entry starts and blocks | DI `test_a_python3_only_path_starts_the_per_host_entry` (sub) | red/wave-2, green/wave-2 | pass |
| AC-1.3 the self-test judges the per-host record | DI `test_the_selftest_judges_the_per_host_record` (sub) | red/wave-2, green/wave-2, green/rework-1 | pass |
| AC-1.4 `--check` reports a missing, stale, duplicated or unreadable record | DI `test_registration_check_reports_per_host_drift` (duplicate and unreadable cases added in rework) | red/wave-2, green/rework-1 | pass |
| AC-1.5 every other key and hook kept | DI `test_local_registration_writes_removes_and_preserves` (a marker-ending project hook and malformed entries added in rework) | red/wave-2, green/rework-1 | pass |
| AC-2.1 the shared block unchanged | DI `test_registration_block_is_the_launcher_in_exec_form`, `test_the_per_host_block_differs_only_by_command_and_marker` | green/wave-2 | pass |
| AC-2.2 no per-host entry on a python host | DI `test_local_registration_writes_removes_and_preserves` | red/wave-2, green/wave-2 | pass |
| AC-2.3 a per-host entry steps aside where `python` resolves | DI `test_a_per_host_entry_steps_aside_on_a_both_path` (sub) | red/wave-2, green/wave-2 | pass |
| AC-2.4 the self-test on a python host | DI `test_the_selftest_judges_the_per_host_record` (sub; every line passes, asserted in rework) | green/rework-1 | pass |
| AC-3.1 one resolver | HI `test_the_resolver_prefers_python_then_python3`; DI `test_only_the_resolver_looks_an_interpreter_up` | red/wave-1, green/wave-1, green/wave-2 | pass |
| AC-3.2 no interpreter reported | HI resolver cases; DI `test_a_host_without_an_interpreter_is_reported`, the resolver-error cases | red/wave-1, red/wave-2, green | pass |
| AC-3.3 exec form | DI the two block tests | green/wave-2 | pass |
| AC-3.4 the Kiro commands from one builder | KC | red/wave-3, green/wave-3 | pass |
| AC-3.5 without the library | DI `test_without_the_library_the_per_host_commands_refuse` | red/wave-2, green/wave-2 | pass |
| AC-4.1 the setup and update prompts | SP Part 6.2, 12.1, 12.2, step 9 rows | red/wave-3, green/wave-3 | pass |
| AC-4.2 the Kiro host check | SP `test_setup_kiro_checks_the_interpreter_before_the_descriptors` (the stop instruction itself, rework) | red/wave-3, green/rework-1 | pass |
| AC-4.3 the retired claim | SP stale-phrase rows | red/wave-3, green/wave-3 | pass |
| AC-5.1, AC-5.2 python3-only, python-only and both PATHs | DI (sub) rows | green/wave-2 | pass |
| AC-5.3 run in CI's `verify` job, none skipped | CI `verify (tests)`: `testpaths: src/hooks/tests, src/payload/test, test`, `6200 passed`, no skipped line | verify/full-suite.txt | pass |
| UB-1 launcher, flags, timeouts, matchers | DI block tests | green/wave-2 | pass |
| UB-2 `registration_check` judges the shared file | DI `test_registration_check_reports_per_host_drift` and the three existing `--check` tests | green/wave-2 | pass |
| UB-3 the Store-alias predicate | HI resolver cases | green/wave-1 | pass |
| UB-4 `python_interpreter` | HI `test_python_interpreter_is_unchanged` | red/wave-1 (passes), green/wave-1 | pass |
| UB-5 fail open | DI the fail-open test with its per-host spawn (sub) | green/wave-2 | pass |

Red for the right reason: red/wave-1 (4 failed, 2 passed), red/wave-2 (9 failed, 12 passed) and red/wave-3 (14
failed) fail on assertions only (`red_for_right_reason.py` OK, verify/refutation-report.md § 4). Green: wave-1 195
passed, wave-2 201, wave-3 307, rework-1 111.

Verifier (verify/refutation-report.md): 72 mutants on dce489d, 62 killed, M1.8 not run (a macOS/Linux branch on a
Windows host; CI ran it on Linux). Nine survived. Five break a criterion (M2.8 and M2.12, AC-1.5; M2.23 and M2.24,
AC-1.4 and AC-1.3; M3.18, AC-4.2), so the verdict was `REFUTED AC-1.3 AC-1.4 AC-1.5 AC-4.2`. The rework added test
cases for those five and for M2.11 and M2.26, and changed no behaviour (DL-008). Rework round
(verify/rework-1-mutants.txt, on 79c2515): all seven are killed, and so are the remaining wave-2 mutants and four new
ones on the `FIELD_*` lines. M2.32 and M2.36 (design wording, no criterion) and R3 (an older-form branch of
`_is_framework_entry`, unchanged since f975a98) survive, so the verdict is `VERIFIED`.

Other lanes: security and best practice CLEAN; standards 3 B (named arguments in `hooks.py` and in the new tests,
fixed; two commit subjects over 72 characters, reworded on a new branch, DL-009); devops 2 B (the venv condition on
the `--check` checklist item and the Kiro host check, fixed); test coverage 1 B (AC-2.4, fixed).

Rework 2 (DL-010): CI run 51264321515 on the first head of PR 149 failed one forge case, `forge_claim_race.py::test_concurrent_claimers_leave_one_holder`: a lost claim race logged the create's raw `HTTP 422` because the re-read did not show the winner's label yet. The golden case `start-issue/exit-1/name-taken-label-not-yet-readable-is-a-refusal` reproduces it (red/rework-2: 2 failed on the logged refusal), and the fix makes that start a claim refusal naming the claim label (green/rework-2: 412 passed).

Local checks: lint, format, types and security clean (`run_checks.py --group lint --group types --group security`,
5 passed). CI: run 51255355982 on dce489d success; the run on the final head and the trunk run after the merge are
named in the issue's closing comment. Deferred, recorded on the issue at decision time: the python3-only Kiro host
(DL-003, findings-ledger row).
