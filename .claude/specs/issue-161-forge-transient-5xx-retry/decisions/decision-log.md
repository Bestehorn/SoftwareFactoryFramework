# Decision Log

## DL-001 — 2026-12-26T11:43:28Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S: one retry policy for transient 5xx answers in the two product transports, idempotent methods only.
**Driver:** #161 body "S if only GET/HEAD are retried"; AC-4 of the ask already names requests the policy does not retry; proportionality.md (smaller tier when in doubt).
**Alternatives considered:** tier M with a reconciled create retry (POST of an issue, PR or MR read back after a 5xx), which adds a command-layer mechanism the ask does not need.
**Evidence:** src/payload/scripts/github_api/transport.py Transport._send; src/payload/scripts/gitlab_api/transport.py Transport._send; #161 Tier line
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2026-12-26T11:43:28Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Retry 500, 502, 503 and 504 answers to GET, HEAD, PUT and DELETE, at most 3 times, waiting an integer Retry-After else 2, 4 and 8 seconds; POST and PATCH (GraphQL included) raise on the first 5xx, so no create is ever resent (AC-3 by construction).
**Driver:** RFC 9110 section 9.2.2 (GET, HEAD, PUT, DELETE are idempotent; POST and PATCH are not); docs/api-reference/github/conventions.md lists 500/502/503/504 as server errors; observed 502s on GET and PUT in CI runs 51616354579, 51937037639, 51939646843, 51941613638.
**Alternatives considered:** GET/HEAD only (leaves the observed PUT merge 502); POST retried with a read-back (needs a per-endpoint key; issues have none).
**Evidence:** #161 Source section; ci-verdict of #100 (run 51939646843); trunk run 51941613638 forge-gitlab GET labels 502
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2026-12-26T11:44:18Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The transient statuses are 502, 503 and 504 only (500 still raises on the first answer), and the wait is a fixed backoff of 2, 4 and 8 seconds with no Retry-After read for a 5xx.
**Driver:** RFC 9110 sections 15.6.3 to 15.6.5 (502, 503, 504 are gateway or temporary conditions; 500 is an unexpected condition); every 5xx observed in #161's runs is a 502; existing suites script 500 answers to reads (test_gitlab_api_ci, test_gitlab_api_label, test_gitlab_api_issue_search, github_wrapper_fixtures LABEL_READ_FAILS) whose meaning would change.
**Alternatives considered:** 500 included (changes those suites and retries real server faults); honouring Retry-After (an unbounded wait unless capped).
**Evidence:** src/payload/test/github_wrapper_fixtures.py LABEL_READ_FAILS, CREATE_ANSWER_LOST; src/payload/test/test_gitlab_api_ci.py SERVER_ERROR
**Supersedes:** DL-002 (its status set and its Retry-After wait only)
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2026-12-26T12:00:53Z — issue-work-orchestrator — phase:REVIEW

**Decision:** Accept review A1: DELETE leaves the resent set, which is now GET, HEAD and PUT; C1 to C5 applied as restatements and one test row.
**Driver:** review/combined/iteration-01.md#A1: a resent GitHub `issues/delete-label` deletes by name and could retire a claim label another host created after a lost answer.
**Alternatives considered:** keep DELETE and exempt label deletes in the command layer (a new mechanism after the scope freeze).
**Evidence:** src/payload/scripts/github_api/commands/claim.py _retire_claim_label; src/payload/scripts/gitlab_api/commands/issue.py _retire_claim_label (deletes by id)
**Supersedes:** DL-002 (its method set only)
**Artifacts touched:** change.md, decisions/decision-log.md

## DL-005 — 2026-12-26T12:07:13Z — issue-work-orchestrator — phase:REVIEW

**Decision:** Approve change.md as reviewed after iteration 02, the tier-S cap: B1 (size) is closed by measurement and C1, C2 and D1 are applied as restatements.
**Driver:** review/combined/iteration-02.md#B1 (8,061 B on disk, CRLF); proportionality.md tier S max 2 iterations.
**Evidence:** `wc -c change.md` 7821 after the two cuts B1 proposed, LF line endings, no line over 120 columns
**Artifacts touched:** change.md, decisions/decision-log.md

## DL-006 — 2026-12-26T13:03:21Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept V1-1 and V1-2 and rework once: GitHub's spent error names the requests actually sent, and a row on each forge pins the rate-limit bound across interleaved 5xx answers; V1-3 and V1-4 are notes.
**Driver:** evidence/verify/verify-01.md#V1-1 (a 5xx that reset the rate-limit count survives), #V1-2 (`_transient_failure` names the constant `TRANSIENT_MAX_RETRIES + 1`).
**Evidence:** src/payload/scripts/github_api/transport.py _transient_failure; the verifier's probe (one rate limit and four 502s: 5 sent, message says 4)
**Artifacts touched:** decisions/decision-log.md
