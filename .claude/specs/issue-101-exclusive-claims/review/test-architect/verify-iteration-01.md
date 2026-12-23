# Test Architect — VERIFY iteration 01 (issue #101, diff 9e52239..9b0d08a)

Counts: A 0, B 1, C 2, D 0.

### B1 — GitHub's start refusal is never checked for naming the holder
Severity: B
Location: `src/payload/test/github_wrapper_fixtures.py` § `_start_cases` (AC-2.1)
Defect: No GitHub test fails if a refusal stops naming the holder. The golden refusal cases have no `log`. The forge
`_is_claim_refusal` accepts a standard error that names only `sff-claim-<N>`, and every refusal from
`_refuse_held_claim_label` / `_acquire_claim_label` contains it ("its claim label {label.name} names ..."). So
`_holder_text` can return any text and every test still passes. Searching `worker-b|e5f6a7b8|_holder_text` over
`src/payload/test` and `test` at 9b0d08a finds only the fixtures' constants. GitLab's version of the case does check
it: `issue-start-another-host-refused` has `logged=(OTHER_CLAIM_HOST, OTHER_CLAIM_RUN)`.
Material-because: the AC-2.1 clause "name the holder where it can read one" has no test on GitHub.
Proposed-edit: in `_start_cases`, add `log=LogExpectation(refusal=(r"\bworker-b\b", r"\be5f6a7b8\b"), withheld=())`
to `exit-1/another-claimers-label-refused`, `exit-1/force-leaves-another-claimers-label` and
`exit-1/lost-race-writes-only-the-create`, and add `log=LogExpectation(refusal=(r"\be5f6a7b8\b",), withheld=())` to
`exit-1/another-run-of-this-host-refused`.

