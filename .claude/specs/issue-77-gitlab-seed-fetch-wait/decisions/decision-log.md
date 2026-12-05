# Decision Log

## DL-001 — 2026-12-05T01:25Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Repair the red trunk after PR #81 with a bounded wait in `fetch_seed`, retrying only `HTTP 404`, in the idiom of `wait_until_checked`; tier S; no revert and no rerun-to-see.
**Driver:** trunk run 47447680931: 2 failed jobs (forge-gitlab, report) -> 1 root cause, `git fetch origin` HTTP 404 one second after project creation; PR #81 changed no GitLab code.
**Alternatives considered:** revert PR #81 (the race stays); retry every failure (would mask an authentication or network error).
**Evidence:** `get-logs 47447680931` forge-gitlab step 6; `test/forge_gitlab/ephemeral.py` `wait_until_checked` (`CHECK_PAUSE_SECONDS`, `CHECK_DEADLINE_SECONDS`).
**Artifacts touched:** change.md

## DL-002 — 2026-12-05T02:10Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Proof rejected (cycle 1 of 3): add the AC-2 stderr assertion and a UB-1 checkout-failure test; the fixture stays as committed in 0dcd77d.
**Driver:** evidence/verify/refutation-report.md REFUTED AC-2 (M4: stderr dropped from the deadline error, 3 passed) and UB-1 (`_run_git`'s raise replaced by `pass`, 43 passed).
**Evidence:** evidence/verify/rework-1-mutants.txt (M4: 1 failed; UB-1: 1 failed; restored: True); evidence/green/rework-1.txt (44 passed); PR run 47451472166 success on 0dcd77d.
**Artifacts touched:** test/test_forge_gitlab_support.py, docs/findings-ledger.md
