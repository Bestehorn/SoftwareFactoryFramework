# Tasks — issue #90: daily framework update check per machine

Tier: M. Inputs: `requirements.md` and `design.md`. A TEST task writes, by test name, the rows of design
§ Acceptance Criteria Mapping that it names, with the cases § Correctness Properties gives the same ids. Expected
strings are the test module's own literals, held in module constants (`coding-standards.md` rule 1).

These conventions apply to every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, `.github/`, `.kiro/`,
  `CLAUDE.md` or `config/toolchain.json` (`project-specific.md`).
- **Red for the right reason.**
  - A test loads `framework_update_check.py` through a helper that first asserts its path is a file, and reads a
    name the change adds only inside a test function, after an `assert hasattr(module, ...)` that names it. No red
    run fails on collection or on an import.
  - A child-process row asserts the script's path is a file before it starts the child; it is red on that assertion,
    its exit code or its output.
  - Rows that pin unchanged behaviour pass in the red run. Every row of an earlier wave stays green in every later
    run.
- **No skip and no xfail.** Git is asserted on PATH. Every module under `src/` stays mypy-clean
  (`test/test_mypy_baseline.py`). Hypothesis only where design § Testing Strategy names it (AC-2.1, AC-3.3).
- **Captures.** Each capture runs through `python scripts/run_tests.py <paths>`, never the full suite, and is saved
  as `evidence/red/wave-<n>.txt` and `evidence/green/wave-<n>.txt`.
- **One commit per wave.**

## Wave 1 — the settings keys and the check

Capture, red then green, every test module that names `framework_settings`, and the new one:
`python scripts/run_tests.py src/payload/test/test_framework_settings.py src/payload/test/test_framework_settings_e2e.py
src/payload/test/test_framework_update_check.py src/payload/test/test_wrapper_delivery.py
src/payload/test/test_merge_steward.py src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_session_verdict.py
test/test_framework_settings_readers.py test/test_framework_settings_texts.py test/test_github_wrapper_coverage.py
test/test_gitlab_api_properties.py`. In the red run the T1 rows that iterate `TODAYS_DEFAULTS` fail on their
assertion or on today's accessor refusing an `update.*` key, and every T2 row fails on its path assertion;
`test_the_built_in_defaults_equal_the_schema` and every other existing row pass.

- [x] T1 TEST: the restated settings rows (design D1, "Tests restated")
  - In `src/payload/test/test_framework_settings.py`:
    - `TODAYS_DEFAULTS` gains the four D1 keys with their defaults at its end, in schema order; `EXPECTED_ALLOWED`
      gains `update.mode`: `("auto", "ask", "off")`; the four key names are module constants, gathered in
      `UPDATE_KEYS`;
    - `test_the_schema_holds_exactly_the_delivery_and_gitlab_keys` is renamed
      `test_the_schema_holds_exactly_the_delivery_gitlab_and_update_keys`, its expected set adding `UPDATE_KEYS`;
    - nothing else changes: `test_every_default_is_todays`, `test_a_later_layer_wins_for_every_key` (the machine-file
      refusal included) and every other row parametrized over `TODAYS_DEFAULTS` reach the new keys, and every
      delivery and GitLab default stays (UB-3).

  Files: `src/payload/test/test_framework_settings.py`. Depends: none. Validates: AC-1.1, AC-1.2, UB-3. Red:
  `python scripts/run_tests.py src/payload/test/test_framework_settings.py`.
