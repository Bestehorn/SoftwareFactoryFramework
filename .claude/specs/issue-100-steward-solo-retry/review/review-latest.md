# Review — issue #100

## Design iteration 01 (2026-12-24)

Six lanes, dispatched together. Lane files: `review/<lane>/iteration-01.md`.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review-agent | NOT-READY | 0 | 2 | 5 | 1 |
| test-architect | NOT-READY | 0 | 8 | 4 | 0 |
| standards-reviewer | NOT-READY | 0 | 2 | 1 | 1 |
| best-practice-reviewer | READY | 0 | 0 | 2 | 0 |
| security-reviewer | READY | 0 | 0 | 1 | 1 |
| devops-iac-reviewer | NOT-READY | 0 | 2 | 3 | 0 |

14 B findings, grouped:

- **The solo train's judgement.** SR-B1: a missing solo run is never dispatched again while the batch runs. OPS-B2: a cancelled solo train on a moved trunk is never judged. SR-B2: AC-2.1 and AC-3.1 conflict for a solo culprit.
- **Delivery and rollback.** STD-B1: part 1 must not merge without its end-to-end check unless the operator chooses that on Q-001. OPS-B1: a downgrade with the new key in place stops the queue.
- **A recorded deviation.** STD-B2: `Report.say` rather than `logging` needs its decision entry. That entry is DL-008, and the module-wide deviation is a findings-ledger row.
- **Tests that would pass on a mutant.** TA-B1 to TA-B8: the wildcards and the case-sensitive matcher; the round's one solo slot; eligibility with nobody ahead and the conflict check; a red solo train while the batch runs; the run link on the issue comment; an interrupted solo landing; the session repository's workflow-free check, as a layout row; and hold, status and dequeue rows.

Every C and D is a restatement and is applied. The exceptions are OPS-C3, which is moot once STD-B1 is applied, and OPS-C2 (Actions minutes for private repositories), which becomes a Residual and a note on Q-001.

## Design iteration 02 (2026-12-24, delta)

Four lanes re-ran on the fix round; best-practice and security were READY in iteration 01 and their sections did not change.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review-agent | READY | 0 | 0 | 1 | 1 |
| test-architect | NOT-READY | 0 | 3 | 1 | 0 |
| standards-reviewer | READY | 0 | 0 | 1 | 0 |
| devops-iac-reviewer | READY | 0 | 0 | 0 | 1 |

All 14 iteration-01 B findings are resolved. The 3 new B findings are test rows the fixes left uncovered:

- **TA-B9 and SR2-C1:** a cancelled solo train on a moved trunk (the OPS-B2 fix) has no row. The fix parametrizes the deterministic-culprit row and the AC-3.1 row over `failure` and `cancelled`, the trunk moved by `push_main`.
- **TA-B10:** no row dispatches a missing solo run again while the batch runs (the SR-B1 fix). The fix adds `missing` to the AC-2.5 row.
- **TA-B11:** the AC-3.1 row passes without `not solo` at the fixture's default. The fix sets `retry_culprit_once` true in that row.

TA-C5, SR2-D1/OPS-D1 and STD-C2 are restatements, all applied: D9's due case, D9's parenthetical, and D13's single branch for parts 1 and 2.

## Design iteration 03 (2026-12-24, delta)

Only test-architect re-ran: the fix round touched test rows, D9's parenthetical and D13's merging sentence, and none of
those is another lane's subject.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| test-architect | READY | 0 | 0 | 1 | 0 |

TA-B9, TA-B10 and TA-B11 are resolved; all 33 criteria are covered. TA-C6 (state the zero landing grace in the AC-2.5
row) is applied. The design is approved (DL-010).

## Tasks iterations 01 and 02 (2026-12-24)

| Lane | Iteration | Verdict | A | B | C | D |
|---|---|---|---|---|---|---|
| test-architect | 01 | READY | 0 | 0 | 3 | 1 |
| spec-review-agent | 01 | NOT-READY | 0 | 1 | 2 | 1 |
| spec-review-agent | 02 | READY | 0 | 0 | 1 | 0 |

