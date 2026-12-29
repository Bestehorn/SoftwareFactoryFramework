# Review — tasks iteration 01 (aggregate, light panel)

The design phase closed at iteration 04, approved as reviewed (decision log DL-006; that aggregate is in git history).

Lanes: spec-review-agent CLEAN (3 C, 1 D), test-architect TEST-READY (0 A, 0 B, 5 C; 20 COVERED, 0 GAP).

Combined A+B = 0 and TEST-READY, so the tasks are approved; the C/D findings are applied in ONE author pass without
another round (`spec-phase-review.md`):

- Wave run commands gain the suites that pin text their IMPL tasks rewrite (spec-review C1, merged: test-architect C1).
- Only 4.4 writes the check's module docstring, the call contract (spec-review C2).
- 5.5 also updates the USAGE and Exit status of `src/payload/scripts/framework_install.py` (spec-review C3).
- 2.4 cites D1, D2, D4 step 5, D6 (spec-review D1).
- 4.1's third release is a constant beside `FIXTURE_RELEASES`, which stays unchanged (test-architect C2).
- A row that passes a keyword the change adds asserts that the keyword exists first (test-architect C3).
- `test_rollback_moves_no_tag` and `test_verify_history_without_parent_or_lock` assert exit 0 first (test-architect C4).
- The AC-3.3 refusals include an upper-case hexadecimal `--merge` value (test-architect C5).
