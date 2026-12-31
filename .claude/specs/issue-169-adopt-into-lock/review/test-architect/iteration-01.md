# Test architect: design review, iteration 01 (issue #169)

Scope: the spec at ae96cbe, the installer fixtures, `test/e2e_installer/`, the `installer-e2e` job. No `tasks.md` exists
yet, so test-first order is a tasks-review check. The property tests sit on input domains (lock round-trip, overlays).

## Findings

### B1: AC-1's seeded and tolerant clause has no case that can fail
Severity: B
Location: design.md § Testing Strategy, "New fixtures" and `test_adopt_records_each_class_and_changes_no_file`
Defect: The fixture names one local edit. It names neither target rows that give `seeded`/`tolerant` nor seeded and tolerant files that differ from the target's. Every existing release holds the same `HOUSE_RULES` and `AGENT`, and for equal files D4's "digest is F's" row records the same class, so the test passes with D4's seeded and tolerant rows removed.
Material-because: AC-1 "A file at a path whose layout row names `seeded` or `tolerant` SHALL be recorded with that class, as `install` records it" is not tested.
Proposed-edit: replace "projects built from the older release's files, with one local edit," with "projects built from the older release's files, the target's rows giving `seeded` and `tolerant` as `classed_layout()` does, with one local edit of a managed file and the seeded and the tolerant file each differing from the target's,". Then append to the AC-1 test item "; the differing seeded file is recorded `seeded` at the target's digest, the differing tolerant file `tolerant` and in `left_to_merge`".

### B2: AC-2's candidate restriction is never exercised
Severity: B
Location: design.md § Testing Strategy, `test_adopt_chooses_a_base_by_content`; requirements.md § Glossary "Candidate"
Defect: No case holds a file that equals only a tag outside the candidates, so D3's order filter and its `is_ancestor` filter can both be dropped with every test green. `make_framework` refuses any release tag at or after `SIDE_TAG`, so the order filter alone excludes the side tag and the ancestry filter is never reached.
Material-because: wrong-behaviour. Without the filters, adopt records a base on a tag after the target, which D2's `_base_problems` refuses, so `read_lock` rejects the lock adopt wrote. AC-2 compares only with "the release tags among the candidates".
Proposed-edit: append to the fixture sentence "and a side-branch tag that orders before the target". Append to the `test_adopt_chooses_a_base_by_content` item "; a file equal only to that side-branch tag, or only to a release after the target, is recorded `project`".

### B3: AC-3's mode oracle passes when adopt writes nothing
Severity: B
Location: design.md § Testing Strategy, `test_adopt_records_the_update_settings`
Defect: `update.mode` already defaults to `ask` (`framework_settings.py`, the `KEY_UPDATE_MODE` schema entry, `default=UPDATE_MODE_ASK`). "Unset values become `ask`", read as a value, therefore holds with no write. A kept `update.mode` of `ask` also cannot be told apart from an overwrite.
Material-because: AC-3 "SHALL record `update.mode` as `ask` ... and SHALL keep each of the two values the project's settings already set" is not tested.
Proposed-edit: replace "unset values become `ask` and the source; set values are kept" with "each unset value is written to `config/framework.json`, its `Settings.origin` no longer `ORIGIN_DEFAULT`: `update.mode` `ask`, `update.source_url` the source; a set `update.mode` of `off`, and a set `update.source_url`, each with the other unset, is kept".

