# Test architect — design review, iteration 02 (delta, issue #191)

## Iteration-01 findings

| Finding | Status | Evidence |
|---|---|---|
| B1 | RESOLVED | C4 start bullet (DL-014); row AC-2.2 `test_team_start_loses_a_concurrent_create`, both wrappers, a line naming `sff-claim-<N>` holding no `answered <status>`. Red for the right reason: with `_acquire` unchanged the line is the create's `answered 409`. The GitLab judge `_refusal_problem` accepts the label outside a transport answer. |
| B2 | RESOLVED | Row AC-2.1: target assigned to another login with the in-progress label, exit 0, exact request list. `_acquire_claim_label` re-reads only on a create error, so read, create, fresh read is the list. |
| B3 | RESOLVED | Property and row pass `--claims=<text>`. |
| B4 | RESOLVED | C3 step 1 returns None for `CLAIMS_READ`; row UB-1 adds read rows to `test_a_failing_install_mode_import_refuses_naming_it` and `test_an_import_of_install_mode_that_raises_refuses_naming_it`, both present. |
| C1 | RESOLVED | AC-2.5 "holds `no-commit`"; rows AC-2.5, UB-1 (`claims: null` in a committed record). |
| C2 | RESOLVED | Row AC-5.1 over the four verbs, `sff-test-*` target. |
| C3 | RESOLVED | Row AC-3.1 serves two pages. |
| C4 | RESOLVED | `merged or closed`; one message, `private`, `every contributor can write`. |
| C5 | RESOLVED | UB-2 cites `test_a_no_commit_text_claims_locally_and_keeps_the_notes`; UB-4 cites `github_wrapper_fixtures.py` `_start_cases`; both present. |
| C6 | RESOLVED | Testing Strategy, assertion before each new name. |
| D1 | RESOLVED | `agreement_layout`. |

## New findings

### B1 — GitLab's mixed-form target read has no case that goes on
Severity: B
Location: design.md § Testing Strategy rows AC-2.1 and AC-2.5 (`test_a_mixed_form_target_is_refused_after_one_read`)
Defect: every listed case of `_refuse_the_target_as_claims`'s read refuses, and no row fixes a GitLab team verb of mixed form that proceeds, so an implementation refusing every mixed form (for one, comparing a member the answer does not hold, which DL-015's "not an integer `id` or a string `path_with_namespace`" branch turns into a refusal) passes every row.
Material-because: AC-2.1: a team whose `gitlab.project_id` is numeric and whose place is a path, or the reverse, could never start.
Proposed-edit: append to the `test_a_mixed_form_target_is_refused_after_one_read` cell: "; both mixings (a numeric target with a path place, a path target with a numeric place), the read answering another project's integer `id` and string `path_with_namespace`: that one `GET` first, then the target issue's read and the place's label read, create and re-read, exit 0".

### C1 — DL-014's `409` bound has no other-status case
Row AC-2.2, GitLab, add: "a create answering `403` with the re-read showing none: exit 1 with the create's own `answered 403` line", so the refusal stays limited to `409` as C4 states.

### C2 — "only the two reads sent" where the place's read fails
Step 6 reads the place and then the target and a raising read refuses, so a place answering `404` can be refused after one read. Row AC-2.5: "a place whose read, or the target's, answers `404` or no integer `id`: exit 2, no request but step 6's reads, no write".

