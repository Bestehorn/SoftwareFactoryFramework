# Evidence report — issue #181

Tier M, two waves and one rework after VERIFY (DL-013). Design review: 3 iterations (approved at 03); tasks review:
1 iteration. All tests are in `src/hooks/tests/test_dispatcher.py`.

| Criterion | Tests | Capture | Verdict |
|---|---|---|---|
| AC-1.1 the full registration for either interpreter | `test_the_no_commit_registration_records_the_full_form`; E2E | red-wave-1, green-wave-1 | pass |
| AC-1.2 no other settings file, no tracked file | E2E (`_record_no_commit`) | red-wave-1, green-wave-1 | pass |
| AC-2.1 `--check` exits 0 on a local registration | `test_the_check_judges_the_full_local_registration`; E2E | red-wave-1, green-wave-1 | pass |
| AC-2.2 `selftest` reports no WARN or FAIL | `test_the_selftest_lines_follow_the_file_that_registers`; E2E | red-wave-1, green-wave-1 | pass |
| AC-3.1 one launcher hook per event, the gates run | E2E (`_assert_one_launcher_hook_per_event`, `_assert_one_blocking_spawn`) | red-wave-1, green-wave-1 | pass |
| AC-3.2 both files register: exit 1 naming both | `test_the_check_reports_a_registration_in_both_files`, `test_the_check_survives_what_it_cannot_resolve_or_read` | red-wave-1, green-verify-fix | pass |
| AC-4.1 nothing registers: non-zero, file and command named | `test_the_check_judges_the_full_local_registration`; E2E (main and linked worktree) | red-wave-1, green-wave-1 | pass |
| AC-4.2 `selftest` FAILs naming file and command | `test_the_selftest_lines_follow_the_file_that_registers`; E2E | red-wave-1, green-wave-1 | pass |
| UB-1 a committed install judged as today | the existing `--check` and per-host tests; the broken and older-form shared files; `test_the_check_survives_what_it_cannot_resolve_or_read` | green-wave-1, green-verify-fix | pass |
| UB-2 every key and hook not written is kept | `test_local_registration_writes_removes_and_preserves` | green-wave-1 | pass |

E2E: `test_a_no_commit_install_runs_its_gates_from_the_local_file` (a scratch repository and its linked worktree, a
python3-only and a python-only PATH, real child processes), run in CI's `verify (tests)` job.

Red for the right reason: red-wave-1, 5 failed and 21 passed, each failure an `AssertionError` (four `hasattr` guards,
the E2E report assertion); no collection error. Green: wave 1 195 passed, wave 2 41 passed, the rework 196 passed.

Verifier (verifier-report.md): round 1 on 8b6f3b0, 30 behaviour mutants, 29 killed; three reachable branches ran in
no test (m27, m28, m29), so the verdict was `REFUTED AC-3.2 UB-1`. The rework added one test row and changed no
behaviour (DL-013); mutants-r1-r3.txt shows each mutant now fails it. Round 2 on 6345f2c: those three plus four
answer-changing variants are all killed, so the verdict is `VERIFIED`.

CI (ci-verdict.txt): run 52439405270 on 8b6f3b0 and run 52444844920 on 6345f2c, both success, 0 failed, 0 skipped.
Local checks: lint, format, types and security clean (`run_checks.py --group lint --group types --group security`).
Residuals: two findings-ledger rows written with the design (`gate_scoped_temp`, `local_settings_file`), two with this
report (`disableAllHooks`, the Ubuntu-only `verify (tests)`); #177 and N6 own the rest.
