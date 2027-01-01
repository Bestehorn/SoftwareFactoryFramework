# Review — implemented diff, iteration 01 (delta, consolidated)

Diff origin/main 397ac99...3347aab, spec directory excluded; VERIFY's one delta pass after the verifier (DL-033).
Lanes: security, devops, best-practice and test-architect CLEAN; spec-review and standards NOT-CLEAN (0 A, 2 B each).

## A and B (fixed in one pass, DL-034)

- spec-review B1 (AC-7.1): the close-out, close-session Step 6 and MERGE_CLEANUP step 2 said the no-commit removal
  runs there, against #172's texts, which keep the worktree at those steps. Each clause now says the mode keeps the
  worktree at that step and names where a no-commit removal runs.
- spec-review B2 (AC-4.2): the failure path quoted its standard error on the issue, which the no-commit wrapper refuses
  (`comment-issue`). It now quotes it in the `AWAITING_USER` line, never on the issue.
- standards B1: named arguments for `re.escape(pattern=...)`, `.filter(condition=...)` and
  `os.path.normcase(s=...)` in `test_install_mode_worktree.py`.
- standards B2: `Path.samefile(other_path=...)` in `test_the_step_makes_no_link`.

## C and D

- Applied: spec-review C1 (the failure paths no longer remove "as" a teardown the mode does not run); standards C1
  (`path.lstat()` in `e2e_worktree_install.py` `link_state`); standards D1 (`max_size=MEMBERS_MAX_SIZE`).
- Declined: standards D2 (DL-034).
- test-architect C1 (no committed row reads a refusal from the script's real standard error): a ledger row, being
  outside the frozen scope.

Verdict: the fixes are re-captured in `evidence/green/diff-review-fixes.txt` and go out in one push; the PR's CI on
that head decides the merge.
