# Test architect: tasks review, iteration 01 (issue #169)

Scope: `tasks.md` at 3dc1258 against AC-1 to AC-5, UB-1 and UB-2, design § Testing Strategy and § Correctness
Properties, and DL-019 to DL-021. I checked it against `framework_installer_fixtures.FrameworkFixture`, `git.TreeEntry`,
`cli.ENGINE_MODULES`, `verifying.check_release`, `commands.VerifyCommand.release_report`,
`e2e_installer.checkout_files`, point 5 of `test/test_framework_install_layout.py`, and steps 1 to 3 of
`spec-phase-implement.md`.

## Red for the right reason, per wave

- **Wave 1.** 1.2 and 1.3 reach `Base`, `Lock.bases` and `ReleaseFile.rewrite` only after `Installer.module(names=...)`
  or `dataclasses.fields` asserts them. `…lock.py` already imports Hypothesis. 1.1 writes no row. Red on assertions.
- **Wave 2.** These names are absent until 2.3 and 2.4: `CacheGit.release_tags` and `list_revision` (`hasattr`),
  `TreeEntry.object_id` (`dataclasses.fields`; today the class has only `mode`, `kind` and `path`), and
  `marker_commit` and `with_bases` (`module(names=...)`). Wave 1 supplies the fixtures, `Lock.bases` and
  `ReleaseFile.rewrite` that `with_bases` needs. Red on assertions.
- **Wave 3.** `Installer.module(name="adoption")` asserts the missing file. In `e2e_adopt.py`, `adopt` exits 2 because
  `build_parser` has no such verb. That fails the exit literal inside a test body, as in the `LazyWorld` pattern of
  `e2e_ownership_classes.py`. DL-020 holds, so the E2E can turn green in this wave:
  `ApplyCommand.merged_writes` calls `merge_bases` only for a `merge` path, and the E2E runs only `verify --offline`.
- **Wave 4.** `test_first_update_after_adopt_runs_from_the_lock` and `test_verify_reads_the_bases` are red before
  4.5. The online `verify` before PR B gives `release differs`, because `check_release` compares the base's
  digest with the target's. The proposal rows assert `proposed_overlays` and the `overlay` lines. 4.2 and 4.3
  assert a text and a row that are both absent. Red on assertions.

## Findings

No A and no B.

### C1 — A green run reads `git ls-files`, so a wave's new files must be staged before it
Severity: C
Location: tasks.md § "Every wave"; 3.3; 4.6
Defect: `spec-phase-implement.md` runs green before the wave's commit, which causes two failures:
- Wave 3: `e2e_installer.checkout_files` builds every E2E framework from `git ls-files -z` of `clients/`, `src/`,
  `templates/` and `prompts/`, and `cli.py` imports each engine module by name. With `adoption.py` unstaged, the
  release that all three `e2e_*.py` modules install has a `cli.py` that imports a module the release lacks. Every
  installed-engine step then fails at import.
- Wave 4: point 5 of `test_framework_install_layout.py` (`git ls-files -z`, "an exact source is a tracked file")
  refuses the unstaged `templates/docs/framework-adoption.md`.
Proposed-edit: add a bullet under "Every wave": "**Stage before green.** Before a wave's green run, `git add` each
new product file of the wave (`adoption.py` in wave 3, `templates/docs/framework-adoption.md` in wave 4).
`e2e_installer.checkout_files` and `test_framework_install_layout.py` read `git ls-files`."

### C2 — 1.1's projects have no file at the target's content, so D4's digest row has no case
Severity: C
Location: tasks.md § 1.1; design § Testing Strategy "New fixtures"
Defect: every project file the fixture item lists differs from the target's. 3.1 promises D4's rules as exhaustive
examples, and the digest row decides AC-1's `managed` clause. That case exists only if the 3.1 author writes the
file in the test body. In the E2E, the unchanged files are `managed`, but no E2E literal asserts it.
Proposed-edit: in 1.1, replace "and a builder of that item's projects" with "and a builder of that item's projects,
each also holding one file at the target's content (D4's digest row)".

