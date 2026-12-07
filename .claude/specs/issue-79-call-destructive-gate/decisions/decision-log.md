# Decision Log

## DL-001 — 2026-12-07T10:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M (the issue's own); Q1 is the operator's "Refuse outright (Recommended)" with the test-marker exception for `sff-test-*` targets; Q2 per member; Q3 `git/delete-ref` in, token revoke/rotate out.
**Driver:** issue #79 "Tier: M — both forges' `call` and the forge-test teardown, with a design choice (Q1)"; the operator's answer (comment 7478618234); AC-5's pattern scan over both registries needs a designed scope and allow-list.
**Alternatives considered:** tier S — `change.md` cannot hold AC-5's scope and allow-list and both forges' exceptions under 8,000 bytes.
**Evidence:** issue #79 body and comments 7420811770, 7420983606, 7478618234; `src/payload/scripts/github_api/commands/call.py` `GATED_OPERATIONS`, `refuse_gated`, `path_values`; `src/payload/scripts/gitlab_api/commands/call.py` `GATED_OPERATIONS`; `test/forge/ephemeral.py` `_deletion_arguments`; `test/forge_gitlab/ephemeral.py` `PROJECT_DELETION`.
**Artifacts touched:** prompt.md, qa_log.md

## DL-002 — 2026-12-07T10:55Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The class lives in a new per-forge `DESTRUCTIVE_OPERATIONS` table (reason, sending subcommand, optional gated members), refused by a new `refuse_destructive` step after the path values are resolved; `GATED_OPERATIONS` and its refusals are unchanged.
**Driver:** AC-1.4's marker exception needs the resolved target, known only after `path_values` / `call_values`; `GATED_OPERATIONS` is refused before the look-up (UB-4).
**Alternatives considered:** add the class to `GATED_OPERATIONS` — no exception is possible there without reordering every refusal.
**Evidence:** design.md D1, D2; `github_api/commands/call.py` `cmd_call` (refusal order).
**Artifacts touched:** design.md

## DL-003 — 2026-12-07T10:55Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The marker constant, the `sff-test-` prefixes and the target predicates move into each package's `commands/_common.py`; the entry scripts import them under their existing names.
**Driver:** the packages may not import their entry scripts; one predicate per forge keeps the entry guard and `call`'s exception the same judgement.
**Alternatives considered:** a copy of the predicate in `call.py` — two definitions of "ephemeral" per forge.
**Evidence:** design.md D3; `github_wrapper.py` `_test_marker_set`, `_refuse_unless_ephemeral`; `gitlab_wrapper.py` `_is_ephemeral_project`.
**Artifacts touched:** design.md

## DL-004 — 2026-12-07T10:55Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Every match of AC-4.1's pattern beyond the issue's Where list is gated when it destroys the repository's content, history, access or secrets (four more GitHub secret writes; GitLab tag delete, release delete, project-webhook delete, avatar upload with `visibility`) and allowed, with its reason, otherwise (label `archived`, registry tag deletes, fork and snippet `visibility`).
**Driver:** issue AC-5 ("neither gated nor explicitly allowed"); the class as the issue words it.
**Evidence:** design.md D4 (each record with its reason; the GitLab fork-visibility rule cited from docs.gitlab.com/api/project_forks/).
**Artifacts touched:** design.md

## DL-005 — 2026-12-07T10:55Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Existing tests that send a call of the class change on purpose (design.md D5): the GitHub golden `string-and-json-body-members` uses `assignees` for `labels`; the two contract tests call member-gated records without the gated members; the GitHub multi-segment and GitLab DELETE cases move to records outside the class.
**Driver:** UB-4 ("no assertion edited but those design.md D5 names"); the spec-author's report (facts 1, 2).
**Evidence:** design.md D5; `src/payload/test/test_github_api_call.py`, `src/payload/test/test_gitlab_api_call.py`, `test/test_{github,gitlab}_wrapper_contract.py`.
**Artifacts touched:** design.md

## DL-006 — 2026-12-07T11:55Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Iteration 1's 8 B applied (no rejection); the map check of AC-5.2 moves to `test/test_{github,gitlab}_wrapper_contract.py`, a table-equality test pins `DESTRUCTIVE_OPERATIONS` to the literal class lists, the package predicate is `marker_set` (not `test_*`), and three residual IDs are cut to keep `## Residuals` at 10 lines.
**Driver:** review/review-latest.md B-T5, B-T4; standards C1; `proportionality.md` (Residuals ≤ 10 lines).
**Evidence:** review/*/iteration-01.md; review/delta-it1-it2-{requirements,design}.diff.
**Artifacts touched:** requirements.md, design.md

## DL-007 — 2026-12-07T12:40Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Iteration 2's 3 B applied: the `--query` route is told from the base's refusal by AC-2.1's record (both exit 2); AC-5.2 is checked by per-forge word lists; the sweep's age is named `LEFTOVER_AGE`. One wave keeps design-named interfaces between its IMPL tasks; UB-1 and UB-5 are held by named existing tests in the Final section, with no TEST task.
**Driver:** review/review-latest.md (iteration 2) B-Q, B-MAP, B-DUR; spec-author's tasks report (T3/T4 green on the base by design).
**Alternatives considered:** a second wave holding only `_common.py` and the `OP_` constants — splits one change in two commits for no proof gained.
**Evidence:** review/*/iteration-02.md; review/delta-it2-it3-*.diff; tasks.md "Final".
**Artifacts touched:** requirements.md, design.md, tasks.md

## DL-008 — 2026-12-07T13:25Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Design approved at iteration 3 of 4 (A+B 0, test-architect TEST-READY, 0 GAP); its remaining C/D applied in one pass without a round. Standards' iteration-3 B is a tasks defect (same-wave dependencies, unspelled GitLab `OP_` names), deduped into tasks T-B1; its design half is a naming rule added to D1.
**Driver:** `spec-phase-review.md` readiness gate; review/review-latest.md (design iteration 3, tasks iteration 1).
**Evidence:** review/*/iteration-03.md; review/{spec-review-agent,test-architect}/tasks-iteration-01.md.
**Artifacts touched:** requirements.md, design.md, tasks.md

## DL-009 — 2026-12-07T16:40Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Proof rejected (cycle 1 of 3) before the push: reopen T1 and T2 for two test gaps (GitLab not-under-the-root case given an ephemeral `id`; a GitHub class call with a second fault refused as the class); the code at 9d184dd stays. The VERIFY panel's wording notes (four `OP_` comments' AC, two GitLab docstrings) are applied; standards C1/C2 and D1 are left as they are (mixed codebase practice; a refactor beyond the ask); security C1 (rename into `sff-test-*`) is a ledger row.
**Driver:** evidence/verify/refutation-report.md REFUTED AC-3.2, AC-2.1; review/test-architect/verify-01.md B1; review/*/verify-01.md (others CLEAN).
**Evidence:** the verifier's mutant runs (`takes_project` removed: 107 passed; `refuse_destructive` after `check_call`: 168 passed).
**Artifacts touched:** src/payload/test/test_{github,gitlab}_api_call_destructive.py, GitLab family/`_common.py` comments, docs/findings-ledger.md
