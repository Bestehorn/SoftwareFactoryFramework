# Evidence report — issue #194: the install question and a no-commit path in the Kiro setup prompt

Tier M. PR 230. Implementation head 656bf5b.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the setup-kiro texts | 1.1, 1.2 | `red/wave-1.txt`: 47 failed, 989 passed, every failure an `AssertionError`; end-to-end guards 48 passed | `green/wave-1.txt`: 1036 passed; end-to-end 48 passed |
| 2 — the mode script, the end-to-end module, the map | 2.1 to 2.5 | `red/wave-2.txt`: 5 failed, 1834 passed; end-to-end 3 failed, 51 passed | `green/wave-2.txt`: 1905 passed; end-to-end 59 passed |

`green/final.txt` (F.1, on a89a33f with the trunk ba8cf2a merged): `CHECK SUMMARY - 5 passed, 0 failed, 0 skipped`,
the wave 1 command 1072 passed, the wave 2 command 2283 passed, the installer end-to-end suite 59 passed.

## Proof gate

- Cycle 1 at a89a33f: `verify/verifier-report.md` REFUTED AC-1.1 and AC-2.7 — "never outside" in Rule 6's staging
  sentence (W1-M7) and "never copy from" in Part 6.2's mode-script bullet (W1-M6) passed the phrase checks.
- DL-023 pins both texts word for word in TXT-18 (`green/proof-gate-1.txt`: each mutant 1 failed, `survivors=[]`).
- The verifier's re-check at cc99e45: **VERIFIED**; W1-M6, W1-M7 and four further rewordings of the same texts each
  fail TXT-18.

## Review of the implemented diff

`review/review-latest.md`: spec-review, test-architect, security and devops READY; standards B1 (a positional
`split` separator) and best-practice B1 (Git Bash rewrites `exclude /<entry>` into a Windows path, so nothing is
hidden) fixed by DL-024, with the C findings of both lanes. `green/diff-review-01.txt`: the affected text suites 1076
passed, `e2e_kiro_no_commit.py` 6 passed, and four mutants (Rule 6 staging, Part 6.2 bullet, PART 13 marker sentence,
Rule 6 one-message sentence) each 1 failed, `survivors=[]`.

## CI verdict

Run 53142389794 on 656bf5b concluded `success` (`regress/ci-53142389794-656bf5b.txt`):
- every one of the ten jobs `success`;
- verify (tests): 12,068 passed;
- installer-e2e: `e2e_kiro_no_commit.py` 6 passed, the suite 59 passed, on Windows and on Ubuntu;
- no job reported a skip.

The first run, 53134528370 on a89a33f (`regress/ci-53134528370-a89a33f.txt`), was also green; it predates the proof
gate's fix.

## Residuals

- Issue #231 (filed through intake): the Claude setup's no-commit install has the same Git Bash problem, where Git
  Bash is Claude Code's only shell on Windows.
- Findings-ledger rows: the setup-claude Rule 6 `dir` has no operator-only rule; `install_mode.py` takes the working
  directory as the root, so a target in a subdirectory of another repository hides nothing.
