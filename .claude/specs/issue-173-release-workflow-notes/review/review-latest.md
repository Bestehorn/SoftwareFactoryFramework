# Review — issue #173 design, latest

## Iteration 03 (2026-12-29) — READY: A=0, B=0 — design approved

| Lane | Verdict | A | B | C | D | File |
|---|---|---|---|---|---|---|
| best-practice | READY | 0 | 0 | 0 | 0 | best-practice/iteration-03.md |
| devops | READY | 0 | 0 | 0 | 0 | devops/iteration-03.md |
| test-architect | READY | 0 | 0 | 1 | 0 | test-architect/iteration-03.md |

The standards and security lanes were READY at iteration 02, and the delta only restates their C and D findings.
All B findings are resolved:
- P5 and O8: the draft's UTF-8 bytes go to `sys.stdout.buffer`, as measured by both lanes.

T12 (C) is applied with the tasks: "The draft" test fakes `draft_notes`, so no real checkout history is needed.

## Iteration 02 (2026-12-29) — NOT-READY: A=0, B=2

| Lane | Verdict | A | B | C | D | File |
|---|---|---|---|---|---|---|
| standards | READY | 0 | 0 | 1 | 2 | standards/iteration-02.md |
| test-architect | READY | 0 | 0 | 1 | 0 | test-architect/iteration-02.md |
| best-practice | NOT-READY | 0 | 1 | 0 | 1 | best-practice/iteration-02.md |
| security | READY | 0 | 0 | 1 | 0 | security/iteration-02.md |
| devops | NOT-READY | 0 | 1 | 0 | 1 | devops/iteration-02.md |

All iteration-01 findings are resolved. Two B findings share one root cause:

1. The draft is not UTF-8 (best-practice P5, devops O8, both measured). Python 3.14 on Windows writes a redirected
   standard output in cp1252. So a `—` in a subject reaches the tag as byte `0x97`, and the release body and the
   update issue show U+FFFD in its place. A character outside cp1252 makes `notes` raise instead. Fix by restating
   D4: `notes` writes the draft's UTF-8 bytes to `sys.stdout.buffer` with `\n` line ends, as
   `framework_update_issue._body_file` does. Add one Testing Strategy line that pins this with `capsysbinary`. This
   is P5's preferred form, and it needs nothing from the operator.

The C and D findings are fixed by restatement in the same pass:
- S9: create the token file through pathlib, as `test/forge/ephemeral.py` `_write_clone_credential` does.
- S10: name the `release_tags` arguments.
- S11: give `token_file` a return type.
- X5 and P6 (one cause): which workflow file a dispatch runs.
- T11: one unit test of `main`'s `publish --token-stdin` path, both functions monkeypatched.
- O9: say "not yet `completed`".

The scope is frozen.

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
