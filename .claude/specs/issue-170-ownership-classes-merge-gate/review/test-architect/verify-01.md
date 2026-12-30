# Test architect — VERIFY iteration 01 (issue #170, head a8f6016)

## Findings

### C1 — The AC-8.4 message row does not pin the words of the overlay route
Severity: C
Location: src/hooks/tests/test_gate_framework_paths.py § test_message_names_the_path_and_both_routes (AC-8.4)
Defect: `fragments` pins the install path, `config/framework-lock.json`, `scripts/framework_installer/lock.py`, `framework-update-` and the `own` command, so a message that dropped "overlay" and "`apply`" from the first route would still pass.
Material-because: a risk only; the shipped `gate_framework_paths.MESSAGE` holds both ("an overlay: record an overlay for", "`apply` applies it"), so AC-8.4 is met and tested today.
Proposed-edit: add `"an overlay"` and `` "`apply` applies it" `` to the `fragments` tuple.

No A or B finding.

## Notes the conductor asked for

- The two 4.1 rows green in red and green are acceptable. `test_project_gates_and_hooks_config_survive` pins UB-2, an unchanged-behaviour clause (tasks.md preamble: such a row is green in both runs). Its oracle is the literal `PROJECT_HOOK_FILES` bytes after install, plan and apply; an apply that deleted unlisted `.claude/hooks/` files fails it. `test_tolerant_without_matching_backup_is_managed` pins AC-6.2/UB-7, the negative branch of AC-6.1. Before 4.3 no backup was read, so every tolerant file was already managed. `UNRESTORED_PROJECTS` makes it fail for a 4.3 that over-restores: a matching `.bak` beside a stale `.bak.1`, and a matching `.bak.9` beside a stale `.bak.10`, which a text-order pick takes. AC-6.2's own red-for-the-right-reason is wave 3's `test_category_table_per_class[locked-file_tolerant_*]` rows.
- Red captures: every failing row of waves 1 to 5 fails on an `assert`, none on collection. Waves 1 and 2 fail on the asserted missing modules, names and files. Wave 3 fails on `keyword_failures` and the category grid. Waves 4 and 5 fail on literal plan, bytes and lock oracles. Wave 4 red also holds 4.2's capture: only the `open` row. Its green holds the `promoted #170` row.
- Green: waves 1 to 5 exit 0. `wave-4-e2e.txt` re-runs the e2e suite that failed in `wave-4.txt` because of a decision-log write made during the run, and records why. F.1: `wave-5.txt`, `test/e2e_installer` collected 14 (8 + 6 `e2e_ownership_classes.py` rows), all passed, on win32. The Ubuntu leg is the pushed run's `installer-e2e` job (ci.yml unchanged; `pytest.ini` `python_files = e2e_*.py` collects the script).
- a8f6016 (after the wave-5 green) renames two constants of `test_framework_installer_structured.py`, values unchanged. Re-run at head: `22 passed`.
- No test was removed, skipped or xfailed in `git diff origin/main...HEAD -- src test`. The two replaced asserts of `test_registration_matcher_is_the_union_of_the_gates_tools` move the project-gate probe from `Write`/`Edit` (now framework tools) to `WebFetch`, as task 1.7 states, so the union check keeps its power. `lock_failures`, `update_lock_failures`, `install_failures` and `apply_failures` only gain members. `STEP_4_TABLE_ROWS` gains `merge` (5.2).
- Oracles: the literals, or relations the criteria state: `layout.apply_rewrite` (AC-7.2's own words), `hooks.registration_block()` and the setup prompts for the shipped entry templates, the test's own `lock_json` for round trips, and `kiro_command` for the descriptors. None is the output of the code under test. The D5 grid in `test_framework_installer_planning.py` is literal, and `DECOY_ROW_CLASSES` forces AC-1.3.
- Hypothesis appears only where a criterion quantifies over a domain: lock records (AC-1.1, AC-7.1), drawn unknown classes and kinds (AC-1.5), content holding a text or placeholder (AC-7.2), entry sets per format (AC-4.1, AC-4.2), and lock bytes (AC-8.5).

## Coverage

| Criterion | Tasks (rows) | Status |
|---|---|---|
| AC-1.1 | 2.1, 3.3, F.1 | COVERED |
| AC-1.2 | 1.1, 2.2, 3.3, 4.1 (`apply_keeps_project_class_and_reason`), 5.1 | COVERED |
| AC-1.3 | 3.1 (decoy row classes), 3.3 (`plan_acts_by_locked_class`) | COVERED |
| AC-1.4 | 3.2 | COVERED |
| AC-1.5 | 2.1, 3.4 (plan, apply, verify, own exit 1) | COVERED |
| AC-2.1 | 3.1, 4.1, F.1 | COVERED |
| AC-2.2 | 3.1, 4.1 | COVERED |
| AC-3.1 | 3.1 (`merge_prints_after_remove_before_changed`) | COVERED |
| AC-3.2 | 1.4, 5.1, F.1 | COVERED |
| AC-3.3 | 1.4, 5.1 (conflict, unrecorded base) | COVERED |
| AC-3.4 | 3.1 (merged grid) | COVERED |
| AC-3.5 | 5.2 | COVERED |
| AC-4.1 | 1.3, 2.2, 2.3, 5.1, F.1 | COVERED |
| AC-4.2 | 1.3, 5.1 | COVERED |
| AC-4.3 | 5.1 (`structured_lock_failures`) | COVERED |
| AC-5.1 | 3.1, 3.3, F.1 | COVERED |
| AC-5.2 | 3.1, 3.3, F.1 | COVERED |
| AC-5.3 | 3.3 | COVERED |
| AC-5.4 | 3.3 | COVERED |
| AC-6.1 | 3.1, 4.1, F.1 | COVERED |
| AC-6.2 | 3.1, 4.1 (pin, see notes) | COVERED |
| AC-7.1 | 2.1 | COVERED |
| AC-7.2 | 1.2, 4.1 (with `verify` and a source) | COVERED |
| AC-7.3 | 1.2, 3.1, 4.1 | COVERED |
| AC-8.1 | 1.7, 1.8 | COVERED |
| AC-8.2 | 1.5 (worktree, reftable rows), F.1 | COVERED |
| AC-8.3 | 1.5 (6 tools x 4 locks x main/detached), F.1 | COVERED |
| AC-8.4 | 1.5, F.1 (C1) | COVERED |
| AC-8.5 | 1.5, 1.6, 2.4, F.1 | COVERED |
| AC-9.1 | 4.2 (captured search, red and green) | COVERED |
| AC-10.1 | F.1 `test_fixture_repositories` | COVERED |
| AC-10.2 | F.1 `test_lock_records_every_class_before_the_update` | COVERED |
| AC-10.3 | F.1 plan and apply/verify rows | COVERED |
| AC-10.4 | F.1 `test_gate_judges_by_the_target_worktree` | COVERED |
| AC-10.5 | F.1 `test_repositories_in_tmp_checkout_unchanged`; ci.yml `installer-e2e` | COVERED |
| UB-1 | 1.5, F.1 | COVERED |
| UB-2 | 1.5, 4.1 (pin, see notes) | COVERED |
| UB-3 | 1.1, 2.1, 3.1, 4.1 | COVERED |
| UB-4 | 2.1, 3.3 | COVERED |
| UB-5 | 1.9 (both files unchanged in the diff) | COVERED |
| UB-6 | 3.3; existing verify rows unchanged | COVERED |
| UB-7 | 4.1, 5.2 | COVERED |
| UB-8 | 1.4, 5.1 (`merge_git_calls_are_isolated`) | COVERED |
| UB-9 | 3.3 (status rows unchanged) | COVERED |
| UB-10 | 1.7, 1.9, 3.1, 3.3, 4.1, F.1; green captures | COVERED |

COVERED: 45 of 45. GAP: 0.

Verdict: READY (TEST-READY, CLEAN): A+B = 0 (0 A, 0 B; 1 C).
