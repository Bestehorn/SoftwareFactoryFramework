# Test lane — design iteration 01, issue #196

### A1 — The KT module cannot import: helpers loaded by path without a `sys.modules` entry
Severity: A
Location: design.md § Testing strategy, Text pins "Loading"; § End to end "The world"
Defect: `test/test_no_commit_work_texts.py` defines frozen dataclasses (`Cut`, `Section`, `Row`) under `from __future__ import annotations`; `dataclasses._is_type` reads `sys.modules.get(cls.__module__).__dict__`, so a by-path load without registration raises `AttributeError: 'NoneType' object has no attribute '__dict__'` at `class Cut` (run here: `spec_from_file_location` + `exec_module`, Python 3.14.2, exit 1). `test/test_kiro_no_commit_texts.py` (`DivergingStep`, `ReviewedText`) and `e2e_kiro_no_commit.py` (`Step`, `World`) are built the same way and the design does not say they are registered.
Material-because: AC-2.1, AC-2.2, AC-2.5, AC-2.7, AC-2.8, AC-3.1 to AC-6.4, UB-1: every KT row errors at collection, red on import and never green.
Proposed-edit: replace "is loaded by path, without a `sys.modules` entry," with "is loaded by path once per process and kept in `sys.modules` under a key of this module's own, as `test/test_kiro_no_commit_texts.py` `_load_helpers` loads its helpers,"; add the same clause after "`test/test_kiro_no_commit_texts.py` is loaded by path" and after the e2e's "loaded by path under a module name of its own".

### B1 — Six KT phrase groups contradict the statements written for them
Severity: B
Location: design.md § C2 (PREPARE step 2; table rows Remote Sync 1c, SELECT, PR step 6), § C4 (Non-negotiable 3, Exit 2); KT1, KT2, KT5, KT7, KT9, KT10
Defect: The design says each statement carries the phrases its pin reads, but as written: KT1's "ledger row" matches neither "findings-ledger row" nor "ledger rows" (`_phrase_re` refuses a `-` before, a word character after); KT2 needs one sentence in order, C2 SELECT spreads it over three sentences in reverse order, C4 NN3 over four; KT5's one sentence is split at "as its own command. This comes before"; KT7 on exit 2 needs "remote branch where one exists" and "pushes nothing", absent from C4 Exit 2; KT9 reads "leaving out every pipeline", C2 writes "leaves out"; KT10 reads `END_STATE` in the section, which no C2 row states.
Material-because: AC-2.2, AC-2.8, AC-3.3, AC-3.5, AC-5.3, AC-5.4: built as designed these rows stay red at the wave's green run, and `tests-must-not-fail.md` forbids relaxing them.
Proposed-edit: C2 Remote Sync 1c: "...becomes a ledger row of the findings ledger."; C2 SELECT and C4 NN3, one sentence: "The claim is the local lock only: step 4 runs no claim verb, steps 1 and 3 take no issue whose `.locks/issue-<N>.lock` exists, whatever its owner's state, and SELECT takes no `framework-update` issue and runs no `framework_update_issue.py take`."; C2 PREPARE: "...from the session's directory, as its own command, before any other command runs in the worktree (step 3's venv included) and before any delegate is dispatched for it."; C4 Exit 2: "An ambiguous issue keeps its worktree, branch, remote branch where one exists and lock, and pushes nothing (Resolution 2)."; C2 PR step 6: "leaves out" -> "leaving out", and "the end-state row" -> "the end-state row `pull request open — target CI green`".

### B2 — KT8 and KT10 skip the clauses that decide what reaches the target
Severity: B
Location: design.md § Testing strategy KT8, KT10
Defect: KT8 pins neither "no push and no pull request" nor the `AWAITING_USER` line, so a text that pushes on `required` passes; KT10 pins none of QUEUE, HAND_OFF, MERGE_CLEANUP, RESOLVE nor the sibling clause, so a text that runs MERGE_CLEANUP's removal or holds the push for a sibling's pull request passes.
Material-because: AC-5.2 and AC-5.6 are untested in those clauses.
Proposed-edit: KT8 adds "first pushed", "no push and no pull request", `AWAITING_USER`; KT10's section phrases add "QUEUE", "HAND_OFF", "MERGE_CLEANUP", "RESOLVE", "sibling branch" (each already in the C2 row it pins).

