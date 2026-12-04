# Decision Log

## DL-001 — 2026-12-04T19:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S; the issue's two open questions are settled: GitLab `call` sends `verify#update-a-variable` and `ai-coding#update-a-merge-request` (neither is in its `GATED_OPERATIONS`), so assets may point at them; GitLab assignee replacement is out of scope (a ledger row).
**Driver:** issue #78 "Tier: S … M if it builds a new GitLab verb" — no new verb is built; title "four GitHub verb defects".
**Alternatives considered:** a new GitLab variable or MR-edit verb (tier M, the convenience-layer spec's job).
**Evidence:** `src/payload/scripts/gitlab_api/commands/call.py` `GATED_OPERATIONS`; `gitlab_api/families/verify.py` `verify#update-a-variable`; `gitlab_api/families/ai_coding.py` `ai-coding#update-a-merge-request`.
**Artifacts touched:** prompt.md, qa_log.md

## DL-002 — 2026-12-04T19:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** `get-logs --failed-only` selects the failed jobs from the run's jobs listing, as chess `daa42bebd6` does, and a red run with no failed job exits 1; `wait-run` defaults to 540 s, the bound every rule names.
**Driver:** issue #78 AC-2, AC-5; `parallel-by-default.md` "`wait-run <id> --timeout-seconds 540`".
**Alternatives considered:** filter entry names by another word — GitHub names entries after the job and step, so no word selects failures.
**Evidence:** chess `git show daa42bebd6 -- scripts/github_wrapper.py` (`_failed_jobs`, `_entry_job_key`, `_judge_no_failed_job`); `github_api/commands/ci.py` `FAILED_ENTRY_MARKER`, `WAIT_RUN_DEFAULT_TIMEOUT_SECONDS`.
**Artifacts touched:** change.md

## DL-003 — 2026-12-04T19:20Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** `get-logs --failed-only` prints each failed job's OWN log (`actions/download-job-logs-for-workflow-run`), not the archive entries chess matches by job key.
**Driver:** AC-2 of change.md; one record per failed job needs no name-mangling rule (chess's `JOB_KEY_UNSAFE_PATTERN`).
**Alternatives considered:** chess's archive matching with a per-job fallback — two paths for one outcome.
**Evidence:** `docs/api-reference/github/rest/actions.md` "Download job logs for a workflow run" (`302`, `job_id`); spec-author report (fork's `_fetch_job_log_content` docstring).
**Supersedes:** DL-002 (its "as chess `daa42bebd6` does" clause only)
**Artifacts touched:** change.md

## DL-004 — 2026-12-04T19:45Z — issue-work-orchestrator — phase:SPEC-REVIEW

**Decision:** AC-1.8 states that deleting a head branch closes the GitLab MR; its source citation lives here, not in change.md (cap).
**Driver:** review/spec-review-agent/iteration-01.md#B1 (the bytes for B1's added sites).
**Evidence:** gitlab-org/gitlab `app/services/merge_requests/refresh_service.rb` `close_upon_missing_source_branch_ref` (runs `MergeRequests::CloseService` on each MR whose source branch no longer exists); gitlab-foss MR !16690.
**Artifacts touched:** change.md

## DL-005 — 2026-12-04T21:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Proof rejected (cycle 1 of 3): reopen T1 and T3 to add the tests the verifier showed missing; the code stays as it is.
**Driver:** evidence/verify/refutation-report.md REFUTED AC-1.9, AC-2, AC-3 (mutants survived: `RED_RUN_CONCLUSIONS` cut to `startup_failure`; the non-list DELETE guard removed; the old housekeeping order restored).
**Alternatives considered:** accept with the gaps recorded as residuals — the ask's AC-2 behaviour would be unpinned.
**Evidence:** evidence/verify/refutation-report.md; CI run 47416556498 success on c1cab137.
**Artifacts touched:** src/payload/test/github_wrapper_fixtures.py, test/test_wrapper_verb_instructions.py, docs/findings-ledger.md (steward row restated)
