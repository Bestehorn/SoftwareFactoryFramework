# Tasks — issue #91: framework settings, one committed file, a shipped schema and one accessor

Tier: L. Inputs: `requirements.md` and `design.md`. A TEST task writes, by test name, the rows of design
§ Acceptance Criteria Mapping that it names, with the oracles of § Correctness Properties. Expected strings (keys, file
names, origins, messages) are the test module's own literals, held in module constants (`coding-standards.md` rule 1).

These conventions apply to every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, or
  `config/toolchain.json` (`project-specific.md`).
- **Loading.** Each test module loads what it tests as design § Testing Strategy states. The accessor is loaded by
  path from `src/payload/scripts/framework_settings.py`, unregistered. The hooks tests locate it in both layouts.
- **Red for the right reason.**
  - A module reads a name the change adds only inside a test function, after an `assert hasattr(...)` or
    `assert path.exists()` that names it. No red run fails on collection.
  - A subprocess row is red on its exit code or its output.
  - In waves 2 and 3, rows that pin unchanged behaviour (the legacy rows, the fail-open rows, the default pins) pass
    in the red run.
  - Every row from an earlier wave stays green in every later run.
- **No skip and no xfail.** Every module under `src/` is mypy-clean (`test/test_mypy_baseline.py`).
- **Captures.** Each capture runs through `python scripts/run_tests.py <paths>` and is saved as
  `evidence/red/wave-<n>.txt` and `evidence/green/wave-<n>.txt`.
- **One commit per wave.**

## Wave 1 — the accessor

Capture, red then green: `python scripts/run_tests.py src/payload/test/test_framework_settings.py
src/payload/test/test_framework_settings_e2e.py test/test_framework_settings_readers.py`. In the red run every row
fails, either on the assertion that `framework_settings.py` exists or, in the CLI row, on the child's exit code.

- [ ] T1 TEST: the accessor's rows and the CLI end-to-end row
  - In `src/payload/test/test_framework_settings.py`, every row of the mapping table under `SCHEMA`,
    `read_settings`, CLI `schema`/`get`/`list`/`check`, `set_value`, `main`, D6, D7, `migrate` and `gitlab_token`:
    - `test_the_schema_holds_exactly_the_delivery_and_gitlab_keys`;
    - `test_only_the_token_type_is_machine_scoped`;
    - `test_schema_json_prints_one_object_per_key`;
    - `test_every_default_is_todays`, against the module's literal `TODAYS_DEFAULTS`;
    - `test_a_later_layer_wins_for_every_key`, parametrized over `SCHEMA`;
    - `test_nested_files_and_comments_are_read`;
    - `test_get_prints_the_value_and_its_origin`;
    - `test_list_json_maps_every_key_to_value_and_origin`;
    - `test_the_module_loads_by_path_unregistered_and_imports_from_its_directory`, including the AST scan for no
      `dataclass` or `NamedTuple`;
    - `test_a_refused_file_names_the_file_and_every_key`;
    - `test_check_lists_every_problem_and_writes_nothing`;
    - `test_set_writes_the_scoped_file_and_keeps_other_members`;
    - `test_a_refused_set_leaves_both_files_unchanged`;
    - `test_set_of_a_project_key_in_legacy_mode_names_migrate`;
    - `test_set_replaces_the_file_atomically_and_runs_no_git`;
    - `test_the_exit_codes_and_no_traceback`;
    - `test_trunk_reads_the_project_layer_from_the_remote_ref`;
    - `test_a_missing_trunk_ref_is_an_error_naming_it`;
    - `test_a_legacy_trunk_answers_from_its_delivery_json`;
    - `test_the_trunk_read_is_one_cat_file_batch_with_names_on_stdin`;
    - `test_legacy_mode_answers_from_the_old_files`;
    - `test_legacy_values_pass_unchecked_and_unknown_members_are_listed`;
    - `test_a_broken_old_file_fails_only_its_namespace`;
    - `test_the_old_token_type_sits_between_project_and_machine`;
    - `test_migrate_wraps_the_old_files`;
    - `test_migrate_keeps_every_resolved_value_and_the_token`;
    - `test_migrate_refuses_an_unknown_key_and_changes_nothing`;
    - `test_migrate_writes_the_token_owner_only_and_never_prints_it`;
    - `test_migrate_without_old_files_is_a_no_op`;
    - `test_the_token_file_wins_when_it_holds_a_token`;
    - `test_a_tracked_gitlab_json_never_yields_its_token`;
    - `test_no_token_names_the_token_file`.
  - In `src/payload/test/test_framework_settings_e2e.py`, `test_the_cli_drives_a_repository_with_a_bare_remote`,
    the ten steps of design § End-to-end check. Each child is a `sys.executable` process with a bounded `timeout`
    and `check=False`. No output of any child holds the test token.
  - In `test/test_framework_settings_readers.py` (framework-only), `test_the_accessor_imports_only_the_standard_
    library`, the `sys.stdlib_module_names` scan.
  - The git fixtures and the git-initialised `tmp_path` of every row with a `config/gitlab.json` token, as design
    § Testing Strategy states.

  Files: `src/payload/test/test_framework_settings.py`, `src/payload/test/test_framework_settings_e2e.py`,
  `test/test_framework_settings_readers.py`. Depends: none. Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.1,
  AC-2.2, AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-3.1, AC-3.2, AC-3.3, AC-3.4, AC-3.5, AC-3.6, AC-3.7, AC-4.1, AC-4.2,
  AC-4.3, AC-4.4, AC-5.1, AC-5.2, AC-5.3, AC-5.4, AC-5.5, AC-5.7, AC-5.8, AC-5.9, AC-5.10, AC-5.11, AC-6.1, AC-6.2,
  AC-9.1, UB-2.
