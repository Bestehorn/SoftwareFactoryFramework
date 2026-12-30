# Verifier report — issue #182 (tier M), head 6fb58cc

Verdict: REFUTED F1 F2 F3 F4. The tree was restored after every mutant (`git checkout -- <file>`, then
`git status --porcelain` empty); a re-run on the restored head passed 1166 + 8 + 4 paired tests, exit 0.

## 1. Whole-suite verdict (CI)

`wait-run 52582522372`: `{"status": "completed", "conclusion": "success"}`; `head_sha`
`6fb58ccaff013913f1a2c6a53fb56e4dad2af16d` = `git rev-parse HEAD`. Event `pull_request`, checkout
`refs/pull/207/merge`, base `369a602` (the head's ancestor, so the merge tree is the head's). `get-jobs`: forge,
forge-gitlab, verify (lint/types/security/tests), installer-e2e (ubuntu/windows), report: all `success`.

- installer-e2e ubuntu: `test/e2e_installer/e2e_framework_root.py ....`, `12 passed in 9.94s`; windows:
  `test\e2e_installer\e2e_framework_root.py ....`, `12 passed in 31.62s`. No SKIPPED line.
- verify (tests): `testpaths: src/hooks/tests, src/payload/test, test`, `8699 passed in 193.75s`, no SKIPPED, no error.
  Coverage rows `src/hooks/tests/test_framework_root.py 279 1 99%`, `src/payload/test/test_memory_compile_root.py 251 3
  99%`. `test/test_framework_root_agreement.py` lies outside `--cov=src`: the log prints no per-file count for it; its
  directory is a testpath and the session had 0 errors, 0 skips.

## 2. Mutants (Windows host, `scripts/run_tests.py`, named files)

| Wave | File: edit | Red test | Failure line |
|---|---|---|---|
| 1 | hooklib: `ROOT_PART_REFUSED_ENDINGS=(" ",)` | agreement hook_runtime[last-part-ends-in-period], [inner-part-…] | `framework_root returned …\root., not …\target` |
| 1 | framework_settings: `target=default` | test_merge_steward configured_target | `the steward's git runs in […src/payload], not the target` |
| 1 | hooks.LAUNCHER: drop `e and not u and sys.exit(…)` | agreement launcher, 11 unusable rows | `the launcher did not exit 1` |
| 1 | pre-commit: fallback config `$MAIN_CHECKOUT` | agreement pre_commit, 3 rows | `--config …/target/.pre-commit-config.yaml` |
| 1 | pre-push: runner `$MAIN_CHECKOUT/scripts/run_tests.py` | agreement pre_push outage | stub python got `…/target/scripts/run_tests.py` |
| 1 | hooks: `_degraded_state_owner` ladder only | test_round3 degraded_stop | `no counter under the root's agent state` |
| 1 | hooks: `_is_launcher_hook` current text only | test_dispatcher, 2 tests | `a previous-launcher hook is a launcher hook` |
| 2 | hooklib: `state_base` from `roots[0]` | test_framework_root, 3 tests | `Context.state_base is …target…, not the framework root's` |
| 2 | gate_claim: wrapper / interpreter of project | test_delivery_gates claim gate | `one claim-check by the root's wrapper in the target; recorded […]` |
| 2 | gate_reinject: `update_record(ctx.project_dir)` | test_reinject rooted update | `the update line from the root's record and marker` |
| 2 | hooklib.framework_stale: marker of project | test_framework_follow, test_reinject | `the root's marker against the project's trunk, not None` |
| 2 | hooklib.live_unparked_runs: Kiro under root | test_framework_follow live runs | `Claude Code's runs … under the root, Kiro's in the project` |
| 2 | hooklib.framework_root: no `KIRO` early return | test_framework_root, 2 tests | `kiro-takes-the-project: … root, not … target` |
| 2 | github_wrapper: `CREDENTIALS_FILE` not rebound | compat, 3 tests | `the target's credentials\github-pat.txt was read` |
| 2 | gitlab_wrapper: `_settings_root` = cwd | compat 3, wrapper_delivery 1 | `the target's delivery.host was read` |
| 2 | memory_compile: `LEDGER` under target | memory_compile_root, 2 tests | `ledger add from A wrote ['docs/findings-ledger.md'] in A` |
| 2 | memory_compile: `_rel` absolute | memory_compile_root not-configured | `AssertionError: exit 0` |
| 2 | merge_steward: no `_bind_framework_root` | test_merge_steward | `with no --config the steward read …src/payload/config…` |
| 2 | run_checks: `checks = CHECKS` | test_run_checks, 2 tests | `AssertionError` (configured list/run) |
| 2 | run_checks: `framework_roots` called twice | test_run_checks | `main called … framework_roots 2 times in one run` |
| 2 | framework_update_check: `run_check(root=working)` | update_check configured | `kept [stamp, json, lock] in the target's shared git directory` |
| 2 | framework_update_issue: `Project(root=working)` | update_issue configured | `main gave Project the roots […target]` |
| 2 | framework_settings.main: `root=working` | E2E 2 tests, settings 1 | `get delivery.host prints ['"" (default)']` |
| 2 | hooklib.framework_stale_cached: key marker of project | **none** (285 passed) | F1 |
| 2 | gate_issue_loop: `_wrapper_verdict`, `_delivered_by_queue` on project | **none** (406 passed) | F2 |
| 2 | gate_issue_loop: no `marker_dir=ctx.framework_root` | **none** (406 passed) | F2 |
| 2 | framework_settings.framework_roots: bare `raise` for OSError | **none** (102 passed) | F3 |
| 2 | hooklib.framework_root: `except …: raise` | **none** (103 passed) | F4 |
| 3 | map, MIGRATION.md, setup-claude.txt at b0da3f6 | none (132 passed) | F6 |

