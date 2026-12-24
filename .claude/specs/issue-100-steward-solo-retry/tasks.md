# Tasks — issue #100: stop a failing PR and append-only files from stalling the merge steward

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-5.3, UB-1 to UB-11), `design.md` (D0 to D13, Files, Testing
Strategy, Correctness Properties, Acceptance Criteria Mapping). A TEST task writes the rows the mapping names for its
ids, with the cases Correctness Properties gives the same ids; expected strings are the test's own literals, held in
constants (`coding-standards.md` rule 1).

Conventions for every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, `.github/`, `.kiro/`,
  `CLAUDE.md` or `config/toolchain.json`; `docs/findings-ledger.md` is written only by
  `python scripts/memory_compile.py ledger add` (design § Files).
- **Red on an assertion.** The steward is loaded by path as `test_merge_steward.py` loads it today; a name this change
  adds (`overlap_exempt`, `TRAILER_SOLO`, `SOLO_PASSED_MARK`) is read after an `assert hasattr` naming it; a row that
  writes `overlap_exempt_paths` into a configuration first asserts the key is in `ms.STEWARD_DEFAULTS`. Rows pinning
  unchanged behaviour pass in red, except the rows that read the literal default oracles (T-1.1, T-1.2), which are red
  on an assertion until T-1.3; earlier waves' rows stay green. No red run fails on collection, import or a fixture.
- **No skip, no xfail.** `mypy src` stays clean. Hypothesis only for AC-1.1 (design § Testing Strategy). New helpers
  and call sites name their arguments; `overlap_exempt`, `_train_states` and `_end_retry` are keyword-only (D5).
- **Captures** through `python scripts/run_tests.py <paths>`, saved as `evidence/red/wave-<n>.txt` and
  `evidence/green/wave-<n>.txt`. One commit per wave.
- **Neighbours.** A part-1 green capture adds the suites that load the steward or its settings or read the delivery
  contract: `src/payload/test/test_framework_settings_e2e.py src/payload/test/test_wrapper_delivery.py
  src/payload/test/test_github_api_comment_marker.py test/test_github_api_comment_marker_properties.py
  test/test_framework_settings_texts.py test/test_framework_settings_readers.py test/test_wrapper_verb_instructions.py
  test/test_deploy_template.py test/test_toolchain_manifest.py src/payload/test/test_github_api_claim_label.py
  src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_session_verdict.py
  src/hooks/tests/test_framework_update_line.py src/payload/test/test_framework_update_check.py
  src/payload/test/test_framework_update_issue.py src/payload/test/test_framework_update_check_e2e.py`.

## Wave 1 — part 1: the exempt set

Red: `python scripts/run_tests.py src/payload/test/test_merge_steward.py src/payload/test/test_framework_settings.py`.
Green: the same paths and the neighbours.

- [ ] T-1.1 TEST: on `World`, which gains a PR and a trunk push that commit several files (design § Testing Strategy):
  - `test_exempt_patterns_match_part_by_part` (AC-1.1's examples, the case example also with `os.path.normcase`
    patched to `ntpath.normcase`), `test_an_exempt_pattern_matches_paths_of_its_shape` (AC-1.1, Hypothesis);
  - `TODAYS_STEWARD_DEFAULTS` gains `overlap_exempt_paths`, last, the three paths and not the map, so
    `test_the_steward_defaults_are_the_schemas` and `test_a_legacy_delivery_json_is_read_as_today` are red until
    T-1.3 (AC-1.2);
  - `test_an_append_only_file_is_not_overlap` (AC-1.3, AC-4.3: one batch of two trains, both landed, the trunk's
    union-merged ledger holding both rows), `test_a_pr_changing_only_exempt_files_joins_the_batch` (AC-1.4);
  - `test_a_refused_exempt_entry_is_a_configuration_error` over the six entries Correctness Properties gives AC-1.5,
    `test_the_exempt_set_is_the_configured_one` (AC-1.6);
  - `test_overlapping_footprints_go_to_separate_batches` and the settings rows unchanged (UB-3, UB-6).

  Files: `src/payload/test/test_merge_steward.py`. Depends: none. Validates: AC-1.1 to AC-1.6, AC-4.3, UB-3, UB-6.