### C1 — KU1 compares only below the Kiro roots
Severity: C. Location: KU1. A carry outside them (`.kiro/agents/`, `credentials/`) passes the property; AC-1.1's "no other file" rests on KU2/KE2 alone. Edit: "the worktree's untracked files are exactly `kiro_carried_paths`, each with the main checkout's bytes; standard output is `placed <path>` per path in plan order, then `installed <worktree>`", as #178's U1 asserts.

### C2 — KE4 is green on an unpopulated worktree
Severity: C. Location: KE4. With the step refused (before C1) KE4 passes. Edit: KE4 first asserts the step exited 0 and the worktree held every placed path before the removal.

### C3 — Clause phrases missing
Severity: C. KT5 failure path adds "no other command", "no delegate", "not on the issue" (AC-2.5); KT6 adds "not run" (AC-2.7); KT12 adds "without" (AC-6.4); KT10's close-session rows add `kept for open PR #<n>`, `kept: disclosure stop, no pull request` (AC-5.7).

### C4 — UB-1 names no pin of the committed Kiro wording
Severity: C. KT14 catches an unkeyed phrase, not a deleted committed one; TXT-17 reads setup-kiro 8.37, 9.4, Part 2.3. Edit: UB-1 row adds "`test/test_selection_dependencies.py`, `test/test_remote_sync_texts.py`, `test/test_kiro_hook_commands.py` unchanged and green", as UB-3's row does.

### D1 — UB-5 row: add TXT-8 (R16, R17, R27 name #196), the pin that keeps the rows.

## Coverage

| Id | Tests | Covered |
|---|---|---|
| AC-1.1 | KU1 (property), KU2, KE2 | yes |
| AC-1.2 | KU3, KU4, KU5 | yes |
| AC-1.3 | KU1, KU6, KE2 | yes |
| AC-1.4 | KU2, KE2 | yes |
| AC-1.5 | KU7 | yes |
| AC-2.1 | KT5, KE2, KE4 | no (A1) |
| AC-2.2 | KT5 | no (A1, B1) |
| AC-2.3 | KE2, KE3 | yes |
| AC-2.4 | KU1, KE2 | yes |
| AC-2.5 | KT5 | no (A1) |
| AC-2.6 | KE4 | yes (C2) |
| AC-2.7 | KT6 | no (A1) |
| AC-2.8 | KT7 | no (A1, B1) |
| AC-3.1 | KT1 | no (A1) |
| AC-3.2 | KT1 | no (A1) |
| AC-3.3 | KT2 | no (A1, B1) |
| AC-3.4 | KT1 | no (A1) |
| AC-3.5 | KT1 | no (A1, B1) |
| AC-3.6 | KT1 | no (A1) |
| AC-4.1 | KT3, KT4 | no (A1) |
| AC-4.2 | KT3 | no (A1) |
| AC-4.3 | KT3 | no (A1) |
| AC-4.4 | KT3 | no (A1) |
| AC-4.5 | KT4 | no (A1) |
| AC-5.1 | KT10 | no (A1) |
| AC-5.2 | KT8 | no (A1, B2) |
| AC-5.3 | KT9 | no (A1, B1) |
| AC-5.4 | KT10 | no (A1, B1) |
| AC-5.5 | KT9 | no (A1) |
| AC-5.6 | KT10 | no (A1, B2) |
| AC-5.7 | KT10 | no (A1) |
| AC-5.8 | KT10, KT11 | no (A1) |
| AC-6.1 | KT1, KT4, KT7 | no (A1) |
| AC-6.2 | KT7, KT10 | no (A1) |
| AC-6.3 | KT10 | no (A1) |
| AC-6.4 | KT12 | no (A1) |
| AC-6.5 | TXT-9, TXT-18 (changed) | yes |
| AC-7.1 | KE1 to KE4 | yes, with A1's e2e loader clause |
| AC-7.2 | KT13; `test_framework_install_ci_job.py` job pin; `installer-e2e` verdict | yes |
| UB-1 | KT11, KT12, KT14 | no (A1) |
| UB-2 | KE1 | yes |
| UB-3 | KU7; `test_install_mode_worktree.py` unchanged | yes |
| UB-4 | KT5 claim-gate rows; `src/hooks/tests/` unchanged | yes |
| UB-5 | TXT-7, TXT-8 | yes |

Verdict: NOT-READY — NOT-CLEAN (1 A, 2 B); 4 C, 1 D; 15 covered, 29 gap (all gaps close with A1, B1, B2).