- [x] T2 TEST: the check's rows
  - `src/payload/test/test_framework_update_check.py` (new), with the loader, the git fixtures and the
    `subprocess.run` recorder of design § Testing Strategy, `now`, `host_name` and `today` passed in:
    - `test_off_and_an_empty_url_start_nothing_and_write_nothing` (AC-1.3, AC-1.4);
    - `test_refused_settings_and_urls_exit_1_before_any_git_call` and
      `test_urls_without_http_user_information_are_listed` (AC-1.5);
    - `test_the_offset_is_stable_and_within_the_hour` (Hypothesis, text host names) and
      `test_main_passes_this_hosts_name` (AC-2.1);
    - `test_a_fresh_stamp_and_a_valid_record_answer_without_listing` and `test_what_makes_the_stamp_stale`
      (AC-2.2, AC-2.3);
    - `test_a_held_lock_returns_busy_at_once` (AC-2.4) and `test_the_stamp_is_judged_again_under_the_lock` (AC-2.5);
    - `test_one_credential_free_listing` (AC-3.1) and `test_the_check_fetches_nothing_and_reads_no_credential`
      (AC-3.2);
    - `test_release_tags_order_as_integer_tuples_like_hooklib` (Hypothesis, tag components) and
      `test_the_newest_listed_release_tag` (AC-3.3);
    - `test_a_failed_listing_writes_nothing` (AC-3.4) and `test_the_result_then_the_stamp_are_replaced_atomically`
      (AC-3.5);
    - `test_each_record_holds_exactly_its_members` (AC-4.1);
    - `test_the_decision` and `test_the_installed_tag_is_the_greater_marker_tag` (AC-4.2 to AC-4.4);
    - `test_each_state_has_its_line_and_exit_status` (AC-4.5);
    - `test_record_source_stores_the_url_without_user_information`, `test_a_failed_get_url_records_nothing` and
      `test_the_record_source_command_reads_the_named_clone` (AC-7.2, AC-7.3).

  Files: `src/payload/test/test_framework_update_check.py`. Depends: none. Validates: AC-1.3, AC-1.4, AC-1.5,
  AC-2.1 to AC-2.5, AC-3.1 to AC-3.5, AC-4.1 to AC-4.5, AC-7.2, AC-7.3. Red:
  `python scripts/run_tests.py src/payload/test/test_framework_update_check.py`.
- [x] T3 IMPL: design D1 and D2 to D6
  - `framework_settings.py`: D1's constants, `NAMESPACE_UPDATE` in `NAMESPACES`, the four `Key` entries after
    `gitlab.token_type`, every one `SCOPE_PROJECT`; `_write_atomically` made public as `write_atomically`, its
    callers in the accessor renamed (D3). Nothing else in the accessor changes (UB-3).
  - `framework_update_check.py` (new): D2's constants, `UpdateCheckError`, functions and `main`, with the flat
    sibling imports and no dataclass, `NamedTuple` or `hooklib` import; D3's files and lock, D4's throttle, D5's
    listing, D6's decision, lines and exit statuses; a module docstring naming the script's two forms; no `.claude`
    literal outside `MARKER_PATHS` (D10).
  - One task owns both files because the check uses D1's names and D3's `write_atomically`.

  Files: `src/payload/scripts/framework_settings.py`, `src/payload/scripts/framework_update_check.py`. Tests: T1, T2.
  Depends: T1, T2. Validates: as T1 and T2. Green: the wave-1 capture.

## Wave 2 — the session-start line and the end-to-end check

Capture, red then green: `python scripts/run_tests.py src/hooks/tests src/payload/test/test_framework_update_check.py
src/payload/test/test_framework_update_check_e2e.py`. `hooklib` is imported by every gate, so the whole hook suite is
the affected set. In the red run every T4 row fails on its `hasattr` assertion, except
`test_delivery_settings_read_the_delivery_namespace_alone`, which pins UB-3 and passes; T5's scenarios 1, 3, 7 and 8
fail on their session-start assertions. T5's scenarios 2, 4, 5 and 6 exercise wave 1's check and today's silent
session start, and pass. Every wave-1 row and every other existing row, `test_reinject.py` among them, passes.

