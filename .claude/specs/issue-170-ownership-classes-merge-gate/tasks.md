# Tasks — ownership classes, three-way merge and the framework paths gate (issue #170)

Tier: L. Inputs: `requirements.md` and the approved `design.md` (`review/review-latest.md`). A TEST task writes the tests
design § Testing Strategy names, with the oracles § Correctness Properties gives; an IMPL task builds what its cited
design decisions state, and names in `Green:` the TEST tasks it turns green. Paths are relative to the worktree root; a
bare engine module name (`lock.py`) is the file under `src/payload/scripts/framework_installer/`. An engine test loads
the engine with `fx.load_installer(monkeypatch=...)` in its own body, and a gate test loads the gate by path in its own
body (a shipped test from its `HOOKS_DIR`, a `test/` module as `test/test_kiro_hook_commands.py` loads `kiro_hooks.py`),
and a test asserts `is_file()` before it reads a file this change adds, so a missing module, name or file fails on an
assertion, never on collection. A row that passes a field or keyword this change adds first asserts that it exists
(`dataclasses.fields(Lock)`, `inspect.signature(make_plan).parameters`). A row that pins unchanged behaviour, and a
`(pins)` TEST task, which writes no row, are green in both runs. An IMPL task that writes only documentation or
operator text names in `Green:` the TEST tasks of the behaviour it states, and the suites that read the edited sections
are in its wave's run. `src/payload/test/framework_installer_fixtures.py` gains releases beside its existing constants,
which stay unchanged, and at most one TEST task of a wave writes it. A wave runs its commands red,
then its IMPL tasks, then the same commands green, each test command through `scripts/run_tests.py`.

## Wave 1 — class names, layout members, overlays, entry formats, `merge_file`, the gate and the descriptors

```
python scripts/run_tests.py src/payload/test/test_framework_installer_*.py test/test_framework_entries.py \
  test/test_gate_framework_paths_contract.py test/test_kiro_hook_commands.py test/test_layout.py \
  test/test_gate_toolchain_paths.py test/test_framework_install_layout.py
python scripts/run_tests.py src/hooks/tests
```

- [x] 1.1 TEST: `test_row_class_is_read` (each of `ROW_CLASSES` as the row's `file_class`; `project`, `structured` and
  an unknown value each named in the `ReleaseError`); `test_structured_member_is_read` (the three targets as literal
  `StructuredRow`s; an unknown target, a target twice, a row that maps a structured target and a member that is not a
  list each refused and named); `test_layout_without_new_members_reads_as_today` (a #168 layout gives every row
  `managed` and no `structured`). — Files: src/payload/test/test_framework_installer_layout.py — Validates: AC-1.2,
  UB-3
- [x] 1.2 TEST: the overlays module (new): `test_literal_replacement_is_apply_rewrite` and
  `test_parameter_replaces_each_placeholder` (Hypothesis, Correctness Properties AC-7.2);
  `test_front_matter_line_is_added`; `test_overlay_that_does_not_apply` (AC-7.3's three cases, each path in
  `unapplied`, the content keeping the other overlays); `test_exclusion_removes_the_file`;
  `test_overlays_apply_in_lock_order_after_rewrite`. — Files: src/payload/test/test_framework_installer_overlays.py —
  Validates: AC-7.2, AC-7.3
- [x] 1.3 TEST: the entry formats (new): `test_union_holds_unowned_and_target_entries` (Hypothesis per format,
  Correctness Properties AC-4.1, AC-4.2), `test_missing_copy_holds_no_entry`, `test_union_keeps_project_text_in_place`,
  `test_project_hook_group_is_kept`, `test_customised_framework_entry_is_left_to_merge`,
  `test_formatting_alone_is_no_change`, `test_unparsable_copy_raises_entries_error`,
  `test_tailored_permissions_are_kept`, each with § Testing Strategy's literal files; and `test/test_framework_entries.py`
  (new) with `test_dispatcher_recognition_is_the_hooks_one` alone. — Files:
  src/payload/test/test_framework_installer_structured.py, test/test_framework_entries.py — Validates: AC-4.1, AC-4.2
