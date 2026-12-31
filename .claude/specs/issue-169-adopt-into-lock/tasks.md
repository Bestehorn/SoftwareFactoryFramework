# Tasks — adopt an existing install into the installer's lock (issue #169)

Tier: M. Inputs: `requirements.md`, the approved `design.md` (DL-018). A TEST task writes the rows design § Testing
Strategy names, with the oracles of § Correctness Properties; an IMPL task builds its cited decisions. A bare engine
module (`lock.py`) is under `src/payload/scripts/framework_installer/`, and `…<module>.py` is
`src/payload/test/test_framework_installer_<module>.py`.

Every wave:

- **Product files only.** No task edits `.claude/` outside this spec directory, `scripts/`, `CLAUDE.md`, `.githooks/`
  or `.github/workflows/` (`project-specific.md`).
- **Red on an assertion.** An engine test loads the engine with `fx.load_installer(monkeypatch=...)` in its own body
  and reads a module through `Installer.module(name=..., names=...)`, which asserts the file and each name; a row that
  passes a field, keyword or method this change adds first asserts that it exists (`dataclasses.fields(Lock)`,
  `inspect.signature(...)`, `hasattr`); a text row asserts `is_file()` before it reads a file this change adds.
- A row marked `(pins)` is an existing row that runs unchanged, green in both runs. Each IMPL task updates the module
  docstring of every product file it writes for what it adds.
- A wave runs its commands red, then its IMPL tasks, then, after `git add` of the wave's new files, the same commands
  green, each through `scripts/run_tests.py` (`e2e_installer.checkout_files` and the layout test read `git ls-files`).
  One commit per wave.

## Wave 1 — the adoption fixtures, the lock member `bases`, `ReleaseFile.rewrite`

```
python scripts/run_tests.py src/payload/test/test_framework_installer_*.py test/test_framework_install_layout.py \
  test/test_framework_entries.py test/test_gate_framework_paths_contract.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 1.1 TEST (fixtures): design § Testing Strategy "New fixtures" on fixture tags of their own: the framework from
  `make_adoption_framework`, a `FrameworkFixture` subclass that publishes its own side tag (DL-019), the side-branch
  tag and the release after the target each holding a file of its own; and a builder of that item's projects, each
  also holding one file at the target's content (D4's digest row).
  `make_framework`, `SIDE_TAG` and every existing constant unchanged. It writes no row: the suites that load the module
  are green in both runs. — Files: src/payload/test/framework_installer_fixtures.py — Validates: UB-2 — Pair: none
  (used by 2.1, 2.2, 3.1, 4.1)
- [x] 1.2 TEST: `…lock.py`: `test_lock_round_trips_bases` (Hypothesis, Correctness Properties "AC-1, UB-1");
  `test_read_lock_refuses_malformed_bases`, parametrized over D2's forms (a member that is no object of paths to
  objects; a base with another member or a value that is no string; both or neither of `release` and `marker`; a key
  that is no `files` key or whose class is not `merged`; a `release` that is no release tag or does not order before
  `release_tag`; a `marker` not in `MARKER_PATHS`), each named in `read_lock`'s one `InstallerError`;
  `test_lock_holds_no_url_or_hex` gains a lock with bases of both kinds; `test_lock_without_class_records_renders_today`
  and `test_render_is_byte_stable` (pins). — Files: src/payload/test/test_framework_installer_lock.py — Validates: AC-1,
  UB-1 — Pair: 1.4
- [x] 1.3 TEST: `…release.py` `test_release_file_records_its_rewrite`: `release_file` gives the Kiro guide the pairs of
  `KIRO_REWRITE` and every other file `()`. — Files: src/payload/test/test_framework_installer_release.py — Validates:
  AC-4, AC-5 — Pair: 1.5
- [x] 1.4 IMPL: `lock.py` (D2): `FIELD_BASES`, `FIELD_BASE_RELEASE`, `FIELD_BASE_MARKER`, `Base`, `Lock.bases` after
  `holds`; `_bases` called by `_lock_of`; `_base_problems` beside `_class_problems`; `render_lock` writing the member
  sorted by path and only when not empty; `LOCK_FORMAT`, `read_lock_listing` and the checksum file unchanged. — Files:
  src/payload/scripts/framework_installer/lock.py — Validates: AC-1, UB-1 — Pair: 1.2
- [x] 1.5 IMPL: `release.py` (D5): `ReleaseFile.rewrite`, default `()`, set by `release_file` to the pairs it applied.
  — Files: src/payload/scripts/framework_installer/release.py — Validates: AC-4, AC-5 — Pair: 1.3

## Wave 2 — the cache reads, `marker_commit`, `with_bases` and `NewLockCommand`

```
python scripts/run_tests.py src/payload/test/test_framework_installer_cache.py \
  src/payload/test/test_framework_installer_git.py src/payload/test/test_framework_installer_commands.py \
  src/payload/test/test_framework_installer_overlays.py src/payload/test/test_framework_installer_release.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 2.1 TEST: on 1.1's framework, `…cache.py`: `test_release_tags_order_before_and_are_contained` (design § Testing
  Strategy "Git and cache": the tags that order before the given tag and that its commit contains; not the given tag,
  the side-branch tag or the release after it); `test_list_revision_lists_a_commit` (the untagged commit);
  `test_tree_entry_carries_its_object_id` (each `object_id` equals `rev-parse <tag>:<path>`); the `list_tree` rows
  (pins). `…git.py`: `test_parse_tree_keeps_the_object_id` (a literal `ls-tree -z` record). — Files:
  src/payload/test/test_framework_installer_cache.py, src/payload/test/test_framework_installer_git.py — Validates:
  AC-2 — Pair: 2.3
