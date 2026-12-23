# Tasks — issue #92: machines follow a landed framework update

Tier: M. Inputs: `requirements.md` and `design.md`. A TEST task writes, by test name, the rows of design
§ Acceptance Criteria Mapping that it names, with the oracles of § Correctness Properties. Expected strings are the
test module's own literals, held in module constants (`coding-standards.md` rule 1).

These conventions apply to every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, or
  `config/toolchain.json` (`project-specific.md`).
- **Red for the right reason.**
  - A module reads a name the change adds only inside a test function, after an `assert hasattr(lib, ...)` that
    names it. No red run fails on collection or on an import.
  - A child-process row is red on its exit code or its output.
  - Rows that pin unchanged behaviour pass in the red run. Every row of an earlier wave stays green in every later
    run.
- **No skip and no xfail.** Git is asserted on PATH. Every module under `src/` stays mypy-clean
  (`test/test_mypy_baseline.py`).
- **Captures.** Each capture runs through `python scripts/run_tests.py <paths>`, never the full suite, and is saved
  as `evidence/red/wave-<n>.txt` and `evidence/green/wave-<n>.txt`.
- **One commit per wave.**

## Wave 1 — hooklib

Capture, red then green: `python scripts/run_tests.py src/hooks/tests`. `hooklib` is imported by every gate, so the
whole hook suite is the affected set. In the red run every T1 row fails on its `hasattr` assertion or its oracle,
except the rows that pin today's behaviour, which pass: `test_the_check_starts_at_most_three_git_processes_and_no_fetch`,
`test_a_newer_contract_alone_is_still_stale` and the fresh-checkout case of `test_the_verdict_order_and_no_cache`;
every existing row passes.

- [ ] T1 TEST: the hooklib rows
  - In `src/hooks/tests/test_framework_follow.py` (new), with the git fixture and the `subprocess.run` recorder of
    design § Testing Strategy:
    - `test_a_newer_trunk_tag_is_stale_whatever_the_contract`;
    - `test_release_tags_order_as_integer_tuples`, the grid of § Correctness Properties AC-1.2;
    - `test_a_missing_or_tagless_marker_is_older_and_a_bad_trunk_tag_is_ignored`;
    - `test_one_batch_reads_marker_and_contract_by_size`;
    - `test_the_stale_value_names_ref_tags_contracts_and_the_change`;
    - `test_follow_when_strictly_behind_and_touched_paths_clean`, which runs the printed command as an argv;
    - `test_a_contract_change_is_a_differing_contract_version`;
    - `test_hold_while_another_run_is_live_and_unparked`, parametrized over every case of § Correctness Properties
      AC-3.2 to AC-3.5: the other run's seeded `workflow_state.md` beside its working `resume_state.md`, and the
      single-run spec state cases, its `Phase: PARKED`, the other host's file and the name `spec-conductor`
      included, with `os.utime` and `now` passed in;
    - `test_diverged_when_head_is_not_an_ancestor`, `test_blocked_names_each_changed_touched_path` and
      `test_the_verdict_order_and_no_cache`. The fresh-checkout case of `test_the_verdict_order_and_no_cache` pins
      today's behaviour and passes in the red run;
    - `test_blocked_and_diverged_name_the_host_and_the_update_issue`, over `framework_follow_lines`;
    - `test_kiro_paths_come_from_the_host`, with the AST scan;
    - `test_the_check_starts_at_most_three_git_processes_and_no_fetch`;
    - `test_a_newer_contract_alone_is_still_stale`;
    - `test_a_moved_marker_or_an_old_cache_entry_misses`.

  Files: `src/hooks/tests/test_framework_follow.py`. Depends: none. Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4,
  AC-1.5, AC-2.1, AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-3.5, AC-4.1, AC-4.2, AC-4.3, AC-4.4, AC-5.1, UB-1, UB-2, UB-3.
  Red: `python scripts/run_tests.py src/hooks/tests/test_framework_follow.py`.
- [ ] T2 IMPL: design D1 to D4, D5's printed command, D6 (`framework_follow_lines`, `wrapper_text`), D7, D8 and D9's
  `Host` paths, in `hooklib`
  - `MARKER_FILENAME`, `RELEASE_TAG_RE`, `FrameworkStale`, `release_tag_key`, `marker_tag`, `local_marker`,
    `_git_bytes`, the new `framework_stale` and `framework_ack_key` (D1, D2).
  - The verdict constants, `FollowVerdict`, `is_main_checkout` and `framework_follow_verdict` (D3).
  - The registry constants, `PARKED_PHASES`, `LIVE_WINDOW_SECONDS`, `declared_run_dir` (with `resolve_run_dir`
    calling it, its behaviour unchanged) and `live_unparked_runs` (D4).
  - `UPDATE_ISSUE_TITLE`, `framework_follow_lines` and `wrapper_text` (D6, D7).
  - `framework_stale_cached` with the new key, value and read rule, every field name a constant (D8).
  - The breaking change of D1: `gate_reinject.run` and `gate_issue_loop.run` read `stale.ref` and
    `stale.trunk_contract` by name in place of unpacking the pair. Their texts and logic are otherwise unchanged.

  Files: `src/hooks/hooklib.py`, `src/hooks/gate_reinject.py`, `src/hooks/gate_issue_loop.py`. Depends: T1.
  Validates: as T1. Green: `python scripts/run_tests.py src/hooks/tests`.

