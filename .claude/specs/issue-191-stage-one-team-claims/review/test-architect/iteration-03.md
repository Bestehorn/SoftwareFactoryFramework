# Test architect — design review, iteration 03 (delta, issue #191)

Scope: the test rows changed since iteration 02 (AC-2.2, AC-2.5, AC-6.1, AC-6.2/AC-6.3, UB-1), the Testing Strategy
preamble's "passes before" sentence, and row C9. Unchanged text was not re-reviewed.

## Iteration-02 findings

| Finding | Status | Evidence |
|---|---|---|
| B1 | RESOLVED | Row AC-2.5, `test_a_mixed_form_target_is_refused_after_one_read` now holds both mixings (a numeric target with a path place, a path target with a numeric place), the read answering another project's integer `id` and string `path_with_namespace`, then the target issue's read and the place's label read, create and re-read, exit 0. An implementation that refuses every mixed form exits 2 there and fails the row. Both members are served, so the case passes whichever member C4 compares. |
| C1 | RESOLVED | Row AC-2.2, GitLab: a create answering `403` with the re-read showing none exits 1 with the create's own `answered 403` line. The oracle matches the code. `gitlab_api/commands/issue.py` `_acquire` re-reads on any create error and re-raises when the label is absent. C4 limits DL-014 to `409`, so the `403` passes through. `gitlab_wrapper.py` `_report` returns `EXIT_API_ERROR` (1). The transport's message is `{method} {url} answered {response.status}: …`. An implementation that maps every create error to the unknown-holder refusal fails this case. |
| C2 | RESOLVED | Row AC-2.5 reads "a place whose read, or the target's, answers `404` or no integer `id` (no request after the read that fails)". This can be checked on the recorded request list. An implementation that sends both reads before it refuses fails the case where the place's read fails. |
| C3 | RESOLVED | Row AC-6.1 has the literal tokens `any other exit` and `standard error`. `test/test_no_commit_work_texts.py` `_phrase_re` compiles with `re.IGNORECASE`, so C6's sentence-initial "Any other exit" matches. |
| C4 | RESOLVED | Row AC-6.2/AC-6.3 now checks: Planner `or above`; the two role-page URLs; the token quote with its URL; `selects both`; the classic-token quote `can access every repository that you can access`. It also checks `private` and `every contributor can write`. C7's block holds the last two. |
| C5 | RESOLVED | The preamble says rows marked "passes before" are kept and stay green. There are three kinds of mark. (1) `test_an_unreadable_record_…` has one mark after the start/release/claim-check clause, and the list verb carries the red. (2) `test_outside_team_mode_…` is marked. (3) The claim-check rows of both import tests are marked. Today's code supports all three. Start and release in a no-commit or unreadable record exit 2 naming the record. The claim check has kind None and reads the target. A committed record holding `claims: null` starts on the target, because C3 step 2 returns before `read_claims`. |
| C6 | RESOLVED | The UB-1 read rows compare against the no-record control. `test_github_wrapper_no_commit.py` `assert_sent_as_the_control` compares the exit code, stdout, requests and steward calls. `test_gitlab_wrapper_no_commit.py` `assert_same` compares the exit code, the exchanges and the steward calls. It also requires that the control sent something and that no log record names the no-commit mode or the record. Both helpers exist. |

## New findings

None. Row C9 is documentation with no acceptance criterion and no test obligation. The changed rows add no
criterion id. UB-2's `test_a_no_commit_text_claims_locally_and_keeps_the_notes` checks only that phrases are present
(`Row.gaps`). The team clause C6 adds contradicts none of those phrases, so the test can keep its "passes before" mark.

## Coverage

Wave: "—", there is no `tasks.md` yet.

| Criterion | Test(s) | Kind | Status |
|---|---|---|---|
| AC-1.1 | `test_set_records_the_claims_place`, `test_set_without_claims_writes_no_claims_member` | example | COVERED |
| AC-1.2 | `test_set_accepts_exactly_the_claims_places` (`=` form), `test_committed_with_claims_is_refused_and_writes_nothing` | property, example | COVERED |
| AC-1.3 | `test_get_claims_prints_the_place_or_none`, `test_a_bad_claims_member_exits_1_naming_the_record` | example | COVERED |
| AC-2.1 | `test_team_start_claims_on_the_place_and_only_reads_the_target`, `..._not_open`, the passing mixed-form cases | example | COVERED |
| AC-2.2 | the four `test_team_start_*`: GitLab `409` and `403` cases | example | COVERED |
| AC-2.3 | the five `test_team_release_*` | example | COVERED |
| AC-2.4 | `test_team_claim_check_exits_3_only_when_open_and_the_place_holds_no_label` | example | COVERED |
| AC-2.5 | unreadable record; bad place over four verbs (id compare, `404`, no `id`, no request after the failing read); mixed form refused and passing | example | COVERED |
| AC-3.1 | `test_the_list_verb_prints_every_claim_label_of_the_place`, `..._outside_team_mode` | example | COVERED |
| AC-4.1 | `test_team_mode_runs_one_claim_check` | example (hook) | COVERED |
| AC-4.2 | `test_the_claims_reader_agrees_with_install_mode`, copies, no process | property, example | COVERED |
| AC-5.1 | `test_the_marker_refuses_a_claims_place_that_is_not_a_test_one` | example | COVERED |
| AC-6.1 | `test_the_team_claim_at_each_site` (literal tokens), `test_every_start_and_release_in_a_work_text_names_the_run` | text | COVERED |
| AC-6.2 | `test_rule_8_asks_the_team_question`, `test_rule_8_asks_the_disclosure_question` | text | COVERED |
| AC-6.3 | `test_rule_8_asks_the_team_question` (the full wording, the URLs, the quotes) | text | COVERED |
| AC-7.1 | `test_team_claimers_race_on_the_claims_place` (`forge`, `forge-gitlab`) | end to end | COVERED |
| UB-1 | `test_outside_team_mode_the_claim_verbs_address_the_target`; the two import tests' read rows compared with the control; the compat and race tests | example | COVERED |
| UB-2 | `test_every_refused_verb_exits_2_and_sends_nothing`, `test_reads_and_pushes_are_unchanged_in_no_commit`, `test_no_commit_allows_the_worktree_without_running_the_wrapper`, `test_a_no_commit_text_claims_locally_and_keeps_the_notes` | example | COVERED |
| UB-3 | `test_every_subcommand_is_classified`, `test_a_write_call_naming_the_claims_place_is_refused` | example | COVERED |
| UB-4 | one-text test, `_start_cases`, `test_issue_of_label_reads_only_claim_label_names` | example | COVERED |
| UB-5 | `test_a_claims_member_changes_no_mode` | example | COVERED |
| UB-6 | `test_the_marker_refusal_comes_first` (extended) | example | COVERED |

The end-to-end check is automated and has no human step. It runs in the `forge` and `forge-gitlab` jobs of
`.github/workflows/ci.yml`.

COVERED: 22. GAP: 0.

Residual candidates: none.

Verdict: READY
A: 0 B: 0 C: 0 D: 0
