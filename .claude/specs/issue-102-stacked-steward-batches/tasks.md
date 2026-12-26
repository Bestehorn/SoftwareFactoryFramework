# Tasks — issue #102: run several stacked merge-steward batches in flight

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-5.4, UB-1 to UB-12), `design.md` (D0 to D15, Files, Testing
Strategy, Correctness Properties, Acceptance Criteria Mapping). A TEST task writes the rows the mapping names for its
ids, with the cases Correctness Properties gives the same ids; expected strings are the test's own literals, held in
constants (`coding-standards.md` rule 1).

Conventions for every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, `.github/`, `.kiro/`,
  `CLAUDE.md`, `config/toolchain.json`, `templates/config/framework.json.template` (UB-6) or any path design § Files
  does not name.
- **Red on an assertion.** `World` writes `batches_in_flight: 1` beside `retry_culprit_once: False`, a row's own
  settings winning, only while `ms.STEWARD_DEFAULTS` holds the key (design § Testing Strategy), so every existing row
  but wave 1's default oracles passes in every red run. A row that writes the key first asserts it is in
  `ms.STEWARD_DEFAULTS` (`require_batches_in_flight_setting`, as `require_exempt_setting` does); a row that reads the
  `base` field first asserts it is there. A stacked row asserts the stack a tick built (`World.stack()`) before
  anything that depends on it. Earlier waves' rows stay green. No red run fails on collection, import, a fixture or a
  `ConfigError`.
- **No skip, no xfail, no Hypothesis** (no property-based test). `mypy src` stays clean.
  New helpers and call sites name their arguments; `plan`, `_choose`, `_stack` and `_finish_solo` are keyword-only
  (D2, D4, D5, D8).
- **Captures** through `python scripts/run_tests.py <paths>`, saved as `evidence/red/wave-<n>.txt` and
  `evidence/green/wave-<n>.txt`. One commit per wave.
- **Neighbours.** Every green capture adds the readers of the steward, its settings and its texts:
  `src/payload/test/test_framework_settings_e2e.py src/payload/test/test_wrapper_delivery.py
  src/payload/test/test_github_api_comment_marker.py test/test_github_api_comment_marker_properties.py
  test/test_framework_settings_texts.py test/test_framework_settings_readers.py test/test_wrapper_verb_instructions.py
  test/test_deploy_template.py test/test_toolchain_manifest.py src/payload/test/test_github_api_claim_label.py
  src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_session_verdict.py
  src/hooks/tests/test_framework_update_line.py src/payload/test/test_framework_update_check.py
  src/payload/test/test_framework_update_issue.py src/payload/test/test_framework_update_check_e2e.py
  test/test_layout.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py`.

## Wave 1 — the setting

Red: `python scripts/run_tests.py src/payload/test/test_merge_steward.py src/payload/test/test_framework_settings.py`:
the rows reading a literal default oracle, the schema or every key fail on an assertion until T-1.3, the AC-1.2 row
on `require_batches_in_flight_setting`; every other row passes. Green: the same paths and the neighbours.

- [x] T-1.1 TEST (design D1, § Testing Strategy):
  - `STEWARD_BATCHES_IN_FLIGHT`, and `TODAYS_STEWARD_DEFAULTS` gaining it, last, at 2, so
    `test_the_steward_defaults_are_the_schemas` and `test_a_legacy_delivery_json_is_read_as_today` are red until
    T-1.3 (AC-1.1, UB-6);
  - `require_batches_in_flight_setting` and `World`'s pin of `batches_in_flight: 1` (Conventions);
  - `test_a_batches_in_flight_below_one_is_refused`: `0` and `-1` in both settings forms, `true` and `"2"` in the
    legacy form, each a `ConfigError` naming `delivery.steward.batches_in_flight` (AC-1.2).

  Files: `src/payload/test/test_merge_steward.py`. Depends: none. Validates: AC-1.1, AC-1.2, UB-6.
  Run: `python scripts/run_tests.py src/payload/test/test_merge_steward.py`.
- [x] T-1.2 TEST: the key, last, at 2, in this suite's `TODAYS_STEWARD_DEFAULTS`, read by its `defaults_under` and
  schema rows; the schema order unchanged before it. Every row that reads the schema, the literal defaults or every
  key of `TODAYS_DEFAULTS` is red on an assertion until T-1.3 (the `assert_every_key_in_schema` rows on that guard).
  Files: `src/payload/test/test_framework_settings.py`. Depends: none. Validates: AC-1.1, UB-6.
  Run: `python scripts/run_tests.py src/payload/test/test_framework_settings.py`.
