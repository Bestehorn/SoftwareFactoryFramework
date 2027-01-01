# Test lane — tasks iteration 01, issue #196

## Checks

- Order and ownership: every AC-1.1 to AC-7.2 and UB-1 to UB-5 is in the `Validates:` of a TEST task. Each TEST task
  (1.1, 1.2; 2.1 to 2.3) comes before its pair in its wave, and the files of each wave are disjoint.
- Red on an assertion: the copied `run_main` catches `SystemExit` and returns its code, and `_parser` gives
  `worktree-install` no `--client` today. So each 1.1 row's first assertion, its exit status, is red with 2, and
  `require` is a `hasattr` assertion. The e2e records each child's status (`e2e_kiro_no_commit.run_step`; the sequence
  records failures and never raises). So KE2 and KE4 are red on the step's exit 2, and KE3 is red on the launcher's
  exit 0 (`KIRO_LAUNCHER` runs nothing without the worktree's dispatcher). TXT-9 is red on the issues `[195, 196]` that
  Rule 8's sentence names today, and TXT-18 is red on the changed `RULE_8_TEXT`.
- Guards: KT13 reads wave 1's file. The shipped descriptor holds `\\.gitignore`. No Kiro work text holds
  `worktree-install`, `END_STATE`, `LOCAL_LOCK_ONLY` or `EXCLUDE_COMMAND` (Grep: Rule 8 writes `exclude /<path>`).
  continue-work and 8A.5 each hold the committed `/goal` sentence once, so KT11 is red only on the missing clause.
- Commands: every path the commands name exists. Wave 1's globs hold every module that reads `install_mode.py`, except
  the forge modules, which CI's forge jobs run. The third command is the `installer-e2e` step and `E2E_COMMAND`, and
  `pytest.ini` `python_files = e2e_*.py` collects `e2e_kiro_worktree_install.py`.
- Removal: requirements § Superseded names `test_no_kiro_file_names_the_step` as no longer holding (DL-015), which is
  the spec removal `tests-must-not-fail.md` requires. Only it reads `KIRO_CLIENT`, `SETUP_KIRO`, `UB_5` and
  `STEP_NAME_BYTES`. `STEP_NAME` stays, because `test_a_teardown_keeps_todays_commands` also reads it.

## Findings

### C1 — Task 2.1 lists KT14 as both red and passing before
Severity: C
Location: tasks.md § Wave 2, task 2.1, "Red" and "Passes before"
Defect: "Red: every KT row but KT13" includes KT14, and "Passes before" names KT14 as well. KT14 reads the texts outside
the section and outside close-session's block. The wave rule says "a text pin asserts ... that its passage is found
before it reads a phrase", so KT14 asserts that both are found. Before 2.4 and 2.7 it is therefore red on the missing
passage.
Proposed-edit: delete "; KT14 (no Kiro text holds a keyed phrase today)" from 2.1's "Passes before".

### C2 — Two "Passes before" clauses name assertions inside rows that are red
Severity: C
Location: tasks.md task 1.1 "Passes before"; task 2.1 "Passes before"
Defect: KU7 is one test (design § Unit, KU7), and it is red on `--client claude` and `--client kiro`. Its refusal with
no `--client` and its `--client other` exit 2 therefore cannot show green in `evidence/red/wave-1.txt`, and if the row
loads with the new names required, they never run. KT12's shipped-descriptor assertion is likewise inside a row that is
red on Rule 8's missing clause. The wave rule says "Passes before marks a guard", and a guard is a whole row.
Proposed-edit: in 1.1, "KU7 parametrized by the `--client` value (none, `claude`, `kiro`, `other`), the none and
`other` cases loading with only `main` required. Passes before: KU7's none and `other` cases." This matches
`test_install_mode.py` `test_marker_takes_no_other_client`, which is its own row. In 2.1, delete "KT12's
shipped-descriptor assertion;" from "Passes before".

### C3 — Task 1.2's sequence never reads the worktree before it is removed
Severity: C
Location: tasks.md task 1.2, "the sequence steps 1 to 9"; design § End to end "The sequence", KE2, KE4
Defect: KE2 asserts that each placed path in the worktree holds "T's bytes", and KE4 that "the worktree held every
placed path before the removal". But steps 5 and 6 record only the status and the launch. Step 7 then removes the
worktree while the lazy world is being built, before any row runs, so neither assertion has data to read.
`e2e_worktree_install.py` records its "after" snapshot directly after the step.
Proposed-edit: in 1.2, "the sequence steps 1 to 9, with the bytes of every path the step printed as placed read from
the worktree right after step 4, through `run_step` in a module-scoped lazy world".

## Coverage

| Id | TEST task (rows) | Status |
|---|---|---|
| AC-1.1 | 1.1 (KU1, KU2), 1.2 (KE2) | COVERED |
| AC-1.2 | 1.1 (KU3, KU4, KU5) | COVERED |
| AC-1.3 | 1.1 (KU1, KU6) | COVERED |
| AC-1.4 | 1.1 (KU2), 1.2 (KE2) | COVERED |
| AC-1.5 | 1.1 (KU7) | COVERED |
| AC-2.1 | 1.2 (KE2, KE4), 2.1 (KT5) | COVERED |
| AC-2.2 | 1.2 (KE2), 2.1 (KT5) | COVERED |
| AC-2.3 | 1.2 (KE2, KE3) | COVERED |
| AC-2.4 | 1.1 (KU1), 1.2 (KE2) | COVERED |
| AC-2.5 | 2.1 (KT5, KT7) | COVERED |
| AC-2.6 | 1.2 (KE4) | COVERED |
| AC-2.7 | 2.1 (KT6) | COVERED |
| AC-2.8 | 2.1 (KT5, KT7) | COVERED |
| AC-3.1 | 2.1 (KT1) | COVERED |
| AC-3.2 | 2.1 (KT1) | COVERED |
| AC-3.3 | 2.1 (KT2) | COVERED |
| AC-3.4 | 2.1 (KT1) | COVERED |
| AC-3.5 | 2.1 (KT1) | COVERED |
| AC-3.6 | 2.1 (KT1) | COVERED |
| AC-4.1 | 2.1 (KT3, KT4) | COVERED |
| AC-4.2 | 2.1 (KT3) | COVERED |
| AC-4.3 | 2.1 (KT3) | COVERED |
| AC-4.4 | 2.1 (KT3) | COVERED |
| AC-4.5 | 2.1 (KT4) | COVERED |
| AC-5.1 | 2.1 (KT10) | COVERED |
| AC-5.2 | 2.1 (KT8) | COVERED |
| AC-5.3 | 2.1 (KT9) | COVERED |
| AC-5.4 | 2.1 (KT10) | COVERED |
| AC-5.5 | 2.1 (KT9) | COVERED |
| AC-5.6 | 2.1 (KT10) | COVERED |
| AC-5.7 | 2.1 (KT10) | COVERED |
| AC-5.8 | 2.1 (KT10, KT11) | COVERED |
| AC-6.1 | 2.1 (KT1, KT4, KT7) | COVERED |
| AC-6.2 | 2.1 (KT7, KT10) | COVERED |
| AC-6.3 | 2.1 (KT10) | COVERED |
| AC-6.4 | 2.1 (KT12), 2.2 (TXT-18) | COVERED |
| AC-6.5 | 2.2 (TXT-9, TXT-18) | COVERED |
| AC-7.1 | 1.2 (KE1 to KE4), 2.1 (KT13) | COVERED |
| AC-7.2 | 1.2, 2.1 (KT13); F.1 step 7 (the job's verdict) | COVERED |
| UB-1 | 2.1 (KT6, KT11, KT12, KT14), 2.2 (TXT-17); guards in wave 2's commands | COVERED |
| UB-2 | 1.2 (KE1) | COVERED |
| UB-3 | 1.1 (KU7), 2.3 (the Claude rows kept); `test_install_mode_worktree.py` guard; F.1 step 6 | COVERED |
| UB-4 | 2.1 (KT5, the claim-gate rows); F.1 step 6 | COVERED |
| UB-5 | 2.2 (TXT-7, TXT-8, `SKIP_ISSUES` kept) | COVERED |

Verdict: TEST-READY — CLEAN (0 A, 0 B); 3 C, 0 D; 44 covered, 0 gap.