- [ ] T-1.2 TEST: the new key, last, in this suite's `TODAYS_STEWARD_DEFAULTS`, read by its `defaults_under` and
  schema rows; the schema order unchanged before it. The rows that resolve every key of `TODAYS_DEFAULTS`
  through `Settings.value` (`test_nested_files_and_comments_are_read`,
  `test_migrate_keeps_every_resolved_value_and_the_token`, `test_migrate_without_a_gitlab_token_moves_the_delivery_file`)
  first assert each key is in `accessor.SCHEMA`. They, the schema rows and `test_every_default_is_todays` are red on an
  assertion until T-1.3. Files:
  `src/payload/test/test_framework_settings.py`. Depends: none. Validates: AC-1.2, UB-6.
- [ ] T-1.3 IMPL: design D1's row, last in `_STEWARD_ROWS`, kind `string-list`, scope project, its default and meaning
  text; D8's meaning texts of `retry_culprit_once` and `retried_label`. Files:
  `src/payload/scripts/framework_settings.py`. Depends: T-1.1, T-1.2. Validates: AC-1.2, UB-6.
- [ ] T-1.4 IMPL: design D1's `PATH_SEPARATOR`, `overlap_exempt`, `KEY_STEWARD_OVERLAP_EXEMPT_PATHS` and
  `_refuse_steward_shapes`' refusals (an empty part, a `\`, `**`, a value that is no list of strings); D3's footprint
  in `plan`. Files: `src/payload/scripts/merge_steward.py`. Depends: T-1.1, and T-1.3's schema row (same wave,
  dispatched together; the wave's green run proves both). Validates: AC-1.1, AC-1.3 to AC-1.6, UB-3.

## Wave 2 — part 1: the solo retry and the texts

Red: `python scripts/run_tests.py src/payload/test/test_merge_steward.py`; the new rows fail on an assertion (a
`hasattr`, `solo_branch()` finding no solo train, a comment phrase), the errored row on its last phrase; the AC-2.4 row's red-CI,
hold and conflict cases pass, because today's batch path judges them the same way, and its `Depends-on` case fails.
Green: wave
1's paths and the neighbours.

- [ ] T-2.1 TEST: the helpers `batches()`, `solo_branch()`, `set_train(branch, state)` and `_maybe_fail` in
  `FakeHost.pr_remove_label` (design § Testing Strategy), then:
  - `test_a_failed_pr_is_retried_alone_beside_the_next_batch` (AC-2.1, AC-2.2), `test_one_solo_retry_per_round`
    (AC-2.3), `test_a_retried_pr_must_be_eligible_for_its_solo_train` (AC-2.4);
  - `test_a_solo_train_waits_for_the_batch_beside_it` over `success`, `failure` and `missing` (`ms.utcnow` patched
    past `dispatch_grace_minutes` and short of twice it; for `missing`, a second `("ci", <solo branch>)` call), and
    `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` (`landing_grace_minutes` 0, `eval_seconds=0`)
    (AC-2.5, UB-8);
  - `test_a_deterministic_culprit_leaves_the_queue_while_the_batch_lands` on both hosts, over `failure` and
    `cancelled` (AC-2.6, AC-3.1, AC-3.2, AC-4.1, UB-9);
  - `test_a_flaky_culprit_lands_from_its_solo_train` (AC-2.7, AC-4.2),
    `test_a_flaky_culprit_beside_a_landing_batch_rejoins_the_queue` (AC-2.6, AC-2.8, AC-4.2),
    `test_an_interrupted_solo_pass_comments_once` (AC-2.8, UB-5);
  - `test_a_failed_solo_retry_drops_the_pr_whatever_its_labels`, `retry_culprit_once` true, over `failure` and
    `cancelled`, the trunk moved by `push_main` while the solo train ran and `queue-retried` removed by hand (AC-3.1);
    `test_an_errored_train_lands_the_green_prefix_and_is_retried_once`'s last phrase becomes the errored solo reason
    (AC-3.2);
  - the UB-5 solo row (`issue_comment` failing once after a solo landing);
    `test_a_pr_dequeued_while_its_train_ran_is_not_landed` parametrized with the hold label added (UB-4); a
    `status --json` row listing a batch and a solo train in flight, and a `dequeue` row (UB-10);
  - every other existing row unchanged (UB-1, UB-2, UB-4, UB-5, UB-7 to UB-10).

  Files: `src/payload/test/test_merge_steward.py`. Depends: T-1.4. Validates: AC-2.1 to AC-2.8, AC-3.1, AC-3.2,
  AC-4.1, AC-4.2, UB-1, UB-2, UB-4, UB-5, UB-7 to UB-10.
