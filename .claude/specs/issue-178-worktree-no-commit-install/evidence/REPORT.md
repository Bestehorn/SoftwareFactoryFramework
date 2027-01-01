# Evidence report — issue #178: carry a no-commit install into each issue worktree

This is a tier M change, delivered as PR 225.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the step and the end-to-end check | 1.1–1.3 | `red/wave-1.txt`: 29 failed, 408 passed (unit); 232 passed (layout and hooks); 5 failed, 48 passed (installer e2e) | `green/wave-1.txt`: 437, 232 and 53 passed; `mypy` clean |
| 2 — the flow texts, the setup prompt and the map | 2.1–2.5 | `red/wave-2.txt`: 21 failed, 1509 passed | `green/wave-2.txt`: 1530 passed; `mypy` clean |
| Verification rework (DL-030) | the AC-4.1 rows | the survivors in `verify-iteration-01.md` | `green/rework-1.txt`: 39 passed; lint and types clean |
| Final, before the merge of the trunk | F.1 | — | `green/final.txt`: 437, 232, 53 and 1530 passed; lint, types and security clean |
| Final, on the merged head (DL-032) | F.1 | — | `green/final-merged.txt`: 474, 232, 53 and 1566 passed; `CHECK SUMMARY - 5 passed, 0 failed` |
| The diff review's fixes (DL-034) | F.1 | the four B of `review/review-latest.md` | `green/diff-review-fixes.txt`: 474, 232, 53 and 1566 passed; `CHECK SUMMARY - 5 passed, 0 failed` |

Wave 1's layout and hooks command was green in the red run as planned: its rows pin behaviour that already held.
The merged head's unit and text counts grow because the merge brings in #172's new rows.

## CI verdict

Run 53116465067 on d55bf3d, the head with the diff review's fixes, concluded `success` with all ten jobs green and
the same counts as the run below (the Windows leg in 92.86 s, the forge job in 606.55 s); `e2e_worktree_install.py`
passed its five rows on both legs.

Run 53108784789 on e9720d7 concluded `success`, with all ten jobs green:

| Job | Result |
|---|---|
| verify (tests) | 11,602 passed, plus 1,273 in the second group |
| forge | 58 passed |
| forge-gitlab | 51 passed |
| e2e | 3 passed |
| installer-e2e (Windows) | 53 passed, `e2e_worktree_install.py` among them |
| installer-e2e (Ubuntu) | 53 passed, `e2e_worktree_install.py` among them |

No job reported a skipped test. The end-to-end check `e2e_worktree_install.py` passed all five of its rows on both
legs. Run 53091400161 on 3eef1da, the head the second verification ran on, also concluded `success` with all ten jobs
green. `ci-verdict.txt` quotes both runs.

## Verification

- `review/adversarial-verifier/verify-iteration-01.md`: REFUTED on AC-4.1 (DL-030). Failure-path lines of
  `install_mode.py` that this change added were unexecuted in the CI coverage. The rework added unit rows that run each
  of them and assert that the message names its path and error. Survivor 01-04 is an equivalent mutant: R8 still
  refuses a tracked path.
- `review/adversarial-verifier/verify-iteration-02.md`: **VERIFIED** on 3eef1da (DL-031), with no refuted id. Its two
  survivors, 02-26 and 02-46, are equivalent mutants.
- After the verification, the trunk's #172 was merged in (cedd96b, DL-032). The conflicts were in
  `docs/forLLMConsumption.md`, `prompts/setup-claude.txt` and `test/test_companion_texts.py`, and each was resolved
  line by line.
  - Rule 8's "not yet available" sentence now names only #183, because #172 shipped.
  - `STILL_NOT_AVAILABLE` narrows to `("#183",)`.
  - The merge adds no behaviour of this change. The merged-head capture and run 53108784789 re-prove it.
- The delta review of the implemented diff (DL-033, `review/review-latest.md`): security, devops, best-practice and
  test-architect CLEAN; spec-review and standards 2 B each, all fixed in d55bf3d (DL-034). The teardown clauses now
  say the no-commit mode keeps the worktree where #172's session keeps it, and the failure path quotes its error in
  the `AWAITING_USER` line, because the no-commit wrapper refuses `comment-issue`.

## Residuals

Each line of requirements § Residuals and design § Residuals is routed as follows:
- The stage-1 spec directory that a plain `git worktree remove` deletes went to #172, as a comment while it was open.
- These went to findings-ledger rows (subject "worktree no-commit install"):
  - the local settings file kept when the root is not user-owned;
  - the macOS and Linux temp residue;
  - a worktree session's missing docs and marker;
  - the Windows deny-rule anchor;
  - a branch tracking `.claude/agents`;
  - the refusal that recurs for every issue;
  - R8's reliance on `check-ignore` honouring a `!` re-include;
  - the diff review's test-architect C1: no committed row reads a refusal from the script's real standard error.
- The promotion that installs `src/payload/test/test_install_mode*.py` in `test/` is already the row from #177's
  devops review, so no second row was written.
