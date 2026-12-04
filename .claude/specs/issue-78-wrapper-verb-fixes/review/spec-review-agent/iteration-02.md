# spec-review-agent — iteration 02 (tier S, combined, delta)

Iteration 1 dispositions, checked against the current change.md (7,947 B, under the 8,000 B cap):

- B1 resolved: AC-1.4 names `prompts/setup-claude.txt` "### Verification checklist" item 10 ("the checklist toggle
  (mark one done)") and `prompts/setup-kiro.txt`'s PART 8A report line ("Wrapper implements ... the checklist
  toggle"); both files are in T7. The AC-1.8 citation moved to DL-004; its claim holds: gitlab-org/gitlab
  `app/services/merge_requests/refresh_service.rb` `close_upon_missing_source_branch_ref` runs
  `MergeRequests::CloseService` on each MR in `merge_requests_for_source_branch.reject(&:source_branch_exists?)`.
- B2 resolved: T5 owns `src/payload/scripts/github_api/families/issues.py`, whose module docstring maps
  `release-issue` to "``issues/get``, ``issues/update``, ``issues/remove-assignees``"; it is disjoint from T4's
  files. Its installed copy `scripts/github_api/families/issues.py` is not edited, so UB-3 holds.
- B3 resolved: at HEAD `test_the_parsers_match_option_by_option` compares each argument's `default`
  (`ArgumentShape.default`) and asserts no difference, with no deviation mechanism; product
  `WAIT_RUN_DEFAULT_TIMEOUT_SECONDS = 3600` (`ci.py`). A deviation that asserts 540 therefore fails before T4 and
  passes after it, and T2 owns the deviation the product-versus-fork difference requires once T4 lands.
- C1 applied (Residuals names AC-2 to AC-4), C2 applied (AC-1.1 "no "removal guard" (both)"), C3 applied
  (AC-1.4 "GitLab spend, due date, epic link best-effort"), C4 applied ("each refusal in `log`"), C5 closed
  (`prompts.md` exists).

Delta sites with no finding: the shortened header, the T5 file list, the AC-5 test line and the Residuals line
contradict no criterion and no text iteration 1 passed.

### C1 — The Kiro "removal guard" spans a line break
Severity: C
Location: change.md § Tests AC-1; § AC-1.1
Defect: `clients/kiro/prompts/close-session.md` Step 6 reads "the ownership evidence the removal" with
"guard reads." on the next line, while the Claude twin holds "the removal guard reads" on one line; a
`test_a_site_names_no_missing_verb` row that matches the literal "removal guard" finds nothing in the Kiro file
today and is green before T7.
Proposed-edit: Tests AC-1, replace "by file and phrase:" with "by file and phrase, whitespace runs collapsed:"
(+25 B).

## Coverage

| Criterion | Test | Fails before the fix |
|---|---|---|
| AC-1.1 to AC-1.10 | `test_a_site_names_no_missing_verb`, `test_a_site_names_the_forge_spelling` | yes, the Kiro "removal guard" row only with whitespace collapsed (C1) |
| AC-2 | `get-logs/exit-0/failed-only`, `exit-1/failed-job-log-unreadable`, `exit-1/red-run-without-a-failed-job`, `exit-0/green-run-without-a-failed-job` (`c_only`) | yes |
| AC-3 | `release-issue`, `issue release`: `label-and-your-assignment-dropped`, `another-assignee-kept` (`c_only`) | yes: today sends `PATCH` |
| AC-4 | `comment-issue/exit-0/body-file-crlf` (`c_only`) | yes |
| AC-5 | the `wait-run` deviation of `test_the_parsers_match_option_by_option`, asserting 540 | yes: product default is 3600 |
| UB-1 | the other `CASES` rows, product and fork; parser parity | guards |
| UB-2 | `get-logs/exit-0/archive-from-the-storage-host` | guards |
| UB-3 | `test_the_wrapper_imports_only_the_standard_library`, `test_an_installed_file_equals_its_source_at_the_release` | guards |

No criterion quantifies over an input domain; no property test owed.

CLEAN
