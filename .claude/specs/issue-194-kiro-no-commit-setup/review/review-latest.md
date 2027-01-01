# Review — VERIFY, implemented diff, iteration 01 (origin/main...cc99e45, consolidated)

Lanes (`review/<lane>/diff-iteration-01.md`): spec-review READY, test-architect READY, security READY, devops READY,
standards NOT-READY (0 A, 1 B), best-practice NOT-READY (0 A, 1 B). The verifier's re-check at cc99e45: VERIFIED.
Both B are fixed in the working tree that follows cc99e45 (DL-024). Verdict: READY.

## B findings and the fix

- **standards B1** — `_rule_6_staging_paragraph` passed `split`'s separator by position. Fixed: `split(sep=...)`.
- **best-practice B1** — from a Git Bash terminal profile, MSYS2 rewrites every `exclude /<entry>` into a Windows
  path (probe: `exclude /venv` wrote `C:/Program Files/Git/venv`), so nothing is hidden (AC-2.1, AC-2.2). Fixed as
  proposed: Rule 8 runs `install_mode.py exclude` from PowerShell or Command Prompt on Windows and stops on an
  `excluded` line that differs from the entry given; Step A's remedy says the same; `RULE_8_TEXT` follows.

## C/D findings applied

- security C1 = best-practice C1: Rule 6's `dir` is one "that only the operator can write"; `RULE_6_STAGING_TEXT`
  follows.
- test-architect C1, C2: plain-form pins of PART 13's no-commit marker sentence and Rule 6's one-message sentence in
  TXT-18; both mutants now fail (`evidence/green/diff-review-01.txt`).
- spec-review D1: the mutant labels follow the verifier report (W1-M6 Part 6.2, W1-M7 Rule 6) from this capture on;
  DL-023's swapped labels stand, corrected here. spec-review D2: TXT-18 gains a docstring naming every pinned text.
- spec-review C1, test-architect C3, devops C1: the CI run on the pushed head is captured before the merge.
- test-architect C4: the `sep=` edit is committed with this round.

## Routed

- setup-claude's twin of best-practice B1 (Claude Code's shell on Windows is Git Bash): issue-intake, OUT-OF-SCOPE.
- The setup-claude Rule 6 `dir` and the working-directory root of `install_mode.py` (security residual, best-practice
  residual): findings-ledger rows.
