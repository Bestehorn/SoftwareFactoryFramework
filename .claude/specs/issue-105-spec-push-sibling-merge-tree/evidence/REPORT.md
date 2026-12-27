# Evidence report — issue #105

Push the reviewed spec at approval, read the sibling specs while writing it, and test-merge the sibling branches at
every Remote Sync. Tier M; instruction texts only, plus one new text test.

## Delivery state

- One PR, branch `issue-105-spec-push-sibling-merge-tree`. The texts reach a project with the next release and its
  promotion.
- The design was approved after design iteration 03 (DL-015) and the tasks after tasks iteration 01 (DL-016).

## Captures

| Wave | Red | Green |
|---|---|---|
| 1, the texts and their test | `red/wave-1.txt`: 84 failed (all AssertionError), 27 passed | `green/wave-1.txt`: 1055 passed (the new test, 22 neighbour files, `test_tdd_gate.py`) |
| VERIFY 01 fixes | the three new pins fail on mutants R1, R2 and R3 and the none-open mutants (`verify/verify-02.md`) | `green/verify-fixes-01.txt`: 1055 passed (same files) |

The red capture passed `red_for_right_reason.py` (OK, exit 0). In `green/checks.txt`,
`run_checks.py --group lint --group types --group security` passed 5 of 5.

## CI (`ci-verdict.txt`)

- At 21dff87 (PR #165), run 52036923346 succeeded, 7 of 7 jobs:
  - `verify (tests)`: 7703 + 1273 passed. 7703 is the 7592 recorded at #102's head plus the 111 rows of
    `test/test_remote_sync_texts.py`.
  - `forge`: 52 passed.
  - `forge-gitlab`: 49 passed.
  - lint, types and security also passed.
- The run on the head that records this verdict is the merge verdict.

## Verification

- **VERIFY 01** (`review/*/verify-01.md`, `verify/verify-01.md`, at 1815bf6):
  - Security and devops are READY.
  - Standards is NOT-READY on B1, the stale "PR rebase step" in `docs/design/agents/code-merge-reviewer.md`.
  - Test-architect is NOT-READY on B1 (AC-2.4) and B2 (AC-1.5).
  - The verifier returned REFUTED with R1–R3, the same two clauses. Its seven requested mutants M1–M7 were killed, one
    for each area of acceptance.
  - All of these are fixed in 190878b (DL-017).
- **VERIFY 02** (`review/standards/verify-02.md`, `review/test-architect/verify-02.md`, `verify/verify-02.md`):
  - Verifier: VERIFIED.
  - Test-architect: READY, with 35 of 35 rows COVERED.
  - Standards: B2, a commit subject over 72 characters, was fixed by rewording it. The tree is identical, 2d1a633.
- `git diff 48c7035 --stat` lists design § Files' 13 paths, the new test, this spec directory and
  `docs/findings-ledger.md`.
- E2E: not applicable in this change, because it alters instruction text only. The end-to-end check goes through X3
  (#119).

## Ledger rows added

- `ci_outage_mode.py status` (security C2).
- `issue-work spec push` (devops DO-V2).