## 3. Vacuity scan

No `skip`, `skipif`, `xfail`, `importorskip` or `assume` in any added test line. Early `return`s in the agreement test
follow `assert_scripts_refuse`, `assert_hook_refused` or three launcher asserts. Red captures: 76/25/30/2 failures, each
an `E   AssertionError`, each in its wave's own test files (wave 1: agreement 68, dispatcher 5, framework_settings 2,
round3 1).

## 4. Coverage map

AC-1.1 agreement launcher rows, test_dispatcher, E2E gate. AC-1.2 test_framework_root, test_round3, test_framework_follow,
E2E. AC-1.3 test_delivery_gates claim gate, test_framework_root; the loop gate: none (F2). AC-1.4 test_reinject,
test_framework_follow; cache key and loop gate: none (F1, F2). AC-1.5 claim-gate cwd, reinject `git status`, follow refs,
scoped temp. AC-2.1 both wrappers, memory_compile, steward, run_checks, settings, E2E. AC-2.2 steward `Git` cwd,
wrapper origin, run_checks paths, memory_compile `CLAUDE.md`. AC-2.3 both update scripts. AC-2.4, AC-3.2 agreement
pre-commit and pre-push rows. AC-3.1 each payload missing-directory row; unreadable record: none (F3). AC-3.3 launcher
and hook-runtime unusable rows; unreadable record: none (F4). AC-4.1 patched readers, round3. AC-4.2 a counting
stand-in in all nine payload test files. AC-4.3 agreement layout table and property. AC-5.1/5.2 E2E on both runners.
UB-1 not-configured rows. UB-2 no accessor / no wrapper rows. UB-3 test_dispatcher. UB-4 Kiro rows. UB-5 outage row.

## 5. Findings

- **F1 REFUTED AC-1.4.** D5: `framework_stale_cached` takes `CACHE_KEY_MARKER` from the root. Keyed on the project's
  marker instead, the four wave-2 hook suites pass (285 passed): a root moved to a new release keeps the cached answer.
- **F2 REFUTED AC-1.3, AC-1.4.** D5 names `gate_issue_loop` (`_wrapper_verdict` and its settings read, the freshness
  call). With wrapper, interpreter and settings taken from the project, and separately without `marker_dir`, the seven
  loop-gate suites pass (406 passed each). No test runs the loop gate under a configured root.
- **F3 REFUTED AC-3.1.** D3: an `OSError` reading the record raises `FrameworkRootError` naming the file. Re-raising the
  bare `OSError` passes every resolver and payload root test (102 passed); CI coverage misses
  `framework_settings.py` 1775-1778.
- **F4 REFUTED AC-3.3.** D4: an unreadable record reads as no record, never raising. With the `except` re-raising, the
  agreement and hook-root suites pass (103 passed); CI coverage misses `hooklib.py` 1055-1056.
- F5 (no refutation). Valid part-rule draws are rare in the property: the first mutant passed it and died on the
  layout table, which carries AC-4.3.
- F6 (no refutation). Wave 3's docs content is read by no test; T24 claims no criterion.
- F7 (no refutation). `run_checks.tests_argv` has no caller; its changed line never runs.

REFUTED F1 F2 F3 F4