## Wave 2 — the gates, the contract bump and the end-to-end check

Capture, red then green: `python scripts/run_tests.py src/hooks/tests`. In the red run these rows fail: every T3
row except `test_no_hook_moves_the_checkout`, which pins UB-5 and passes; the restated expectation of `test_freshness_stale_framework_not_yet_told_blocks`, because the gate still prints
`merge --ff-only origin/main`; every T4 scenario, on the output of today's gate texts. Every wave-1 row and every
other existing row passes.

- [ ] T3 TEST: the gate rows
  - In `src/hooks/tests/test_framework_follow.py`:
    - `test_session_start_prints_the_lag_and_the_verdict`, for each of the five verdicts, with the D6 sentences of
      § Correctness Properties AC-2.2;
    - `test_the_loop_gate_refuses_once_per_release`, parametrized over FOLLOW, BLOCKED and DIVERGED;
    - `test_a_linked_worktree_gets_the_lag_line_only`, with a run seeded in the worktree that has claimed work and
      acknowledged its contract;
    - `test_hold_only_logs_at_stop_and_names_the_runs`;
    - `test_a_failed_verdict_call_is_unchecked`: the verdict is UNCHECKED, and the loop gate gives no refusal and
      writes no `framework-ack-*` file;
    - `test_at_cap_the_notice_auto_acks_and_falls_through`;
    - `test_no_hook_moves_the_checkout`.
  - In `src/hooks/tests/test_stop_gates.py`, the one existing expectation that changes:
    `test_freshness_stale_framework_not_yet_told_blocks` asserts
    `"merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/origin/main"` in place of
    `"merge --ff-only origin/main"` (design D6, DL-009). Every other assertion of the module stays as it is.

  Files: `src/hooks/tests/test_framework_follow.py`, `src/hooks/tests/test_stop_gates.py`. Depends: T2.
  Validates: AC-2.2, AC-2.3, AC-3.6, AC-4.3, AC-5.2, UB-4, UB-5, Glossary "Checkout". Red: `python scripts/run_tests.py
  src/hooks/tests/test_framework_follow.py src/hooks/tests/test_stop_gates.py`.
- [ ] T4 TEST: the end-to-end check (AC-6.1)
  - `src/hooks/tests/test_framework_follow_e2e.py` (new): the fixture, the baseline and the five scenarios of
    design § End-to-end check. Each child is a `sys.executable` process with a bounded `timeout` and `check=False`.
    Every event of a scenario carries one `session_id`.

  Files: `src/hooks/tests/test_framework_follow_e2e.py`. Depends: T2. Validates: AC-6.1, and through it AC-2.1,
  AC-2.2, AC-2.3, AC-3.2 to AC-3.6, AC-4.1, AC-4.2, AC-4.4, AC-5.1, AC-5.2, UB-5. Red:
  `python scripts/run_tests.py src/hooks/tests/test_framework_follow_e2e.py`.
- [ ] T5 IMPL: design D6, `gate_reinject`
  - The FRAMEWORK STALE head in every checkout, the verdict's lines in a main checkout only, and
    `framework=<verdict> trunk=<key>` on the existing log line. The working-tree note is unchanged.

  Files: `src/hooks/gate_reinject.py`. Depends: T3, T4. Validates: AC-2.2, AC-3.6, AC-5.2, UB-5, Glossary
  "Checkout". Green: `python scripts/run_tests.py src/hooks/tests`.
- [ ] T6 IMPL: design D2 and D6, `gate_issue_loop` and the contract bump
  - The FRAMEWORK FRESHNESS block: main checkout only, the ack key, HOLD and UNCHECKED logged with no
    acknowledgement, the at-cap path of today, `block_or_stand_down` otherwise.
  - `_freshness_message` as D6 lists it. `_wrapper_text` is removed and its callers use `hooklib.wrapper_text`.
  - `src/hooks/CONTRACT_VERSION` is bumped (DL-006).

  Files: `src/hooks/gate_issue_loop.py`, `src/hooks/CONTRACT_VERSION`, and `src/hooks/hooklib.py` for any defect the
  wave-2 tests find in what T2 wrote (TT1-2). Depends: T3, T4. Validates: AC-2.3, AC-3.6, AC-4.3, UB-4, UB-5,
  Glossary "Checkout". Green: `python scripts/run_tests.py src/hooks/tests`.

