# Tasks — issue #180: run the checks without editing the target's pyproject.toml

Tier M. The inputs are `requirements.md` and `design.md`, approved at design iteration 04 (`review/review-latest.md`).
A TEST task writes the tests design § Test plan names, in the file it names, with the oracles written there; an IMPL
task builds the design sections it names, with their symbols.

Every wave:

- **Product files only.** No task edits `CLAUDE.md`, `.claude/` outside this spec directory, `.githooks/`, the
  installed `scripts/`, `.github/workflows/` or a key of `config/toolchain.json` `files`. `docs/findings-ledger.md` is
  written only by `python scripts/memory_compile.py ledger add`.
- **Red for the right reason.** Every name a test calls or reads exists from Wave 0, and a test calls it with Wave 0's
  signature, so a red run fails on an assertion, never on an import, a missing attribute or an unknown keyword. The
  no-commit paths of `run_check` and `emit_summary` are reached through `main` or through today's keywords. Rows that
  pin today's behaviour pass in a valid red run.
- **Test rules.** The unit tests of `run_checks.py` and `run_tests.py` follow § Test plan's opening paragraph:
  in-process, `subprocess.call` replaced by a recorder, and the `install_mode.Clone.at` stand-in that returns a scratch
  clone whose git common directory is a plain `.git` directory (no git runs) and raises `NotAGitRepositoryError` for a
  project without one. In `test_run_tests.py`, `run_tests.suite_slot` is replaced too, by a stand-in recording its
  label, so no test takes a slot of the per-user lock directory.
- **Captures.** Red: `python scripts/run_tests.py <the wave's TEST files>`. Green: the same files, 0.4's guard files
  and every `test/` module naming the product path (`src/payload/scripts/<name>`, `prompts/setup-claude.txt`,
  `docs/forLLMConsumption.md`) of a file the wave's IMPL tasks edit, found with Grep. Wave 0 has a green run only, of
  0.4's files.
- One commit per wave.

## Wave 0 — stubs

- [x] 0.1 STUB: `install_mode.hidden_paths(*, clone: Clone) -> Tuple[str, ...]` beside `add_excludes`, returning the
  empty tuple. — Files: `src/payload/scripts/install_mode.py` — Validates: UB-1 (0.4 stays green)
- [x] 0.2 STUB: in `run_checks.py`, `EXIT_MODE_REFUSED`, `FRAMEWORK_RUFF_SETTINGS` and `FRAMEWORK_BANDIT_SKIPS` (D4),
  `PIP_PACKAGES` (D8), `NOT_CONFIGURED_TEMPLATE`, `NO_TARGET_PATHS_TEMPLATE` and `NO_FRAMEWORK_FILES_TEMPLATE` (D5),
  each with its design value but D4's two, each the empty tuple; `InstallStateError`, taking a message and
  `details=None` as `framework_settings.SettingsError` does; frozen `TargetConfiguration` (D3's table, each field
  defaulting to the tool not configured) and
  `NoCommitInstall` (D1); `install_state(*, root: Path)` returning `None`, which `main` does not call yet; the keyword
  `install: NoCommitInstall | None = None` on `inventory`, ignored, so it returns today's rows. — Files:
  `src/payload/scripts/run_checks.py` — Validates: UB-1 (0.4 stays green)
- [x] 0.3 STUB: in `run_tests.py`, the `sys.path` insertion `run_checks.py` has, before the `suite_semaphore` import;
  a module `logger`, unconfigured; `InstallStateError` as 0.2's; frozen `NoCommitInstall` holding the hidden paths;
  `install_state(*, root: Path)` returning `None`, which `main` does not call yet; the keywords
  `hidden: tuple[str, ...] | None = None` on `build_command` and `no_commit: bool = False` on `require_pytest`, both
  ignored, so each builds or writes today's text. — Files: `src/payload/scripts/run_tests.py` — Validates: UB-1 (0.4
  stays green)
- [x] 0.4 TEST (guard, no red run, no file written): green, assertions untouched, in every run from this wave on:
  `src/payload/test/test_run_checks.py` (`test_a_checkout_without_a_root_record_lists_todays_relative_text` and
  `test_configured_run_starts_every_check_on_the_framework_files_under_the_root` among them),
  `src/payload/test/test_install_mode.py`, `src/payload/test/test_suite_semaphore.py` (it imports `run_tests.py`),
  `test/test_install_mode_texts.py` but 1.3's rows, and `test/test_toolchain_integrity.py`. Before the push,
  `git diff --name-only origin/main` lists no path the first rule of "Every wave" bars. — Files: none — Validates:
  UB-1, UB-2, UB-3

