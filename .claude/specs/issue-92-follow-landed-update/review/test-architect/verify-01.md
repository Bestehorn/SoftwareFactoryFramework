# Test Architect — VERIFY, iteration 01 (issue #92, PR 152, head a048f2f)

## Findings

No A and no B finding.

### C1 — the BLOCKED-before-HOLD case uses an untracked path where the design names a modified one
Severity: C
Location: design.md § Correctness Properties, AC-4.1 to AC-4.3 (the "with a contract change and a live unparked
run" bullet); `test_framework_follow.py` `blocked_before_hold`
Defect: The design bullet says "a modified touched path gives BLOCKED". The fixture writes the untracked
`.claude/rules/follow.md`. The order oracle (BLOCKED wins over HOLD) is still proven, and a modified touched path is
proven by `test_blocked_names_each_changed_touched_path[modified]`, so AC-4.3 is met.
Material-because: not material; recorded as a clarification.
Proposed-edit: in that design bullet, replace "a modified touched path gives BLOCKED" with "an untracked touched path
gives BLOCKED".

### C2 — the AC-3.3 clause "status SHALL NOT be read" is proven for the seeded value only
Severity: C
Location: requirements.md § AC-3.3; `test_hold_while_another_run_is_live_and_unparked`
Defect: Every holding case seeds registry `status: starting`, so an implementation that skipped a terminal registry
status would pass. `hooklib.live_unparked_runs` reads only `state_dir`, `last_heartbeat` and `run_id` from an entry,
so the code under review has no such defect.
Material-because: not material; the oracle is the one design § Correctness Properties AC-3.2 to AC-3.5 states.
Proposed-edit: none (residual note only).

## Checks

- The named modules all pass at head: `python scripts/run_tests.py src/hooks/tests/test_framework_follow.py
  src/hooks/tests/test_framework_follow_e2e.py src/hooks/tests/test_stop_gates.py
  test/test_framework_follow_texts.py` gave `141 passed`.
- CI run 51439914862 (`ci`, `pull_request`, head a048f2fdd31d) is `success`. Its `verify (tests)` leg collected the
  testpaths `src/hooks/tests, src/payload/test, test` and reported `6587 passed` with no skipped row. Coverage there
  lists `test_framework_follow_e2e.py` at 100%, so every scenario ran in the job AC-6.1 names.
- No new or existing test module has a skip, xfail or importorskip. `test_stop_gates.py` changes only the one
  expectation that design D6 restates, to a stricter string. Every other freshness row is unchanged, including
  `test_freshness_told_once_falls_through_to_the_brake` and `test_freshness_cache_spares_git_while_the_refs_are_unchanged`.
- The captures match the tasks they declare. red/wave-1 (T1) has 58 failures, all T1 rows; the UB-1, UB-2 and
  fresh-checkout rows pass. red/wave-2 (T3, T4) has 23 failures: every T3 row except UB-5, the one restated
  `test_stop_gates` row and the five e2e scenarios, each red on output (missing `carries release`). red/wave-3 (T7)
  has 21 failures, every row of `test_framework_follow_texts.py`. Each green capture is all-pass, with exit=0.
- The e2e check exercises the real entry points. It runs the machine clone's own copy of `hooks.py` (or
  `kiro_hooks.py`) under `sys.executable`, with the payload on stdin, `cwd` set to the clone, the project-dir,
  PYTHONPATH and block-cap variables removed, a bounded timeout and `check=False`. The release is pushed to a bare
  remote and fetched.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_a_newer_trunk_tag_is_stale_whatever_the_contract` (equal, older trunk contract, working-tree marker) | COVERED |
| AC-1.2 | `test_release_tags_order_as_integer_tuples` (grid, reversed string pair, `.0` equals absent) | COVERED |
| AC-1.3 | `test_a_missing_or_tagless_marker_is_older_and_a_bad_trunk_tag_is_ignored` | COVERED |
| AC-1.4 | `test_one_batch_reads_marker_and_contract_by_size` (one batch, CRLF and two-line blobs, two remotes) | COVERED |
| AC-1.5 | `test_the_stale_value_names_ref_tags_contracts_and_the_change` | COVERED |
| AC-2.1 | `test_follow_when_strictly_behind_and_touched_paths_clean`; E2E scenario 1 | COVERED |
| AC-2.2 | `test_session_start_prints_the_lag_and_the_verdict[FOLLOW]`; E2E scenarios 1, 5 | COVERED |
| AC-2.3 | `test_the_loop_gate_refuses_once_per_release` (FOLLOW, BLOCKED, DIVERGED, untagged key); E2E 1, 3, 4 | COVERED |
| AC-2.4 | `test_every_text_states_the_follow_precondition`, `test_no_text_keeps_the_clean_checkout_precondition` (8 sections), `test_the_kiro_orchestrator_names_the_loop_gate` | COVERED |
| AC-2.5 | `test_both_orchestrators_compare_the_marker_with_diff_quiet` | COVERED |
| AC-3.1 | `test_a_contract_change_is_a_differing_contract_version` | COVERED |
| AC-3.2 | `test_hold_while_another_run_is_live_and_unparked`; E2E scenario 2 | COVERED |
| AC-3.3 | same row: one fresh source each, all stale, no `resume_state.md`, status `starting` (C2) | COVERED |
| AC-3.4 | same row: run_is_released cases, `Phase: PARKED` in either file, spec-state cases; E2E 2 (parks) | COVERED |
| AC-3.5 | same row: own entry, spec state of this session, spec state without `SESSION_ID` | COVERED |
| AC-3.6 | `test_hold_only_logs_at_stop_and_names_the_runs` (one line per Stop, no ack); E2E scenario 2 | COVERED |
| AC-3.7 | `test_migration_md_says_a_contract_change_bumps_contract_version` | COVERED |
| AC-4.1 | `test_diverged_when_head_is_not_an_ancestor`; E2E scenario 4 | COVERED |
| AC-4.2 | `test_blocked_names_each_changed_touched_path` (6 kinds, limit and `more`); E2E scenario 3 | COVERED |
| AC-4.3 | `test_the_verdict_order_and_no_cache`, `test_a_failed_verdict_call_is_unchecked` (3 calls) | COVERED |
| AC-4.4 | `test_blocked_and_diverged_name_the_host_and_the_update_issue`; E2E scenario 3 | COVERED |
| AC-5.1 | `test_kiro_paths_come_from_the_host` (paths and AST scan), HOLD other-host cases; E2E scenario 5 | COVERED |
| AC-5.2 | `test_session_start_prints_the_lag_and_the_verdict` (5 verdicts, `no release tag`, contract lag); E2E 1 to 5 | COVERED |
| AC-5.3 | `test_update_step_9_closes_on_landing_and_each_machine_reports_its_lag` | COVERED |
| AC-6.1 | `test_framework_follow_e2e.py`, 5 scenarios, green in CI run 51439914862 `verify (tests)` | COVERED |
| UB-1 | `test_the_check_starts_at_most_three_git_processes_and_no_fetch` (2 and 3 remotes) | COVERED |
| UB-2 | `test_a_newer_contract_alone_is_still_stale`, `test_freshness_stale_framework_not_yet_told_blocks` | COVERED |
| UB-3 | `test_a_moved_marker_or_an_old_cache_entry_misses`, `test_freshness_cache_spares_git_while_the_refs_are_unchanged` | COVERED |
| UB-4 | `test_at_cap_the_notice_auto_acks_and_falls_through`, `test_freshness_told_once_falls_through_to_the_brake` | COVERED |
| UB-5 | `test_no_hook_moves_the_checkout` (5 verdicts); E2E scenarios 2 to 4 | COVERED |
| Glossary "Checkout" | `test_a_linked_worktree_gets_the_lag_line_only` | COVERED |

31 COVERED, 0 GAP.

Verdict: READY (0 A, 0 B, 2 C; 31 COVERED, 0 GAP)
