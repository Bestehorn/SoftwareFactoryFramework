# Review — design iteration 02 (consolidated delta)

Subject: the delta 4090b8c..bb1b689 of `requirements.md` and `design.md`. Lanes: spec-review READY, standards READY,
security READY, devops READY, test-architect NOT-READY (0 A, 3 B), best-practice NOT-READY (0 A, 1 B). Every
iteration-01 A/B finding is FIXED in every lane. 4 new B, all accepted and fixed by restating; none rejected.

## New B, with their disposition

| Id | Lane ids | Defect | Fix (restatement) | DL |
|---|---|---|---|---|
| S1 | test-architect N1, spec-review C3 | AC-6.4's oracle cannot tell `required` from `unasked` | `unasked` line: `this clone records the disclosure answer unasked (<record>): the operator records it with python scripts/install_mode.py set --mode no-commit --disclosure <required\|not-required>; nothing was sent`; the rows assert `the disclosure answer required` / `the disclosure answer unasked` plus the `set` command; E2E step 7 asserts `the disclosure answer required` | — |
| S2 | test-architect N2 | AC-5.2's loop clause asserted nowhere | the work-issue block holds every token but the loop clause; the orchestrator test asserts the single-issue `Phase: DONE`/`Status: COMPLETED`, the `pull request open` mark in `issue_queue.md` and refresh → LOAD_ISSUES | — |
| S3 | test-architect N3 | AC-5.5 asks keep-git-clean for the watchdog; three sites have no tokens | AC-5.5: keep-git-clean states the same but the watchdog; the AC-5.5 entry lists each site's tokens (test-architect N3's edit) | — |
| S4 | best-practice B3, spec-review C2 (devops concurs) | after a fix push, GitLab's newest pipeline of a ref is the old head's red one | a listing after a push leaves out every pipeline a listing taken before that push held (no `sha` filter: it drops merged results pipelines) | DL-020 |

## C and D, applied (restatements only)

- best-practice C4: a failed job of pipeline `<id>` is read with `ci grep <pattern> <id> --failed-only`, not
  `pipeline log`.
- spec-review C1, devops D2: drop "and `evidence/REPORT.md` is written" from AC-5.1 and the CI bullet.
- spec-review C4, standards C1: the filing clause, AC-3.2 and the Deviations bullet say the filing gate refuses every
  create in every no-commit install, and that with no companion bound a row stays uncommitted.
- spec-review D1, devops D1, security C3: close-session Step 6's row after a disclosure stop is ✅ `kept: disclosure
  stop, no pull request`, and that bullet says it pushes nothing.
- spec-review D2: binding decisions DL-001 to DL-020.
- standards C2: the Kiro residual adds `prompts/setup-kiro.txt` §8.30 and §8.32. Standards D1: `DECISION_ALLOW`
  (`= "ALLOW"`). Standards D2: the rule clause names `issue-filing-gate`.
- security C1: the Glossary says the description-only update may carry GitLab quick actions and may name any merge
  request the token writes; one residual line. Security C2: the orchestrator's disclosure mapping says it runs no
  `install_mode.py set`.
- devops C5: the lock-stop row `not started: locked (<lock path>): /continue-work resumes an unfinished run; after its
  pull request is merged or closed the operator removes the lock`; the kept-worktree residual names the lock too.
  Devops C6: one residual line (two back-to-back empty listings give a false `blocked`) → ledger.
- test-architect C1: GitHub E2E asserts `create-issue` through `support.CREATE_ISSUE_SUBCOMMAND`; C2: the
  `run-identity.md` §5 site asserts "end state".
- Residuals stay at most ten entries: merge lines rather than add.

Verdict: NOT-READY — 0 A, 4 B. Iteration 03 is a delta review by the two lanes with open B (test-architect,
best-practice).
