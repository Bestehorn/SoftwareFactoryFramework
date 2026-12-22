# Adversarial verification, round 2: issue #98, tier S, wave 1

Verdict: REFUTED

HEAD is `e592085a8921a9a7e4f073d2f983f28210f8ec47`. Since `dc5759f`, only `test/test_selection_dependencies.py` (now 66 rows) and spec
artefacts have changed; `git diff --stat dc5759f..HEAD -- clients/ src/ scripts/ .kiro/` is empty. Round 1 is in
`evidence/verify-01-refuted.md`.

Every test ran with the venv active, as `python scripts/run_tests.py <files> -o addopts=`, in the worktree. Each
mutation was restored with `git checkout HEAD -- clients/`, and `git status --porcelain` printed nothing after
every restore.

## Claims, commands, results

| Claim | Command / mutation | Result |
|---|---|---|
| Whole suite green | `github_wrapper.py ci runs --sha e592085…` → `"runs": []`; `git branch -r --contains e592085` lists nothing | NOT GRADED. The branch is not pushed, so the verdict will be the CI run on the pushed SHA; I ran no local full suite |
| M0: the wave's tests fail without T2 | `git checkout 2b71452 --` the six `clients/` files | FAILED-TO-REFUTE: `58 failed, 8 passed`. All 15 new rows fail, so none is satisfied by base text. The 8 rows that pass are UB rows |
| F1 closed: the AC-3 row is bound to its clause | M3, as in round 1: delete `, and one with an open sub-issue, recording it there as a tracking parent` from both SELECTs | FAILED-TO-REFUTE: `2 failed, 64 passed`. The two failures are the AC-3 `recording it there as a tracking parent` rows of the two orchestrators |
| F2 and F3 closed | M4, as in round 1, Claude SELECT: delete `in rank order and`, the blocked-by and issue-links `--path …=<…>`, and `` (GitLab `opened`) ``. Step 1: delete `` (`state` `open`, GitLab `opened`) `` and `` — and record `Phase: ABANDONED` `` | FAILED-TO-REFUTE: `6 failed, 60 passed`, one row for each deleted clause |
| The new rows hold for Kiro, for sub-issues, and against a parameter swap | M5 (new), Kiro SELECT: delete `in rank order and`, the sub-issues `--path`, and `` (GitLab `opened`) ``. Step 1: blocked-by `issue_number=` → `issue_iid=`, and delete the sub-issues `--path` | FAILED-TO-REFUTE: `5 failed, 61 passed`. The swap fails the `list-dependencies-blocked-by --path issue_number=` row, so binding each parameter to its record works |
| The remaining AC-1, AC-4 and UB-3 clauses are pinned | M6 (new): delete the clauses listed under F4 to F6 below | **REFUTED (F4, F5, F6)**: `66 passed`, exit 0 |
| The new rows are not vacuous | Grep of `clients/` for each new phrase; read the test diff | FAILED-TO-REFUTE. Within its section, each new phrase occurs only once. The other `Phase: ABANDONED` occurrences (orchestrators 241/789, auto-work 186) lie outside Step 1. No skip, xfail or deselect; `pyproject.toml` excludes nothing |
| The red capture failed for the right reason | `red_for_right_reason.py evidence/red/wave-1.txt`, and Grep of that capture | FAILED-TO-REFUTE: `OK`, exit 0. The capture shows `58 failed, 8 passed`, every failure an `AssertionError … does not name` with no collection or import error; M0 reproduces it |
| Affected tests green | the eight files of `affected.txt` | FAILED-TO-REFUTE: `625 passed`, exit 0 |
| UB-4 | the changed paths, compared with the keys of `config/toolchain.json` | FAILED-TO-REFUTE. Nothing changed under `clients/`, `src/`, `scripts/` or `.kiro/` since round 1; round 1's check of the `clients/` files still holds |

## Findings

Round 1 did not raise F4 to F6. They are the same kind as F2: an AC clause that no row pins. M6 found them in
text unchanged since `dc5759f`.

- **F4 (medium; AC-4 via AC-1).** Step 1's GitLab filter has no Step 1 row: ", the links whose `link_type` is
  `is_blocked_by`" (`work-issue.md` Step 1). AC-4 says Step 1 reads "as AC-1 reads a candidate", and AC-1
  counts only `is_blocked_by` links. Without the filter, `/work-issue` on GitLab treats a `relates_to` or `blocks`
  link to an open issue as a blocker and refuses X. SELECT has an `is_blocked_by` row; Step 1 has none. M6
  deleted the filter and the result was `66 passed`.
  To pass: add a Step 1 row `` `link_type` is `is_blocked_by` `` that fails under M6.
- **F5 (medium; AC-1 and UB-3).** Nothing pins that only GitHub reads sub-issues:
  - "on GitHub," before "its sub-issues", in the Claude SELECT and in Step 1;
  - SELECT's sentence "GitLab reads no hierarchy: a tracking parent there is assigned to the operator, so step 1's
    assignee discard keeps it out".

  UB-3 says "On GitLab no hierarchy is read", and `issues/list-sub-issues` exists only in
  `src/payload/scripts/github_api/families/issues.py`, not in the GitLab families. M6 deleted all three and the
  result was `66 passed`.
  To pass: add rows `on GitHub, its sub-issues` in each SELECT and in Step 1, and `GitLab reads no hierarchy` in
  each SELECT, each failing under M6.
- **F6 (low; AC-4).** "read as SELECT reads a candidate" has no row in any of the three named-issue paths (Claude
  `auto-work.md`, Kiro `auto-work.md`, `issues-work.md`). This clause is what makes those paths read native edges
  (AC-4: "read as AC-1 reads a candidate"). M6 deleted it from all three and the result was `66 passed`.
  To pass: add a row `read as SELECT reads a candidate` to each named-issue path, failing under M6.

F1, F2 and F3 are closed: the M3, M4 and M5 runs above are the evidence. The instruction text still says what
AC-1 to AC-4 require (round 1's substance audit; `clients/` is unchanged). The refutation is about AC-5 and
step 5 (coverage of the change) only.

## Tree

All mutations were restored. After the last restore, `git -C <WORKTREE> status --porcelain` printed nothing. The one
temporary capture (`tmp/verify98-m0.txt` in the main checkout) has been deleted. This report is the only file
written in the worktree.

REFUTED F4 F5 F6
