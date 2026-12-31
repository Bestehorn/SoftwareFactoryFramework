# Test architect: VERIFY, iteration 01 (issue #169)

Scope: the committed tests at 932f43a (`git diff origin/main...HEAD -- src/payload/test test`) against AC-1 to AC-5,
UB-1 and UB-2, and the wave captures `evidence/wave-{1..4}-{red,green}.txt`. I read the tests and reasoned about the
mutants. I applied no mutations and ran no tests.

## Findings

No A and no B.

### C1 — The directory-source case does not check the source path that the module docstring says no line holds
Severity: C
Location: `src/payload/test/test_framework_installer_adoption.py` § `test_adopt_records_the_update_settings`
Defect: The module docstring says "No line, and no reason, holds the framework source's URL or path". In the
directory case the `--source` is `str(framework.root)`, but `secrets` holds only `framework_secrets` (the URL and
the bare repository's paths), the root's file URI and the settings URLs. An `adopt` that printed the directory path
would pass. D9 forbids only URLs and commits, so this is a mismatch between the docstring and the oracle, not an
AC gap.
Proposed-edit: append `str(framework.root)` and `framework.root.as_posix()` to `secrets` in that test. The other
option is to change "the framework source's URL or path" to "the framework source's URL" in the module docstring.

## Checks that hold

- **Every row the tasks name exists and asserts behaviour.**
  - Tasks 1.2, 1.3, 2.1, 2.2, 3.1, 3.2, 4.1, 4.2 and 4.3 each have their named rows.
  - The pins `test_lock_without_class_records_renders_today`, `test_render_is_byte_stable`,
    `test_install_refuses_lock_or_no_tree`, `test_install_refuses_non_release`, `test_exit_statuses_per_verb`,
    `test_refusals_change_nothing` and `test_task_steps_open_in_sequence` exist and are unchanged.
  - Each adoption row compares the whole output, the changed-path set, both lock files and the refs with literal
    oracles (`adopt_failures`). It does not just check that no exception was raised.
- **Mutants these rows kill, by reading.**
  - The oldest tag chosen over the newest, or the marker chosen over a matching tag: `test_adopt_prefers_the_newest_tag`
    and the kiro-marker case.
  - The `--merged` or order filter dropped: the side and later hooks become `merged`.
  - A marker taken as a candidate when the project has none: the untagged hook stays `project`.
  - The Kiro rewrite skipped: the guide becomes `project`.
  - A seeded or tolerant file classed by digest (`PRECEDENCE_PREMISES`), or `left_to_merge` always true (the edge
    project's equal tolerant file).
  - A project or seeded checksum at the file's digest, or a base at the last path in sorted order or one that ignores
    `F.source_path` (the ties framework, whose copy sorts first).
  - The settings write order reversed, or a set value overwritten.
  - `merge_bases` without `with_bases`: the merge then gives the project's file, not `MERGED_TOOL`.
  - `verify` without `with_bases`: exit 20, as in the wave-4 red.
  - `own` keeping the base: `read_lock` refuses it.
  - `bases` written after `apply`.
  - The Hypothesis property: its explicit examples make "propose nothing" (`RECURRING_CASE`), "propose a single
    holder" (`ONE_FILE_CASE`) and "ignore the target text" (`LACKING_TARGET_CASE`) fail.
- **The end-to-end check runs the real CLI.**
  - `e2e_adopt.py` runs `adopt`, `plan` and `apply` as child `sys.executable` processes of this checkout's
    `src/payload/scripts/framework_install.py`, and `verify --offline` with the installed `scripts/framework_install.py`.
  - The project holds no engine files. Its oracles are literals: the exact `adopt` and `plan` lines, the exact
    changed-path sets and no `bases` after `apply`.
  - `test/e2e_installer/pytest.ini` collects it through `python_files = e2e_*.py`, and the `installer-e2e` job of
    `.github/workflows/ci.yml` runs it.
  - The CI verdict on both runners belongs to task F.1 and is still open.
- **Nothing is skipped or weakened.**
  - No `skip`, `xfail` or `importorskip` appears in the changed test files.
  - The branch removed only these lines:
    - docstring lines;
    - imports;
    - `require_methods`' signature, which gained a defaulted `design`;
    - `test_lock_holds_no_url_or_hex`, now parametrized: its `fixture-lock` case still asserts `LOCK_MEMBERS`;
    - `OVERLAY_PREFIX`, re-expressed with the same value.
  - No test under `test/forge/` changed.
- **The evidence matches the tasks.**
  - Each wave's red fails exactly that wave's new rows, on assertions:
    - wave 1: 19, from 1.2 and 1.3;
    - wave 2: 12, from 2.1 and 2.2;
    - wave 3: 9 adoption rows and 5 `e2e_adopt.py` rows, with `adopt` exiting 2;
    - wave 4: 7 adoption, 9 texts and 1 layout.
  - Each green capture runs that wave's command block with 0 failed and nothing skipped. The `e2e_adopt.py` rows
    show `.....` in the wave-3 and wave-4 greens.

## Residuals

None.

## Coverage

| Criterion | Test rows (as implemented) | Status |
|---|---|---|
| AC-1 | `…adoption.py::test_adopt_records_each_class_and_changes_no_file` (dual fixture + edge project: managed, merged-row, seeded, tolerant, based, project, absent); `…lock.py::test_lock_round_trips_bases`, `::test_read_lock_refuses_malformed_bases[16 forms]`, `::test_lock_holds_no_url_or_hex[bases-of-both-kinds]`; `e2e_adopt.py::test_adopt_records_the_lock_and_changes_no_file` | COVERED |
| AC-2 | `…cache.py::test_release_tags_order_before_and_are_contained`, `::test_list_revision_lists_a_commit`, `::test_tree_entry_carries_its_object_id`; `…git.py::test_parse_tree_keeps_the_object_id`; `…commands.py::test_marker_commit_gives_none_for_each_failure[6]`, `::test_marker_commit_refuses_a_linked_marker`; `…adoption.py::test_adopt_chooses_a_base_by_content`, `::test_adopt_takes_the_marker_commit_as_candidate`, `::test_adopt_prefers_the_newest_tag`, `::test_adopt_refusals` (step 10); E2E `merged … <older tag>` line | COVERED |
| AC-3 | `…adoption.py::test_adopt_records_the_update_settings` (both unset, mode set, source set beside another `--source`, both set, directory with user information in `origin`); E2E `settings_failures` | COVERED |
| AC-4 | `…adoption.py::test_adopt_in_each_tree_combination[claude-only, dual, kiro-only]`, `::test_adopt_proposes_recurring_overlays`, `::test_proposed_overlays_recur_and_apply` (Hypothesis); `…release.py::test_release_file_records_its_rewrite` | COVERED |
| AC-5 | `…adoption.py::test_first_update_after_adopt_runs_from_the_lock`, `::test_apply_merges_an_edited_adopted_file_against_its_base`, `::test_verify_reads_the_bases`, `::test_unreadable_base_is_a_conflict_and_release_differs`, `::test_own_drops_the_base`; `…commands.py::test_with_bases_reads_each_base`; `e2e_adopt.py::test_plan_after_adopt_runs_from_the_lock`, `::test_apply_after_adopt_writes_a_lock_without_bases`, `::test_verify_offline_with_the_installed_engine`; `test_framework_install_texts.py::test_step_4_adopts_a_project_without_a_lock[3]`, `::test_setup_parts_install_the_adoption_document[6]`; `test_framework_install_layout.py::test_layout_matches_setup_prompts` | COVERED |
| UB-1 | `…lock.py` pins and the round-trip example `bases={}` (no `bases` member); `…commands.py` install and refusal pins after the `NewLockCommand` move; `…adoption.py::test_adopt_refusals` (existing lock, `MESSAGE_LOCK_EXISTS`); every engine suite, `e2e_installer.py` and `e2e_ownership_classes.py` green in the wave-4 capture | COVERED |
| UB-2 | the fixtures' local file-URI repositories under `tmp_path`; `e2e_adopt.py::test_repositories_in_tmp_checkout_unchanged`; no forge-facing test in the branch diff | COVERED |

COVERED 7, GAP 0.

Verdict: READY
