# Test architect - design iteration 03 (delta), issue #95

U = `src/payload/test/test_framework_update_issue.py`, X = `test/test_framework_update_command_texts.py`.

## Resolution of iteration 02

| Finding | Verdict | Evidence (the text that now stands) |
|---|---|---|
| N1 (B) | RESOLVED | Testing Strategy, X bullet: "`work-issue.md` Step 1 names `take <X> --run-id`, the UPDATE section in place of Steps 3 to 7 and Step 8's landing, a returned PR re-claimed with `take <X> --run-id`, and Step 8's close-out on the branch `framework-update-<tag>`". Each clause stands in the D11 `work-issue.md` bullet ("Step 2 claims it with `python scripts/framework_update_issue.py take <X> --run-id <run id>`", "replaces Steps 3 to 7 and Step 8's landing (a returned PR is re-claimed with `take <X> --run-id <run id>`)", "Step 8's close-out, on the branch `framework-update-<tag>`"). Red first: `clients/claude/commands/work-issue.md` today names neither `framework-update` nor `take <X>`; its only re-claim is Step 8's `start-issue <X> --run-id <run id>`. Falsifiable: a bullet that drops the returned-PR clause, so Step 8's `start-issue` re-claim governs a returned update PR, fails the "re-claimed with `take <X> --run-id`" check. AC-4.9 is covered. |
| C1 (C) | RESOLVED | D9 step 2: "the stamp `%Y%m%dT%H%M%SZ` returned by the module function `utc_stamp()`, which the AC-3.1 to AC-3.3 oracle patches"; Correctness Properties AC-3.1 to AC-3.3: "with `utc_stamp` patched to a fixed stamp". The seam can be patched: U loads the script in-process (`load_script`, `Harness` calling `script.main(argv=...)`) and already replaces a module function on it (`install_clock` sets `NAME_NOW` `_now` through `monkeypatch.setattr(target=script, ...)`), so the TEST task can patch what IMPL provides before IMPL exists. |

## Coverage (changed rows only)

| Criterion | Test | Red first | Status |
|---|---|---|---|
| AC-3.1 to AC-3.3 | U `test_mode_opens_settings_pr_from_detached_worktree`, `test_mode_failure_leaves_no_worktree` (`utc_stamp` patched, pre-pushed branch: exit 1, branch commit unchanged, no worktree, no PR call); e2e step 6 | Y | COVERED |
| AC-4.7 | X `test_update_section_applies_the_release`, `test_update_merges_only_after_hold_check_and_issue_read` ("`delivery.verification`", "a return re-taken with `take`", "step 2's returned work"); the new `reverify` sentence of D11 item 7 removes none of those phrases | Y | COVERED |
| AC-4.9 | X `test_work_issue_takes_update_issue` (the four clauses above) | Y | COVERED (was GAP N1) |

Every other row stands as iteration 02 recorded it: 44 COVERED, 0 GAP of 44 criteria (requirements.md carries 44 `AC-`/`UB-` items).

## New findings

None. Changed text checked in this lens: the Testing Strategy X bullet (above); D7 `dequeue-pr <P> --reason '<why>'`, a known-limit sentence that no criterion and no test obligation reads; D9 step 2 `utc_stamp()` (above); D11 item 7's `reverify` route, which adds clean-up on that route, contradicts no AC-4.7 phrase the X oracle pins, and touches no end-to-end step; the last Residuals line, which names a limit and no criterion (requirements.md sets no criterion on quoting `update.source_url`); the AC-3.1 to AC-3.3 property, whose only change is the named seam.

Verdict: READY - CLEAN (0 A, 0 B); 0 C, 0 D; iteration-02: 1 B RESOLVED, 1 C RESOLVED, 0 NOT-RESOLVED; 44 COVERED, 0 GAP of 44 criteria.
