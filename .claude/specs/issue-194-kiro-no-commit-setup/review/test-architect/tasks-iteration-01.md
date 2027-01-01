# Test architect — tasks review, iteration 01 (tasks.md at e33ce94)

No A or B finding.

### C1 — The AC-2.1 and AC-5.1 Coverage row names no wave-1 test for IMPL 1.2
Severity: C
Location: tasks.md § Coverage (row AC-2.1, AC-5.1); § Wave 1, task 1.1 `Validates:`
Defect: This row pairs IMPL 1.2 (wave 1) with only TEST 2.2 (wave 2). E2E-1, which is 2.2's row for AC-2.1, is a guard before and after 2.4. So the table shows no test that is red before 1.2's Rule 8 text for these two criteria. The red-first rows do exist in 1.1. For AC-2.1 they are TXT-15 (item 14's empty-status check) and TXT-18 (R1's tracked path not written, R25's "makes no commit"). For AC-5.1 they are TXT-6 (the `/.kiro` entry) and TXT-18.
Material-because: Both criteria stay tested red first, so this is a clarification of the trace only.
Proposed-edit: Change the Coverage row to `| AC-2.1, AC-5.1 | 1.1 (AC-2.1: TXT-15, TXT-18; AC-5.1: TXT-6, TXT-18); 2.2, F.1 | 1.2, 2.4 |`. Change 1.1's Validates to "AC-1.1 to AC-1.5, AC-2.1 to AC-2.9, AC-3.1, AC-4.1, AC-4.2, AC-5.1, AC-6.1, AC-6.2, UB-1, UB-2, UB-3".

## Checked, no finding

- **Red reasons hold against the current code.**
  - `install_mode.read_mode` checks only `MARKER_RELATIVE` (`.claude/FRAMEWORK_COMMIT`). So UNIT-1 reads `not-installed`.
  - The `marker` parser adds only `--line`. So `--client kiro` is argparse's exit 2, and UNIT-3 (expects 0) and UNIT-4 (expects 1) fail on their assertions.
  - The script has no `MARKER_OF`. So UNIT-6 fails in `require`.
  - In `prompts/setup-kiro.txt`, Rule 6 is followed directly by `---`. The prompt has no `install_mode` text, its checklist stops at item 13 and its Summary has no `- Install mode:` line. So TXT-1 to TXT-16 and TXT-18 fail.
  - The map's `install_mode.py` bullet has none of TXT-19's four phrases.
- **Guards pass today, and each shares its task with a red row.**
  - UNIT-2 passes because the record is read first.
  - UNIT-5 passes because an unknown option exits 2 and writes nothing.
  - TXT-17 passes on the current text:
    - 8.37 holds "Search with the search tools" and no `git grep`;
    - 9.4 Step A holds "add an entry to .gitignore";
    - Part 2.3 holds `git config --local core.hooksPath .githooks`.
  - The three UB-4 rows of `src/payload/test/test_install_mode.py` exist unchanged.
- **The end-to-end module in wave 2.**
  - In `e2e_install_mode.py`, `NoCommitSequence.mode_script` records each step's status without raising, and each row asserts only its own step (`exit_failures`).
  - So the marker's exit 2 fails E2E-3 directly. It also fails E2E-2 (the exclude bytes) and E2E-4 (`framework_paths` reads the exclude file's lines), through their `/.kiro/FRAMEWORK_COMMIT` literal.
  - E2E-1, E2E-5 and E2E-6 pass.
  - The `installer-e2e` job runs `test/e2e_installer` on `ubuntu-latest` and on `windows-latest`. `pytest.ini` collects `e2e_*.py`, and F.1 step 6 reads both legs.
- **Wave structure.**
  - Each wave's tasks own disjoint files, and every TEST task precedes its IMPL.
  - No existing test writes a `.kiro/FRAMEWORK_COMMIT` and then runs `install_mode.py`. So D1 changes no row that stays unchanged.
  - Wave 2's command holds every test module that loads `install_mode.py`, apart from the forge suites, which write no Kiro marker.
  - Wave 1's commands hold every module that reads `prompts/setup-kiro.txt`.

