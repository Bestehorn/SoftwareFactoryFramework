# Evidence report — issue #215

The forge fixtures now recover from a lone GitHub 5xx to a pull-request or issue creation and to the teardown's repository delete, without leaving a second pull request. Tier S, one wave.

## Captures

| Capture | File | Result |
|---|---|---|
| Wave 1 red (T-1, T-2 before T-3, T-4) | `wave-1-red.txt` | 42 failed, 47 passed; every row fails on an assertion |
| Wave 1 green | `wave-1-green.txt` | 89 passed |
| After the trunk merge and the AC-2 rows | `verify-fix-green.txt` | 97 passed (`test_forge_support.py`, `test_forge_suite_layout.py`) |
| Lint and types | `run_checks.py --group lint --group types` | 3 passed, 0 failed |
| PR CI on d7c451b | run 52886853262 | success; the forge job recovered a live HTTP 500 |
| PR CI on f05f555 | run 52895580937 | success, all 10 jobs: verify (tests) 10671 passed, forge 57 passed, forge-gitlab 50 passed |

## Verification

- **Spec review:**
  - Iteration 01: 1 B finding.
  - Iteration 02: READY (DL-003).
- **Adversarial verifier, iteration 01:** REFUTED AC-2. Deleting the non-array guard in `_read_back` (mutant M33) left every test green.
- **Adversarial verifier, iteration 02:** VERIFIED.
  - f05f555 added `test_a_read_back_printing_no_array_of_records_raises`: six rows, for both helpers.
  - M33 and four variants of the guard (`any`, return empty, resend, message) are each killed by those rows.
  - The AC-7 layout ban still catches a site, and a module outside the site list.
  - The survivors M04 (the exit-code test in `_answered`) and M36 (the title at `_fresh_issue`) refute no acceptance criterion.
- **Trunk merge:** e34e0f0 merged origin/main (issues 103, 106 and 180). The one conflict was a docstring hunk in `test/test_forge_suite_layout.py`, where both paragraphs were kept (DL-004).

## The motivating failure

Trunk run 52892903059 on d507b71 failed in the forge job on two `create-issue` POSTs answered HTTP 500. A third test failed as a knock-on. `forge_framework_update._create_issue` is one of the AC-7 sites this change routes through the recovering helper.

## Residuals

Listed in `change.md` § Residuals. The routing is one findings-ledger row and no issue.