- [x] T-1.3 IMPL: D1's row `("batches_in_flight", 2, <meaning>)`, last in `_STEWARD_ROWS`, kind integer, scope
  project, with D1's meaning text. Files: `src/payload/scripts/framework_settings.py`. Depends: T-1.1, T-1.2.
  Validates: AC-1.1, UB-6. Run: wave 1's green command.
- [x] T-1.4 IMPL: D1's `STEWARD_BATCHES_IN_FLIGHT`, `KEY_STEWARD_BATCHES_IN_FLIGHT` and `MINIMUM_BATCHES_IN_FLIGHT`
  beside `KEY_STEWARD_OVERLAP_EXEMPT_PATHS`; `_refuse_steward_shapes` refuses a `bool`, a value that is no `int` and
  one below the minimum, with a `ConfigError` naming the key and the value, a legacy value checked as held. Files:
  `src/payload/scripts/merge_steward.py`. Depends: T-1.1, and T-1.3's row (same wave; its green run proves both).
  Validates: AC-1.2. Run: wave 1's green command.

## Wave 2 — the stack: plan, judge, rebuild, deploy

Red: `python scripts/run_tests.py src/payload/test/test_merge_steward.py`: each new row fails on an assertion — a
stacked row on the stack a tick built, the setting-2 case of `test_a_solo_holds_the_slot_only_at_one` on the batch it
expects beside the pending solo train; the cases today's steward meets and every existing row pass.
Green: wave 1's paths and the neighbours.

- [x] T-2.1 TEST: design § Testing Strategy's helpers — `World.stack()`, `World.set_batch(trains, *states)`,
  `World.snapshot()`, `assert_tested_landing(world, before)` (P1), `batch_trains()` reading `stack()`, and
  `FakeHost.pr_remove_label` appending `("remove-label", (number, label))` (P2) — then, P1 asserted after every tick
  of every stacked row:
  - `test_a_tick_fills_every_free_slot_with_a_stacked_batch` over `batch_size` 1 and `parallel_trains` false
    (AC-1.3, AC-1.4, UB-5, UB-7);
  - `test_a_pr_in_flight_is_not_planned_again`, both cases (AC-1.5, AC-4.2); `test_a_pr_overlapping_the_stack_waits`
    (AC-1.6); `test_a_dependency_in_the_stack_counts_as_ahead`, both cases (AC-1.7);
  - `test_two_stacked_batches_land_in_one_tick` on both hosts, one deploy call (AC-2.1, AC-2.2, AC-2.6, AC-5.1);
  - `test_a_stacked_batch_waits_for_the_batch_below` over `success`, `failure` and `missing`, the lower train 1
    `failure` and train 2 `pending`, `ms.utcnow` patched as `test_a_solo_train_waits_for_the_batch_beside_it` does, P2
    (AC-2.3);
  - `test_an_incomplete_landing_holds_the_stack`, PR 3 queued, PR 4's green solo train beside the lower batch,
    `issue_comment` failing once, P3 (AC-2.5, UB-4);
  - `test_a_partial_landing_rebuilds_the_stacked_batch` on both hosts over train 2 `failure` and PR 2 dequeued
    (AC-3.1, AC-3.3, AC-3.4, AC-5.2); `test_a_batch_below_that_lands_nothing_abandons_the_stack` at setting 3 over the
    lowest red and the trunk moved by `push_main` (AC-3.1, AC-3.2, AC-3.3);
  - `test_a_solo_holds_the_slot_only_at_one` (AC-4.2); `test_a_solo_train_waits_only_for_the_batch_on_its_base`
    (AC-4.3);
  - P1 and `test_the_landed_commit_is_exactly_the_tested_train` (AC-2.4, UB-1); every existing row unchanged at
    `World`'s 1 (AC-4.1), with the rows Correctness Properties names for UB-2 to UB-5, UB-7, UB-10 and UB-11.

  Files: `src/payload/test/test_merge_steward.py`. Depends: T-1.4. Validates: AC-1.3 to AC-1.7, AC-2.1 to AC-2.6,
  AC-3.1 to AC-3.4, AC-4.1 to AC-4.3, AC-5.1, AC-5.2, UB-1 to UB-5, UB-7, UB-10, UB-11.
  Run: `python scripts/run_tests.py src/payload/test/test_merge_steward.py`.
