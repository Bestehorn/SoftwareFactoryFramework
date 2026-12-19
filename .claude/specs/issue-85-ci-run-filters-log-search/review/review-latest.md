# Review — latest consolidation

## Iteration 1 (full panel, whole artefacts) — combined 1 A, 8 B

| Lane | Verdict |
|---|---|
| spec-review-agent | NOT-CLEAN (0 A, 2 B) |
| test-architect | NOT-CLEAN (1 A, 4 B), NOT-TEST-READY (GAP: AC-2.2, AC-3.4, AC-5.2, AC-7.2, UB-6) |
| standards-reviewer | NOT-CLEAN (0 A, 2 B) |
| best-practice-reviewer | CLEAN (5 C) |
| security-reviewer | CLEAN (1 C, 1 D) |
| devops-iac-reviewer | NOT-CLEAN (0 A, 1 B) — the same defect as standards B1 |

Surviving A/B (all pass the materiality gate: each names its criterion or failure class and carries an edit):

| Id | Finding | Source |
|---|---|---|
| A1 | AC-3.4's GitHub attribution oracle contradicts D7's forward-only cursor on unordered input | test-architect A1 (+ spec C6) |
| B1 | Rung 0 of `docs/ci-capacity-ladder.md` (read here on the installed wrapper) would name `ci runs` before promotion | spec B1 |
| B2 | one `cut` value hides a later bound behind `--max-runs`; make it a list | spec B2 |
| B3 | printed `status`/`event` checked on one run only; a case per D3 row | test-architect B1 |
| B4 | the cross-forge fixture never exercises `unretrievable`; add a 404 job | test-architect B2 |
| B5 | the docstring check cannot fail for codes/options already present; scope it to the new usage lines | test-architect B3 |
| B6 | UB-6 rows miss "before changing anything" at each rewritten site | test-architect B4 |
| B7 | new test module names match no `not_installed` pattern → installed as toolchain at promotion; rename `test_github_api_ci_contract.py`, `test_github_api_ci_group.py`, `test_gitlab_api_ci.py` | standards B1 = devops B1 (standards' names chosen: the package's module-coverage convention, spec D2) |
| B8 | `print_document` duplicates each package's `print_json` | standards B2 |

C/D (applied in the same author pass, never adding scope): spec C1–C7, D1–D2; test-architect C1–C4; standards C1;
best-practice C1–C5 (C2 and C5 as Residuals lines where joining/per-step logs would add a mechanism); security C1
(GitHub `read_log` also catches `http.client.HTTPException` and `OSError`, AC-4.5), D1; devops C1–C3 (C3: record
`.claude/commands/git-push.md`'s interim `call actions/list-workflow-runs-for-repo --query head_sha=<sha>` route as a
ledger row; no edit of that file here).

Rejected or downgraded: none.
