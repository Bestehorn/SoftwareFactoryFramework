# Tasks review: issue #169, lane spec-review, iteration 01

Reviewed at 3dc1258: `tasks.md`, which is under the 15,000 B cap, and `git diff efb520d 3dc1258` of `design.md` and
DL-019 to DL-021. I checked them against `src/payload/`, `test/`, `config/toolchain.json` and the #170, #171 and
#177 task lists.

## Lens results without a finding

- **Restatements.** The seven `design.md` hunks are the iteration-02 proposals as routed: spec-review C1 (D3),
  standards C1 (D1 and the `commands.py` Components row), and test-architect C1 to C4. `requirements.md` is unchanged.
  No AC id and no requirement is added.
- **Completeness.** Every Components row and every one of D1 to D13 has a task. D11 needs none, because the AC-1
  snapshot row covers it. No task builds anything the design does not name.
- **Waves.** In each wave, the tasks own disjoint files. Each task depends only on earlier waves, and each TEST comes
  before its IMPL. DL-020 holds: `ApplyCommand.merged_writes` calls `merge_bases` only for `merge` paths, and
  `planning` never reads the source paths in `lock.files` (only `verifying.check_release` does). So 3.2's oracles can
  turn green before 4.5.
- **Paths.** Every file a task names exists, or the task creates it. No task writes `scripts/`, `.claude/` outside
  the spec, `CLAUDE.md`, `.githooks/` or `.github/workflows/`. `docs/forLLMConsumption.md` is not in
  `config/toolchain.json`.
- **Flagged assumption, task 2.3 (`TreeEntry.object_id` default): sound.** `git._tree_entry` is the only product
  code that builds a `TreeEntry`. `git grep "TreeEntry("` finds only it and the three-keyword call in
  `test_framework_installer_overlays.py`. Giving an added field a default is the design's own pattern
  (`ReleaseFile.rewrite = ()`, `Lock.bases` empty). D1 asks only that the task name the value.
- **Flagged assumption, task 4.8 (USAGE docstring): within the design.** #171's design listed no change to
  `framework_install.py`, yet its tasks updated the USAGE for `rollback`. #170's tasks did the same for `own`. The
  USAGE lists every verb and every verb that exits with the refused status. Without 4.8 it contradicts
  `cli.build_parser` (`post-activity.md` item 4).

## Findings

### A1: Waves 3 and 4 run their green commands while the wave's new files are untracked
Severity: A
Location: tasks.md § preamble, "A wave runs its commands red, then its IMPL tasks, then the same commands green";
§ Wave 3; § Wave 4
Defect: Two suites read the checkout through `git ls-files`, which lists only the index:
- `e2e_installer.checkout_files` (`LS_FILES = ("ls-files", "-z", "--")`) builds every e2e fixture release, and its
  `ENGINE_SOURCE` row installs `src/payload/scripts/framework_installer/`.
- `test_framework_install_layout.tracked_files` (`git ls-files -z`) resolves each layout row (point 5 of
  `test_layout_matches_setup_prompts`).

In wave 3, the release carries the edited `cli.py`, which imports every `ENGINE_MODULES` member, but not the untracked
`adoption.py`. Every step after `install` runs the installed `scripts/framework_install.py` (the `e2e_installer.py`
docstring; `ProjectSequence.engine` defaults to `INSTALLED_ENTRY`). So `e2e_installer.py`, `e2e_ownership_classes.py`
and 3.2's `verify --offline` fail on the import.

In wave 4, the exact row for the untracked `templates/docs/framework-adoption.md` fails point 5.

#177's tasks carry a sentence for exactly this case: "The green run follows `git add` of the wave's new files".
Material-because: the change cannot be implemented as written. Waves 3 and 4 cannot reach their green run, and 3.2 is
the end-to-end evidence for AC-5 and UB-2.
Proposed-edit: in the preamble, replace "then the same commands green, each through `scripts/run_tests.py`." with
"then, after `git add` of the wave's new files, the same commands green, each through `scripts/run_tests.py`
(`e2e_installer.checkout_files` and point 5 of `test_layout_matches_setup_prompts` read `git ls-files`, so an
untracked `adoption.py` or `framework-adoption.md` fails them)."

### C1: F.1's toolchain check, read literally, rejects files this change has to edit
Severity: C
Location: tasks.md § Final, F.1
Defect: Read literally, "`git diff origin/main --name-only` names no file `config/toolchain.json` lists" fails for this
change. `config/toolchain.json` lists `src/payload/scripts/framework_settings.py` in `files`, as the source of
`scripts/framework_settings.py`, and task 3.3 edits it. It also lists `templates/docs/README.md` in `not_installed`,
and task 4.6 edits it.
Proposed-edit: replace "names no file `config/toolchain.json` lists" with "names no install path of the `files`
member of `config/toolchain.json`".

### D1: Task 2.3 relies on a default for `TreeEntry.object_id` without naming it
Severity: D
Location: tasks.md § Wave 2, 2.3
Proposed-edit: replace "`TreeEntry.object_id` and" with "`TreeEntry.object_id: str = \"\"` after `path`, and".

### D2: Three lines are wider than the files' 120-column wrap
Severity: D
Location: tasks.md § Final, F.1 (the `git diff` line); design.md § Testing Strategy, the third "New fixtures" item
and "Git and cache"
Proposed-edit: rewrap those three lines at 120 columns.

Counts: 1 A, 0 B, 1 C, 2 D.

Verdict: NOT-READY