- [ ] T2 IMPL: design D1 to D8, the accessor
  - `SettingsError`, `Key`, `SCHEMA`, `Settings`, `defaults_under` and `schema_document` (D1, D2).
  - `read_settings` with its layers, origins, namespaces and legacy mode (D3, D7), and the validation walk
    `_problems` (D4).
  - `GIT_LOCAL_ENV` and `isolated_git_env`, moved from `merge_steward` (D1); the namespace, prefix, `PROJECT_FILE`
    and `KEY_*` constants.
  - The trunk read: one `git cat-file --batch`, the ref text checked first (D6).
  - `gitlab_token` (D7).
  - `set_value` with the parse by kind and the `tempfile.mkstemp`, `os.fsync`, close, `os.replace` write; `check_files`;
    `migrate` with its invariant, its write order and its read-back (D5, D8).
  - `main` and its subcommands, and the module docstring stating the CLI and the files (D5).

  Files: `src/payload/scripts/framework_settings.py`. Depends: T1. Validates: as T1.

## Wave 2 — the readers

Capture, red then green: `python scripts/run_tests.py src/hooks/tests src/payload/test
test/test_gitlab_wrapper_contract.py test/test_gitlab_api_call_properties.py test/test_framework_settings_readers.py`.
In the red run these rows fail:

- the `config/framework.json` rows, because every reader still reads the old files;
- every GitLab wrapper row whose project `write_config` writes, because the wrapper still reads `config/gitlab.json`;
- the `World` rows of `test_merge_steward.py` that depend on a non-default value, because `load_settings` still reads
  a delivery-shaped file;
- `test_no_reader_opens_an_old_file`, on today's path constants;
- `test_deploy_guard_reads_trunk_and_remote_from_framework_json`, on its exit code;
- the legacy-form cases of `test_the_configuration_is_validated` and `test_a_legacy_delivery_json_is_read_as_today`,
  because today's `load_settings` reads only the file it is given, never the `delivery.json` beside it.

The other legacy rows, the fail-open rows and `test_dispatcher.py`'s selftest rows pass.

- [ ] T3 TEST: the hooks rows
  - `install_accessor(arena)` and the two-form `steward_project(arena, trunk, source)`, which runs `install_accessor`
    on both forms (design § Testing Strategy).
    `test_the_trunk_is_written_only_by_the_steward`, `test_everything_else_passes`,
    `test_a_project_without_the_steward_is_not_judged`, `test_the_configured_trunk_name_is_the_one_protected` and
    `test_a_broken_delivery_config_fails_open` run on both forms.
  - New: `test_delivery_settings_reads_through_the_accessor` (with the unregistered check);
    `test_the_hooks_fail_open_without_a_working_accessor` (its five cases, four beside a steward
    `config/framework.json`); `test_the_built_in_defaults_equal_the_schema`.
  - In `test_session_verdict.py`, `steward_config` and `two_wrappers` write `config/framework.json` and install the
    accessor. `test_the_queue_hosts_wrapper_answers` and `test_without_a_host_the_old_order_stands` stay as they are.

  Files: `src/hooks/tests/test_delivery_gates.py`, `src/hooks/tests/test_session_verdict.py`. Depends: T2.
  Validates: AC-5.6, AC-7.1, UB-1, UB-2, UB-3.