## Wave 3 — the texts

Capture, red then green: `python scripts/run_tests.py test src/hooks/tests/test_crlf_hygiene.py`. The `test`
directory holds every phrase test of the edited texts, `test_framework_settings_texts.py`,
`test_setup_prompts_hook_interpreter.py` and `test_instruction_corpus_budget.py` among them. In the red run the rows
of `test/test_framework_follow_texts.py` fail on today's texts; every other row passes.

- [ ] T7 TEST: the text rows
  - `test/test_framework_follow_texts.py` (new), each section found by its heading:
    - `test_every_text_states_the_follow_precondition`: P1's phrases and `live and not parked` in each section
      AC-2.4 lists; every `merge --ff-only` in D5's form, and every `merge-base --is-ancestor HEAD` and
      `diff --quiet HEAD` naming a trunk under `refs/remotes/`;
    - `test_no_text_keeps_the_clean_checkout_precondition`: none of the four old phrases, whitespace-normalized;
    - `test_both_orchestrators_compare_the_marker_with_diff_quiet` and
      `test_the_kiro_orchestrator_names_the_loop_gate`;
    - `test_migration_md_says_a_contract_change_bumps_contract_version`;
    - `test_update_step_9_closes_on_landing_and_each_machine_reports_its_lag`.

  Files: `test/test_framework_follow_texts.py`. Depends: T5, T6. Validates: AC-2.4, AC-2.5, AC-3.7, AC-5.3. Red:
  `python scripts/run_tests.py test/test_framework_follow_texts.py`.
- [ ] T8 IMPL: design D2 and D10, the rule, the agents and the migration notes
  - The D10 rows for `keep-git-clean.md` "The one sanctioned move", both orchestrators' Remote Sync 1b (the Kiro
    sentence "(Kiro has no Stop-time handshake …)" replaced), and `MIGRATION.md` §3 (the D2 sentence) and §3b.
  - `keep-git-clean.md` stays near its current length (design D10). `test_instruction_corpus_budget.py` measures the
    installed `.claude/rules/`, so its caps reach this file once a release is promoted, not in this wave's capture.

  Files: `clients/claude/rules/keep-git-clean.md`, `clients/claude/agents/issue-work-orchestrator.md`,
  `clients/kiro/agents/issue-work-orchestrator.md`, `src/hooks/MIGRATION.md`. Depends: T7. Validates: AC-2.4,
  AC-2.5, AC-3.7. Green: `python scripts/run_tests.py test src/hooks/tests/test_crlf_hygiene.py`.
- [ ] T9 IMPL: design D10, the prompts
  - The D10 rows for `setup-kiro.txt` 8.29, `setup-claude.txt` Part 12.1 and Part 12.2b item 4, and `update.txt`
    step 9. Step 9 keeps its opening words and its order: the fast-forward, `migrate`, `hooks.py selftest`.

  Files: `prompts/setup-kiro.txt`, `prompts/setup-claude.txt`, `prompts/update.txt`. Depends: T7. Validates:
  AC-2.4, AC-5.3. Green: `python scripts/run_tests.py test`.

## Final — verify

- [ ] T10 VERIFY: the closing checks and the end-to-end evidence
  - `python scripts/run_checks.py --group lint --group types --group security` passes clean.
  - `python scripts/memory_compile.py ledger add` records each residual design § Residuals routes to the ledger,
    committed before the push.
  - Push and open the PR. Every job of the PR's `ci` run for the head SHA is green. In the `verify` job's `tests`
    leg, every row of `test_framework_follow_e2e.py` passes and none is skipped (E2E: design § End-to-end check).
  - `git diff origin/main --name-only -- config/toolchain.json scripts .claude/hooks .claude/rules .claude/agents
    .claude/commands .claude/docs .claude/specs/_workflow docs/codebuild-ci-backup-mechanism.md CLAUDE.md .githooks
    .github/workflows test/test_instruction_corpus_budget.py` prints nothing.
  - The `adversarial-verifier` and the review lanes run on the diff.
  - `evidence/REPORT.md` is written, and design § Residuals is posted as a note on #92.

  Files: `evidence/REPORT.md`, `docs/findings-ledger.md`. Depends: T1 to T9. Validates: AC-6.1.

## Coverage

| Id | Tasks |
|---|---|
| AC-1.1 to AC-1.5, AC-3.1, UB-1, UB-2, UB-3 | T1, T2 |
| AC-2.1, AC-3.2 to AC-3.5, AC-4.1 to AC-4.4, AC-5.1 | T1, T2; T4 |
| AC-2.2, AC-2.3, AC-3.6, AC-4.3 (UNCHECKED at Stop), AC-5.2, UB-4, UB-5, Glossary "Checkout" | T3, T5, T6; T4 |
| AC-2.4, AC-2.5, AC-3.7, AC-5.3 | T7, T8, T9 |
| AC-6.1 | T4, T10 |