### C1 — The race tests have no passing capture yet
Severity: C
Location: `tasks.md` § T22 (AC-1.1, P1)
Defect: `evidence/green/wave-4.txt` runs only `test_forge_suite_layout.py` and `test_forge_gitlab_layout.py`
("22 passed"). Neither `forge_claim_race.py` has run against a forge. Both do assert P1 strictly
(`assert len(winners) == 1`, every loser checked as a claim refusal, and exactly one claim record, the winner's), but
the only capture that can prove them passing is T22's `forge` and `forge-gitlab` job verdict.
Proposed-edit: none in this pass. T22 quotes both jobs' run ids and conclusions on the PR head before AC-1.1 and P1
count as passed.

### C2 — No GitHub case has the verify re-read find another claimer's label
Severity: C
Location: `src/payload/test/github_wrapper_fixtures.py` § `_start_cases` (AC-1.2, D3 step 8)
Defect: `claim-label-not-on-re-read` covers only an absent label. If `label.holder == claimer` were dropped from
`_verify_claim`, every test would still pass. GitLab covers this case (`re-read-label-names-another-claimer`).
Proposed-edit: add `start-issue/exit-1/claim-label-names-another-on-re-read`. Its routes are the
`claim-label-not-on-re-read` routes with `claim_label_reads(replies=(NOT_FOUND,
label_held(description=OTHER_CLAIMER_DESCRIPTION)))` in place of `no_claim_label`; it expects `writes=acquiring`,
exit 1 and `c_only=True`.

## Coverage

Capture keys: W1 = `green/wave-1.txt` (526 passed), W2 = `wave-2.txt` (757), W3 = `wave-3.txt` (625),
W4 = `wave-4.txt` (collection and layout only), T22 = the CI forge jobs (pending). "golden" = `_start_cases`,
`_release_cases` or `_claim_check_cases` in `github_wrapper_fixtures.py`; "GL" = `test_gitlab_wrapper_compat.py`;
"forge" = both `forge_claim_race.py`.

| Criterion | Tests | Capture | Status |
|---|---|---|---|
| AC-1.1 | `test_run_together_*` / `test_processes_started_together_all_start_before_any_is_waited_for` (support); golden `lost-race-writes-only-the-create`; GL `issue-start-create-conflict-another-holds`; forge `test_concurrent_claimers_leave_one_holder` | W1, W2; T22 | COVERED (E2E pending, C1) |
| AC-1.2 | golden `open-and-unclaimed`, `claim-not-on-re-read`, `claim-label-not-on-re-read`; GL `issue-start`, `re-read-label-names-another-claimer`; forge `_assert_held` | W2 | COVERED (C2) |
| AC-1.3 | golden `CLAIM_RECORD_POSTED` exact body; GL `claim_record_post`; forge `records == [expected]` | W2 | COVERED |
| AC-1.4 | golden `your-claim-re-claimed-writes-nothing`, `your-claim-completed-posts-nothing`, `strict-refuses-your-own-claim`; GL `issue-start-reclaim-*`; forge reclaim test | W2 | COVERED |
| AC-1.5 | `test_a_claimer_id_no_claim_can_record_is_a_usage_error`, `test_a_start_refuses_a_defaulted_host_name_no_claim_can_record`; GL `test_a_bad_claimer_value_is_a_usage_error`, `test_a_defaulted_host_outside_the_grammar_is_refused`; parity `PARSER_ADDITIONS`; claim-label examples | W1, W2 | COVERED |
| AC-2.1 | golden `another-claimers-label-refused`, `force-leaves-*`, `label-naming-no-claimer-refused` (no writes); GL `issue-start-another-host-refused` (holder logged) | W2 | GAP (B1, GitHub holder naming) |
| AC-2.2 | golden `legacy-claim-refused`, `your-assignment-without-the-in-progress-label-refused`, `label-without-an-assignee`, `force-takes-over`; GL `issue-start-legacy-*` | W2 | COVERED |
| AC-3.1 | golden `your-claim-retired-then-the-issue-cleared`, `retire-answers-404-writes-nothing-more`; GL `issue-release-own-claim`, `issue-release-retire-answers-404`; forge retire test | W2 | COVERED |
| AC-3.2 | golden `another-claimers-label-writes-nothing`, `another-run-of-this-host-writes-nothing`, `label-naming-no-claimer-writes-nothing`; GL `issue-release-*-refused`; forge reclaim test | W2 | COVERED |
| AC-3.3 | golden `label-and-your-assignment-dropped`, `another-assignee-kept`; GL `issue-release` (keeps two others) | W2 | COVERED |
| AC-3.4 | golden `claim-host-retires-that-hosts-claim`; GL `issue-release-claim-host-retires-any-run`; forge | W2 | COVERED |
| AC-3.5 | golden and GL `claim-host-*-writes-nothing` (no label, another host, no claimer); forge | W2 | COVERED |
| AC-3.6 | `test_the_steward_release_retires_the_claim_label_first`, `test_the_steward_carries_the_claim_label_prefix` | W1 | COVERED |
| AC-4.1 | golden claim-check open/closed x label/in-progress/assignee; GL `claim_check_cases`; forge `test_claim_check_counts_the_claim_label` | W2 | COVERED |
| AC-5.1 | `PRESENT_ROWS` at `WORK_ISSUE_STEP_2`, `SELECT_*` incl. `HOST_ID_STATEMENT` | W3 | COVERED |
| AC-5.2 | `PRESENT_ROWS`; `test_every_start_and_release_in_a_work_text_names_the_run`; `test_a_resolved_issue_is_released_after_its_close` | W3 | COVERED |
| UB-1 | golden `claim-label-read-fails`; GL `claim-label-read-error`; `src/hooks/gate_claim.py` not in the diff | W2 | COVERED |
| UB-2 | `test_a_start_given_neither_option_claims_for_*`, `test_a_release_given_neither_option_retires_*`; GL `test_the_default_claimer_claims_and_releases`; parity | W2 | COVERED |
| UB-3 | golden `not-open`, `assigned-to-another`, `force-takes-over`, `claim-not-on-re-read`; GL `test_issue_start_refusals` | W2 | COVERED |
| UB-4 | golden exact `writes`, no `PATCH` route; GL exact `PUT` bodies | W2 | COVERED |
| UB-5 | `test_a_claim_record_is_no_steward_line_and_is_marked_once`; steward request-order test | W1 | COVERED |
| UB-6 | usage-error tests (exit 2, no request); refusals exit 1; marked-once test | W1, W2 | COVERED |
| P1 | forge `assert len(winners) == 1`, both forges | T22 | COVERED (pending, C1) |
| P2, P3 | golden exact ordered `writes`; GL exact exchanges | W2 | COVERED |
| P4 | `test_github_api_claim_label_properties.py` (Hypothesis, both copies, own alphabet) | W1 | COVERED |
| P5 | golden and GL claim-check cases | W2 | COVERED |

Every capture matches the files its wave declares. No skip, xfail or weakened assertion is in the diff; the replaced
`ABSENT_ROWS` / `PRESENT_ROWS` rows are the ones requirements.md names.

COVERED 21, GAP 1 (AC-2.1).

Verdict: NOT-READY (0 A, 1 B)