- [x] T4 TEST: the hook rows
  - `src/hooks/tests/test_framework_update_line.py` (new), on the checkouts and the recorder of design § Testing
    Strategy:
    - `test_the_line_for_each_record` (AC-5.1, AC-5.2), its cases including the `git worktree add` checkout and
      `lib.KIRO`;
    - `test_the_line_sits_after_the_framework_report` (AC-5.3);
    - `test_no_line_for_anything_else` (AC-5.3, AC-5.4), every case of § Correctness Properties AC-5.1 to AC-5.4 that
      prints nothing;
    - `test_the_line_starts_no_process_and_reads_no_settings` (AC-5.4, UB-1);
    - `test_delivery_settings_read_the_delivery_namespace_alone` (UB-3), which pins today's behaviour.
  - In `src/payload/test/test_framework_update_check.py`: `test_the_hook_and_the_check_name_one_result_file`
    (AC-4.1).

  Files: `src/hooks/tests/test_framework_update_line.py`, `src/payload/test/test_framework_update_check.py` (one row
  added to T2's module; it reads the `hooklib` names T6 adds). Depends: T3. Validates: AC-4.1, AC-5.1, AC-5.2,
  AC-5.3, AC-5.4, UB-1, UB-3. Red: `python scripts/run_tests.py src/hooks/tests/test_framework_update_line.py
  src/payload/test/test_framework_update_check.py`.
- [x] T5 TEST: the end-to-end check (AC-8.1)
  - `src/payload/test/test_framework_update_check_e2e.py` (new): the fixture and the eight scenarios of design
    § End-to-end check, by their names: `test_available_then_recorded_then_current`,
    `test_a_release_dated_today_is_held_for_its_cooldown`, `test_a_record_of_the_update_steps_is_kept`,
    `test_off_and_not_configured_write_nothing`, `test_a_held_lock_skips_without_waiting`,
    `test_a_failed_listing_writes_nothing`, `test_a_linked_worktree_shares_the_record` and
    `test_kiro_host_prints_the_line`. Every child is a `sys.executable` process with a bounded `timeout` and
    `check=False`; no network.
  - E2E: this module, run by CI's `verify` job in its `tests` leg (`.github/workflows/ci.yml`,
    `python scripts/run_checks.py --group tests`).

  Files: `src/payload/test/test_framework_update_check_e2e.py`. Depends: T3. Validates: AC-8.1, and through it
  AC-1.3, AC-1.4, AC-1.5, AC-2.2, AC-2.4, AC-3.1, AC-3.3, AC-3.4, AC-3.5, AC-4.2 to AC-4.5, AC-5.1, AC-5.2, AC-5.3.
  Red: `python scripts/run_tests.py src/payload/test/test_framework_update_check_e2e.py`.
- [x] T6 IMPL: design D7
  - `hooklib.py`: the `UPDATE_*` names of the result file, beside the marker constants.
  - `gate_reinject.py`: the four line constants, `update_report` in D7's steps, and its append in `run` after the
    framework report and before `## Your recorded place in the work`. The decision-log line is unchanged and
    `CONTRACT_VERSION` is not bumped (D7).

  Files: `src/hooks/hooklib.py`, `src/hooks/gate_reinject.py`. Tests: T4, T5. Depends: T4, T5. Validates: AC-4.1,
  AC-5.1 to AC-5.4, AC-8.1, UB-1. Green: the wave-2 capture.

## Wave 3 — the texts