- [x] 2.2 TEST: on 1.1's framework, `…commands.py`: `test_marker_commit_gives_none_for_each_failure` (an absent marker,
  a first field `MERGE_ID_RE` refuses, a commit the cache does not hold, one `release` does not contain; a valid
  marker gives the untagged commit); `test_marker_commit_refuses_a_linked_marker` (`RefusedError`, D3);
  `test_with_bases_reads_each_base` (a tag base at the moved source path with the Kiro rewrite, a marker base, and no
  file for an unreadable base); `test_install_refuses_lock_or_no_tree`, `test_install_refuses_non_release`,
  `test_exit_statuses_per_verb` and `test_refusals_change_nothing` (pins). — Files:
  src/payload/test/test_framework_installer_commands.py — Validates: AC-2, AC-5, UB-1 — Pair: 2.4
- [x] 2.3 IMPL: `git.py` (D3 "Reading"): `TreeEntry.object_id: str = ""` after `path`, and the `TREE_RECORD_RE`
  group that keeps it, the three-keyword `TreeEntry` call of `…overlays.py` running unchanged;
  `CacheGit.list_revision`, `list_tree` through it with its result unchanged; `CacheGit.release_tags`
  (`for-each-ref --merged`, parsed by `framework_update_check.release_tags`, kept when it orders before the tag by
  `release_tag_key`). — Files:
  src/payload/scripts/framework_installer/git.py — Validates: AC-2 — Pair: 2.1
- [x] 2.4 IMPL: `commands.py`: `NewLockCommand(ReleaseCommand)` with `refusals`, `refuse_lock` and `checked_trees`
  moved unchanged from `InstallCommand`, now its subclass (D1); `marker_commit` (D3); `with_bases` beside
  `merge_bases`, not yet called (D5). — Files: src/payload/scripts/framework_installer/commands.py — Validates: AC-2,
  AC-5, UB-1 — Pair: 2.2

## Wave 3 — `adopt`: refusals, candidates, classification, settings and output