SR-T-B1: three settings rows would have been red on the accessor's unknown-key exception, not on an assertion; they
now assert schema membership first (DL-011, which takes it over TA-TC2's reading). Every C and D is a restatement and
is applied, SR-T2-C1 included. The tasks are approved.

## Verify iteration 01 (2026-12-24)

Four lanes and the adversarial verifier, dispatched together on PR #157 head d602260 (CI run 51658060887, all seven
jobs success) and part 2 at 44a59b8.

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| test-architect | READY | 0 | 0 | 2 | 0 |
| standards-reviewer | NOT-READY | 0 | 1 | 1 | 0 |
| security-reviewer | READY | 0 | 0 | 1 | 0 |
| devops-iac-reviewer | READY | 0 | 0 | 3 | 0 |
| adversarial-verifier | REFUTED | | | | |

The verifier killed 29 of 31 mutants. It refuted on two test gaps: no row ticks while a lone solo train is pending
(V1-1), and no row queues a retried PR behind a full batch (V1-2, also TA-V-C1). One row hangs rather than fails
under a mutant (V1-3), and the no-list refusal row misses its mutant (V1-4, also TA-V-C2).

Rework 1, one batch:
- STD-V-B1: the call sites this change adds or edits now name their arguments.
- V1-1 to V1-4: rows that pass on the code and fail on their mutant.
- OPS-V1-C3: the downgrade sentence in delivery.md section 3.
- STD-V-C1: DL-012 and a ledger pointer row.
- OPS-V1-C2: a ledger row.
- SEC-V-C1: the organization-secret sentence in docs/forge-suite.md, part 2.
- OPS-V1-C1 is DL-012: not observed, fixed here if the forge job shows it.

## Verify iteration 02 (2026-12-24, delta)

On PR #157 head fccc90b (CI run 51671592764, all seven jobs success).

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| standards-reviewer | READY | 0 | 0 | 0 | 0 |
| adversarial-verifier | VERIFIED | | | | |

V1-1 to V1-4 are closed. Every re-applied mutant fails a row on an assertion within bounded time, and the rework adds
no skip, xfail or weakened assertion. Part 1 is verified. Part 2 has no CI verdict until Q-001 is answered.

## Verify iteration 03 (2026-12-26, part 2)

Q-001 was answered on 2026-12-26: the token has both permissions. Part 2 and the trunk at ca6493f are merged onto PR
#157. CI run 51936960259 on 74b5328 passed all seven jobs, and its `forge` job ran
`test_a_batch_lands_past_a_failing_pr`: PASSED, 50 passed.

| Lane | Verdict |
|---|---|
| adversarial-verifier | REFUTED (V3-1) |

The forge test holds: each old behaviour fails a named assertion, and the CI log's ticks match them.

V3-1: the token-table row counted any line naming a permission and "write", so the sentence added in 563b40a stood in
for the Actions and Workflows rows. Rework 2 counts table rows only (`missing_permissions`, `table_cells`). A new row,
`test_a_sentence_outside_the_table_grants_no_permission`, fails on an AssertionError against the old helper
(`red/rework-2.txt`) and passes on the fix (`green/rework-2.txt`, 33 passed).

V3-2 to V3-4 are paths the forge test leaves to the unit rows that already kill them, a C finding each, recorded here.

## Verify iteration 04 (2026-12-26, V3-1 only)

| Lane | Verdict |
|---|---|
| adversarial-verifier | VERIFIED |

The verifier ran 18 mutants of the token-table guard. D1, verify-03's surviving edit, now fails the credential row, and
so does every other edit that takes Actions write or Workflows write out of the table. V4-1 (P2, P5, T2) survives only
because the note holds no confounding row, and each is killed beside such an edit: a C finding, recorded here. V4-2
mutates code outside this diff.
