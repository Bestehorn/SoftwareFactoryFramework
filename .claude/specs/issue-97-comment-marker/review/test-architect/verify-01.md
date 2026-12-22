# Test Architect — VERIFY, iteration 01 (a90e595..6f9d55d, `src` and `test`)

Every expected text is the test module's own literal: `CLAIM_MARKED`, `COMMENT_TEXT_MARKED`, `NOTE_BODY_MARKED`,
`literal_marked`, `_marked_literal`, and each forge module's `COMMENT_MARKER` and `MARKER_SEPARATOR`. None comes from
the code under test. The diff adds no skip, xfail or `importorskip`. Seven assertions were removed, all in the forge
modules, and each was replaced by an equality with the literal marked text. `test_merge_steward.py` gains
decorators and `stored_comment` wrappers and loses no assertion. Every direct `issue.comments` append and every
`add_issue` seed goes through `stored_comment`.

The captures match their tasks. Red wave 1 has 142 failures, each an `AssertionError`; green wave 1 passes all 230
tests. Red wave 2 has 41 failures, each a marking oracle; green wave 2 passes all 1025. The UB-1 steward payload
tests and the GitLab refusal test are green in both runs, as the tasks preamble expects.

Ruff `F,E9` reports nothing for the five forge modules. Both forge suites check the marker on the real forges:

- They require the literal marked text in the post answer and in the read-back (`get-issue-comments`,
  `plan#retrieve-an-issue-note`). So a forge or a wrapper that drops or changes the marker fails AC-4.1 and AC-4.2.
- A rendered marker puts `software-factory-framework` into the `HTMLParser` visible text, which fails AC-4.3.

## Findings

### C1 — the end-to-end verdict is still outstanding
Severity: C
Location: tasks.md § 3.1, § 3.2, § F.1 (AC-4.1 to AC-4.4, UB-6)
Defect: tasks 3.1, 3.2 and F.1 are unticked, and `evidence/` holds no capture of a `forge` or `forge-gitlab` run.
So the live-forge tests exist but have no verdict yet.
Material-because: none. This is sequencing: the tests are committed, and their jobs (`on: pull_request` in
`.github/workflows/ci.yml`) collect `forge_*.py`.
Proposed-edit: none to the spec. Tick 3.1, 3.2 and F.1 only when the pull request head's `forge` and `forge-gitlab`
runs are green, quoted through the wrapper.

## Coverage

Test names are in `src/payload/test/test_github_api_comment_marker.py` (GH), `test_gitlab_api_comment_marker.py`
(GL), `test/test_github_api_comment_marker_properties.py` (P), `test_merge_steward.py` (MS) and the forge modules.