```
python scripts/run_tests.py src/payload/test/test_framework_installer_adoption.py \
  src/payload/test/test_framework_installer_commands.py src/payload/test/test_framework_settings.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

- [x] 3.1 TEST: `…adoption.py` (new), on 1.1's fixtures, design § Testing Strategy "Adoption", D4's rules and ties as
  exhaustive examples: `test_adopt_records_each_class_and_changes_no_file` (AC-1);
  `test_adopt_chooses_a_base_by_content`, `test_adopt_takes_the_marker_commit_as_candidate` and
  `test_adopt_prefers_the_newest_tag` (AC-2); `test_adopt_refusals` (each refusal of D1 exits with the refused status
  and leaves `fx.snapshot` unchanged, the existing lock and the old settings file among them);
  `test_adopt_records_the_update_settings` (AC-3, a set `update.source_url` beside a `--source` naming another
  source); `test_adopt_in_each_tree_combination` (AC-4, Claude-only, dual, Kiro-only). — Files:
  src/payload/test/test_framework_installer_adoption.py — Validates: AC-1, AC-2, AC-3, AC-4, UB-1 — Pair: 3.3
- [x] 3.2 TEST: `test/e2e_installer/e2e_adopt.py` (new), design § Testing Strategy "End-to-end": an
  `e2e.FrameworkBuilder` subclass with an older and a target release on tags of its own; the project from the older
  release's files with one local edit and a marker and none of the engine rows' files; `adopt` on
  `framework-update-<YYYYMMDD>`, committed and merged; `plan` and `apply` at the same release on
  `framework-update-<tag>`, each with this checkout's entry script; `verify --offline` with the installed engine; the
  module's literal oracles and its `test_repositories_in_tmp_checkout_unchanged` row. Collected by
  `test/e2e_installer/pytest.ini`, run by the `installer-e2e` job on both runners, the workflow unchanged. Red:
  `adopt` exits with the usage status. — Files: test/e2e_installer/e2e_adopt.py — Validates: AC-1, AC-2, AC-5, UB-2
  — Pair: 3.3
- [x] 3.3 IMPL: `adoption.py` (new): `AdoptCommand(NewLockCommand)` in D1's order with `ADOPT_TREE_TEXTS`;
  `CandidateIndex` (D3); the groups (D8); the classification and `ADOPT_REASON` (D4); the settings,
  `MODE_RECORDED_LINE` and the re-raised errors (D7); D9's class lines, no overlay line yet; § Data flow's write order.
  `cli.py`: `adopt` through `_add_verb` and `_add_release`, the module in `ENGINE_MODULES`. `framework_settings.py`:
  `refuse_beside_old_files(*, root)` (D1 step 4), `set_value` unchanged. — Files:
  src/payload/scripts/framework_installer/adoption.py, src/payload/scripts/framework_installer/cli.py,
  src/payload/scripts/framework_settings.py — Validates: AC-1, AC-2, AC-3, AC-4, UB-1 — Pair: 3.1, 3.2

## Wave 4 — proposed overlays, the first update from the lock, the operator texts and the map

```
python scripts/run_tests.py src/payload/test/test_framework_installer_*.py src/payload/test/test_framework_settings.py \
  test/test_framework_*.py test/test_setup_prompts_*.py test/test_*_contract.py test/test_forge_*_layout.py \
  test/test_install_mode_texts.py test/test_release_install_instructions.py test/test_post_activity_prompts.py \
  test/test_wrapper_verb_instructions.py test/test_remote_sync_texts.py test/test_session_title.py \
  test/test_no_ai_attribution_rule.py test/test_agent_rule_references.py test/test_instruction_corpus_budget.py \
  test/test_toolchain_manifest.py test/test_layout.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

The first command holds every `test/` module whose oracle reads a changed part of an edited text.

- [x] 4.1 TEST: `…adoption.py` gains `test_adopt_proposes_recurring_overlays` (two `project` files with one shared
  replacement print its `overlay` lines; a difference in one file prints none; the lock holds no overlay) and
  `test_proposed_overlays_recur_and_apply` (Hypothesis, Correctness Properties "AC-4", the target content drawn with
  or without each replaced line); and `test_first_update_after_adopt_runs_from_the_lock`,
  `test_apply_merges_an_edited_adopted_file_against_its_base`, `test_verify_reads_the_bases`,
  `test_unreadable_base_is_a_conflict_and_release_differs` and `test_own_drops_the_base` (D5, D6). — Files:
  src/payload/test/test_framework_installer_adoption.py — Validates: AC-4, AC-5 — Pair: 4.4, 4.5
