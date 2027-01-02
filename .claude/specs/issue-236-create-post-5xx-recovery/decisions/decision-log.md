# Decision Log

## DL-001 — 2027-01-02T07:12:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S; recover in the product `create-pr` command (read back the head's open pull request, then resend) and in `create_ephemeral` through #215's `_create_recovering`; the transport stays unchanged.
**Driver:** Issue #236 ask and its open question 1; the three observed 500s (runs 53242525812, 53257777794, 53261110760) hit exactly these two creations.
**Alternatives considered:** a transport-level 5xx resend of POST — rejected, the transport cannot read a record back, so a resend can create a second one (#236 AC-3); a `ModeStep`-only recovery — rejected, every other `create-pr` caller would still fail.
**Evidence:** `test/forge/ephemeral.py` `_create_recovering`; `src/payload/scripts/github_api/commands/pulls.py` `cmd_create_pr`; `.claude/specs/issue-215-forge-server-error-recovery/change.md` Residuals.
**Supersedes:** none
**Artifacts touched:** change.md, prompts.md

## DL-002 — 2027-01-02T07:12:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The issue's two open questions are settled by precedent, not asked: `call` creations other than `create_ephemeral` and the GitLab wrapper stay out of scope as residuals.
**Driver:** `issue-filing-discipline.md` (observed defects only): only GitHub answered 500, and only to these two creations; #215's Residuals recorded the same split.
**Alternatives considered:** a shared recovery for every product create verb and both forges — a larger ask (tier M) nothing observed requires.
**Evidence:** issue #236 body "Open questions"; `docs/findings-ledger.md` row `forge fixtures` (2026-12-31).
**Supersedes:** none
**Artifacts touched:** change.md

## DL-003 — 2027-01-02T07:22:49Z — issue-work-orchestrator — phase:SPEC-REVIEW

**Decision:** Review iteration 01 is NOT-READY on B1 alone. B1 is fixed by the AC-3 row it names, with no new criterion. C1, C2, C3, C5, C6 and D1 are applied as restatements, and C4 as a harness note in Tests.
**Driver:** `review/spec-review/iteration-01.md` B1 (AC-3's raise branch had no row), C1 to C6, D1.
**Alternatives considered:** none
**Evidence:** `review/spec-review/iteration-01.md`; change.md § Acceptance criteria, § Files, § Tests.
**Supersedes:** none
**Artifacts touched:** change.md

## DL-004 — 2027-01-02T08:23:25Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The merge of origin/main 55ade48 (#186) keeps both sides of `test/forge/ephemeral.py`: #186's `_run_repository`, companion and `_deletion_arguments` rewrite, with #236's `_listing_arguments`, `_named` and recovering `create_ephemeral`; only comment text was reworded.
**Driver:** the conflict in `test/forge/ephemeral.py`; #186's companion, named `<run name>-companion`, is now also created by the recovering `create_ephemeral`, which `_named`'s whole-name match keeps apart.
**Alternatives considered:** none (taking either side alone breaks a caller of `_listing_arguments` or `_deletion_arguments`).
**Evidence:** merge commit 7b219a1; `git diff origin/main -- test/forge/ephemeral.py` shows only #236's change; `test/test_forge_support.py`, `test/test_forge_suite_layout.py`, `test/test_e2e_layout.py` 121 passed.
**Supersedes:** none
**Artifacts touched:** test/forge/ephemeral.py

## DL-005 — 2027-01-02T09:02:09Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof rejection, cycle 1 of 3: F-1 to F-4 are accepted as test gaps and closed by new rows in the recovery module only; no implementation or spec change.
**Driver:** `evidence/verify/verifier-report.md` F-1 to F-4 (mutants P8, P11, P12, P13, P20, P21 survived 36/36).
**Alternatives considered:** downgrading F-3 and F-4 as preamble detail — rejected, each is stated behaviour that a mutant removes unseen.
**Evidence:** `evidence/verify/mutant-P8.txt`, `mutant-P11.txt` to `mutant-P13.txt`, `mutant-P20.txt`, `mutant-P21.txt`.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_github_api_create_pr_recovery.py

## DL-006 — 2027-01-02T09:28:18Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof rejection, cycle 2 of 3: F-1 to F-4 closed; F-5 accepted and closed by rows with a record on page 1 and on two pages, again in the recovery module only.
**Driver:** `evidence/verify/verifier-report-02.md` F-5 (mutant N2, keeping only the last page's records, passed 51/51).
**Alternatives considered:** none (the criterion "every page" is stated; N2 changes the outcome, so it is not equivalent).
**Evidence:** `evidence/verify/reverify-02-mutant-N2.txt`; `reverify-02-full-suite.txt` (CI run 53276866405 success).
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_github_api_create_pr_recovery.py

## DL-007 — 2027-01-02T09:48:53Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The proof is accepted at cycle 3: VERIFIED, and the surviving N6 (at most two pages) is agreed not a finding.
**Driver:** `evidence/verify/verifier-report-03.md` (N2, P20, N5 killed; CI run 53278907630 success on 741675c).
**Alternatives considered:** a third-page row — rejected, the change has no page loop to bound, and "at most k" always survives its largest row; the transport's three-page rows already assert the loop.
**Evidence:** `reverify-03-mutant-N6.txt`; `src/payload/test/test_github_api_transport.py` `test_link_pages_are_followed_as_given`.
**Supersedes:** none
**Artifacts touched:** evidence/REPORT.md