### C3 — Waves 1 and 2 change what the E2E checks run, but their commands leave out `test/e2e_installer`
Severity: C
Location: tasks.md § Wave 1 and § Wave 2 commands; 1.1 "the suites that load the module are green in both runs"
Defect: `e2e_installer.py` and `e2e_ownership_classes.py` load `framework_installer_fixtures.py` and run the engine.
Wave 1 changes `lock.py` and `release.py`; wave 2 changes `git.py` (`TREE_RECORD_RE`, `list_tree`) and `commands.py`.
No E2E run covers these changes before wave 3's red capture, where a regression would look like that wave's
expected red.
Proposed-edit: append `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` to the command blocks
of waves 1 and 2. There its rows are pins.

### D1 — The wave-4 claim about modules that read an edited text
Severity: D
Location: tasks.md § Wave 4, "The first command holds every `test/` module that reads an edited text."
Defect: `test/test_installed_clone.py` reads `layout.json` and is not in the command. It reads only the
`.claude/hooks/` row, which the new row does not change.
Proposed-edit: replace the sentence with "The first command holds every `test/` module whose oracle reads a changed
part of an edited text."

## Residuals

None.

## Coverage

| Criterion | TEST task(s) and rows | Status |
|---|---|---|
| AC-1 | 1.2 `test_lock_round_trips_bases`, `test_read_lock_refuses_malformed_bases`; 3.1 `test_adopt_records_each_class_and_changes_no_file`; 3.2 E2E | COVERED (digest-row input: C2) |
| AC-2 | 2.1 `test_release_tags_order_before_and_are_contained` (excludes the target, the side tag and the later release; iteration-02 C3 applied), `test_list_revision_lists_a_commit`, `test_tree_entry_carries_its_object_id`, `test_parse_tree_keeps_the_object_id`; 2.2 `marker_commit` rows; 3.1 `test_adopt_chooses_a_base_by_content`, `test_adopt_takes_the_marker_commit_as_candidate`, `test_adopt_prefers_the_newest_tag`; 3.2 | COVERED |
| AC-3 | 3.1 `test_adopt_records_the_update_settings` (iteration-02 C1 applied: `--source` names another source) | COVERED |
| AC-4 | 1.3 `test_release_file_records_its_rewrite`; 3.1 `test_adopt_in_each_tree_combination`; 4.1 `test_adopt_proposes_recurring_overlays`, `test_proposed_overlays_recur_and_apply` (iteration-02 C4 applied) | COVERED |
| AC-5 | 2.2 `test_with_bases_reads_each_base`; 4.1 the five D5/D6 rows; 4.2 texts; 4.3 layout; 3.2 E2E (`replace`, no `bases` after `apply`, `verify --offline`) | COVERED |
| UB-1 | 1.2 pins `test_lock_without_class_records_renders_today`, `test_render_is_byte_stable`; 2.2 `install` pins after the `NewLockCommand` move; 3.1 `test_adopt_refusals` (existing lock); wave 4 runs every engine suite and `test/e2e_installer` | COVERED |
| UB-2 | 1.1 local file-URI fixtures; 3.2 `test_repositories_in_tmp_checkout_unchanged`; F.1 `installer-e2e` on both runners | COVERED |

COVERED 7, GAP 0. These checks hold:
- Every row in design § Testing Strategy is named in a TEST task, and `tasks.md` § Coverage matches the `Validates:`
  lines.
- Each TEST task comes before its IMPL task in its wave, and the tasks of a wave own disjoint files.
- F.1 names `e2e_adopt.py` and the `installer-e2e` job. That job (`.github/workflows/ci.yml`) runs `run_tests.py
  --workers 1 test/e2e_installer -o addopts=` and collects the module through the `e2e_*.py` pattern of
  `pytest.ini`, so the workflow stays unchanged.

Fixtures: `FrameworkFixture.build` publishes `SIDE_TAG` from the last release, and `make_framework` asserts that every
release orders before that tag. So only DL-019's own builder can place a side tag before the target and a release
after it. 1.1 takes design § "New fixtures", which already has iteration-02 C2 applied, so every based file differs
from the target's. That gives the 2.1, 2.2, 3.1 and 4.1 oracles their inputs, except for C2.

Verdict: READY