- [x] 4.2 TEST: `test/test_framework_install_texts.py`: rows pinning D13's sentences in `prompts/update.txt` step 4,
  `prompts/setup-claude.txt` PART 9 and `prompts/setup-kiro.txt` PART 12, and D12's `cp` line in both documentation
  `cp` blocks; every existing row and `test_task_steps_open_in_sequence` (pins). — Files:
  test/test_framework_install_texts.py — Validates: AC-5 — Pair: 4.7
- [x] 4.3 TEST: `test/test_framework_install_layout.py`: `D6_SHARED` gains the document's tuple (D12) after the
  `codebuild-ci-backup-mechanism.md` tuple. — Files: test/test_framework_install_layout.py — Validates: AC-5 — Pair:
  4.6, 4.7
- [x] 4.4 IMPL: `adoption.py`: `proposed_overlays` (D10) and its `overlay` lines after the class lines (D9). — Files:
  src/payload/scripts/framework_installer/adoption.py — Validates: AC-4 — Pair: 4.1
- [x] 4.5 IMPL: `commands.py`: `merge_bases` and `VerifyCommand.release_report` apply `with_bases` before `overlaid`
  (D5); `OwnCommand` drops `PATH`'s base (D6); `UpdatePlan.new_lock` unchanged. — Files:
  src/payload/scripts/framework_installer/commands.py — Validates: AC-5 — Pair: 4.1
- [x] 4.6 IMPL: `templates/docs/framework-adoption.md` (new) with D12's outline, project-agnostic, naming no old
  settings file by its path (DL-021); its row in `templates/docs/README.md`'s Contents; D12's exact row in
  `layout.json`. — Files: templates/docs/framework-adoption.md, templates/docs/README.md,
  src/payload/scripts/framework_installer/layout.json — Validates: AC-5 — Pair: 4.3
- [x] 4.7 IMPL: D12's `cp` line in the documentation blocks of `prompts/setup-claude.txt` PART 9 and
  `prompts/setup-kiro.txt` PART 12; D13's sentences in `prompts/update.txt` step 4 and after those blocks; no added
  line opens with digits and a period or with `#`. — Files: prompts/update.txt, prompts/setup-claude.txt,
  prompts/setup-kiro.txt — Validates: AC-5 — Pair: 4.2, 4.3
- [x] 4.8 IMPL: the map's installer entry names `adopt --release <tag>` and `e2e_adopt.py` in the `installer-e2e`
  job, the map under its cap; the entry script's USAGE docstring names `adopt --release TAG [--source SOURCE]`, and
  its Exit status line names `adopt` under the refused status. — Files: docs/forLLMConsumption.md,
  src/payload/scripts/framework_install.py — Validates: AC-1, AC-5 — Pair: 3.1, 3.2 (the behaviour stated)

## Final

- [ ] F.1 VERIFY: `python scripts/run_checks.py --group lint --group types --group security` clean; one push; every
  job of the PR's `ci` run on the head SHA green, read through `scripts/github_wrapper.py`, the `installer-e2e` job on
  both runners reporting every row of `e2e_adopt.py` passed and none skipped (the end-to-end evidence);
  `git diff origin/main --name-only` names no install path of the `files` member of `config/toolchain.json`; the
  `adversarial-verifier` and the review lanes on the diff; `evidence/REPORT.md` naming each wave's red and green
  captures and the CI run; requirements § Residuals posted as a note on #169. — Files: evidence/REPORT.md —
  Depends: 1.1 to 4.8 — Validates: AC-1 to AC-5, UB-1, UB-2

## Coverage

| Criterion | TEST tasks |
|---|---|
| AC-1 | 1.2, 3.1, 3.2 |
| AC-2 | 2.1, 2.2, 3.1, 3.2 |
| AC-3 | 3.1 |
| AC-4 | 1.3, 3.1, 4.1 |
| AC-5 | 1.3, 2.2, 3.2, 4.1, 4.2, 4.3 |
| UB-1 | 1.2, 2.2, 3.1 |
| UB-2 | 1.1, 3.2 |

GAP: 0.
