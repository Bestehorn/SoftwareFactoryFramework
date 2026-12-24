# Review — issue #95 — latest

## Design iteration 01 (2026-12-24)

Six lanes, dispatched together. Lane files: `review/<lane>/iteration-01.md`.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review-agent | NOT-READY | 0 | 3 | 8 | 1 |
| test-architect | NOT-READY | 0 | 5 | 8 | 0 |
| standards | NOT-READY | 0 | 1 | 5 | 2 |
| best-practice | READY | 0 | 0 | 2 | 1 |
| security | NOT-READY | 0 | 2 | 4 | 0 |
| devops | NOT-READY | 0 | 3 | 5 | 0 |

The 14 B findings come to 12 distinct defects. Standards B1 equals devops B3, and spec-review B3 equals test-architect B1.

### The distinct B findings, by root cause

1. **The update run's contract.**
   - spec-review B1: AC-4.2 lets update.txt step 8 merge on 13, while AC-4.4 and AC-4.5 forbid it.
   - spec-review B2: the `/work-issue` path still runs Step 8's claim verb and its LOAD_ISSUES ending.
   - devops B1: a landed update returned `needs-rework` reaches `take` and then update.txt step 2's "already current", which item 8 counts as a failure.
2. **Clean git at the run's exits** (standards B1, devops B3): the hold, the retitle and the cannot-finish exits leave the local `framework-update-<tag>` branch.
3. **Test expectations of #93's rows** (spec-review B3, test-architect B1): `ALL_LABELS` must gain the fourth label, and the spec must say so.
4. **The test oracles.**
   - test-architect B3: the property domain needs decoys, so that no non-update issue is touched.
   - test-architect B4: the position of the question, and an `auto` retarget.
   - test-architect B5: the text phrases for AC-4.1, 4.2, 4.3, 4.7, 5.1, 5.2 and 6.2.
5. **Commit identity for `mode`** (test-architect B2, with spec-review C7 the same): the unit clone and end-to-end machine A need `user.name` and `user.email` on a CI runner.
6. **End-to-end reads under github.com's list lag** (devops B2, with test-architect C1 the same): wait with the bounded re-list before each verb that reads a label list another machine just changed.
7. **Security.**
   - B1: state the unsigned-release trust boundary in auto mode, in Security Considerations and in Residuals.
   - B2: pass the `fail --reason` text safely, so that no shell expansion can happen.

### C and D findings sent with the batch

They are restatements, and each lane file names its edit.
- spec-review: C1 to C8, D1.
- test-architect: C1 to C8.
- standards: C1 to C5, D1, D2.
- best-practice: C1, C2, D1.
- security: C1 to C4.
- devops: C1 to C5.

The author applies each one, or declines it with a one-line reason in the fix report.

## Design iteration 02 (2026-12-24, delta)

Five lanes, dispatched together; best-practice was READY in iteration 01 and was not re-run. Every iteration-01 B
finding is resolved (12 of 12). Lane files: `review/<lane>/iteration-02.md`.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review-agent | READY | 0 | 0 | 0 | 0 |
| test-architect | NOT-READY | 0 | 1 | 1 | 0 |
| standards | READY | 0 | 0 | 1 | 0 |
| security | READY | 0 | 0 | 1 | 0 |
| devops | NOT-READY | 0 | 1 | 0 | 0 |

### The new B findings, both in text the round-1 fixes wrote

1. **test-architect N1:** the `work-issue.md` phrase check still asks only that Step 1 name `take`, so it cannot fail on
   the returned-PR re-claim that spec-review B2 fixed (AC-4.9).
2. **devops OPS-B4:** D11 item 7's `reverify` route for returned work states no ending: the remote branch `take`
   pushed, the worktree, the local branch and the claim are left undefined (`keep-git-clean.md`).

### C findings sent with the batch

- standards C1: `dequeue-pr` requires `--reason`.
- security C5: one clause on the `'` in `update.source_url`, added to the existing residual line.
- test-architect C1: name the seam that returns the branch's time stamp.

## Design iteration 03 (2026-12-24, delta)

The two lanes that were NOT-READY were re-run. The author applied all five iteration-02 findings and declined none.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| test-architect | READY | 0 | 0 | 0 | 0 |
| devops | READY | 0 | 0 | 1 | 0 |

N1 and OPS-B4 are resolved. AC-4.9 is covered, so all 44 criteria are covered. devops OPS-C6 (under
`verification: session` the `reverify` route is RESOLVE's) is applied with the tasks dispatch.

**Design approved** (DL-013): every lane READY, 0 A, 0 B, at iteration 03 of the tier-M cap of 4.

## Tasks iteration 01 (2026-12-24)

Two lanes, dispatched together. Lane files: `review/<lane>/tasks-iteration-01.md`.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review-agent | NOT-READY | 0 | 1 | 2 | 1 |
| test-architect | NOT-READY | 0 | 1 | 1 | 1 |

Both B1 findings are the same defect: the wave-1 green command leaves out existing suites that read files the wave
edits (`post-activity.md` rule 1). The orchestrator applied every proposed edit verbatim: the green command gains the
union of both lists, T-1.1's argv row asserts `hasattr` and names AC-3.5, T-2.1 writes its own machine setup, the
ledger rows go with the spec commit, and wave 2 names one verdict.

## Tasks iteration 02 (2026-12-24, delta)

test-architect judged all seven iteration-01 findings of both lanes RESOLVED and found no new one: READY, 0 A, 0 B,
44 of 44 criteria covered (`review/test-architect/tasks-iteration-02.md`). **Tasks approved** (DL-014).

## Verify iteration 01 (2026-12-24, CI run 51597492559 on daaba35)

Five lanes, dispatched together. Lane files: `review/<lane>/verify-01.md`.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| test-architect | READY | 0 | 0 | 1 | 1 |
| standards-reviewer | READY | 0 | 0 | 3 | 1 |
| security-reviewer | READY | 0 | 0 | 0 | 0 |
| devops-iac-reviewer | READY | 0 | 0 | 3 | 0 |
| adversarial-verifier | REFUTED (V-1) | — | — | — | — |

V-1: the `mode` failure paths of AC-3.3 (the temporary directory, the PR create after the push, the worktree
clean-up) ran in no test. Rework 1 added those rows and applied every C and D except STD-C2 and STD-D1 (declined,
DL-015) and STD-C3 (a findings-ledger row).

## Verify iteration 02 (2026-12-24, rework 1, delta)

adversarial-verifier: VERIFIED, 0 A, 0 B; V-1 resolved, eight of nine mutants killed
(`review/adversarial-verifier/verify-02.md`). Its two C findings (no test fails the temporary directory's removal or
the worktree prune) are a findings-ledger row (DL-016).
