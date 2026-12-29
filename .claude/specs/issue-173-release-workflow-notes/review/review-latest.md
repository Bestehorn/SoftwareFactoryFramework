# Review — issue #173 design, latest

## Iteration 01 (2026-12-29) — NOT-READY: A=0, B=9

| Lane | Verdict | A | B | C | D | File |
|---|---|---|---|---|---|---|
| standards | NOT-READY | 0 | 1 | 6 | 1 | standards/iteration-01.md |
| test-architect | NOT-READY | 0 | 5 | 4 | 1 | test-architect/iteration-01.md |
| best-practice | NOT-READY | 0 | 1 | 2 | 1 | best-practice/iteration-01.md |
| security | NOT-READY | 0 | 1 | 2 | 1 | security/iteration-01.md |
| devops | NOT-READY | 0 | 1 | 5 | 1 | devops/iteration-01.md |

Nine B findings, four root causes:

1. The token file can land in the operator's real `credentials/` (security X1; devops O6 is the same cause at C).
   D8 binds the token file to the tool's own root, and its `finally` can remove a file this run did not create. Fix
   by restating D8: a context manager that creates the file only where none exists, removes only what it created, and
   takes its root as a parameter. The tests use `tmp_path` and assert that an existing file is left unchanged.
2. The tag filter misses names that contain `/` (best-practice P1). Fix by restating D9 and its static test with
   `v**`, and supersede DL-012.
3. The test plan has gaps and misplaced tests (test-architect T1 to T5, standards S1):
   - T1: the step's tag value.
   - T2: no forge case for a tag without a trunk run.
   - T3: no contract row that contradicts git.
   - T4: UB-3 counts only step names.
   - T5: UB-5 omits `ci.yml`'s permissions and concurrency.
   - S1: the contract-line tests belong in `src/payload/test/test_framework_update_issue.py`.

   Fix by restating the test plan. Each test pins an existing criterion.
4. The release procedure names no shell (devops O1). PowerShell 5.1's `>` writes UTF-16. Fix by restating D11: the
   procedure runs from Git Bash.

The C and D findings are fixed in the same pass where the fix is a restatement. Otherwise they go to
`## Residuals`. The scope is frozen: no finding adds a requirement, a mechanism or a command.