- [ ] T-2.2 IMPL: design D4 to D10 and D11's docstring: `TRAILER_SOLO`, `Train.solo` set by `trains_in_flight`,
  `SOLO_PASSED_MARK`; D5's `plan` and `build`'s keyword `solo`; D6's `finish`, `_train_states`, `_end_retry` and `land`
  passing `solo`; D7's `after_red_train` keyword `solo` and its texts; D9's `_landing_due`; D10's `Report.say` lines;
  the ONE TICK steps 2 and 3. Files: `src/payload/scripts/merge_steward.py`. Depends: T-1.4, T-2.1. Validates: as
  T-2.1.
- [ ] T-2.3 IMPL: design D11's `clients/common/docs/delivery.md` §3 paragraph and §4 rows, the phrases the neighbours'
  text rows read kept; the ledger row, subject `forge S4 scope`, status `promoted #100`, through
  `python scripts/memory_compile.py ledger add`. Files: `clients/common/docs/delivery.md`, `docs/findings-ledger.md`.
  Depends: T-1.3. Validates: the contract text of AC-1.1, AC-2.1 and AC-3.1; the `delivery.md` rows of
  `test/test_framework_settings_texts.py` and `test/test_wrapper_verb_instructions.py` stay green.

## Wave 3 — part 2: the forge test (lands only after Q-001 is answered)

Built after wave 2 on a branch off part 1's branch, committed and pushed with no PR; once Q-001 adds the two
permissions, its commits go onto part 1's branch and that one PR merges (design D13). T-3.1 has no IMPL: it exercises
waves 1 and 2 and is written to pass. The forge suite is never run locally against a forge; its verdict is CI's
`forge` job (`.github/workflows/ci.yml`, unchanged). Red: `python scripts/run_tests.py test/test_forge_suite_layout.py`:
`test_the_setup_note_names_the_credential` fails on today's token table; the UB-11 row and the collection-only row
`test_the_forge_path_collects_every_forge_test`, which collects the new module, pass. Green: the same path and
`test/test_forge_gitlab_layout.py`.

- [ ] T-3.1 TEST: design D12 in one module: its fixture (`refuse_distributed_run`, then a second repository from
  `provision` of `test/forge/ephemeral.py` under its own `tempfile.mkdtemp` workspace; the `workflow_dispatch`-only
  `ci.yml` constant pushed and awaited, bounded, through `call actions/list-repo-workflows`; the six labels, the three
  issues and the PRs of `steward-culprit`, `steward-first`, `steward-second`, in that order); the steward loaded by
  path under a fixed `sys.modules` key with `sys.path` restored, its `framework.json` in the workspace, `Git` extended
  by `credential_helper_arguments`, `GitHubAPI`, `Steward`; `test_a_batch_lands_past_a_failing_pr`: the three
  enqueues, then tick, wait, tick, wait, tick with D12's bounded waits and its asserts after ticks 2 and 3, read
  through the product wrapper and git. No other forge file is edited. Files: `test/forge/forge_merge_steward.py` (new).
  Depends: T-2.2. Validates: AC-5.1, AC-5.2; end to end AC-2.1, AC-2.2, AC-2.6, AC-3.1, AC-3.2.
