# Adversarial verification, round 4 (confirming): issue #98, tier S, wave 1

Verdict: VERIFIED

**Scope of the verdict.** It covers the change under test at HEAD `59e139930a576eeda5d70c5c7b0fa845965cf2c9`. The
whole-suite verdict is not part of it: that is the CI run on the pushed SHA, and none exists yet.

**What changed since round 3.** `git diff --stat dc5759f..HEAD -- clients/ src/ scripts/ .kiro/` is empty. Only
`test/test_selection_dependencies.py` (149 presence rows plus 2 absence rows) and spec artefacts changed. Rounds 1 to
3 are in `evidence/verify-01-refuted.md`, `verify-02-refuted.md` and `verify-03-refuted.md`.

**How the runs were made.** Every test ran in the worktree with the venv active, as
`python scripts/run_tests.py test/test_selection_dependencies.py -o addopts=`. Each mutation was restored with
`git checkout HEAD -- clients/`, and `git status --porcelain` printed nothing after every restore.

## Claims, commands, results

| Claim | Command / mutation | Result |
|---|---|---|
| Whole suite green | `github_wrapper.py ci runs --sha 59e1399…` gives `"runs": []`; `git branch -r --contains 59e1399` lists nothing | NOT GRADED: there is no CI run, so the verdict will be the CI run on the pushed SHA. I ran no local full suite |
| M0: the tests fail without T2 | revert the six `clients/` files to `2b71452` | FAILED-TO-REFUTE: `129 failed, 22 passed`. The only UB rows that fail are the 4 rows on SELECT's new GitLab sentence; both absence rows pass on the base |
| Each phrase occurs once in its section | a disposable probe (in `tmp/`, deleted after use) counted matches for all 149 rows in their folded sections | FAILED-TO-REFUTE: every count is exactly 1 |
| F7, F8 and F9 are closed | NEG-2 replayed exactly as in round 3 (12 edits) | FAILED-TO-REFUTE: `12 failed, 139 passed`. Each edit fails its own row (list below) |
| F8 and F10 are closed | NEG-3 replayed exactly as in round 3 (4 edits) | FAILED-TO-REFUTE: `5 failed, 146 passed`. The forge-label swap fails two rows; each other edit fails one |
| Fresh single-word inversions are caught | FR-1: Kiro verdict "an open blocked-by dependency" → "a closed…". FR-2: Step 1 "X: stop with" → "X: continue with". FR-3: Kiro `auto-work.md` "is not claimed" → "is claimed" | FAILED-TO-REFUTE: `3 failed, 148 passed`, one row each. A fourth edit in the same run, the residual demonstration R2, failed no row |
| Red capture failed for the right reason | `red_for_right_reason.py evidence/red/wave-1.txt` | FAILED-TO-REFUTE: `OK`, exit 0; M0 reproduces 129/22 |
| Affected tests green | the eight files of `affected.txt` | FAILED-TO-REFUTE: `710 passed` |
| No vacuous tests | read the test diff and the test file | FAILED-TO-REFUTE: no skip, xfail or deselect. The extended rows replace the shorter ones (`IN_RANK_ORDER`, `CALL_BLOCKED_BY`, `CALL_ISSUE_LINKS`, `IS_BLOCKED_BY`, `LINK_TYPE_FILTER`, `PHASE_ABANDONED`), and each replacement contains the old phrase |
| UB-4 | the changed paths since round 3 | FAILED-TO-REFUTE: nothing changed under `clients/`, `src/`, `scripts/` or `.kiro/`; round 1's check against `config/toolchain.json` still holds |

**The NEG-2 rows that failed:**
- Step 1: `If one of them is open`.
- Claude `auto-work.md` and `issues-work.md`: `A named issue with an open blocked-by dependency`.
- Kiro `auto-work.md`: `that has an open blocked-by dependency`.
- Both SELECTs: `no other issue's edges are read`.
- Claude SELECT and Step 1: ``the links whose `link_type` is `is_blocked_by` ``.
- Both DONE sections: `a candidate skipped for an open blocker`.
- Claude item 1: `a candidate it skips for an open blocker`.
- `issues-work.md` lifecycle: `a candidate SELECT skips for an open blocker`.

**The NEG-3 rows that failed:**
- Claude SELECT: `Then read, in rank order`.
- Kiro SELECT: ``(GitHub `call issues/list-dependencies-blocked-by`` and ``GitLab `call plan#list-all-issue-links``.
- Step 1: ``and record `Phase: ABANDONED` ``.
- Claude verdict: `an open blocked-by dependency, or a`.

**Correction to round 3.** That report said NEG-2 made inversions "at 13 sites". Its diff has 12 edits, and the
replay above is those 12.

## Findings

None open. F1 to F10 are closed by the runs above: F1 to F3 since round 2, F4 to F6 since round 3, F7 to F10 here.

## Residuals (not findings; no work owed by this change)

- **R1.** A negating word inserted directly before a pinned phrase, for example "Never" before a pinned rule. Presence
  tests cannot close this class. It was left ungraded on purpose (coordinator, round 4).
- **R2.** A word that no row covers, whose rule a pinned phrase in the same sentence restates. The probe lists three:
  - DONE's "issue it can take". The pinned colon clause and `DONE is reached when only such issues remain` restate
    it. Demonstrated in the fresh run: changing it to "cannot take" failed no row.
  - SELECT's UB-3 premise "a tracking parent there is assigned to the operator". It is restated by
    `step 1's assignee discard keeps it out`.
  - The Kiro wording "An issue the operator names". It is restated by `names in the invoking message`.

  Every other added word no row covers is punctuation, a connector, a `<n>`/`<X>` placeholder, or SELECT's
  "in the same" (the `DL-NNN` entry for the choice, which is not an AC clause).

## Tree

All mutations were restored. After the last restore, `git -C <WORKTREE> status --porcelain` printed nothing. The
probe and the five captures in the main checkout's `tmp/` were deleted. This report is the only file I wrote in the
worktree.

VERIFIED
