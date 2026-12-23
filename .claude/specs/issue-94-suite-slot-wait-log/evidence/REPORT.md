# Evidence report — issue #94

Tier M (DL-001). Three waves, the cap-file fix (DL-005), and two VERIFY reworks (DL-006 and DL-007 in fbd358e, DL-008
in 4e15497). Design review: 2 iterations, READY in iteration 2. All tests are in
`src/payload/test/test_suite_semaphore.py` (34 rows). (sub) marks a row that drives the CLI or a second process for
real.

| Criterion | Tests | Capture | Verdict |
|---|---|---|---|
| AC-1.1 a wait that takes a slot writes one `acquired` record | `test_a_wait_that_takes_the_slot_writes_one_acquired_record` | red/wave-3, green/wave-3, green/verify-rework | pass |
| AC-1.2 a timeout writes `timeout` and still raises | `test_a_timeout_writes_a_timeout_record_and_still_raises`, `test_a_cli_timeout_leaves_a_timeout_record` (sub) | red/wave-3, green/wave-3 | pass |
| AC-1.3 an escaping exception writes `interrupted` | `test_an_escaping_exception_writes_an_interrupted_record` (keyboard interrupt in the sleep, OSError from a pass) | red/wave-3, green/wave-3 | pass |
| AC-1.4 the five fields; `at` is when the wait ended; `waited_seconds` starts at the first refusal | the acquired row, on a first pass that takes time and a `datetime` that follows the fake clock (rework, R1 and R2) | green/verify-rework | pass |
| AC-1.5 one LF-terminated JSON line, one `os.write`, binary append | `test_a_record_is_one_lf_terminated_json_line` (seven hostile labels) | red/wave-3, green/wave-3 | pass |
| AC-1.6 appends lock `waits.lock`, never the log; bounded retries | `test_appends_lock_waits_lock_and_never_the_log`, `test_a_busy_log_lock_is_retried_then_skipped` | red/wave-3, green/wave-3 | pass |
| AC-1.7 rotation at the cap, one previous generation | `test_a_log_at_the_cap_is_rotated_before_the_append` | red/wave-3, green/wave-3 | pass |
| AC-1.8 a failed rotation, append or log-lock close is one warning naming the file, and `acquire` is unchanged | `test_a_failed_append_is_a_warning_and_the_slot_is_still_taken` (a refused write added in rework, R3), `test_a_failed_rotation_is_a_warning_and_the_record_is_kept` (strict file-name oracle, R4), `test_a_failed_log_lock_close_is_a_warning_and_the_slot_is_still_taken` (R7) | red/wave-3, green/verify-rework, red/verify-rework-2, green/verify-rework-2 | pass |
| AC-1.9 the `WAIT LOG` docstring section | `test_the_docstring_states_the_wait_log_contract` (field lines and reading order, R5 and R6) | red/wave-3, green/verify-rework | pass |
| AC-2.1, AC-2.2 no wait, no record | `test_a_first_pass_slot_writes_nothing`, `test_an_exception_before_any_refusal_writes_nothing` | green/wave-3 | pass |
| AC-3.1 the public keyword-only pair | `test_the_lock_pair_is_public_and_keyword_only` | red/wave-2, green/wave-2 | pass |
| AC-3.2, AC-3.3 both platform branches | `test_try_lock_on_windows_uses_msvcrt_locking`, `test_try_lock_elsewhere_uses_fcntl_flock` (fake `msvcrt` and `fcntl`) | red/wave-2, green/wave-2 | pass |
| AC-3.4 every lock goes through the pair | `test_the_slots_and_holders_lock_through_the_pair` (spy plus AST scan) | red/wave-2, green/wave-2 | pass |
| AC-4.1 a held lock refuses another process at once | `test_a_held_lock_refuses_another_process_at_once` (sub) | red/wave-2, green/wave-2 | pass |
| AC-5.1 the pins, committed before the module changed | the wave-1 rows, commit 17c9d19 | green/wave-1 | pass |
| AC-5.2 the selftest | `test_selftest_passes` (sub); `suite_semaphore.py selftest`: 6 passed, 0 failed | green/wave-3, green/verify-rework | pass |
| AC-5.3 E2E: two `run` processes, one record | `test_two_run_processes_contending_for_one_slot_leave_one_wait_record` (sub; holder released in `finally`) | red/wave-3, green/wave-3 | pass |
| AC-5.4 no skip in CI's `verify` job | CI run 51292626076 `verify (tests)`: `6234 passed`, no skipped or xfail line | verify/ci-51292626076.txt | pass |
| UB-1, UB-2 public surface and CLI | `test_the_public_surface_keeps_its_signatures`, `test_help_lists_exactly_status_run_and_selftest`, the `run` rows (sub) | green/wave-1 | pass |
| UB-3 cap, poll and texts | `test_the_waiter_announces_then_polls_and_reannounces`, `test_the_cap_file_overrides_the_default_within_bounds`, `test_a_cap_file_with_a_non_decimal_digit_falls_back_to_the_default` | green/wave-1, red/cap-file, green/cap-file | pass |
| UB-4 slot files and a dying holder | `test_a_slot_writes_its_info_file_and_release_removes_it`, `test_status_names_each_holder_and_each_free_slot`, the selftest | green/wave-1 | pass |
| UB-5 `run_tests.py` unchanged | `test_run_tests_imports_suite_slot` | green/wave-1 | pass |

