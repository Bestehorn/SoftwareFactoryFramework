# Test architect - tasks iteration 02 (delta), issue #95

## Resolution of iteration 01

| Lane, id | Text that now stands | Status |
|---|---|---|
| test B1 | Wave 1 green adds "`test/test_setup_prompts_hook_interpreter.py test/test_agent_rule_references.py test/test_toolchain_manifest.py test/test_setup_prompts_github_wrapper.py test/test_setup_prompts_gitlab_wrapper.py test/test_setup_prompts_gitignore.py test/test_github_wrapper_contract.py test/test_gitlab_wrapper_contract.py test/test_github_graphql_contract.py test/test_gitlab_graphql_contract.py`": all ten | RESOLVED |
| spec-review B1 | The same command. Each node id it proposed is inside one of these whole files. The four contract suites run offline (socket guards: `_refuse_connection` in both graphql suites and in `test_github_wrapper_contract.py`, `socket_guard` in `test_gitlab_wrapper_contract.py`), so running whole files adds no forge reach | RESOLVED |
| test C1 | T-1.1: "gains D2's four rows on both forge classes and asserts `hasattr(forge_class, row.method)` before the call". The row body binds `forge_class = getattr(script, FORGE_CLASSES[row.forge])` before `getattr(forge_class(runner=runner), row.method)`, so a missing method is red on the assertion | RESOLVED |
| spec-review D1 | T-1.1: "(AC-2.1, AC-2.4, AC-3.1, AC-3.5)" | RESOLVED |
| test D1 | Wave 2: "Their verdict is CI's `forge` and `forge-gitlab` jobs on the PR head" | RESOLVED |
| spec-review C1 | T-2.1: "with the machine setup and the bounded re-list written in the new module; `forge_framework_update.py` and the support module are not edited" | RESOLVED |
| spec-review C2 | Final checks: "are committed with the spec commit, referenced from `evidence/REPORT.md` and not re-added". The text names the commit. `git status --porcelain` in the worktree shows ` M docs/findings-ledger.md` and `?? .claude/specs/issue-95-framework-update-command/`, so the spec commit is still to come and comes before any push | RESOLVED |

## Paths in the wave-1 commands

All 23 files of the green command exist in the worktree: `test/` (20, Glob `test/test_*.py`) and
`src/payload/test/test_framework_update_check.py`, `src/hooks/tests/test_framework_update_line.py` and
`src/payload/test/test_framework_update_issue.py`. Two of the red command's files exist
(`test_framework_update_issue.py`, `src/hooks/tests/test_gate_filing.py`). The third,
`test/test_framework_update_command_texts.py`, is new and T-1.3 writes it. The wave-2 layout suites
(`test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py`) exist.

## New findings in the changed text

None. The edits added no acceptance-criterion id and no requirement. T-1.1's Validates line and the coverage table
already list AC-3.5, so the iteration-01 coverage table stands at 44 COVERED, 0 GAP.

Verdict: READY (0 A, 0 B); 0 C, 0 D; 7 of 7 RESOLVED; 44 COVERED, 0 GAP.
