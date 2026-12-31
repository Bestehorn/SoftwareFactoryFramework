# DevOps / IaC review — design iteration 03 (issue #174, delta e53e94d..15b34f5)

## Iteration-02 findings

- O8 resolved. Measured on git 2.53.0.windows.2 in scratch repositories, since deleted:
  - `git rev-parse -q --verify MERGE_HEAD` exits 1 before a merge and 0 during a stopped one. D7 step 3's probe
    therefore sees D9's hand merge. The refusal comes before step 4's `target.json` and before step 6's add, so another
    session's `companion commit` writes and stages nothing while that merge is in progress. DL-023's reason for step 3
    over my step 5 holds: step 4 would already have written.
  - The hand merge takes no lock, so it can begin after a caller's step 3. In that case step 6 adds the caller's paths,
    and `git commit -F - -- ledger` fails (`fatal: cannot do a partial commit during a merge.`, exit 128). With no
    reset, the reviewer's staged resolution of `map` stays in the index, and `git merge --continue` commits `map`
    resolved. The caller's `ledger` rides along in the merge commit. The data loss O8 measured no longer occurs.
  - A merge run while `MERGE_HEAD` exists exits 128 and leaves `MERGE_HEAD` and the unmerged entries as they were.
    With the probe taken right before the merge, "no `MERGE_HEAD` before it, one after" does not abort it. One window
    remains (O10).
  - The Error-handling rows still hold:
    - Row 1, "nothing written": the step-3 refusal precedes step 4. `companion.lock` already exists by then. `open_lock`
      creates it with `O_CREAT`, and the bind takes it first; the bind writes the only record `commit` accepts.
    - Row 3: "unless `MERGE_HEAD` is present" matches step 6.
    - The exit-3 row: "no merge of its own" matches step 6's abort condition.
- O9 resolved. D5 exit 3 carries git's folded standard error. D9 Step 5 names "a merge git refused before starting",
  and Step 6 handles exit 3 "as in Step 5".

## New findings

### O10 — The abort condition reads `MERGE_HEAD` around the merge, not git's result
Severity: C
Location: design.md § D7 step 6
Defect: Measured case: a caller probes `MERGE_HEAD` just before another session's hand merge begins. Git then refuses
the caller's own merge (`fatal: You have not concluded your merge (MERGE_HEAD exists).`, exit 128). The caller next
finds `MERGE_HEAD` and aborts the other session's merge: `git merge --abort` exited 0, `MERGE_HEAD` was gone and the
staged resolution of `map` was reverted. A merge stopped by this call's own run exits 1 (`CONFLICT (content)`, exit 1).
The window is the gap between the probe and the merge, so this is a risk, not a B.
Proposed-edit: D7 step 6: "a merge this call started that stops (git exits 1, with no `MERGE_HEAD` before it and one
after) is aborted (`git merge --abort`); a merge git refuses because one is already in progress (exit 128) is not, and
is the call's exit 3 as a merge refused".

### O11 — D9 has no branch for a merge another session is resolving
Severity: C
Location: design.md § D9 (`work-issue.md` Step 5 and Step 6 rows)
Defect: D7 step 3's new exit 1 ("the merge in progress") reaches Steps 5 and 6, which map only exits 0 and 3. A second
session meets the same state when it got its own stopped-merge exit 3 before the first session's hand merge began. Its
hand merge is then refused by git (exit 128, measured). The row's only instruction, "its conflict delegated to
`code-merge-reviewer`", would put a second reviewer on the first session's merge.
Proposed-edit: D9 Step 5, after the stopped-merge branch: "exit 1 naming a merge in progress, or a hand merge git
refuses because one is in progress: another session is resolving it; this session neither resolves nor aborts it, and
runs `companion commit` again once that merge is concluded".

## Checked, no finding

- A bind re-run during a hand merge (D6 step 7 recovery, while bound sessions work):
  - A left-behind path that the merge changed now differs from the target's copy. Step 3 refuses it as other bytes,
    and nothing is written.
  - Where a `target.json` is listed, its path-limited commit fails with git's message (exit 1, which is observable).
    The file stays staged and rides the merge commit, as measured for `ledger`.
  - Where nothing is listed, the merge exits 128 and is not aborted. The bind exits 3 and goes on to step 7, as D6
    step 6 states.
  - A re-run after the merge is concluded completes.
- The seeded-`.gitignore` row: the judgement runs before any copy (D6 step 4), so only `.gitignore` and
  `.gitattributes` are left in `P`. The refusal names the file, and an edit of the companion's ignore rules lets the
  re-run past D6 step 2.
- D10's new order: a Rule 9 stopped after a failed bind leaves only the deny rule for `<checkout>/credentials/**` in
  the target's local settings. That rule changes no other state. `additionalDirectories` is written only after exit
  0 or 3.
- CI: the delta touches no workflow. § End-to-end check still runs in `installer-e2e` on both runners, with each
  companion checkout configured by `git config` (TA-B1), and has no human step. IaC/CDK: none.

CLEAN
A=0 B=0 C=2 D=0
Verdict: READY