- [x] 1.4 TEST: `test_merge_file_clean_and_conflict` (a clean merge of literal inputs gives the literal merged bytes; a
  conflict gives None; the argv starts with `ISOLATION_PREFIX`); `test_merge_file_error_raises` (a `subprocess.run`
  stand-in's status outside 0 to 127 raises `GitCallError`). — Files: src/payload/test/test_framework_installer_git.py
  — Validates: AC-3.2, AC-3.3, UB-8
- [x] 1.5 TEST: the gate (new, shipped: pytest and the standard library only, real temporary repositories):
  `test_refuses_a_managed_path_off_an_update_branch`, `test_message_names_the_path_and_both_routes`,
  `test_allows_every_other_call`, `test_judges_by_the_containing_worktree`, `test_reftable_head_is_asked_of_git` and
  `test_judged_decision_blocks`, each parametrized as § Testing Strategy "The gate" states. — Files:
  src/hooks/tests/test_gate_framework_paths.py — Validates: AC-8.2, AC-8.3, AC-8.4, AC-8.5, UB-1, UB-2
- [x] 1.6 TEST: `test/test_gate_framework_paths_contract.py` (new, not shipped) with `test_unreadable_lock_is_allowed`
  (Hypothesis over the lock file's bytes, Correctness Properties AC-8.5), the gate loaded by path. — Files:
  test/test_gate_framework_paths_contract.py — Validates: AC-8.5
- [x] 1.7 TEST: the dispatcher pins: `test_framework_gates_are_discovered_in_order` gains `framework-paths` after
  `archive-after-verdict`; `test_registration_matcher_is_the_union_of_the_gates_tools`'s exact framework set gains
  `Edit`, `MultiEdit`, `NotebookEdit`, `Write`, `fs_write` and `write`, and its project gate and union assertion name
  `WebFetch` in place of `Write` and `Edit`; nothing else is lost. — Files: src/hooks/tests/test_dispatcher.py —
  Validates: AC-8.1, UB-10
- [x] 1.8 TEST: `test_every_descriptor_runs_pre_tool_use_for_fs_write` (every descriptor's `hooks.preToolUse` holds an
  entry with matcher `fs_write` and the builder's command; every `execute_bash` entry stays). — Files:
  test/test_kiro_hook_commands.py — Validates: AC-8.1
- [x] 1.9 TEST (pins): `test/test_gate_toolchain_paths.py` runs unchanged against the unchanged
  `.claude/hooks/gate_toolchain_paths.py` (DL-001). — Files: none — Validates: UB-5, UB-10
- [x] 1.10 IMPL: `ownership.py` (new): `CLASS_MANAGED`, `CLASS_MERGED`, `CLASS_STRUCTURED`, `CLASS_SEEDED`,
  `CLASS_PROJECT`, `CLASS_TOLERANT`, `CLASSES`, `ROW_CLASSES` (D1); `layout.py`: `FIELD_CLASS`, `FIELD_STRUCTURED`,
  `LayoutRow.file_class`, `StructuredRow`, `Layout.structured` and `parse_layout`'s collected problems (D2, D3 "The
  member"); the shipped `layout.json` is written in 3.6. — Files: src/payload/scripts/framework_installer/ownership.py,
  src/payload/scripts/framework_installer/layout.py — Green: 1.1 — Validates: AC-1.2, UB-3
- [x] 1.11 IMPL: `overlays.py` (new): `Overlay`, `KIND_*`, `FIELD_*`, `overlay_problems`, `overlaid` and
  `OverlaidFiles` (D7 Shape, Placeholder, Application). — Files: src/payload/scripts/framework_installer/overlays.py —
  Green: 1.2 — Validates: AC-7.2, AC-7.3
- [x] 1.12 IMPL: `structured.py` (new): `EntryFormat`, `SettingsEntriesFormat`, `SectionFormat`, `LineFormat`,
  `FORMATS`, `FIELD_PERMISSIONS`, `FIELD_HOOKS`, `LAUNCHER`, `DISPATCHER_PATHS`, `union`, `StructuredOutcome` and
  `structured_outcomes` (D4); `errors.EntriesError`. — Files: src/payload/scripts/framework_installer/structured.py,
  src/payload/scripts/framework_installer/errors.py — Green: 1.3 — Validates: AC-4.1, AC-4.2
- [x] 1.13 IMPL: `ProjectGit.merge_file`, `STEP_MERGE_FILE`, `MERGE_FILE_ARGUMENTS` and `MERGE_CONFLICT_STATUSES` (D6
  The call, No labels). — Files: src/payload/scripts/framework_installer/git.py — Green: 1.4 — Validates: AC-3.2,
  AC-3.3, UB-8
- [x] 1.14 IMPL: the gate (D12): `HOOK`, `EVENT`, `ORDER`, `TOOLS`, `run`, `judged_decision`, `containing_worktree`,
  `branch_of`, `lock_class`, `MESSAGE` and its own `LOCK_RELATIVE`, `FIELD_FILES`, `FIELD_CLASSES`, `CLASS_MANAGED` and
  `UPDATE_BRANCH_PREFIX`; the `hooks.py` usage docstring names it in the PreToolUse list, and `REGISTRATION_MATCHERS`
  stays as it is (D13). — Files: src/hooks/gate_framework_paths.py, src/hooks/hooks.py — Green: 1.5, 1.6, 1.7 —
  Validates: AC-8.1, AC-8.2, AC-8.3, AC-8.4, AC-8.5, UB-1, UB-2
- [x] 1.15 IMPL: each descriptor's `hooks.preToolUse` (created where `hooks` holds none) gains the entry with command
  `kiro_command("preToolUse")` and matcher `fs_write`, beside any `execute_bash` entry (D13). — Files:
  clients/kiro/agents/*.json — Green: 1.8 — Validates: AC-8.1

## Wave 2 — the lock records, the release's structured sources, the framework entries and the gate's texts

```
python scripts/run_tests.py src/payload/test/test_framework_installer_*.py test/test_framework_entries.py \
  test/test_gate_framework_paths_contract.py test/test_release_install_instructions.py \
  test/test_setup_prompts_hook_interpreter.py test/test_wrapper_verb_instructions.py \
  test/test_framework_follow_texts.py test/test_agent_rule_references.py test/test_kiro_hook_commands.py \
  test/test_layout.py test/test_framework_settings_texts.py
```

- [x] 2.1 TEST: `test_lock_round_trips_class_records` (Hypothesis, Correctness Properties AC-1.1, AC-7.1);
  `test_read_lock_refuses_unknown_class_or_kind`, parametrized over § Testing Strategy's cases, each refused by
  `read_lock` and exiting 1 through `plan`, `apply` and `verify` with the problem in the message, with Correctness
  Properties AC-1.5's property (`InstallerError`, never `NoLockError` or `RefusedError`);
  `test_lock_without_class_records_renders_today` (#168's literal bytes). The existing `test_lock_holds_no_url_or_hex`
  and `test_render_is_byte_stable` unchanged. — Files: src/payload/test/test_framework_installer_lock.py — Validates:
  AC-1.1, AC-1.5, AC-7.1, UB-4
- [x] 2.2 TEST: `test_read_target_reads_structured_sources` (the three sources' literal bytes, read in the files'
  `cat-file --batch`; a CR LF source refused as `read_contents` refuses it; a prefix row's class on each `ReleaseFile`
  it maps; `read_release` equal to `read_target(...).files`); the fixtures gain a release whose rows give classes and
  whose layout has a `structured` member. — Files: src/payload/test/test_framework_installer_release.py,
  src/payload/test/framework_installer_fixtures.py — Validates: AC-1.2, AC-4.1
- [x] 2.3 TEST: `test/test_framework_entries.py` gains `test_settings_hooks_are_the_registration` (oracle
  `hooks.registration_block()` of `src/hooks/`), `test_settings_permissions_are_the_untailored_baseline`,
  `test_claude_md_sections_are_setup_sections` and `test_gitignore_lines_are_setup_lines`, each asserting its template
  `is_file()` before reading it. — Files: test/test_framework_entries.py — Validates: AC-4.1
- [x] 2.4 TEST: `test/test_gate_framework_paths_contract.py` gains `test_gate_names_the_lock_fields_the_engine_writes`
  (the gate's `LOCK_RELATIVE`, `FIELD_FILES`, `FIELD_CLASSES` and `CLASS_MANAGED` equal the engine's `lock` and
  `ownership` values, and `UPDATE_BRANCH_PREFIX` equals `project.BRANCH_PREFIX`; the engine through
  `fx.load_installer`). — Files: test/test_gate_framework_paths_contract.py — Validates: AC-8.5
- [x] 2.5 IMPL: `lock.py` (D1): `FIELD_CLASSES`, `FIELD_REASONS`, `FIELD_OVERLAYS`, `FIELD_FRAMEWORK_ENTRIES`; `Lock`'s
  four fields with empty defaults after its five, and `Lock.class_of`; `render_lock` writing each member only when not
  empty; `read_lock` reading each member when present; `_lock_problems`'s D1 rules, so `render_lock` refuses what
  `read_lock` refuses; `read_lock_listing`, `LOCK_FORMAT` and the checksum file unchanged; the module docstring
  documents the overlay record (D7 Recording). — Files: src/payload/scripts/framework_installer/lock.py — Green: 2.1,
  2.4 — Validates: AC-1.1, AC-1.5, AC-7.1, UB-4
- [x] 2.6 IMPL: `release.py`: `ReleaseFile.file_class`, set by `release_file` from its row; `read_target`,
  `ReleaseTarget` and `StructuredSource`; `read_release` through `read_target` (D2, D3 Reading). — Files:
  src/payload/scripts/framework_installer/release.py — Green: 2.2 — Validates: AC-1.2, AC-4.1
- [x] 2.7 IMPL: `templates/framework-entries/settings.json.template` (D3 The shipped sources): `permissions` holds the
  `prompts/setup-claude.txt` Part 5.1 `Bash(...)` allow and `Read(...)` deny rules; `hooks` is the `hooks` member of
  `registration_block()` of `src/hooks/`, 1.14's gate included; it names neither `config/delivery.json` nor
  `config/gitlab.json` (D3). — Files: templates/framework-entries/settings.json.template — Green: 2.3 — Validates:
  AC-4.1
- [x] 2.8 IMPL: `templates/framework-entries/CLAUDE.md.template` (Part 8.1's `## Always` and
  `## Fleet conventions (all agents and the main session)` sections), `templates/framework-entries/gitignore.template`
  (PART 3's entry lines except `config/gitlab.json`; a project's own `config/gitlab.json` line stays a project entry,
  AC-4.1), and a row for each of the three sources in `templates/README.md`. None of these names `config/delivery.json`
  or `config/gitlab.json`, which `test/test_framework_settings_texts.py::test_no_live_text_names_an_old_settings_file`
  allows only in the migration text of `prompts/update.txt` and the setup prompts' PART 3 block (D3). — Files:
  templates/framework-entries/CLAUDE.md.template, templates/framework-entries/gitignore.template, templates/README.md —
  Green: 2.3 — Validates: AC-4.1
- [x] 2.9 IMPL: `prompts/setup-claude.txt` Part 12.1 names the gate in its list of shipped gates, and the PreToolUse
  `matcher` examples of Parts 6.2 and 12.2 show the registration matcher this change ships (the union of the gates'
  tools, D13); the "Why" sentence of
  `clients/claude/rules/native-tools-over-shell.md` states that Write and Edit start the PreToolUse dispatcher (D13).
  — Files: prompts/setup-claude.txt, clients/claude/rules/native-tools-over-shell.md — Green: 1.5, 1.7 (the behaviour
  stated) — Validates: AC-8.1
- [x] 2.10 IMPL: the `kiro_hooks.py` docstring, and the descriptor block and the `preToolUse` bullet of
  `prompts/setup-kiro.txt` PART 8A.2, show the `fs_write` entry (D13). — Files: src/hooks/kiro_hooks.py,
  prompts/setup-kiro.txt — Green: 1.8 (the behaviour stated) — Validates: AC-8.1
- [x] 2.11 IMPL (refactor): `structured.py`'s `SETTINGS_PATH`, `CLAUDE_MD_PATH` and `GITIGNORE_PATH` give way to
  `layout.STRUCTURED_SETTINGS`, `STRUCTURED_CLAUDE_MD` and `STRUCTURED_GITIGNORE` (DL-030); no behaviour changes. —
  Files: src/payload/scripts/framework_installer/structured.py — Green: 1.3 — Validates: AC-4.1, AC-4.2
- [x] 2.12 IMPL (guard): `test/test_layout.py`'s `tracked()` also lists the files git does not ignore and does not yet
  track, so a wave's green run checks the files the wave adds (DL-031). — Files: test/test_layout.py — Green:
  `test/test_layout.py` — Validates: none (a defect found in wave 1, DL-031)

## Wave 3 — planning per class, the shipped layout, and `install`, `verify` and `own`

```
python scripts/run_tests.py src/payload/test/test_framework_installer_*.py test/test_framework_install_layout.py
```

- [ ] 3.1 TEST: `test_category_table_per_class` (parametrized over every combination of class, locked or not, state,
  target present, target digest equal, `backups` and `unapplied`; the oracle is D5's precedence and table restated as a
  literal — Correctness Properties' exhaustive examples); `test_merge_prints_after_remove_before_changed`; the pin
  `test_categories_match_clauses`: `CATEGORY_WORDS` gains `merge` after `remove`. The existing rows, whose locks record
  no class, unchanged. — Files: src/payload/test/test_framework_installer_planning.py — Validates: AC-1.3, AC-2.1,
  AC-2.2, AC-3.1, AC-3.4, AC-5.1, AC-5.2, AC-6.1, AC-6.2, AC-7.3, UB-3, UB-10
- [ ] 3.2 TEST: `test_layout_matches_setup_prompts` gains two points: the Kiro agents row's class is `tolerant` and no
  other row gives one; the `structured` member names the three targets, each source a tracked file. — Files:
  test/test_framework_install_layout.py — Validates: AC-1.4
- [ ] 3.3 TEST: `test_install_records_a_class_per_file` (the lock JSON equals #168's literal plus `classes`);
  `test_install_keeps_an_existing_seeded_file`; `test_verify_skips_merged_structured_seeded_project` (offline and
  online, with a source); `test_own_records_project_and_reason` (only `config/framework-lock.json` changes,
  `fx.snapshot`; exit 0; no process recorded); `test_own_refusals` (no lock, an unrecorded path, an empty and a blank
  text: exit 22, snapshot unchanged); `test_plan_acts_by_locked_class`; `test_apply_skips_seeded_and_project_files`;
  install's `lock_failures` and apply's `update_lock_failures` gain the `classes` member; the fixtures gain a release
  with a row of each of `ROW_CLASSES`. The existing `test_verify_offline_no_process_no_socket`,
  `test_status_prints_tag_and_paths` and `test_status_reads_only_lock` unchanged. — Files:
  src/payload/test/test_framework_installer_commands.py, src/payload/test/framework_installer_fixtures.py — Validates:
  AC-1.1, AC-1.2, AC-1.3, AC-5.1, AC-5.2, AC-5.3, AC-5.4, UB-4, UB-6, UB-9, UB-10
- [ ] 3.4 TEST: `test_read_lock_refuses_unknown_class_or_kind` gains `own`: each case exits 1 through `own`, the
  problem in the message. — Files: src/payload/test/test_framework_installer_lock.py — Validates: AC-1.5
- [ ] 3.5 IMPL: `planning.py` (D5): `Category.MERGE` between `REMOVE` and `CHANGED_SINCE_INSTALL`; `ClassRule`,
  `ManagedRule`, `MergedRule(ManagedRule)`, `TolerantRule(ManagedRule)`, `SeededRule`, `ProjectRule` and `RULES`;
  `make_plan`'s `backups`, `unapplied` and `structured` with empty defaults; the precedence and the rules table. —
  Files: src/payload/scripts/framework_installer/planning.py — Green: 3.1, 3.3 — Validates: AC-1.3, AC-2.1, AC-2.2,
  AC-3.1, AC-3.4, AC-5.1, AC-5.2, AC-6.1, AC-6.2, AC-7.3, UB-3
- [ ] 3.6 IMPL: `layout.json`: `"class": "tolerant"` on the row `clients/kiro/agents/` → `.kiro/agents/`, and the
  member `structured` naming the three targets with 2.7's and 2.8's sources (D2, D3). — Files:
  src/payload/scripts/framework_installer/layout.json — Green: 3.2 — Validates: AC-1.4
- [ ] 3.7 IMPL: `commands.py`: `release_lock` records each file's class from its `ReleaseFile` (D10 `install`);
  `install_writes` drops a seeded write over a present file (D9 Seeded); `VerifyCommand.release_report` reads the
  lock's release through `read_target` and `overlaid` (D11); `OwnCommand` (D9 `own` steps 1 to 4, its refusals and
  exit statuses). `cli.py`: `build_parser` registers `own PATH --reason TEXT` through `_add_verb`; `ENGINE_MODULES`
  gains `ownership`, `overlays` and `structured`. — Files: src/payload/scripts/framework_installer/commands.py,
  src/payload/scripts/framework_installer/cli.py — Green: 3.3, 3.4 — Validates: AC-1.1, AC-1.2, AC-1.5, AC-5.1, AC-5.3,
  AC-5.4, UB-4, UB-6
- [ ] 3.8 IMPL: `verifying.py` (D11): `check_offline` skips each `files` key whose class is `merged`, `seeded` or
  `project`; `check_release` skips `project` paths. — Files: src/payload/scripts/framework_installer/verifying.py —
  Green: 3.3 — Validates: UB-6

## Wave 4 — `plan` and `apply` by class, overlays and the Kiro backup; the ledger row

```
python scripts/run_tests.py src/payload/test/test_framework_installer_*.py test/test_instruction_corpus_budget.py
python scripts/memory_compile.py search update paths gate
```

The second line is AC-9.1's check (4.2), captured red and green.

- [ ] 4.1 TEST: `test_apply_keeps_project_class_and_reason` with its owned `files` path;
  `test_project_gates_and_hooks_config_survive`; `test_apply_restores_a_kiro_rewrite` and
  `test_tolerant_without_matching_backup_is_managed` (the backup cases § Testing Strategy lists);
  `test_apply_applies_overlays` (then `verify` with the source exits 0 and names no overlaid path);
  `test_overlay_that_does_not_apply_leaves_the_path`. The existing update rows,
  `test_apply_follows_plan` and `test_apply_commits_nothing` unchanged. — Files:
  src/payload/test/test_framework_installer_commands.py, src/payload/test/framework_installer_fixtures.py — Validates:
  AC-1.2, AC-2.1, AC-2.2, AC-6.1, AC-6.2, AC-7.2, AC-7.3, UB-2, UB-3, UB-7, UB-10
- [ ] 4.2 TEST: `python scripts/memory_compile.py search update paths gate` prints no row whose subject is
  `update paths gate` and whose status is `promoted #170`; its captured output is the red run. — Files: none —
  Validates: AC-9.1
- [ ] 4.3 IMPL: `commands.py`: `UpdateCommand.update_plan` reads the target through `read_target`, applies `overlaid`
  with the lock's overlays (the target files and `unapplied`), reads the newest Kiro backup of each `differs` tolerant
  path through `Project.state_of` (D8), and passes `backups` and `unapplied` to `make_plan`; `UpdatePlan.new_lock`
  gives the `files` paths' digests, `classes`, `reasons`, `overlays` and `left_to_merge` as D10 states them, and drops
  the record of a `project` path the target does not install (D9 Project); `UpdatePlan.writes` writes a seeded path
  only when it is named `add`, and never writes or deletes a `project` path; a `merge` path is written by 5.3. — Files:
  src/payload/scripts/framework_installer/commands.py — Green: 4.1 — Validates: AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-2.2,
  AC-5.1, AC-5.2, AC-6.1, AC-6.2, AC-7.2, AC-7.3, UB-3
- [ ] 4.4 IMPL: one row written by `python scripts/memory_compile.py ledger add` with subject `update paths gate` and
  `--status "promoted #170"`, pointing at this issue; the file is never edited by hand. — Files:
  docs/findings-ledger.md (through the tool) — Green: 4.2 — Validates: AC-9.1

## Wave 5 — the three-way merge and the structured union; the operator texts and the map

```
python scripts/run_tests.py src/payload/test/test_framework_installer_*.py test/test_framework_install_texts.py \
  test/test_instruction_corpus_budget.py test/test_layout.py test/test_framework_settings_texts.py \
  test/test_framework_update_check_texts.py test/test_framework_update_command_texts.py \
  test/test_framework_update_issue_texts.py test/test_framework_follow_texts.py \
  test/test_release_install_instructions.py test/test_setup_prompts_hook_interpreter.py \
  test/test_toolchain_manifest.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py \
  test/test_github_wrapper_contract.py test/test_github_graphql_contract.py test/test_gitlab_wrapper_contract.py \
  test/test_gitlab_graphql_contract.py
```

- [ ] 5.1 TEST: `test_apply_merges_a_merged_file` (with the merged file whose recorded digest includes a `replace`
  overlay); `test_apply_leaves_a_conflict`; `test_apply_conflict_when_base_is_not_recorded`;
  `test_apply_unions_structured_files`; `test_apply_leaves_a_customised_structured_file`;
  `test_apply_keeps_project_class_and_reason` gains the owned `CLAUDE.md`, also when the target's `structured` member
  does not name it; `test_merge_git_calls_are_isolated` (at least one recorded call is `merge-file`); the fixtures gain
  releases with a merged row and a
  `structured` member over the three targets. — Files: src/payload/test/test_framework_installer_commands.py,
  src/payload/test/framework_installer_fixtures.py — Validates: AC-1.2, AC-3.2, AC-3.3, AC-4.1, AC-4.2, AC-4.3, UB-8
- [ ] 5.2 TEST: `STEP_4_TABLE_ROWS` gains `merge`; the new rows `STEP_5_MERGE_WRITTEN` and `STEP_5_CONFLICT_MERGED`;
  every other pinned phrase, `STEP_5_VERBATIM_DESCRIPTORS` among them, stays (D14). — Files:
  test/test_framework_install_texts.py — Validates: AC-3.5, UB-7
- [ ] 5.3 IMPL: `commands.py`: `update_plan` passes the `structured_outcomes` of D4's judged paths to `make_plan`;
  `ApplyCommand.merged_writes` reads the lock's release only when a merged path is named `merge`
  (`cache.ensure_release`, `read_target`, `overlaid`), takes a base whose digest is not the recorded one as a conflict,
  merges through `ProjectGit.merge_file`, and computes each structured union, all before the first write (D6);
  `ApplyCommand.run` writes in § Data flow's order, a merged result with the target's executable flag, then prints
  `conflict`, a TAB and each conflict path; `new_lock` gains the structured `classes`, the `framework_entries` (an owned
  structured path's record kept) and the structured and conflict paths in `left_to_merge` (D10). — Files:
  src/payload/scripts/framework_installer/commands.py — Green: 5.1 — Validates: AC-1.2, AC-3.2, AC-3.3, AC-4.1, AC-4.2,
  AC-4.3, UB-8
- [ ] 5.4 IMPL: `prompts/update.txt` `## Task` step 4's sentence names `merge`, and step 5 gains D14's text after "so
  none of those paths is copied by hand."; no added line opens with a digit and a full stop. — Files:
  prompts/update.txt — Green: 5.2 — Validates: AC-3.5, UB-7
- [ ] 5.5 IMPL: the USAGE docstring names `own PATH --reason TEXT`, the `merge` category, `apply`'s `conflict` line,
  and `own` under the refused status 22. — Files: src/payload/scripts/framework_install.py — Green: 3.3, 5.1 (the
  behaviour stated) — Validates: AC-3.1, AC-3.3, AC-5.3, AC-5.4
- [ ] 5.6 IMPL: the map's installer entry names the classes, overlays recorded in the lock, `own`, the
  `framework-paths` gate, and `e2e_ownership_classes.py` in the `installer-e2e` job; the map stays under its cap. —
  Files: docs/forLLMConsumption.md — Green: 1.5, 3.3, 5.1 (the behaviour stated) — Validates: AC-5.3, AC-8.1

## Final

- [ ] F.1 E2E: `test/e2e_installer/e2e_ownership_classes.py` (design D15: the framework, the project, steps 1 to 6 and
  the oracles), collected by `test/e2e_installer/pytest.ini` beside the unchanged `e2e_installer.py`, loading that
  module and the fixtures by path; run by the `installer-e2e` job of `.github/workflows/ci.yml` on its Ubuntu and
  Windows runners, the workflow unchanged; locally `python scripts/run_tests.py --workers 1 test/e2e_installer -o
  addopts=`. It needs git, no network, no credential and no human step. — Files:
  test/e2e_installer/e2e_ownership_classes.py — Validates: AC-10.1, AC-10.2, AC-10.3, AC-10.4, AC-10.5, AC-1.1, AC-2.1,
  AC-3.2, AC-4.1, AC-5.1, AC-5.2, AC-6.1, AC-8.2, AC-8.3, AC-8.4, AC-8.5, UB-1, UB-10

## Coverage

| Criterion | TEST and E2E tasks |
|---|---|
| AC-1.1 | 2.1, 3.3, F.1 |
| AC-1.2 | 1.1, 2.2, 3.3, 4.1, 5.1 |
| AC-1.3 | 3.1, 3.3 |
| AC-1.4 | 3.2 |
| AC-1.5 | 2.1, 3.4 |
| AC-2.1 | 3.1, 4.1, F.1 |
| AC-2.2 | 3.1, 4.1 |
| AC-3.1, AC-3.4 | 3.1 |
| AC-3.2 | 1.4, 5.1, F.1 |
| AC-3.3 | 1.4, 5.1 |
| AC-3.5 | 5.2 |
| AC-4.1 | 1.3, 2.2, 2.3, 5.1, F.1 |
| AC-4.2 | 1.3, 5.1 |
| AC-4.3 | 5.1 |
| AC-5.1, AC-5.2 | 3.1, 3.3, F.1 |
| AC-5.3, AC-5.4 | 3.3 |
| AC-6.1 | 3.1, 4.1, F.1 |
| AC-6.2 | 3.1, 4.1 |
| AC-7.1 | 2.1 |
| AC-7.2 | 1.2, 4.1 |
| AC-7.3 | 1.2, 3.1, 4.1 |
| AC-8.1 | 1.7, 1.8 |
| AC-8.2, AC-8.3, AC-8.4 | 1.5, F.1 |
| AC-8.5 | 1.5, 1.6, 2.4, F.1 |
| AC-9.1 | 4.2 |
| AC-10.1 to AC-10.5 | F.1 |
| UB-1 | 1.5, F.1 |
| UB-2 | 1.5, 4.1 |
| UB-3 | 1.1, 3.1, 4.1 |
| UB-4 | 2.1, 3.3 |
| UB-5 | 1.9 |
| UB-6, UB-9 | 3.3 |
| UB-7 | 4.1, 5.2 |
| UB-8 | 1.4, 5.1 |
| UB-10 | 1.7, 1.9, 3.1, 3.3, 4.1, F.1 |

GAP: 0.