- [ ] T4 TEST: the payload rows
  - `gitlab_wrapper_fixtures.write_config` writes the three files as design § Testing Strategy states, with its
    signature and its callers unchanged.
  - In `test_gitlab_wrapper_compat.py`:
    - every `write_json` of `config/gitlab.json` goes through `fixtures.write_config`;
    - the `file-missing` and `token-trailing-newline` cases change as § Testing Strategy states, the latter pinning
      `U+000A`;
    - `test_delivery_verb_through_main` merges `{"delivery": {"merge": "steward", "host": "gitlab"}}` into the
      project file `write_config` returns;
    - `test_environment_token_ignored`'s assertion text names the token file;
    - new: `test_the_token_comes_from_the_token_file`, `test_a_legacy_gitlab_json_still_serves` (a git-initialised
      `tmp_path` whose `.gitignore` names the file), `test_a_settings_error_exits_1` (the log names `gitlab.speed`
      and `config/framework.json`) and `test_the_machine_file_sets_the_token_type`.
  - `test_github_wrapper_compat.py`: `test_the_other_verbs_read_no_setting`.
  - `test_wrapper_delivery.py`: the delivery rows on `config/framework.json` beside the legacy rows,
    `test_an_unset_host_is_github`, and `test_a_settings_error_refuses_the_delivery_verb_cleanly`, parametrized over
    both wrappers and calling `steward_delegate` directly.
  - `test_merge_steward.py`:
    - `World.__init__`, `test_a_closing_keyword_is_never_a_reference_keyword` and
      `test_a_direct_project_tick_is_green_and_lands_nothing` write their object as `{"delivery": {...}}` to a
      `framework.json`;
    - `test_the_configuration_is_validated` gets both forms and the legacy `{"steward": "x"}` case;
    - `test_a_token_is_never_read_from_a_tracked_file` gains the token-file case;
    - new: `test_the_steward_defaults_are_the_schemas`, `test_a_settings_error_exits_2` (a child with `--config`)
      and `test_a_legacy_delivery_json_is_read_as_today`.
  - `test/test_framework_settings_readers.py`: `test_no_reader_opens_an_old_file`, over the readers and
    `src/hooks/gate_merge_steward.py`.
  - `test_framework_settings_e2e.py`: `test_deploy_guard_reads_trunk_and_remote_from_framework_json` (`upstream` the
    only remote) and `test_deploy_guard_reads_a_legacy_delivery_json`.

  Files: `src/payload/test/gitlab_wrapper_fixtures.py`, `src/payload/test/test_gitlab_wrapper_compat.py`,
  `src/payload/test/test_github_wrapper_compat.py`, `src/payload/test/test_wrapper_delivery.py`,
  `src/payload/test/test_merge_steward.py`, `test/test_framework_settings_readers.py`,
  `src/payload/test/test_framework_settings_e2e.py`. Depends: T2. Validates: AC-5.6, AC-6.3, AC-7.2, AC-7.3, AC-7.4,
  AC-7.5, AC-9.2, UB-1, UB-4, UB-5.
- [ ] T5 IMPL: design D9, the hooks
  - `hooklib`:
    - remove `DELIVERY_CONFIG`;
    - add `SETTINGS_SCRIPT`, `SETTINGS_MODULE_NAME`, the per-path cache and `_settings_module`;
    - `delivery_settings` reads through the accessor and fails open;
    - the docstrings of `delivery_settings` and `project_wrapper` name the keys.
  - `gate_merge_steward`: the docstring and refusal text name `delivery.merge` and keep `enqueue-pr`.
  - `gate_claim`: its comment names `delivery.host`.

  Files: `src/hooks/hooklib.py`, `src/hooks/gate_merge_steward.py`, `src/hooks/gate_claim.py`. Depends: T3.
  Validates: AC-7.1, AC-7.5, UB-1, UB-3.