### C3 — AC-6.1's stop clause named by description
Row AC-6.1: "the stop on any other exit" → "`any other exit` and `standard error`" (C6's words), so the token is a literal.

### C4 — AC-6.3 tokens short of the criterion
Row AC-6.2, AC-6.3 adds `or above`, the two role-page URLs, the second quote `can access every repository that you can access`, and the same-owner clause (`selects both`).

### C5 — cases that pass before are not marked
Today start and release in a no-commit or unreadable record exit 2 naming the record (`github_wrapper.py` `NO_COMMIT_REFUSAL` carries `{record}`, as GitLab `NO_COMMIT_LINE` does; `UNREADABLE_RECORD_REFUSAL`, `UNREADABLE_LINE`), and the claim check is kind None (GitLab `_handler_kinds` lists no `claim_check_issue`), so it reads the target. Mark "(passes before)" on those cases of `test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone`, on `test_outside_team_mode_the_claim_verbs_address_the_target`, and on the claim-check row of the two import tests; the list-verb cases carry the red.

### C6 — the import tests' read rows need their own oracle
Both functions assert a refusal (exit 2, nothing sent). Row UB-1: "…as rows that read the target: exit and requests as the no-record control (GitHub `assert_sent_as_the_control`, GitLab `assert_same`)".

## Coverage

Wave: "—", no `tasks.md` yet.

| Criterion | Test(s) | Kind | Status |
|---|---|---|---|
| AC-1.1 | `test_set_records_the_claims_place`, `test_set_without_claims_writes_no_claims_member` | example | COVERED |
| AC-1.2 | `test_set_accepts_exactly_the_claims_places` (`=` form), `test_committed_with_claims_is_refused_and_writes_nothing` | property, example | COVERED |
| AC-1.3 | `test_get_claims_prints_the_place_or_none`, `test_a_bad_claims_member_exits_1_naming_the_record` | example | COVERED |
| AC-2.1 | `test_team_start_claims_on_the_place_and_only_reads_the_target`, `..._not_open` | example | GAP (B1) |
| AC-2.2 | the four `test_team_start_*`, GitLab `409` case | example | COVERED |
| AC-2.3 | the five `test_team_release_*` | example | COVERED |
| AC-2.4 | `test_team_claim_check_exits_3_only_when_open_and_the_place_holds_no_label` | example | COVERED |
| AC-2.5 | unreadable record, bad place over four verbs (id compare, `404`, no `id`), mixed form | example | COVERED |
| AC-3.1 | `test_the_list_verb_prints_every_claim_label_of_the_place`, `..._outside_team_mode` | example | COVERED |
| AC-4.1 | `test_team_mode_runs_one_claim_check` | example (hook) | COVERED |
| AC-4.2 | `test_the_claims_reader_agrees_with_install_mode`, copies, no process | property, example | COVERED |
| AC-5.1 | `test_the_marker_refuses_a_claims_place_that_is_not_a_test_one` | example | COVERED |
| AC-6.1 | `test_the_team_claim_at_each_site`, `test_every_start_and_release_in_a_work_text_names_the_run` | text | COVERED |
| AC-6.2 | `test_rule_8_asks_the_team_question`, `test_rule_8_asks_the_disclosure_question` | text | COVERED |
| AC-6.3 | `test_rule_8_asks_the_team_question` | text | COVERED |
| AC-7.1 | `test_team_claimers_race_on_the_claims_place` (`forge`, `forge-gitlab`) | end to end | COVERED |
| UB-1 | `test_outside_team_mode_the_claim_verbs_address_the_target`, the two import tests, compat and race tests | example | COVERED |
| UB-2 | `test_every_refused_verb_exits_2_and_sends_nothing`, `test_reads_and_pushes_are_unchanged_in_no_commit`, `test_no_commit_allows_the_worktree_without_running_the_wrapper`, `test_a_no_commit_text_claims_locally_and_keeps_the_notes` | example | COVERED |
| UB-3 | `test_every_subcommand_is_classified`, `test_a_write_call_naming_the_claims_place_is_refused` | example | COVERED |
| UB-4 | one-text test, `_start_cases`, `test_issue_of_label_reads_only_claim_label_names` | example | COVERED |
| UB-5 | `test_a_claims_member_changes_no_mode` | example | COVERED |
| UB-6 | `test_the_marker_refusal_comes_first` (extended) | example | COVERED |

The end-to-end check stays automated, with no human step, in the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml`.

COVERED: 21. GAP: 1.

Residual candidates: none.

Verdict: NOT-READY
A: 0 B: 1 C: 6 D: 0
