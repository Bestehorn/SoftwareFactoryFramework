# Review — design iteration 01 (consolidated)

Subject: `requirements.md`, `design.md` at 4090b8c. Lanes: spec-review (1 A, 3 B), test-architect (0 A, 6 B),
standards (0 A, 4 B), best-practice (0 A, 2 B), security (0 A, 2 B), devops (0 A, 2 B). Total 1 A, 19 B; after merging
duplicates, 15 distinct A/B defects. All are accepted and fixed by restating or removing (scope frozen). None is
rejected.

## A and B, with their disposition

| Id | Lane ids | Defect | Fix (restatement) | DL |
|---|---|---|---|---|
| R1 | spec-review A1 | `call` refusal breaks Rule 9's companion creation | exempt `repos/create-for-authenticated-user`, `repos/create-in-org`, `tenant-scale#create-a-project` | DL-012 |
| R2 | best-practice B1, devops B2 | one CI listing, right after the PR opens | list after the close-out writes, again after the waits; "no run" only from a second empty listing | DL-013 |
| R3 | best-practice B2 (devops C4) | GitLab `ci runs --sha` misses merged results pipelines | GitLab lists with `mr checks <iid>`, awaits the newest pipeline per ref | DL-013 |
| R4 | security B1 | the disclosure stop names the command that lifts it | the session runs no `install_mode.py set`; messages say the operator records it | DL-014 |
| R5 | spec-review B2, test-architect B3 | `required` message vs AC-6.4 | AC-6.4: the answer, and for `unasked` the `set` command; `required` message names the token `required` | DL-014 |
| R6 | security B2 (best-practice C1) | GitLab MR-update exemption admits every member | exempt only when `description` is the only attribute the field options give; a whole-body file refuses | DL-015 |
| R7 | spec-review B1, devops B1 | orchestrator PR steps misnamed; a loop ends after one issue; the kept lock keeps nothing out | PR step 5 not run, step 6's wait is the head's CI wait ending at the end state; a loop continues at refresh; in a no-commit install SELECT and work-issue Step 2 skip an issue whose lock exists; AC-5.2's DONE is the single-issue run's | DL-016 |
| R8 | spec-review B3 | the disclosure stop's close-out pushes the branch | close-out keeps worktree, branch, remote branch where one exists, lock; pushes nothing | DL-016 |
| R9 | standards B1 | wrong precedent (#174) | the precedent is work-issue Step 1's `framework-update` override | — |
| R10 | standards B2 | issue-filing-discipline deviation unflagged | Deviations bullet + one clause in the product rule | DL-017 |
| R11 | standards B3 | issue-tracking rule states the opposite | one clause in the product rule; Overview row names it | DL-017 |
| R12 | standards B4 | positional call sites | keyword calls, a `DECISION_ALLOW_NO_COMMIT` constant | — |
| R13 | test-architect B1 | "exit 2, nothing sent" passes with no refusal | assert the no-commit line; a control run; the `call` write record neither gated nor destructive | — |
| R14 | test-architect B2, B4, B5 | clauses with no oracle; phrase tests bound to no site; UB-1 not covered for the wrappers | name each oracle and each site; `test_a_committed_record_sends_as_before` | — |
| R15 | test-architect B6 (devops C3) | E2E uses what the forge layout suites forbid | the support module's `_invoke_together` and `CREATE_*_SUBCOMMAND`; a refusal through `ForgeCommandError` | — |

## C and D, applied where cheap (restatements only)

- spec-review C1 (UB-5 "before the no-commit refusal"), C2 (which conclusions pass; a non-success run with no failed
  job is `blocked`), C3 (Step 7's first bullet not run), C4 (AC-4.1 "no tracked path changed"), C5 / security C2 /
  best-practice C2 (GitLab look-up with `--endpoint`), C6 (Steps 4 to 7), C7 (continue-work Step 5), C8 (PROOF_GATE's
  whole-suite verdict is the pre-push local run, #179), C9 (no `Name: value` line in notes); D1, D2.
- test-architect C1 to C5; standards C1 / security C3 (any other import failure refuses), C2 (flag the
  `remote-ci-must-pass.md` departure), C3 (one message with Rule 9), C4 (each residual routed), C5 (close-session
  rows 6 and 7), D1; security C1 (git failure reads as no record), C4 (`merge_steward.py` bypass named), C5 (GitLab
  from a companion checkout: residual), D1; devops C1 (Operability), C2 (second clone under the session workspace);
  best-practice C3 (conflicting PR: residual).

## Residual routes (DL-018)

Kiro texts, verdict words and `prompts/setup-kiro.txt` §8.29 → #196; shared claims → #191; companion tracker → #186;
every other residual → one findings-ledger row each, written at implementation.

Verdict: NOT-READY — 1 A, 19 B (15 distinct). Iteration 02 is a delta review of the fixes.