- [ ] T6 IMPL: design D9, the scripts
  - `github_wrapper`:
    - remove `DELIVERY_CONFIG` and import `framework_settings`;
    - `steward_delegate` reads `delivery.host` and refuses a settings error with exit 2.
  - `gitlab_wrapper`:
    - remove `CONFIG_FILE` and `DELIVERY_CONFIG`;
    - `REQUIRED_SETTINGS`, `_read_settings`, `_refuse_incomplete`, `_load_token`, `_refuse_token_characters`,
      `_token_type` and `_load_config` as D9 states, and `_refuse_unless_ephemeral`'s message;
    - `steward_delegate` names `delivery.host` in its mismatch message and refuses a settings error with exit 1;
    - the "Exit codes" and "Credentials" docstring sections.
  - `gitlab_api/transport.py`: the field comment, the module docstring's token sentence, and the `TokenType` and
    `Transport.from_config` docstrings. `gitlab_api/commands/call.py`: the docstring.
  - `merge_steward`:
    - the bootstrap and import, `CONFIG_PATH`, the derived `STEWARD_DEFAULTS`, and `GIT_LOCAL_ENV` and
      `isolated_git_env` bound to the accessor's;
    - `load_settings`, which refuses an `ignored` `delivery.steward` and every entry under it, and the gitlab branch
      of `read_token`, both through the accessor;
    - the enqueue refusal, the `http_json` cookie hint and the docstrings name the keys.

  Files: `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/gitlab_wrapper.py`,
  `src/payload/scripts/gitlab_api/transport.py`, `src/payload/scripts/gitlab_api/commands/call.py`,
  `src/payload/scripts/merge_steward.py`. Depends: T4. Validates: AC-6.3, AC-7.2, AC-7.3, AC-7.4, AC-7.5, AC-9.2,
  UB-1, UB-4, UB-5.

## Wave 3 — templates, prompts and texts

Capture, red then green: `python scripts/run_tests.py test src/payload/test/test_gitlab_wrapper_compat.py`. The
`test` directory holds every phrase test of the edited prompts and client texts:

- `test_wrapper_verb_instructions.py`, `test_setup_prompts_gitlab_wrapper.py` and the other `test_setup_prompts_*`;
- `test_agent_rule_references.py`, `test_release_install_instructions.py` and `test_selection_dependencies.py`;
- `test_layout.py` and `test_instruction_corpus_budget.py`.

In the red run the rows of `test/test_framework_settings_texts.py` fail on today's texts and on the files present.
`test_template_config_sends_private_token` fails on the assertion that `framework.json.template` exists. Every
other row passes.

- [ ] T7 TEST: the text rows
  - `test/test_framework_settings_texts.py`:
    - `test_no_live_text_names_an_old_settings_file`, with the exceptions of design § Correctness Properties AC-8.3;
    - `test_agents_are_told_to_run_the_accessor` and `test_mode_conditional_texts_name_the_key`, over the D10
      sections that design § Correctness Properties names;
    - `test_delivery_md_names_the_keys`;
    - `test_the_setup_prompts_install_the_accessor_and_the_template` and
      `test_the_gitignore_blocks_ignore_the_machine_file`, with the AC-5.13 oracles of design § Correctness
      Properties, the accessor copy of setup-claude Part 5.3 and setup-kiro Part 6.2 included;
    - `test_update_runs_migrate_in_the_worktree_and_the_main_checkout`: the `## Settings` section with its copy
      before step 5 and nothing written before `migrate`, the order before the marker step, and step 9;
    - `test_the_old_templates_are_gone`;
    - `test_the_template_validates_once_filled`: the placeholders are filled, the file is written as
      `config/framework.json` in `tmp_path`, and the accessor's `check` exits 0.
  - `test_gitlab_wrapper_compat.py`: `TEMPLATE_FILE` names `templates/config/framework.json.template`, and
    `template_config` takes its `gitlab` object and fills the `PASTE_` placeholders and the token from
    `TEMPLATE_FILLED`. The comments naming `gitlab.json.template` become D8's line.
  - The comment line naming `templates/config/gitlab.json.template` in each `src/payload/test/test_gitlab_api_*.py`
    module and in `test/test_gitlab_api_call_properties.py` becomes D8's line. No test logic changes.

  Files: `test/test_framework_settings_texts.py`, `src/payload/test/test_gitlab_wrapper_compat.py`,
  `src/payload/test/test_gitlab_api_*.py` (the modules naming the template), `test/test_gitlab_api_call_properties.py`.
  Depends: T5, T6. Validates: AC-5.12, AC-5.13, AC-5.14, AC-7.6, AC-8.1, AC-8.2, AC-8.3.
