# Spec review — implemented diff, iteration 01 (issue #194, tier M, head cc99e45)

Scope: `git diff origin/main...HEAD` against requirements.md AC-1.1 to AC-6.2 and UB-1 to UB-5, design D1 to D8.

## A — Execution blockers

None.

## B — User-intent deviations

None. The verifier's two refutations (AC-1.1 and AC-2.7 at a89a33f) are met at cc99e45. The `REVIEWED_TEXTS` rows
`Rule 6 staging paragraph` and `Part 6.2 mode-script bullet` of `test/test_kiro_no_commit_texts.py` fail on both
negation mutants, with `survivors=[]` in `evidence/green/proof-gate-1.txt`. No UB-4 or UB-5 source is in the diff.

## C — Clarifications / risks

### C1 — The pushed head has no CI capture yet
Severity: C
Location: tasks.md § Final, F.1 steps 6 and 8; `evidence/regress/`
Defect: `evidence/regress/` holds only `ci-53134528370-a89a33f.txt`. cc99e45 changes
`test/test_kiro_no_commit_texts.py` (DL-023's two pinned texts), and its only capture is the local
`evidence/green/proof-gate-1.txt` (`53 passed`). So F.1 step 6's verdict on the pushed head is not yet evidence.
Proposed-edit: capture the PR run on cc99e45 as `evidence/regress/ci-<run id>-cc99e45.txt`, with both
`installer-e2e` legs and the `verify` tests leg green, and cite it in `evidence/REPORT.md` (F.1 step 8).

## D — Minor nits

### D1 — The mutant ids of DL-023 are the verifier's, swapped
Severity: D
Location: decisions/decision-log.md § DL-023 (Driver); `evidence/green/proof-gate-1.txt`
Defect: `evidence/verify/verifier-report.md` §2 names W1-M6 the Part 6.2 "never copy from" mutant and W1-M7 the
Rule 6 "never outside" mutant. DL-023's Driver and proof-gate-1.txt give each mutant the other one's id.
Proposed-edit: append one decision-log entry: "DL-023 and evidence/green/proof-gate-1.txt name the verifier's W1-M7
(Rule 6 'never outside') W1-M6 and its W1-M6 (Part 6.2 'never copy from') W1-M7; both mutations are killed as
recorded." Leave the capture unedited.

### D2 — TXT-18's name no longer names all it pins
Severity: D
Location: `test/test_kiro_no_commit_texts.py` `test_rules_7_8_and_item_14_keep_their_reviewed_text`
Defect: since DL-023 the test also pins Rule 6's staging paragraph and Part 6.2's mode-script bullet, but its name
names only Rule 7, Rule 8 and item 14, and the function has no docstring.
Proposed-edit: add the docstring `"""TXT-18: the folded text of Rule 7, Rule 8, PART 13 item 14, Rule 6's staging
paragraph and Part 6.2's mode-script bullet equals its reviewed constant (DL-017, DL-023)."""`.

Verdict: READY
