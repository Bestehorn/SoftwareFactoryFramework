# Decision Log

## DL-001 — 2026-12-30T17:49:50Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Tier M, as filed: new test infrastructure (a fake client, scenarios and a CI job) with a design choice in how the fake runs the real hooks.
**Driver:** issue #103 body, `Tier:` line; `proportionality.md` tier table.
**Alternatives considered:** S — refused, the ask spans a new client, a fixture, a CI job and their tests.
**Evidence:** issue #103 body (`get-issue 103`), `prompt.md` § Scope.
**Artifacts touched:** prompt.md, qa_log.md

## DL-002 — 2026-12-30T17:49:50Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** The GitHub-hosted e2e job does not run the AWS deployed-runner verifier, which stays runnable locally by one documented command; the design picks the mechanism, and no skip or silent guard is allowed.
**Driver:** AC-4/AC-5 run `--group e2e` in CI, and `test/e2e/e2e_runner_deployed.py` needs an AWS profile CI does not hold.
**Alternatives considered:** a credential guard that passes — refused, a disguised skip (`tests-must-not-fail.md`); a narrower CI command — refused, AC-5 names the e2e group.
**Evidence:** research/codebase-integration.md § Conflicts 1; `.github/workflows/ci.yml` header.
**Artifacts touched:** requirements.md (dispatched)

## DL-003 — 2026-12-30T17:49:50Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** The fake also accepts `--include-hook-events`, and an API-error exit fires the StopFailure hooks with the documented payload before a non-zero exit; the layout pins of `test_e2e_layout.py`, `test_forge_suite_layout.py` and `test_forge_gitlab_layout.py` are rewritten by this spec, keeping their intent; the scenarios run one at a time.
**Driver:** X1's leg passes `session_builder.HOOK_EVENTS_FLAG`; an API error reaches hooks only through StopFailure; the pins fail the moment the ask lands; X1's `refuse_distributed_run`.
**Alternatives considered:** none that meets AC-1, AC-2 and AC-5 together.
**Evidence:** research/codebase-integration.md § Conflicts 2–5; research/claude-headless-cli.md § API errors.
**Artifacts touched:** requirements.md (dispatched)