## Coverage

| Criterion | TEST task (rows) | IMPL | Status |
|---|---|---|---|
| AC-1.1 | 1.1 (TXT-1, TXT-2, TXT-3, TXT-18) | 1.2 | COVERED |
| AC-1.2 | 1.1 (TXT-3, TXT-18); 2.2 (E2E-6) | 1.2 | COVERED |
| AC-1.3 | 1.1 (TXT-4, TXT-18) | 1.2 | COVERED |
| AC-1.4 | 1.1 (TXT-5) | 1.2 | COVERED |
| AC-1.5 | 1.1 (TXT-16) | 1.2 | COVERED |
| AC-2.1 | 2.2 (E2E-1); 1.1 (TXT-15, TXT-18, see C1) | 1.2, 2.4 | COVERED |
| AC-2.2 | 1.1 (TXT-6); 2.2 (E2E-2) | 1.2, 2.4 | COVERED |
| AC-2.3 | 1.1 (TXT-6) | 1.2 | COVERED |
| AC-2.4 | 1.1 (TXT-7, TXT-8) | 1.2 | COVERED |
| AC-2.5 | 1.1 (TXT-8 R1, TXT-15) | 1.2 | COVERED |
| AC-2.6 | 1.1 (TXT-8 R5, R6, R9, R11, R23; TXT-18) | 1.2 | COVERED |
| AC-2.7 | 1.1 (TXT-12, TXT-13); 2.2 (E2E-6) | 1.2 | COVERED |
| AC-2.8 | 1.1 (TXT-7; TXT-8 R14, R16, R17, R27) | 1.2 | COVERED |
| AC-2.9 | 1.1 (TXT-9, TXT-15, TXT-16, TXT-18) | 1.2 | COVERED |
| AC-3.1 | 1.1 (TXT-8 R24, TXT-14); 2.1 (UNIT-3, UNIT-4); 2.2 (E2E-3) | 1.2, 2.4 | COVERED |
| AC-4.1 | 1.1 (TXT-8 R2, R18 to R22); 2.2 (E2E-5) | 1.2 | COVERED |
| AC-4.2 | 1.1 (TXT-11); 2.2 (E2E-5) | 1.2 | COVERED |
| AC-5.1 | 2.2 (E2E-4); 1.1 (TXT-6, see C1) | 1.2, 2.4 | COVERED |
| AC-6.1 | 1.1 (TXT-10) | 1.2 | COVERED |
| AC-6.2 | 1.1 (TXT-10, TXT-16); 2.2 (E2E-6) | 1.2 | COVERED |
| UB-1 | 1.1 (TXT-13, TXT-17); wave 1's unchanged `test_git_hooks_texts.py`, `test_setup_prompts_gitignore.py`, `test_framework_install_layout.py` | 1.2 | COVERED |
| UB-2 | 1.1 (TXT-4); 2.1 (UNIT-1, UNIT-2) | 1.2, 2.4 | COVERED |
| UB-3 | 1.1 (TXT-1); wave 1's unchanged `test_the_setup_prompts_ask_the_mode_once` (`RULE_6_KIRO`) | 1.2 | COVERED |
| UB-4 | 2.1's unchanged `get` and `marker` rows; unchanged `test/test_install_mode_texts.py`; F.1 step 4 | 2.4 | COVERED |
| UB-5 | wave 2's unchanged `test_git_hooks.py`, `test_setup_hooks.py`, `test_run_checks.py`, `test_run_tests.py`; F.1 step 4 | 2.4 | COVERED |

The E2E rows (E2E-1 to E2E-6) run in CI in both `installer-e2e` legs through F.1 step 6.

Verdict: CLEAN (0 A, 0 B); TEST-READY (25 COVERED, 0 GAP)