- [x] T-2.2 IMPL: D1's `Settings.batches_in_flight`; D2's `Steward._stack` and `Flight`; D3's fill in `tick`; D4's
  `plan(*, trunk, base, flight, solo_allowed)` and `build(base, chosen, *, solo)`, every call site naming its
  arguments; D5's `_choose(*, queued, flight, solo_allowed)`; D6's walk in `finish`, returning a `Flight`; D7 through
  D3 and D6; D8's `_finish_solo(*, batches, stack, settled)`; D9's `after_batch_landed`, `_landed_tip`,
  `_landed_trains`, `_deploy_landed` in `finish`'s `finally` and `_do` forwarding keyword arguments; D12's
  `Report.say` lines; D13's ONE TICK and the docstrings of `finish`, `plan`, `_choose`, `build`, `land` and
  `_finish_solo` naming `issue #102 design D<n>`. Files: `src/payload/scripts/merge_steward.py`. Depends: T-1.4,
  T-2.1. Validates: as T-2.1. Run: wave 2's green command.
- [x] T-2.3 DOC: D13's `delivery.md` §3 paragraph, after the batching paragraph and ending with #100's downgrade
  sentence for this key, and its new §4 row; the existing §4 rows' text and the phrases the neighbours' text rows read
  kept. Files: `clients/common/docs/delivery.md`. Depends: T-1.3. Validates: the contract text of AC-1.1, AC-1.3,
  AC-1.6, AC-2.1 and AC-3.1; `test_delivery_md_names_the_keys`, `test_no_live_text_names_an_old_settings_file` and
  `test/test_wrapper_verb_instructions.py` stay green. Run: `python scripts/run_tests.py
  test/test_framework_settings_texts.py test/test_wrapper_verb_instructions.py test/test_layout.py`.
- [x] T-2.4 DOC: D13's comment texts: the header paragraph and the two header phrases of
  `github-merge-steward.yml.template`; THE TRAINS and THE TICK comments of `gitlab-delivery.gitlab-ci.yml.template`.
  No trigger, `concurrency` group, permission, `resource_group` or `interruptible` changes. No test reads these
  comments; `test/test_layout.py` and `test_no_live_text_names_an_old_settings_file`, which scans `templates/`, stay
  green. Files: `templates/ci/github-merge-steward.yml.template`, `templates/ci/gitlab-delivery.gitlab-ci.yml.template`.
  Depends: T-1.3. Validates: D13's CI load; no criterion.
  Run: `python scripts/run_tests.py test/test_framework_settings_texts.py test/test_layout.py`.

## Wave 3 — the stack read back, and the forge test

T-3.2 has no local forge run: the forge suite is never run locally against a forge; its verdict is the PR's `forge`
CI job. Red: `python scripts/run_tests.py src/payload/test/test_merge_steward.py test/test_forge_suite_layout.py
test/test_forge_gitlab_layout.py`: T-3.1's rows fail on an assertion (a tick nudged or not nudged, `base` missing);
the cases today's steward meets pass; the layout suites pass, `test_the_forge_path_collects_every_forge_test`
collecting `test_two_stacked_batches_land` and `test_the_steward_test_owns_its_repository` holding for two
`provision` fixtures. Green: the same paths and the neighbours.

- [x] T-3.1 TEST: `test_wait_landed_waits_for_the_batch_below` with every case Correctness Properties gives AC-2.7,
  AC-4.4 and UB-8 (`landing_grace_minutes` 0, `eval_seconds=0`), and
  `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` unchanged; `test_status_names_each_batch_base`, and
  `test_status_lists_a_batch_and_a_solo_train_in_flight` unchanged (AC-2.8, UB-9). Files:
  `src/payload/test/test_merge_steward.py`. Depends: T-2.2. Validates: AC-2.7, AC-2.8, AC-4.4, UB-8, UB-9.
  Run: `python scripts/run_tests.py src/payload/test/test_merge_steward.py`.