## DL-004 — 2026-12-30T18:58:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Accept the design's eight choices as written (script file beside the fake's copy; "Stop gate disabled" as no Stop entry run; one process from the initial conftest's `pytest_cmdline_main`; the verifier renamed in place; hooks run in entry order; the transcript in the client directory; one assistant event per turn; `--resume` UUID only), each reversible.
**Driver:** spec-review iteration-01 C6 (no entry recorded them); AC-2.1, AC-2.7, AC-4.2, UB-5.
**Alternatives considered:** as design.md § Design choices lists each refused option.
**Evidence:** design.md § Design choices; review/best-practice/iteration-01.md (D8 and D10 claims verified in the venv's pytest and xdist sources).
**Artifacts touched:** none

## DL-005 — 2026-12-30T18:58:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Iteration 01's 10 B findings group into 8 root causes (R1 to R8), all applied by restatement; best-practice B1 removes AC-1.2's flag condition on SessionStart's hook events, a correction of the criterion to the documented client rather than new scope.
**Driver:** review/review-latest.md; cli-reference `--include-hook-events` ("SessionStart and Setup hook events are always included").
**Alternatives considered:** keep the flag condition — rejected, the fake would write a stream the client never writes.
**Evidence:** review/*/iteration-01.md.
**Artifacts touched:** review/review-latest.md

## DL-006 — 2026-12-30T19:30:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Iteration 02's 3 B findings are 3 root causes (R9 to R11), all fixed by restating D1 and two oracle rows; the AC-1.7 checks test-architect B6 asks for are oracle rows of an existing criterion, not new scope, and the Node 20 residual points at the existing ledger rows instead of adding one.
**Driver:** best-practice B1, test-architect B5 and B6, standards C3 in review/*/iteration-02.md.
**Alternatives considered:** approve with B6 as a residual — rejected, a criterion whose oracle passes a wrong fake is untested.
**Evidence:** review/review-latest.md; docs/findings-ledger.md rows of 2026-11-22, #168 and #173.
**Artifacts touched:** review/review-latest.md

## DL-007 — 2026-12-30T19:40:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Approve the design after iteration 03 (every lane READY, 0 A, 0 B); its five non-gating C/D items are applied by restatement in the same author pass that writes tasks.md.
**Driver:** review/test-architect/iteration-03.md and review/best-practice/iteration-03.md READY; the other three lanes READY in iteration 02.
**Alternatives considered:** a fourth review iteration for the C items — rejected, none is material and scope is frozen.
**Evidence:** review/review-latest.md (iteration 03).
**Artifacts touched:** review/review-latest.md

## DL-008 — 2026-12-30T20:10:00Z — issue-work-orchestrator — phase:TASKS

**Decision:** Approve tasks.md after tasks iteration 01 (spec-review and test-architect READY, 0 A, 0 B); their C and D items are applied by restatement without a second iteration.
**Driver:** review/spec-review/tasks-iteration-01.md and review/test-architect/tasks-iteration-01.md, both `Verdict: READY`, all 33 coverage rows COVERED.
**Alternatives considered:** a second tasks iteration — rejected, no finding is material.
**Evidence:** the two lane files named above.
**Artifacts touched:** tasks.md (by spec-author)

## DL-009 — 2026-12-30T22:47:26Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Answer the VERIFY refutation by adding tests for the fake's existing refusal, matcher, turn-limit and append branches (R1–R5), each shown to kill the verifier's probe mutant, and fix the 13 positional call sites in one batch; no behaviour of the fake changes.
**Driver:** review/adversarial-verifier/verify-iteration-01.md R1–R5 (probes P1–P3 survived 66 passed); review/standards/verify-iteration-01.md B1.
**Alternatives considered:** narrow the AC mappings instead — rejected, the branches are D1/D3/D4 behaviour the criteria name.
**Evidence:** the two lane files named above.
**Artifacts touched:** test/test_fake_claude.py, test/test_e2e_layout.py, test/e2e/fake_claude.py, test/e2e/e2e_session_hooks.py, design.md (D3 hang row)

## DL-010 — 2026-12-30T22:47:26Z — issue-work-orchestrator — phase:VERIFY

**Decision:** `test/test_e2e_layout.py` imports `pluggy` through pytest's own dependency; `pyproject.toml` gains no entry.
**Driver:** review/standards/verify-iteration-01.md C1.
**Alternatives considered:** declare `pluggy` in the `dev` extra — a dependency change for a package pytest already requires.
**Evidence:** pytest's package metadata requires `pluggy`; `test_an_e2e_run_is_one_process` reads the conftest's hookimpl options.
**Artifacts touched:** none

## DL-011 — 2026-12-30T23:53:49Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Close verify-iteration-02's N1–N4 with test rows, and close every other uncovered refusal or handling branch of `test/e2e/fake_claude.py` in the same batch, found by a branch-coverage run rather than by probe, so a third verification has no untested branch of D1–D4 to find.
**Driver:** review/adversarial-verifier/verify-iteration-02.md §5 (probe P4, 20 mutations, survived with 117 passed).
**Alternatives considered:** accept the refutation as a residual for a test double — rejected, D1–D4 state these refusals and the mutants survive; fix only N1–N4 — rejected, a fourth probe would repeat the loop.
**Evidence:** verify-iteration-02.md §5 N1–N4; K1–K27 all killed (§2).
**Artifacts touched:** test/test_fake_claude.py

## DL-012 — 2026-12-31T01:50:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Close verify-iteration-03's survivors with three rows. S1: a timed-out entry is killed before its sleep ends. S2: two blocking entries give both reasons in entry order. S3: a step with no result gets an empty one. The E2E refutation is a GitHub 500 to `create-issue` in the forge job, which this change does not touch; it is answered by #215's recovery, not here.
**Driver:** review/adversarial-verifier/verify-iteration-03.md S1, S2 and the uncounted `KEY_RESULT` default; CI run 52873764461 attempt 3 (`forge_claim_race`, `POST …/issues` HTTP 500).
**Alternatives considered:** count S3 as no criterion: rejected, D3 states "empty when absent" and one row closes it.
**Evidence:** each row fails on its mutant (implementer report: S1 `Stop.count exists`, S2 one reason, S3a/S3b content); evidence/verify-fix3-green.txt; evidence/ci-verdict-3.txt.
**Artifacts touched:** test/test_fake_claude.py

## DL-013 — 2026-12-31T02:10:32Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept VERIFY at adversarial iteration 04 (VERIFIED). Security, test-architect and standards are READY. F.1 is ticked on run 52881103744, and the PR merges after the CI run of this evidence commit.
**Driver:** review/adversarial-verifier/verify-iteration-04.md (VERIFIED); evidence/ci-verdict-4.txt (10 of 10 jobs success on afd808d).
**Evidence:** the two files named above; evidence/REPORT.md.
**Artifacts touched:** tasks.md (F.1), evidence/REPORT.md, evidence/ci-verdict-4.txt