| Criterion | Test(s) in the diff | Kind | Verdict |
|---|---|---|---|
| AC-1.1 | GH `test_carries_marker_is_true_for_a_text_holding_the_marker`, `..._is_false_for_a_text_without_the_marker` (changed `<!--`, name, `-->`); P `test_a_text_holding_the_marker_carries_it`, `test_a_text_without_an_opening_bracket_does_not_carry_the_marker`; each on both copies | example + property | COVERED |
| AC-1.2 | GH `test_the_marker_is_one_html_comment_naming_the_framework` | example | COVERED |
| AC-1.3 | GH `test_the_two_comment_marker_copies_are_one_text`, `test_the_marker_is_the_steward_comment_marker`, `test_a_comment_marker_copy_imports_neither_package` | example | COVERED |
| AC-2.1 | GH `test_marked_text_adds_the_marker_once_after_a_blank_line`, `test_marked_text_gives_back_a_marked_or_white_space_text`, `test_comment_issue_sends_the_marked_text`, `test_comment_issue_sends_a_white_space_body_as_given`; GL `test_issue_comment_sends_the_marked_text`, `..._white_space_body_as_given`; golden `comment-issue/*` and `issue-comment`; P `test_marked_text_appends_...`, `test_marked_text_returns_a_text_of_white_space_as_given` (all three writers) | example + property | COVERED |
| AC-2.2 | GH and GL `test_call_of_a_comment_write_sends_the_marked_text` (5 and 9 ids, other path and body values equal); `test_the_comment_write_operations_are_the_five_records_of_d2` / `_ten_records_of_d2`; both completeness scans | example | COVERED |
| AC-2.3 | GH and GL `test_call_of_a_comment_write_sends_a_marked_text_as_given`; P `test_marked_text_returns_a_text_carrying_the_marker_as_given`, `test_marking_a_marked_text_changes_nothing` | example + property | COVERED |
| AC-3.1 | MS `test_a_steward_comment_is_sent_as_its_marked_text` (four adapter methods, marker once) | example | COVERED |
| AC-3.2 | MS `test_an_already_marked_steward_comment_is_sent_unchanged` (marked and quoting texts) | example | COVERED |
| AC-3.3 | MS: 22 scenarios on `MarkingHost`, `test_the_last_landing_line_wins_on_marked_comments`, `test_claim_started_reads_a_marked_hand_off_note`; P `test_the_steward_readers_read_a_marked_sequence_as_the_unmarked_one`, `test_wait_landed_prints_the_marked_text_of_the_comment_it_selects` (generated sequences of record lines, CRLF, missing final line end, cut-inside-marker examples) | example + property | COVERED |
| AC-4.1 | `test/forge/forge_subcommands.py` `test_an_issue_round_trip`; `forge_issue_search.py` `_commented_issue` | forge integration | COVERED (verdict pending, C1) |
| AC-4.2 | `test/forge_gitlab/forge_subcommands.py` `test_an_issue_and_label_round_trip`; `forge_records.py` `test_the_issue_and_note_records`; `forge_issue_search.py` `search_backlog` | forge integration | COVERED (verdict pending, C1) |
| AC-4.3 | both round trips: the visible text from `_visible_text` of `call markdown/render` and `call plan#render-markdown-content` lacks the marker name and holds the comment's word | forge integration | COVERED (verdict pending, C1) |
| AC-4.4 | the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml` (unchanged) collect the modules above | CI job | COVERED (verdict pending, C1) |
| UB-1 | GH `test_call_of_an_issue_update_sends_its_body_as_given`, `test_create_pr_sends_its_body_as_given`, `test_approve_pr_sends_its_review_body_as_given`; GL `test_issue_create_sends_its_description_as_given`, `test_call_of_a_snippet_note_sends_its_body_as_given`; MS `test_the_steward_creates_an_issue_with_its_text_as_given`, `test_the_steward_rewrites_an_issue_body_as_given`; unchanged golden cases | example | COVERED |
| UB-2 | GH `test_send_of_a_comment_write_without_a_body_sends_no_body`, `test_marked_members_marks_only_a_text_body`; GL `test_a_thread_note_update_that_only_resolves_sends_no_body` | example | COVERED |
| UB-3 | GH `_body_sent` and GL `sent_json_body` compare stdout with the reply; the golden replies `COMMENT_POSTED` and `note` carry unmarked bodies, so a re-marked printout fails | example | COVERED |
| UB-4 | GL `test_call_still_refuses_the_merge_request_note` (exit 2, logged message, no request); the four unchanged `test_git*_api_call*.py` suites are in both wave 2 runs | example | COVERED |
| UB-5 | MS on `MarkingHost`: `test_an_interrupted_culprit_judgement_writes_one_culprit_comment`, `test_the_verdict_is_idempotent`, `test_an_interrupted_verdict_is_completed_by_the_next_one`, `test_an_issue_landed_into_a_red_environment_is_not_blamed`, `test_an_interrupted_landing_is_completed_by_the_next_tick` (repeat counts) | example | COVERED |
| UB-6 | the unchanged comment-hit tests of both `forge_issue_search.py`, now run on marked comments | forge integration | COVERED (verdict pending, C1) |

COVERED 20, GAP 0.

CLEAN
TEST-READY
