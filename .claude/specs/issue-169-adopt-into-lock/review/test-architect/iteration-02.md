# Test architect: design review, iteration 02 (delta, issue #169)

Scope: revision 8776031 against ae96cbe (DL-008 to DL-016): `design.md` § Testing Strategy, § Correctness Properties,
§ Acceptance Criteria Mapping, and the restated AC-1 to AC-4. To check the oracles I read the fixtures module,
`planning.MergedRule`, `overlays.overlaid` and `commands.MESSAGE_OLDER_TAG`.

## Iteration-01 findings re-judged

- **B1: resolved.** The target's rows give `seeded` and `tolerant` as `classed_layout()` does (`CLASSED_FILE_CLASSES`:
  `HOUSE_RULES_TARGET` seeded, `AGENT_TARGET` tolerant). The project's seeded and tolerant files differ from the
  target's, and the AC-1 item asserts `seeded` at the target's digest and `tolerant` in `left_to_merge`. Remove D4's
  two rows and both files fall to the `merged` or `project` row, so the assertion fails.
- **B2: resolved.** The side-branch tag that orders before the target and the release after the target each hold a
  file of their own. The AC-2 item asserts that both files are `project`, and the git item asserts that `release_tags`
  lists no side-branch tag. Drop the `--merged` restriction and both fail. C3 covers the part neither case reaches.
- **B3: resolved for `update.mode`.** The oracle is the written key (`Settings.origin` no longer `ORIGIN_DEFAULT`). A
  set `off` (`UPDATE_MODE_OFF`) tells a kept value from an overwrite. The `update.source_url` half is C1.
- **B4: resolved.** The e2e oracles are literal values:
  - the lock records the edited file `project` and the changed file `merged` on the older tag;
  - `plan` names the changed file `replace`, because `MergedRule.locked` on state `same` delegates to
    `locked_category`;
  - after `apply`, that file holds the target's bytes, the edited file keeps its own, and the lock holds no `bases`;
  - the module's own `test_repositories_in_tmp_checkout_unchanged` row holds UB-2, as in `e2e_ownership_classes.py`.
  An adopt that records every file `project` now fails the `merged` and the `replace` oracles. PR B at the adopted
  release is runnable, because `UpdateCommand` refuses only an older tag (`MESSAGE_OLDER_TAG`).
- **C1: applied.** The fixtures now name two older releases without `layout.json`, the shared file, the untagged
  commit and the marker. `test_adopt_prefers_the_newest_tag` covers both ties.
- **C2: applied** to the test item. Its fixture is C2 below.

## Findings

No A and no B. The revision introduced no criterion that cannot fail. Each restated clause of AC-1 to AC-3 has an
oracle above. The moved `with_bases` and the new `marker_commit` have their unit items under **Commands**.

### C1: A kept `update.source_url` is indistinguishable from an overwrite unless `--source` names another source
Severity: C
Location: design.md § Testing Strategy, `test_adopt_records_the_update_settings`
Defect: When `--source` is absent, D1 step 5 takes the source from `update.source_url`. A run with a set URL and no
`--source` therefore passes when `adopt` writes the same URL over the set one.
Proposed-edit: replace "and a set `update.source_url`, each with the other unset, is kept" with "and a set
`update.source_url` with `--source` naming another source, each with the other unset, is kept, and no
`SOURCE_RECORDED_LINE` is printed for it".

### C2: The fixture sentence neither sets the based files apart from the target nor holds the Kiro guide
Severity: C
Location: design.md § Testing Strategy, "New fixtures"
Defect: D4's digest row comes first, so the moved file, the shared file and the untagged commit's file are recorded
`merged` only when the target's content differs. The sentence does not say that it differs. The Kiro guide that
`test_adopt_in_each_tree_combination` names (`GUIDE_TARGET`, rewritten by `KIRO_REWRITE`) is in no fixture item.
Proposed-edit: in the first item, after "both hold one shared file's content", insert "and the Kiro guide's source".
In the third item, replace "holding the moved file and the shared file at the older releases' content, the file the
untagged commit changed at that commit's content," with "holding the moved file, the shared file and, under `.kiro/`,
the guide at the older releases' content, and the file the untagged commit changed at that commit's content, each
differing from the target's,".