Capture, red then green: `python scripts/run_tests.py test`. The `test` directory holds every phrase test of the
edited texts, `test_framework_settings_texts.py`, the `test_setup_prompts_*.py` modules, `test_toolchain_manifest.py`
(update step 7), `test_release_install_instructions.py` (UB-2), `test_layout.py` and `test_instruction_corpus_budget.py`
(the map's cap) among them. In the red run every row of `test/test_framework_update_check_texts.py` fails on today's
texts; every other row passes.

- [x] T7 TEST: the text rows
  - `test/test_framework_update_check_texts.py` (new), each D8 section found by its heading or opening words,
    phrases matched on whitespace-folded text, a file's existence asserted before it is read:
    - `test_every_caller_runs_the_check_after_its_network_step` (AC-6.1, UB-1);
    - `test_the_call_contract_is_stated` (AC-6.2), over `docs/framework-update-check.md` and the script's docstring;
    - `test_the_setup_prompts_ask_the_mode_once` (AC-7.1);
    - `test_the_copy_steps_record_the_mode_and_the_url` (AC-7.2);
    - `test_update_step_7_records_the_url` (AC-7.3);
    - `test_the_checklists_verify_the_keys` and `test_the_shipped_python_lists_name_the_check` (AC-7.4);
    - `test_the_map_names_the_check` (AC-7.5).
  - UB-2 stays pinned by `test/test_release_install_instructions.py`, unchanged, which this wave's capture runs.

  Files: `test/test_framework_update_check_texts.py`. Depends: T3. Validates: AC-6.1, AC-6.2, AC-7.1 to AC-7.5,
  UB-1, UB-2. Red: `python scripts/run_tests.py test/test_framework_update_check_texts.py`.
- [x] T8 IMPL: design D8, the callers
  - C1 at the six caller rows of D8: Remote Sync `1c.` of both orchestrators, step 2 of both `continue-work` texts,
    one Step 3 bullet of both `close-session` texts; each Kiro text in its Claude twin's words (D10). No section
    gains a network call (UB-1).

  Files: `clients/claude/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-work-orchestrator.md`,
  `clients/claude/commands/continue-work.md`, `clients/kiro/prompts/continue-work.md`,
  `clients/claude/commands/close-session.md`, `clients/kiro/prompts/close-session.md`. Tests: T7. Depends: T7.
  Validates: AC-6.1, UB-1. Green: the wave-3 capture.
- [x] T9 IMPL: design D8, the prompts
  - The D8 rows for `setup-claude.txt` Rule 7, Part 5.3, Part 11 and "Shipped Python"; `setup-kiro.txt` Rule 6,
    Part 6.2, PART 13 and "Shipped Python"; `update.txt` step 7, which keeps its opening words. Update step 1 is
    unchanged (UB-2), and every phrase today's tests pin in these sections stays.

  Files: `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`. Tests: T7. Depends: T7.
  Validates: AC-7.1 to AC-7.4, UB-2. Green: the wave-3 capture.
- [x] T10 IMPL: design D8 and D9, the docs and the docstring
  - `docs/framework-update-check.md` (new): D9's contract. `framework_update_check.py`: D9's contract in its module
    docstring. `docs/forLLMConsumption.md`: D8's one "Layout" bullet, the map staying under its cap.

  Files: `docs/framework-update-check.md`, `src/payload/scripts/framework_update_check.py` (its docstring only),
  `docs/forLLMConsumption.md`. Tests: T7. Depends: T7. Validates: AC-6.2, AC-7.5. Green: the wave-3 capture.

## Final checks

No implementation; each item's output is captured.

- [x] `python scripts/run_checks.py --group lint --group types --group security` passes clean, every failure it lists
  fixed in one pass.
- [x] The toolchain-path diff is empty: `git diff origin/main --name-only -- config/toolchain.json scripts .claude
  ':(exclude).claude/specs/issue-90-daily-update-check' .kiro docs/codebuild-ci-backup-mechanism.md CLAUDE.md
  .githooks .github/workflows test/test_instruction_corpus_budget.py` prints nothing.
- [x] The docs map is under its cap: `python scripts/run_tests.py test/test_instruction_corpus_budget.py -k
  test_llm_map_within_cap` passes.
- [x] The design § Residuals `Ledger:` row is written with `python scripts/memory_compile.py ledger add`, committed
  before the push.
- [ ] `tmp/` holds no file of this issue, and `git status --porcelain` prints nothing.
- [x] The `.github/workflows/ci.yml` run on the pushed SHA: the `verify` job's `tests` leg is green, with
  `test_framework_update_check_e2e.py` among its passed tests, captured under `evidence/`.

## Coverage

| Id | Tasks |
|---|---|
| AC-1.1, AC-1.2 | T1, T3 |
| AC-1.3 to AC-1.5, AC-2.2, AC-2.4, AC-3.1, AC-3.3 to AC-3.5, AC-4.2 to AC-4.5 | T2, T3; T5, T6 |
| AC-2.1, AC-2.3, AC-2.5, AC-3.2 | T2, T3 |
| AC-4.1 | T2, T3; T4, T6 |
| AC-5.1 to AC-5.4 | T4, T6; T5 (AC-5.1 to AC-5.3) |
| AC-6.1, AC-6.2, AC-7.1, AC-7.4, AC-7.5 | T7; T8 (AC-6.1), T9 (AC-7.1, AC-7.4), T10 (AC-6.2, AC-7.5) |
| AC-7.2, AC-7.3 | T2, T3; T7, T9 |
| AC-8.1 | T5, T6 |
| UB-1 | T4, T6; T7, T8 |
| UB-2 | T7, T9 |
| UB-3 | T1, T3; T4 |
