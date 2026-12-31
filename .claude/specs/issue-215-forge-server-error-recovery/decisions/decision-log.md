# Decision Log

## DL-001 — 2026-12-31T01:20:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S. A GitHub 500 is absorbed in the forge suite's fixtures, not in the shipped transport. A fixture's `create-pr` that fails on a 5xx reads the head's pull requests back with `list-prs`; it resends only when none is open, within a bound. The teardown's repository DELETE resends on a 5xx within a bound, and a 404 counts as deleted, as `delete_leftover` counts it.
**Driver:** #215 work items 1 and 2. In runs 52869929623 and 52873764461 (attempts 1 and 2) the `forge` job went red on GitHub 500s to `POST …/pulls` and `DELETE …/repos/…`.
**Alternatives considered:** Resend a 500 to POST and DELETE in `transport.py`: rejected; it changes shipped behaviour for every project and #161's deliberate policy (DL-004 there: a label DELETE is sent once). A `create-pr` read-back in `pulls.py`: rejected for this change; it is shipped behaviour too, and the observed damage is only the test suite's.
**Evidence:** #215 body (Ask, Where); the runs' `get-logs --failed-only` outputs quoted on #215 and in the PR #213 and #214 CI records.
**Artifacts touched:** `change.md`

## DL-002 — 2026-12-31T01:40:00Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** Widen the change to `create-issue`: a 5xx answer is read back by the sent title and resent only when none is listed, and every `create-issue` of `test/forge/` goes through one helper. Apply iteration-01's B1 (a resend answered 422 gets one more read-back), C1, D1 and D2, with a pause before every read-back.
**Driver:** CI run 52873764461 attempt 3: `forge_claim_race.py::test_concurrent_claimers_leave_one_holder` failed because `create-issue` `POST …/issues` answered HTTP 500. That refutes the residual "none is observed failing", and #215's ask names any POST. Also review/spec-review/iteration-01.md B1.
**Alternatives considered:** keep `create-issue` a residual: rejected, it is now observed failing the job #215 exists to keep green. A second issue: rejected, one root cause makes one issue (`issue-filing-discipline.md`). Rerun a test that a 5xx failed: rejected, a retry dodge (`tests-must-not-fail-procedures.md`, network flakiness).
**Evidence:** issue-103 spec `evidence/ci-verdict-3.txt` (attempt 3); review/spec-review/iteration-01.md#B1.
**Artifacts touched:** `change.md` (by spec-author)

## DL-003 — 2026-12-31T01:51:52Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** Approve change.md at review iteration 02 (0 A, 0 B). Its two C items, the `--title-file` match and AC-6's count, are applied by restatement, and implementation begins.
**Driver:** review/spec-review/iteration-02.md, `Verdict: READY`; tier S allows at most 2 iterations.
**Evidence:** review/spec-review/iteration-02.md C1, C2.
**Artifacts touched:** `change.md`

## DL-004 — 2026-12-31T03:55:06Z — issue-work-orchestrator — phase:VERIFY

**Decision:** origin/main d507b71 is merged into the branch, not rebased onto: the branch was already pushed. In the conflicting docstring hunk of `test/test_forge_suite_layout.py`, both paragraphs are kept, #103's before #215's.
**Driver:** PR #217 went `dirty` after #213 and #216 merged. Both appended paragraphs after the #168 paragraph.
**Alternatives considered:** rebase and force-push (rejected: it rewrites a pushed branch).
**Evidence:** merge commit e34e0f0; the code-merge-reviewer report (247 passed on four files, 97 passed on four more).
**Artifacts touched:** `test/test_forge_suite_layout.py`, `docs/findings-ledger.md`

## DL-005 — 2026-12-31T03:55:06Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept the fix. The AC-2 refutation is answered with test rows only: the guard already existed and had no test.
**Driver:** review/adversarial-verifier/verify-iteration-01.md (REFUTED AC-2, M33) and verify-iteration-02.md (VERIFIED).
**Alternatives considered:** none
**Evidence:** evidence/verify-fix-green.txt (97 passed); CI run 52895580937 success on f05f555.
**Artifacts touched:** `test/test_forge_support.py`, `evidence/REPORT.md`
