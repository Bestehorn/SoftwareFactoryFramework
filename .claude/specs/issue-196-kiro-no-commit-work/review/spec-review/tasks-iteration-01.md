# Tasks review — iteration 01 (spec lane, tier M)

### C1 — 2.1's red list contradicts its passes-before list for KT14
Severity: C
Location: tasks.md § Wave 2, task 2.1
Defect: "Red: every KT row but KT13" counts KT14 as red, while "Passes before" lists KT14; today no `clients/kiro/` file
or `prompts/setup-kiro.txt` holds `pull request open — target CI green`, `local lock only` or
`python scripts/install_mode.py exclude <entry>`, and T6 keeps `worktree-install` out of them, so KT14 passes before
only if it does not assert its excluded cuts (the section, close-session's block), which are absent before wave 2.
Material-because: wave 2's red capture is audited against the task's red claim (`spec-phase-implement.md` § IMPLEMENT
step 1), and one of the two statements is false whichever way KT14 is written.
Proposed-edit: replace "Red: every KT row but KT13," with "Red: every KT row but KT13 and KT14,", and replace
"KT14 (no Kiro text holds a keyed phrase today)" with "KT14 (no Kiro text holds a keyed phrase today; it reads the
whole files and subtracts the section and close-session's block only where found)".

### C2 — F.1 commits the ledger rows before the push but not the map edit
Severity: C
Location: tasks.md § Final, F.1 steps 2 and 3
Defect: step 3 has the ledger rows "committed before the push"; step 2's C8 edit of `docs/forLLMConsumption.md` is
given no commit before step 7's one push, so read literally C8 stays in the working tree.
Material-because: C8 is the post-activity docs duty (design § C8, `post-activity.md` item 3), and an uncommitted edit
leaves the tree unclean at the PR (`keep-git-clean.md`).
Proposed-edit: in step 3 replace "committed before the push." with "committed, with step 2's map edit, before the
push."

### C3 — F.1 names no capture of the CI verdict that step 8's report cites
Severity: C
Location: tasks.md § Final, F.1 steps 7 and 8
Defect: step 8 has `evidence/REPORT.md` cite "the run", but no step writes the run's verdict to
`evidence/regress/ci-<run id>-<sha>.txt`, which `spec-phase-implement.md` § Batch boundary step 3 requires and the
#186 model's F.1 step 8 cites.
Material-because: `proportionality.md` § Evidence is test output: the CI verdict is a capture under `evidence/`, and
the report has none to point at.
Proposed-edit: in step 7, after "every job `success`," insert "its verdict captured to
`evidence/regress/ci-<run id>-<sha>.txt`,"; in step 8 replace "citing the captures and the run" with "citing the
captures and that file".

### D1 — 1.3 omits C1's help text
Severity: D
Location: tasks.md § Wave 1, task 1.3
Defect: design § C1 `_parser` says "Its help and the subcommand's help text name the Kiro roots"; 1.3 names only the
option.
Proposed-edit: replace "`_parser`'s `OPTION_CLIENT` on `worktree-install`;" with "`_parser`'s `OPTION_CLIENT` on
`worktree-install`, its help and the subcommand's help naming the Kiro roots;".

### D2 — F.1 step 5 runs the installer end-to-end suite twice
Severity: D
Location: tasks.md § Final, F.1 step 5
Defect: "both waves' commands" repeats `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` (the
last command of each wave) and the modules both waves name (`test/test_*_texts.py`, `test/test_layout.py`,
`test/test_framework_install_layout.py`, `test/test_framework_install_ci_job.py`).
Proposed-edit: replace "both waves' commands, green," with "every module of both waves' commands but the end-to-end
suite in one `run_tests.py` call, then the end-to-end suite once, green,".

READY — CLEAN (0 A, 0 B); 3 C, 2 D.