- [ ] T-3.2 TEST: `TOKEN_PERMISSIONS` with Actions write and Workflows write (AC-5.3); the UB-11 row reading
  `forge_merge_steward.py` with `ast` (`parameter_names`): it creates its repository with `provision`, and no function
  of it takes `ephemeral_repository`; `test_the_forge_job_runs_beside_verify` and
  `test_the_forge_path_collects_every_forge_test` unchanged (AC-5.2). Files: `test/test_forge_suite_layout.py`.
  Depends: none (the red run reads T-3.1's module). Validates: AC-5.2, AC-5.3, UB-11.
- [ ] T-3.3 IMPL: design D12's texts: `docs/forge-suite.md`'s Actions write and Workflows write rows, its "Not needed"
  sentence without Workflows, its opening paragraph's second repository and why; the map's forge-suite line names the
  merge steward beside the product wrapper, the phrases `test_the_map_names_the_forge_suite` reads kept. Files:
  `docs/forge-suite.md`, `docs/forLLMConsumption.md`. Depends: T-3.2. Validates: AC-5.3.

## Final checks

Each item's output is captured.

- [ ] The affected tests are green: the wave-2 and wave-3 green captures.
- [ ] `python scripts/run_checks.py --group lint --group types --group security` passes, every failure fixed in one
  pass.
- [ ] `docs/forLLMConsumption.md` is under its cap: `python scripts/run_tests.py test/test_instruction_corpus_budget.py
  -k test_llm_map_within_cap` passes.
- [ ] `git diff origin/main --stat`, reviewed, lists only design § Files' paths and this spec directory: no
  `scripts/`, `.claude/` outside the spec, `.github/`, `.kiro/`, `CLAUDE.md`, `config/toolchain.json` or
  `test/test_instruction_corpus_budget.py`.
- [ ] CI, read through the wrapper: part 1's PR run has every job green. Once Q-001 adds the permissions (and the test
  organization runs GitHub-hosted jobs for private repositories), part 2's commits go onto part 1's branch in one push,
  and that run has every job green, its `forge` job with `test_a_batch_lands_past_a_failing_pr` collected and passed;
  captured under `evidence/`; then the one PR merges. If Q-001 is answered "leave the token as it is", part 1 merges
  alone and AC-5 stays open on the issue (D13).
- [ ] `evidence/REPORT.md` names the red and green captures and the CI runs.
- [ ] `tmp/` holds no file of this issue; `git status --porcelain` prints nothing.

## Coverage

| Id | TEST | IMPL |
|---|---|---|
| AC-1.1 | T-1.1 | T-1.4, T-2.3 (text) |
| AC-1.2, UB-6 | T-1.1, T-1.2 | T-1.3 |
| AC-1.3 to AC-1.6, AC-4.3, UB-3 | T-1.1 | T-1.4 |
| AC-2.1, AC-2.2, AC-2.6, AC-3.1, AC-3.2 | T-2.1; T-3.1 (CI `forge`) | T-2.2; T-2.3 (text of AC-2.1, AC-3.1) |
| AC-2.3 to AC-2.5, AC-2.7, AC-2.8, AC-4.1, AC-4.2 | T-2.1 | T-2.2 |
| AC-5.1 | T-3.1 (CI `forge`) | none: exercises T-2.2 |
| AC-5.2 | T-3.1, T-3.2 | none: `ci.yml` unchanged |
| AC-5.3 | T-3.2 | T-3.3 |
| UB-1, UB-2, UB-4, UB-5, UB-7 to UB-10 | T-2.1 (existing rows; new rows for UB-4, UB-5, UB-10) | T-2.2 |
| UB-11 | T-3.2; `forge_ci_security.py` `test_no_workflow_has_run` unchanged (CI) | none: T-3.1's own repository |