- [x] T-3.2 TEST: design D14 — the module fixture `stacked_queue`, made as `steward_queue` is
  (`refuse_distributed_run`, then its own `provision` under its own `tempfile.mkdtemp` workspace), the setup helpers
  shared with the branch names and the settings as their parameters; `RemoteTrain.base`, read from `Steward-Base`;
  `test_two_stacked_batches_land` with D14's queue, rounds and asserts; `steward_queue`'s settings gaining
  `batches_in_flight: 1`, `test_a_batch_lands_past_a_failing_pr`'s rounds and asserts unchanged (UB-12); the module
  docstring naming both fixtures, both scenarios and their `batches_in_flight`. No other forge file is edited. Files:
  `test/forge/forge_merge_steward.py`. Depends: T-2.2. Validates: AC-5.3, AC-5.4, UB-12; end to end AC-1.3, AC-1.4,
  AC-2.1, AC-2.4. Run (local check): `python scripts/run_tests.py test/test_forge_suite_layout.py
  test/test_forge_gitlab_layout.py`; verdict: the `forge` job.
- [x] T-3.3 IMPL: D10's `_landing_due` (reading `trains_in_flight` and `_stack`; its three answers; the free slot as
  D3's loop counts it), its docstring naming `issue #102 design D10`; D11's `base` in each `status --json` train
  entry, under a module constant. Files: `src/payload/scripts/merge_steward.py`. Depends: T-2.2, T-3.1. Validates:
  AC-2.7, AC-2.8, AC-4.4, UB-8, UB-9. Run: wave 3's green command.
- [x] T-3.4 DOC: D13's `docs/forge-suite.md`: where the opening paragraph and "Running the suite locally" say the
  steward's test creates "a second" repository, they say it creates one of its own for each of its two scenarios;
  `test_the_setup_note_names_the_credential` and `test/test_forge_gitlab_layout.py`'s setup-note rows stay green.
  Files: `docs/forge-suite.md`. Depends: none (it describes T-3.2). Validates: the setup text of AC-5.3.
  Run: `python scripts/run_tests.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py`.

## Final checks

- [x] The affected tests are green: the wave-3 green capture; every check below is captured.
- [x] `python scripts/run_checks.py --group lint --group types --group security` passes, every failure fixed in one
  pass.
- [x] `git diff origin/main --stat`, reviewed, lists only design § Files' paths and this spec directory.
- [x] CI, read through the wrapper: the PR's run has every job green, its `forge` job with
  `test_two_stacked_batches_land` and `test_a_batch_lands_past_a_failing_pr` collected and passed and
  `forge_ci_security.py` `test_no_workflow_has_run` passed (AC-5.3, AC-5.4, UB-12); captured under `evidence/`.
- [x] `evidence/REPORT.md` names the red and green captures and the CI run.
- [x] `tmp/` holds no file of this issue; `git status --porcelain` prints nothing.

## Coverage

| Id | TEST | IMPL or DOC |
|---|---|---|
| AC-1.1, UB-6 | T-1.1, T-1.2; the settings text rows unchanged | T-1.3; T-2.2 (the read); T-2.3 (text) |
| AC-1.2 | T-1.1 | T-1.4 |
| AC-1.3, AC-1.4 | T-2.1; T-3.2 (CI `forge`) | T-2.2; T-2.3, T-2.4 (text) |
| AC-1.5 to AC-1.7 | T-2.1 | T-2.2; T-2.3 (text of AC-1.6) |
| AC-2.1, AC-2.4 | T-2.1; T-3.2 (CI `forge`) | T-2.2; T-2.3 (text of AC-2.1) |
| AC-2.2, AC-2.3, AC-2.5, AC-2.6 | T-2.1 | T-2.2 |
| AC-2.7, AC-2.8, AC-4.4 | T-3.1 | T-3.3 |
| AC-3.1 to AC-3.4 | T-2.1 | T-2.2; T-2.3 (text of AC-3.1) |
| AC-4.1 to AC-4.3 | T-2.1 (AC-4.1: every existing row at 1) | T-2.2 |
| AC-5.1, AC-5.2 | T-2.1 | T-2.2 |
| AC-5.3 | T-3.2 (CI `forge`) | none: exercises T-2.2; T-3.4 (text) |
| AC-5.4 | T-3.2; the layout rows Correctness Properties names | none: `ci.yml` unchanged |
| UB-1 to UB-5, UB-7, UB-10, UB-11 | T-2.1 (existing rows; P1; the AC-1.3 and AC-2.5 rows) | T-2.2 |
| UB-8, UB-9 | T-3.1 | T-3.3 |
| UB-12 | T-3.2; `test_no_workflow_has_run` (CI); `test_the_steward_test_owns_its_repository` | none |