Red for the right reason: red/cap-file fails with the `ValueError` the defect raises. red/wave-2 (5 failed, 12 passed)
and red/wave-3 (15 failed, 17 passed) fail on assertions only; the verifier regenerated all three
(verify/red-regenerated.txt). red/verify-rework-2 (1 failed, 33 passed) fails on the assertion that the close warning
names `waits.lock`. Green: wave-1 11 passed, cap-file 12, wave-2 17, wave-3 32, verify-rework 32, verify-rework-2 34
(each rework capture also has the selftest: 6 passed, 0 failed).

Found along the way and fixed here: a cap file holding a non-decimal digit such as `²` crashed `configured_cap` with a
`ValueError`; it now falls back to the default (DL-005).

Verifier round 1 (verify/refutation-report.md, on 748e386): 61 mutants, 52 killed. Six survivors broke a criterion:
R1 and R2 (AC-1.4), R3 and R4 (AC-1.8), R5 and R6 (AC-1.9), so the verdict was `REFUTED R1 R2 R3 R4 R5 R6`. The rework
(fbd358e) added an oracle for each one and changed no behaviour (DL-007). Round 2 (verify/refutation-report-02.md, on
fbd358e) killed all six and found one new survivor, R7 (AC-1.8): the new guard on the log-lock close was never
exercised. Rework 2 (4e15497, DL-008) adds a close-refusing proxy and an unregistered-load test, and makes the close
warning name `waits.lock`, which AC-1.8 requires and the red run showed missing. Round 3
(verify/refutation-report-03.md, on 4e15497): R2-2, R2-1, the warning naming the directory again, and a close seam
that never raises are all killed, and no vacuous assertion was found, so the verdict is `VERIFIED`. Two round-2
survivors are not refutations: the E2E `finally` release is cleanup that no assertion observes, and the warnings
that drop the error text break no criterion.

Other VERIFY lanes, on 748e386: security, best practice, test coverage and devops READY; standards NOT-READY with
2 B (rule 4, named arguments: `default_cap` and nine test calls). All of their B and C findings were applied in
fbd358e (DL-006): `_Wait` as a plain slotted class, the guarded lock close, design D3 as built, and the E2E release
in `finally`.

Local checks: `run_checks.py --group lint --group types --group security`, 5 passed; the pre-push mypy Passed. CI:
run 51285847687 on 748e386 success (6234 passed); run 51292626076 on fbd358e success, 7/7 jobs, `verify (tests)`
`6234 passed`, which is the base main run 51282890758 (6202 passed) plus the 32 rows it had; coverage
`src/payload/test/test_suite_semaphore.py 1033 9 99%`. The run on the final head, which adds the two rework-2 rows,
and the trunk run after the merge are named in the issue's closing comment.
