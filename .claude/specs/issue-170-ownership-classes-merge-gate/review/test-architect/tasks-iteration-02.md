# Test architect: tasks, iteration 02 (delta)

Delta: `git diff beccc68 f0b8d3a` of `tasks.md`, `design.md` and `requirements.md`, read against the iteration-01 list in
`review/review-latest.md`.

## Findings

### C1 - 4.1 says the existing update rows' locks record no class
Severity: C
Location: tasks.md § Wave 4, task 4.1
Defect: The existing update rows get their lock from the engine's own `install` (`installed_project` in
`src/payload/test/test_framework_installer_commands.py`). From 3.7 on, that lock records `managed` for each file, so
"whose locks record no class" is not true in wave 4. UB-3 is still covered: 3.1's `managed (and no class)` rows build
`Lock` directly, and 2.1 reads #168's lock bytes.
Proposed-edit: in 4.1, delete ", whose locks record no class," from "The existing update rows, whose locks record no
class, `test_apply_follows_plan` ...".

## Iteration-01 findings: closed

- B1. I grepped `test/`, `src/payload/test/` and `src/hooks/tests/` for `update.txt` and `forLLMConsumption`. These
  modules read `prompts/update.txt`: `test_framework_follow_texts`, `_install_texts`, `_settings_texts`,
  `_update_check_texts`, `_update_command_texts`, `_update_issue_texts`, `test_release_install_instructions`,
  `test_setup_prompts_hook_interpreter` and `test_toolchain_manifest`. These read the map: `test_forge_suite_layout`,
  `test_forge_gitlab_layout`, the three `_update_*_texts`, the four `test_git{hub,lab}_{wrapper,graphql}_contract`,
  `test_instruction_corpus_budget` and `test_toolchain_manifest`. Wave 5's run names every one of them. The other hits
  do not read the files 5.4 and 5.6 edit:
  - two are comments, in `src/payload/test/test_framework_settings.py` and `test_merge_steward.py`;
  - `src/payload/test/test_instruction_corpus_budget.py` takes `ROOT` as `src/payload`, which holds no map.
- C1 (from iteration 01), wave 3 red, on wave-2 code. Every failure is on an assertion:
  - `make_plan` has no `merge` and ignores classes. So `test_plan_acts_by_locked_class` gets `changed since install`,
    and `test_apply_skips_seeded_and_project_files` finds the seeded or project path named.
  - `release_lock` writes no `classes`, so `update_lock_failures` fails
    `test_apply_lock_records_target_and_left_to_merge`.
- C1, wave 3 green, on wave-3 code only:
  - 3.5 gives `merge`, and `SeededRule` and `ProjectRule` name nothing.
  - `ApplyCommand.run` writes only `WRITTEN_CATEGORIES` and deletes only `remove`, so a `merge` path stays as it is.
  - `UpdatePlan.new_lock` calls `release_lock`, which 3.7 makes record the target row's class (`managed`).
  - No moved assertion needs 4.3 or 5.3, and 3.5's `Green:` now names 3.3.
- C1, wave 4 red still fails for each IMPL:
  - 4.3, by `test_apply_keeps_project_class_and_reason` (wave 3's `release_lock` writes the target row's class and no
    reason), by `test_apply_restores_a_kiro_rewrite` (no `backups`) and by `test_apply_applies_overlays` (no
    `overlaid`);
  - 4.4, by 4.2.
- C2. Before 5.3 no `merge-file` call is recorded, so 5.1's added clause fails wave 5's red.
- C3. The preamble, and each 2.3 test, assert `is_file()` before reading.
- C4. Wave 1's run now has `test/test_framework_install_layout.py`, and wave 4's has
  `test/test_instruction_corpus_budget.py`.
- The fix for spec B1 breaks no oracle:
  - `test_gitignore_lines_are_setup_lines` checks that each template line appears in PART 3 (design § Testing
    Strategy), so leaving out `config/gitlab.json` keeps it green.
  - Wave 2 now runs `test/test_framework_settings_texts.py`. It lists files with
    `git ls-files --cached --others --exclude-standard`, so it scans the new untracked templates.
  - D15's `.gitignore` oracle reads its own `templates/installer-classes/gitignore`.