### C3: No case reaches D3's order filter, and the git item's oracle reads as including the target
Severity: C
Location: design.md § Testing Strategy, "Git and cache"; D3 "Release tags"
Defect: `for-each-ref --merged=<commit>` lists a ref whose tip is that commit, so the listing holds the target's own
tag. (Checked: `git for-each-ref --merged=HEAD` lists this branch at 8776031.) The release after the target and the
side-branch tag both fall outside `--merged`. So D3's "each that orders before the target" is the only exclusion of the
target, and no test drops it. Read literally, "lists the fixture tags the given tag's commit contains" includes the
given tag.
Proposed-edit: replace "`release_tags` lists the fixture tags the given tag's commit contains and no side-branch tag"
with "`release_tags` lists the fixture tags that order before the given tag and that its commit contains: not the
given tag, and no side-branch tag".

### C4: AC-4's restated clause has an oracle only if the property draws a target without the text
Severity: C
Location: design.md § Correctness Properties, "AC-4"; requirements.md AC-4
Defect: DL-016 adds "whose text the target's file holds" to AC-4. Its oracle is the property's "`overlaid` applies
it": `overlays.overlaid` puts a path whose overlay does not apply into `unapplied`. That fails only when the drawn
target content can lack a replaced line, and the input domain names only a reference and its replacements.
Proposed-edit: replace "(Hypothesis over sets of `project` files built from a reference with line replacements)"
with "(Hypothesis over sets of `project` files built from a reference with line replacements, and a target content
drawn with or without each replaced line)".

## Coverage

| Criterion | Test(s) | Falsifiable? | Status |
|---|---|---|---|
| AC-1 | `…adoption.py::test_adopt_records_each_class_and_changes_no_file`; lock round-trip property; e2e | managed, merged, project, seeded, tolerant, no file changed: yes | COVERED |
| AC-2 | `::test_adopt_chooses_a_base_by_content`, `::test_adopt_takes_the_marker_commit_as_candidate`, `::test_adopt_prefers_the_newest_tag`; `…git.py` `release_tags` | content base, printed tag or marker, side tag and later release excluded, both ties: yes. Target excluded: C3 | COVERED |
| AC-3 | `::test_adopt_records_the_update_settings` | keys written, mode kept, directory `origin` URL, no URL printed: yes. Source kept: C1 | COVERED |
| AC-4 | `::test_adopt_in_each_tree_combination`, `::test_adopt_proposes_recurring_overlays`; overlay property | three trees with D4's table and the Kiro guide, recurrence, no overlay recorded: yes. Target holds the text: C4 | COVERED |
| AC-5 | `::test_first_update_after_adopt_runs_from_the_lock`, `::test_apply_merges_an_edited_adopted_file_against_its_base`, `::test_verify_reads_the_bases`, `::test_unreadable_base_is_a_conflict_and_release_differs`; texts rows; e2e | unit and e2e literals: yes | COVERED |
| UB-1 | `::test_adopt_refusals`; `test_lock_without_class_records_renders_today`; existing engine suites | yes | COVERED |
| UB-2 | local file-URI fixtures; e2e `test_repositories_in_tmp_checkout_unchanged` row | yes | COVERED |

Fixtures: `make_framework` asserts that every release orders before `SIDE_TAG`, and it publishes `SIDE_TAG` itself.
The adoption framework's side tag before the target and its release after the target therefore need a builder of
their own or a side-tag parameter. That is fixture work for the tasks, not a design defect. `installer-e2e` collects
`e2e_adopt.py` through `test/e2e_installer/pytest.ini`'s `e2e_*.py`.

Verdict: READY
