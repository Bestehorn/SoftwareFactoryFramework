# Tasks review iteration 02 — spec-review-agent (issue #170, tier L, light panel, delta)

Delta: `git diff beccc68 f0b8d3a` over `tasks.md`, `design.md` and `requirements.md`, together with the fix sites the
iteration-01 aggregate names. Spec C1 was rejected (DL-027), so this review does not raise it again.

Checked and found closed:

- B1 is closed. In `prompts/setup-claude.txt`, the only line that names `config/(delivery|gitlab).json` is PART 3's
  `config/gitlab.json`. So the Part 5.1 rules (2.7) and the Part 8.1 sections (2.8) carry neither literal into a
  template. 2.8 and the restated D3 bullet both leave that line out of `gitignore.template`. The 2.8 sentence "None of
  these names ..." covers the `templates/README.md` rows. The design oracle of `test_gitignore_lines_are_setup_lines`
  is "each appears in ... PART 3", a subset check, so the exclusion does not contradict it. Wave 2's command now runs
  `test/test_framework_settings_texts.py`. Waves 3 and 4 write nothing under `clients/`, `prompts/` or `templates/`.
- The moved assertions turn green in wave 3. `UpdatePlan.new_lock` builds its lock through `release_lock`
  (`commands.py`), and 3.7 has that function record each `ReleaseFile`'s class. So apply's `update_lock_failures`
  `classes` member and `test_plan_acts_by_locked_class`'s "`managed`, the target row's class" both hold after 3.7.
  `plan` printing `merge` comes from 3.5's `MergedRule`. `test_apply_skips_seeded_and_project_files` holds after 3.5,
  because `UpdatePlan.writes` writes only `WRITTEN_CATEGORIES` paths and `apply` deletes only `REMOVE` paths. 3.5 and
  3.7 both name 3.3 in `Green:`. 4.1 keeps rows that are red before 4.3: the project class and reason kept in
  `new_lock`, the Kiro backup, and the overlays.
- The `Validates` lines and the Coverage rows agree. In the AC-1.1, AC-1.3 and AC-5.1/AC-5.2 rows, 4.1 is gone and 3.3
  takes its place. Every criterion that 3.3 and 4.1 list appears in their rows, and every row that names 4.1 is a
  criterion 4.1 still validates.
- Wave 5's command lists all 11 `test/` modules that read `docs/forLLMConsumption.md` and all 9 that read
  `prompts/update.txt`, plus `test/test_framework_install_texts.py` for the 5.5 docstring.
  `test/test_toolchain_manifest.py` derives the manifest from the committed tag, not from the working tree.
- `## Residuals` has 10 lines. Byte sizes: `tasks.md` 26,589 (cap 30,000), `requirements.md` 21,438, `design.md`
  69,707.
- Within each wave, the tasks own disjoint files. In waves 2 to 5, only one TEST task per wave writes
  `framework_installer_fixtures.py`.

### D1 — Two lines of the delta wrap short

Severity: D

Location: tasks.md, the header paragraph (the sentence "which stay unchanged, and at most one TEST task of a wave
writes it."), and § Wave 5, task 5.1

Defect: the edit left two short lines. The header line ends at "A wave runs its commands red,", and in 5.1 the line
"releases with a merged row and a" breaks well before the 120-column margin.

Proposed-edit: reflow both paragraphs to the 120-column margin. The words stay the same.

CLEAN

Verdict: READY
A+B = 0