- The preamble now says "the suites that read the edited sections". Wave 2's run has every reader of the sections 2.9
  and 2.10 edit:
  - setup-claude Parts 6.2, 12.1 and 12.2: `test_setup_prompts_hook_interpreter`, `test_framework_follow_texts`,
    `test_wrapper_verb_instructions`;
  - setup-kiro 8A.2: `test_release_install_instructions`, `test_agent_rule_references`;
  - `kiro_hooks.py`: `test_kiro_hook_commands`, and `test_setup_prompts_hook_interpreter` (`STALE_SITES`).
- `test/e2e_installer/e2e_installer.py` compares lock members one at a time (`expected_lock`), so the added `classes`
  member does not turn it red.

## Coverage

Each criterion maps to its TEST and E2E tasks, checked against every task's `Validates:`.

| Criterion | Task(s) | Status |
|---|---|---|
| AC-1.1 | 2.1, 3.3 (install and `update_lock_failures` `classes`; `plan_acts_by_locked_class`), F.1 | COVERED |
| AC-1.2 | 1.1, 2.2, 3.3, 4.1, 5.1 | COVERED |
| AC-1.3 | 3.1, 3.3 (`plan_acts_by_locked_class`, `apply_skips_seeded_and_project_files`) | COVERED |
| AC-1.4 | 3.2 | COVERED |
| AC-1.5 | 2.1, 3.4 | COVERED |
| AC-2.1 | 3.1, 4.1, F.1 | COVERED |
| AC-2.2 | 3.1, 4.1 | COVERED |
| AC-3.1 | 3.1 | COVERED |
| AC-3.2 | 1.4, 5.1, F.1 | COVERED |
| AC-3.3 | 1.4, 5.1 | COVERED |
| AC-3.4 | 3.1 | COVERED |
| AC-3.5 | 5.2 | COVERED |
| AC-4.1 | 1.3, 2.2, 2.3, 5.1, F.1 | COVERED |
| AC-4.2 | 1.3, 5.1 | COVERED |
| AC-4.3 | 5.1 | COVERED |
| AC-5.1 | 3.1, 3.3 (`install_keeps_an_existing_seeded_file`, `apply_skips_...`), F.1 | COVERED |
| AC-5.2 | 3.1, 3.3 (`apply_skips_seeded_and_project_files`), F.1 | COVERED |
| AC-5.3 | 3.3 | COVERED |
| AC-5.4 | 3.3 | COVERED |
| AC-6.1 | 3.1, 4.1, F.1 | COVERED |
| AC-6.2 | 3.1, 4.1 | COVERED |
| AC-7.1 | 2.1 | COVERED |
| AC-7.2 | 1.2, 4.1 | COVERED |
| AC-7.3 | 1.2, 3.1, 4.1 | COVERED |
| AC-8.1 | 1.7, 1.8 | COVERED |
| AC-8.2 | 1.5, F.1 | COVERED |
| AC-8.3 | 1.5, F.1 | COVERED |
| AC-8.4 | 1.5, F.1 | COVERED |
| AC-8.5 | 1.5, 1.6, 2.4, F.1 | COVERED |
| AC-9.1 | 4.2 | COVERED |
| AC-10.1 | F.1 | COVERED |
| AC-10.2 | F.1 | COVERED |
| AC-10.3 | F.1 | COVERED |
| AC-10.4 | F.1 | COVERED |
| AC-10.5 | F.1 | COVERED |
| UB-1 | 1.5, F.1 | COVERED |
| UB-2 | 1.5, 4.1 | COVERED |
| UB-3 | 1.1, 3.1, 4.1 | COVERED |
| UB-4 | 2.1, 3.3 | COVERED |
| UB-5 | 1.9 | COVERED |
| UB-6 | 3.3 | COVERED |
| UB-7 | 4.1, 5.2 | COVERED |
| UB-8 | 1.4, 5.1 | COVERED |
| UB-9 | 3.3 | COVERED |
| UB-10 | 1.7, 1.9, 3.1, 3.3, 4.1, F.1 | COVERED |

45 criteria: 45 COVERED, 0 GAP. The `tasks.md` § Coverage table matches every task's `Validates:`.

Verdict: READY
A+B = 0