### B4: The end-to-end check's only oracle cannot see the adoption
Severity: B
Location: design.md § Testing Strategy, "End-to-end (E2E)"
Defect: The one oracle named is "`verify --offline` clean", and `verifying.OFFLINE_SKIPPED_CLASSES` skips every `merged`, `seeded` and `project` path. An adopt that records every file `project`, followed by an apply that writes nothing, passes it. AC-5's "no base record" has no e2e oracle, and neither does UB-2's isolation.
Material-because: `unmaintainable-by-rule .claude/rules/always-test-e2e.md`. The e2e is the change's running-system check, and § Acceptance Criteria Mapping cites it for AC-1, AC-4 and AC-5.
Proposed-edit: replace "`verify --offline` clean." with "The oracles are the module's literals, as in `e2e_ownership_classes.py`: each step exits 0; `adopt` changes no path but the two lock files and `config/framework.json`, and its lock records the edited file `project` and a file the middle release changed `merged` with the oldest tag as its base; `plan` names that file `replace` and not the edited one; after `apply` that file holds the newest release's bytes, the edited file its own, and the lock holds no `bases`; `verify --offline` exits 0; and the `test_repositories_in_tmp_checkout_unchanged` row holds (UB-2)."

### C1: The fixture sentence omits cases its own tests need
Severity: C
Location: design.md § Testing Strategy, "New fixtures"
Defect: The fixture sentence leaves out four cases:
- `test_adopt_prefers_the_newest_tag` needs two candidate tags that hold one file's content.
- The tag-over-marker tie (§ Correctness Properties "each tie") needs a file that equals both a tag and the marker's commit.
- The untagged commit must change a file, or no file can equal only that commit.
- The older release is not said to ship no `layout.json`, which is true of every real candidate (requirements.md § Residuals) and is the case D5's refused alternative rests on.
Proposed-edit: restate the fixture sentence to name two older tags that share one file's content, the older of them holding it at a moved source path, neither shipping `layout.json`. Also name an untagged commit on `main` that changes one file, a marker naming that commit, and a file that the commit leaves equal to the newer older tag.

### C2: AC-4's tree test names no oracle beyond completion
Severity: C
Location: design.md § Testing Strategy, `test_adopt_in_each_tree_combination`
Defect: "Complete" means exit 0 only, and the AC-1 test names no tree, so no test judges D3's Kiro rewrite in `CandidateIndex`. A Kiro guide installed from the older release is recorded `merged` only when the index applies the rewrite.
Proposed-edit: append "; each exits 0 and records D4's table for its trees, the Kiro guide `merged` against the older tag in the Kiro-only and the dual project".

## Coverage

| Criterion | Test(s) | Falsifiable? | Status |
|---|---|---|---|
| AC-1 | `…adoption.py::test_adopt_records_each_class_and_changes_no_file`; lock property; e2e | managed, merged, project, no file changed: yes. Seeded, tolerant: no (B1) | GAP |
| AC-2 | `::test_adopt_chooses_a_base_by_content`, `::test_adopt_takes_the_marker_commit_as_candidate`, `::test_adopt_prefers_the_newest_tag` | content base, printed tag, marker: yes. Candidate restriction: no (B2) | GAP |
| AC-3 | `::test_adopt_records_the_update_settings` | source: yes. Mode, kept values: no (B3) | GAP |
| AC-4 | `::test_adopt_in_each_tree_combination`, `::test_adopt_proposes_recurring_overlays`; overlay property | yes (C2) | COVERED |
| AC-5 | `::test_first_update_after_adopt_runs_from_the_lock`, `::test_apply_merges_…`, `::test_verify_reads_the_bases`, `::test_unreadable_base_…`; texts rows; e2e | unit: yes. e2e: no (B4) | COVERED (unit); e2e GAP |
| UB-1 | `::test_adopt_refusals`; `test_lock_without_class_records_renders_today` (`TODAY_LOCK_JSON`); existing suites | yes | COVERED |
| UB-2 | local file-URI fixtures; e2e isolation row | unit: yes. e2e row (B4) | COVERED (unit) |

Fixtures: `make_framework` takes any file map (a moved source path, a release without `layout.json`) and `make_project` builds all three trees. The untagged commit, the earlier side tag and the marker need the new fixtures. `installer-e2e` runs `test/e2e_installer` on Ubuntu and Windows, and `pytest.ini` collects `e2e_*.py`.

Verdict: NOT-READY (A+B = 4)