## Wave 1 — the hidden paths (D2), the profile and its agreement (D4), Rule 8's rows (D8)

- [x] 1.1 TEST: `src/payload/test/test_install_mode.py`, `hidden_paths` among the names `load_script` requires:
  `test_hidden_paths_are_the_anchored_existing_entries` (a property, its oracle applying D2's rule),
  `test_hidden_paths_without_an_exclude_file_is_empty` and
  `test_hidden_paths_from_a_linked_worktree_reads_the_common_exclude_file`, each as § Test plan writes it. The
  empty-file test passes in the red run. — Files: `src/payload/test/test_install_mode.py` — Validates: AC-2.3
- [x] 1.2 TEST: `test/test_check_profile_agreement.py` (new), loading `src/payload/scripts/run_checks.py` by path as
  `src/payload/test/test_run_checks.py` `_load` does: `test_the_framework_ruff_settings_are_the_hooks_profile`
  (`src/hooks/ruff.toml` read as plain text, split into tables as `test/test_mypy_baseline.py` `split_tables` does,
  each key prefixed with its table, `lint.ignore` before `lint.select`) and
  `test_the_framework_bandit_skips_are_the_framework_skips` (the root `pyproject.toml`'s `[tool.bandit]` `skips`).
  Both fail in the red run on their assertion. — Files: `test/test_check_profile_agreement.py` — Validates: AC-3.2
- [x] 1.3 TEST: `test/test_install_mode_texts.py`, as § Test plan writes it: `DIVERGING_STEPS`' Part 4 step takes
  `UNTRACKED_ONLY` and names `python -m pip install`, `"bandit[toml]"` with its quotes and `#180`; a new step for
  Part 11 items 4, 5 takes `UNTRACKED_ONLY` and names `#180`, `bandit finding` and `addopts`; the skipped Part 11 step
  names #179 and #172 only; `SKIP_ISSUES` loses 180; the module docstring follows. Run by
  `test_rule_8_has_a_row_for_each_diverging_step` and `test_every_row_of_rule_8_takes_one_branch`. — Files:
  `test/test_install_mode_texts.py` — Validates: AC-7.2
- [x] 1.4 IMPL: D2's `hidden_paths`, reading `clone.exclude_path` through `whole_lines` and `_exclude_bytes`, and its
  docstring entry. — Files: `src/payload/scripts/install_mode.py` — Validates: AC-2.3
- [x] 1.5 IMPL: D8's three changes to Rule 8's table, as written there: the Part 4 row, the new row for Part 11
  checklist items 4, 5, and the skipped Part 11 row with #179 and #172 only. — Files: `prompts/setup-claude.txt`
  — Validates: AC-7.2
- [x] 1.6 IMPL: D4's `FRAMEWORK_RUFF_SETTINGS` and `FRAMEWORK_BANDIT_SKIPS` with their design values. — Files:
  `src/payload/scripts/run_checks.py` — Validates: AC-3.2

## Wave 2 — the mode in both scripts (D1, Error handling); run_tests.py (D6, D8)

- [x] 2.1 TEST: `src/payload/test/test_run_checks.py`: `isolate` installs the `Clone.at` stand-in, and so does
  `test_chg_list_shows_the_bandit_command_whole`, the existing tests' assertions unchanged;
  `test_the_mode_is_read_once_before_any_check`, `test_an_unreadable_state_refuses_before_any_check` but its
  `pyproject.toml`-directory row (3.1 adds it) and `test_committed_states_list_todays_commands`, each as § Test plan
  writes it. In the red run the committed-state rows but the `NotAGitRepositoryError` row pass. — Files:
  `src/payload/test/test_run_checks.py` — Validates: AC-6.1, AC-6.2, AC-6.3, UB-1
- [x] 2.2 TEST: `src/payload/test/test_run_tests.py` (new), loading `src/payload/scripts/run_tests.py` by path as
  `test_run_checks.py` loads its script, `os.cpu_count` and `has_xdist` pinned through `monkeypatch` for every literal
  argv, with the `Clone.at` and `suite_slot` stand-ins: `test_no_commit_coverage_adds_no_coverage_option`,
  `test_no_commit_command_ignores_every_hidden_path`, `test_no_commit_command_keeps_reporting_workers_and_junit`,
  `test_no_commit_coverage_note_goes_to_standard_error`, `test_committed_command_is_todays`,
  `test_committed_states_print_todays_command`, `test_fail_fast_is_refused_in_both_modes`,
  `test_missing_pytest_names_its_pip_command`, `test_the_mode_is_read_once_before_the_command` and
  `test_an_unreadable_state_refuses_before_pytest`, each as § Test plan writes it. In the red run
  `test_committed_command_is_todays`, `test_fail_fast_is_refused_in_both_modes` and the committed rows of
  `test_committed_states_print_todays_command` pass. — Files: `src/payload/test/test_run_tests.py` — Validates:
  AC-1.1, AC-4.1, AC-4.2, AC-6.1, AC-6.2, AC-6.3, AC-7.1, UB-1, UB-2
- [x] 2.3 IMPL: in `run_checks.py`, D1's `install_state`, in the no-commit mode only, its `NoCommitInstall` carrying
  0.2's `TargetConfiguration` defaults; § Error handling's `run_checks.py` column but the unreadable-configuration
  row, through `InstallStateError`, `logger` and `EXIT_MODE_REFUSED`; `main` calling it where D1 places it and passing
  a `NoCommitInstall` to `inventory`, `None` keeping `CHECKS`; EXIT CODES naming the refused mode state under exit 2.
  — Files: `src/payload/scripts/run_checks.py` — Validates: AC-6.1, AC-6.2, AC-6.3, UB-1, UB-3
- [x] 2.4 IMPL: in `run_tests.py`, D1's `install_state`, called where D1 places it; D6's `build_command` for a tuple
  and its coverage warning; D8's `require_pytest(no_commit=True)` message; § Error handling's `run_tests.py` column;
  the module docstring's no-commit section. — Files: `src/payload/scripts/run_tests.py` — Validates: AC-1.1, AC-4.1,
  AC-4.2, AC-6.1, AC-6.2, AC-6.3, AC-7.1, UB-1, UB-2

## Wave 3 — D3's read, the no-commit inventory (D4, D5, D7, D8), the end-to-end check, the map, the ledger rows

- [x] 3.1 TEST: `src/payload/test/test_run_checks.py`: `test_no_commit_inventory_names_both_halves`,
  `test_no_commit_commands_name_no_framework_section`, `test_target_halves_take_the_target_configuration` (each
  configured tool's command written out as D5's no-commit row),
  `test_an_unconfigured_tool_passes_with_a_note`, `test_target_halves_exclude_every_hidden_path_under_their_paths`,
  `test_framework_halves_judge_the_framework_files_by_the_profile`, `test_a_long_framework_file_list_runs_in_batches`,
  `test_target_ruff_halves_never_write`, `test_detect_secrets_scans_a_copy_of_the_target_baseline`,
  `test_every_no_commit_report_lies_under_reports`, `test_no_commit_e2e_keeps_the_target_pytest_options`,
  `test_a_missing_tool_names_its_pip_command`,
  `test_a_root_record_keeps_the_framework_files_under_the_root_in_no_commit` and
  `test_a_failing_no_commit_check_stops_no_other` (naming the checks it expects recorded, the three framework halves
  among them), each as § Test plan writes it; and the `pyproject.toml`-directory row of
  `test_an_unreadable_state_refuses_before_any_check`.
  — Files: `src/payload/test/test_run_checks.py` — Validates: AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-2.3, AC-3.1,
  AC-4.3, AC-5.1, AC-6.2, AC-7.1, UB-2, UB-3
- [x] 3.2 TEST: `src/payload/test/test_run_checks_no_commit_e2e.py` (new), § Test plan's End-to-end as written there,
  every child under `child_environment()` of `src/payload/test/test_framework_update_check_e2e.py` with its own `HOME`
  and `USERPROFILE`. It fails red on a step 4 assertion. — Files:
  `src/payload/test/test_run_checks_no_commit_e2e.py` — Validates: AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-2.3, AC-3.1,
  AC-4.1, AC-4.2, AC-5.1, UB-2
- [x] 3.3 IMPL: in `run_checks.py`, D3's `TargetConfiguration` read with § Error handling's unreadable-configuration
  row; `inventory`'s no-commit rows of D5's table over D2's `H` and `F`, with D4's flags and D5's notes; D5's
  `FILE_LIST_FIXED_ARGS` and `RELAYED_REPORTS` entries and `run_check`'s baseline copy and exit-3 reading (DL-010),
  with § Error handling's failed-copy row; D7's report paths; D8's SKIP reason from `PIP_PACKAGES` and
  `emit_summary`'s skipped sentence; the module docstring's no-commit section. `run_groups`, `write_reports` and
  `summarize_from` stay unchanged (D5). — Files: `src/payload/scripts/run_checks.py` — Validates: AC-1.1, AC-1.2,
  AC-2.1, AC-2.2, AC-2.3, AC-3.1, AC-4.3, AC-5.1, AC-6.2, AC-7.1, UB-2, UB-3
- [x] 3.4 IMPL: the map's `src/payload/scripts/install_mode.py` bullet names the no-commit checks of `run_checks.py`
  and `run_tests.py` and `src/payload/test/test_run_checks_no_commit_e2e.py`, keeping what
  `test_the_map_names_the_script` reads; the map stays under its cap. — Files: `docs/forLLMConsumption.md`
  — Validates: design § Files (no criterion)
- [x] 3.5 IMPL (ledger): one `python scripts/memory_compile.py ledger add --subject "no-commit checks" --finding …
  --evidence … --why …` per row, `--evidence` naming `requirements.md` § Residuals and its bullet, `--why` that it
  lies outside the frozen scope: the source and configurations not judged; the findings judged otherwise (another
  formatter, a failing git, mypy into a hidden module, DL-013); a root record's shared baseline copy and exit 3's
  `git add` request; the hidden-path limits of D2, bandit's `-x`, the target halves and the secret scan; the
  reporting limits (a note's `[PASS]`, a batched `bandit-framework`'s last report, a target without tests). No row
  for the `.secrets.baseline` residual (#179) or the `-n auto` one (the row "run_checks tests workers"). — Files:
  `docs/findings-ledger.md` — Validates: `requirements.md` § Residuals

## Final

The push comes after `python scripts/run_checks.py --group lint --group types --group security`, every failure it
lists fixed in one pass, and 0.4's diff check.

- [ ] F.1 E2E: `src/payload/test/test_run_checks_no_commit_e2e.py`, collected by the default suite, run by the
  `tests` leg of the `verify` job in `.github/workflows/ci.yml` and judged by `report`. After one push and the pull
  request, its `ci` run, found with `python scripts/github_wrapper.py list-runs`, is awaited with the bounded
  `wait-run <id> --timeout-seconds 540` in the foreground and read with `get-run` and `get-jobs`; `success` of the
  `tests` leg and of `report` on the head SHA is the evidence. A red run is read whole, every cause fixed before one
  more push. No step is a person's. — Files: the module of 3.2 — Validates: AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-2.3,
  AC-3.1, AC-4.1, AC-4.2, AC-5.1, UB-2

## Coverage

| Id | TEST tasks | IMPL tasks |
|---|---|---|
| AC-1.1 | 2.2, 3.1, 3.2; F.1 | 2.4, 3.3 |
| AC-1.2, AC-2.1, AC-2.2, AC-5.1 | 3.1, 3.2; F.1 | 3.3 |
| AC-3.1 | 3.1, 3.2; F.1 | 1.6, 3.3 |
| AC-2.3 | 1.1, 3.1, 3.2; F.1 | 1.4, 3.3 |
| AC-3.2 | 1.2 | 1.6 |
| AC-4.1, AC-4.2 | 2.2, 3.2; F.1 | 1.4, 2.4 |
| AC-4.3 | 3.1 | 3.3 |
| AC-6.1, AC-6.2, AC-6.3 | 2.1, 2.2; AC-6.2 also 3.1 | 2.3, 2.4; AC-6.2 also 3.3 |
| AC-7.1 | 2.2, 3.1 | 2.4, 3.3 |
| AC-7.2 | 1.3 | 1.5 |
| UB-1 | 0.4, 2.1, 2.2 | 0.1 to 0.3, 2.3, 2.4 |
| UB-2 | 0.4, 2.2, 3.1, 3.2; F.1 | 2.4, 3.3 |
| UB-3 | 0.4, 3.1 | 2.3, 3.3 |
| E2E | 3.2; F.1 | 1.4, 1.6, 2.3, 2.4, 3.3 |