- [ ] T8 IMPL: design D8 and D9, the templates
  - `templates/config/framework.json.template`, as D8 gives it.
  - Delete `templates/config/delivery.json.template` and `templates/config/gitlab.json.template`.
  - `templates/README.md`: the new rows and the steward row, as D8 states.
  - The comments of the three CI templates, both GitLab ones included, as D9 states. Their steps stay
    byte-identical.

  Files: `templates/config/framework.json.template`, `templates/config/delivery.json.template`,
  `templates/config/gitlab.json.template`, `templates/README.md`, `templates/ci/github-merge-steward.yml.template`,
  `templates/ci/github-steward-wake.yml.template`, `templates/ci/gitlab-delivery.gitlab-ci.yml.template`. Depends:
  T7. Validates: AC-5.13, AC-5.14, AC-7.6.
- [ ] T9 IMPL: design D8 and D10, the prompts
  - `setup-claude.txt` and `setup-kiro.txt`: the rows of D8's table and every D10 site; Part 5.3 copies the accessor
    whether or not a wrapper is installed. Every phrase `test_wrapper_verb_instructions.py` and
    `test_setup_prompts_gitlab_wrapper.py` pin stays. The `setup-kiro.txt` 8.36 line grows by nothing.
  - `update.txt`: the `## Settings` section (the `config/gitlab.json` copy before step 5, nothing written before
    `migrate` beside an old file, the `set` commands after it, the rebase rule), step 8, step 9 and the "## Delivery"
    items, as D8 states.

  Files: `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`. Depends: T7. Validates:
  AC-5.12, AC-5.13, AC-8.3.
- [ ] T10 IMPL: design D10, the client texts and the map
  - Every row of D10's table under `clients/`.
  - The `clients/claude/rules/parallel-by-default.md` line grows by nothing.
  - The JSON of `clients/kiro/agents/issue-work-orchestrator.json` stays valid.
  - The `docs/forLLMConsumption.md` bullet, with the file under its cap.

  Files: `clients/claude/README.md`, `clients/claude/agents/issue-work-orchestrator.md`,
  `clients/claude/commands/auto-work.md`, `clients/claude/commands/close-session.md`,
  `clients/claude/commands/continue-work.md`, `clients/claude/commands/issues-work.md`,
  `clients/claude/commands/work-issue.md`, `clients/claude/rules/parallel-by-default.md`,
  `clients/common/docs/delivery.md`, `clients/common/phases/spec-phase-implement.md`,
  `clients/kiro/agents/issue-work-orchestrator.json`, `clients/kiro/agents/issue-work-orchestrator.md`,
  `clients/kiro/prompts/auto-work.md`, `clients/kiro/prompts/close-session.md`,
  `clients/kiro/prompts/continue-work.md`, `docs/forLLMConsumption.md`. Depends: T7. Validates: AC-8.1, AC-8.2,
  AC-8.3.

## Final — E2E and verify

- [ ] T11 VERIFY: the end-to-end evidence and the closing checks
  - `python scripts/run_checks.py --group lint --group types --group security` passes clean.
  - Push and open the PR. Every job of the PR's `ci` run for the head SHA is green. In the `verify` job's `tests`
    leg, every row of `test_framework_settings_e2e.py` passes and none is skipped (E2E: design § End-to-end check).
  - `git diff origin/main -- templates/ci/` changes comment lines only (AC-7.6).
  - `git diff origin/main --name-only -- config/toolchain.json scripts .claude/hooks .claude/rules .claude/agents
    .claude/commands .claude/docs CLAUDE.md .githooks .github/workflows test/test_instruction_corpus_budget.py`
    prints nothing.
  - The `adversarial-verifier` and the review lanes run on the diff.
  - `evidence/REPORT.md` is written.
  - Design § Residuals is posted as a note on #91.

  Files: `evidence/REPORT.md`. Depends: T1 to T10. Validates: AC-7.6, AC-9.1, AC-9.2.
