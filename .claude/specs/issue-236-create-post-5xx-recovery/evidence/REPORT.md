# Evidence report — issue #236: stop a GitHub HTTP 500 to a create POST failing mode auto or forge setup

Tier S. PR 237.
- Wave 1: c228cdc.
- Trunk 55ade48 merged in 7b219a1 (conflict in `test/forge/ephemeral.py` resolved keeping both sides, DL-004).
- Proof-gate reworks: f056799 (cycle 1), 741675c (cycle 2).

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the `create-pr` recovery and the `create_ephemeral` recovery | T-1 to T-4 | `red/wave-1.txt`: 40 failed, 72 passed, all 40 an `AssertionError` | `green/wave-1.txt`: 1227 passed over the paired and neighbouring modules |

After the trunk merge, `green/merge-55ade48.txt`: 464 passed (the recovery module, `test_github_api_pulls.py`, the
no-commit and companion wrapper modules). Lint, types and security: 5 passed, 0 failed.

## Proof gate

**Cycle 1: REFUTED** (`verify/verifier-report.md`, on ca203e1, run 53272634172). 24 of 30 mutants killed; six
survived the 36 rows of the recovery module:
- F-1: a resend answered 422 whose re-read lists two was untested (P8).
- F-2: the error raised at the bound was not asserted; the WARNING lines satisfied the check (P11 to P13).
- F-3: the fake host served one page, so a first-page-only read-back passed (P20).
- F-4: no row used a head already holding `:` (P21).

**Rework 1 (DL-005, f056799):** new rows for F-1, F-3 and F-4, and the bound row reads only the `ERROR:` lines.
Green: `verify/rework1-green.txt`, 51 passed.

**Cycle 2: REFUTED F-5** (`verify/verifier-report-02.md`, on f056799, run 53276866405). F-1 to F-4 closed, each
mutant killed at the mutated behaviour; N1, N3 and N4 killed. F-5: a read-back keeping only the last page's records
(N2) passed, because the paged row held its pull request on the last page only.

**Rework 2 (DL-006, 741675c):** a pull request on the first of two pages is answered; one on each page raises naming
the count. Green: `verify/rework2-green.txt`, 61 passed.

**Cycle 3: VERIFIED (DL-007)** (`verify/verifier-report-03.md`, on 741675c, run 53278907630).
- F-5 closed: N2 fails 10 rows at the mutated behaviour; P20 still fails 15 after the helper refactor; N5 (paging
  stopped at the first non-empty page) killed.
- N6 (at most two pages) survives and is not a finding: the change has no page loop to mutate, and the transport's
  third page is asserted by `test_github_api_transport.py` `test_link_pages_are_followed_as_given`.
- No vacuous test; the tree restored green, 137 passed (`verify/reverify-03-restored-green.txt`).

## CI verdict

Every PR run, attempt 1, all ten jobs `success` (forge, forge-gitlab, e2e, installer-e2e on Ubuntu and Windows,
verify lint, types, security and tests, report):
- run 53272634172 on ca203e1 (`regress/ci-53272634172-ca203e1.txt`);
- run 53276866405 on f056799 (`regress/ci-53276866405-f056799.txt`);
- run 53278907630 on 741675c (`regress/ci-53278907630-741675c.txt`).

The `forge` job drives `mode auto`'s `create-pr` and provisions every forge repository through `create_ephemeral`.

## Residuals

Findings-ledger rows, no issue:
- the other product POSTs (comment, issue, `call`, GraphQL) still fail on a first 5xx;
- `mr create` and the GitLab fixtures have no 5xx read-back;
- a pull request list lagging behind a created pull request gets one more read-back after the resend's 422, and a
  second lag raises.
