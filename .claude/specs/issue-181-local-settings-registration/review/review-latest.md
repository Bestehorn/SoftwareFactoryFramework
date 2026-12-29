# Review — design iteration 01 (consolidated)

Panel: standards, test-architect, best-practice, security, devops (lane files under `review/<lane>/iteration-01.md`).
Totals: 0 A, 11 B, 16 C. Verdict: NOT-CLEAN. Every finding is fixed by restating or removing text; none adds a
requirement.

## B — apply

| Id | Lane | Where | Fix (as the lane's Proposed-edit, unless noted) |
|---|---|---|---|
| S1 | standards | design § D2 CLI | usage line `... registration --local --no-commit  # record every entry (settings.local.json)` |
| S2 | standards | design § Operability | list every changed verdict; merged with O1 into one bullet |
| S3 | standards | decision log | orchestrator appends DL-007 (evidence re-pointed); not an author edit |
| X1 | security | requirements Glossary; design § D3 `_shared_file_registers` | framework entry = launcher in `args` or the dispatcher path `.claude/hooks/hooks.py`; `_is_framework_entry` keeps selecting compared entries (DL-009) |
| O1 | devops | design § Operability, § D5 | Part 12.1 sentence of `prompts/setup-claude.txt` restated in this change (DL-008), Operability bullet per S2+O1 |
| O2 | devops | design § Operability "Rollback" | rollback runs plain `--local` on this release first; after a downgrade, removed by hand |
| T1 | test-architect | design § Correctness Properties AC-1.1 | oracle derived from plain `registration_block()` via an `_as_no_commit` helper |
| T2 | test-architect | AC-1.1 vs UB-2 | whole-file `written == expected` oracle from `_local_settings_before` |
| T3 | test-architect | AC-4.1; § D3 error row | name the rows the file/command assertion covers; error row asserted separately (exit 2 + error text) |
| T4 | test-architect | UB-1 | add `{not json` and `[]` settings.json cases through selftest and `_main(CHECK_ARGV)` |
| T5 | test-architect | UB-2; § D1 `_is_no_commit_hook` | fixture: project hook ending `--no-commit` with no launcher survives both forms |

## C — apply (restatements and residuals only)

S4 (`hooks` object of `registration_block(...)`), S5 (`path.is_file()`), P1 (worktree exceptions + residual), P2
(global excludes fact + residual), P3 (AC-1.2 "no settings file other than", E2E step 3 names the `__pycache__`
exclusion), X2 (`_registration_line` WARNs in the Both case), X3 (residual: no dispatcher in a POSIX linked
worktree of a no-commit install), X4 (Security bullet restated + residual `disableAllHooks`), O3 (residual names
the CI unit row for AC-4.1's Windows clause), O4 (residual hand-offs to #177), T6 (E2E counts every event), T7
(E2E step 4 names its PATH), T8 (patched path outside `<project>/.claude/`), T9 (AC-3.2 asserts the doubled
report's own text), T10 (residual names both Windows CI gaps), T11 (AC-2.1 exit 0 beside `env`/`permissions`),
T12 (§ D3: a pasted copy beside the full form is AC-3.1's drift; its remedy is removing the copy by hand).

## Scope

Acceptance criteria are frozen. X1 and P3 restate a glossary entry and AC-1.2; O1 restates one existing operator
sentence the change would otherwise invalidate. No new requirement, mechanism or interface.
