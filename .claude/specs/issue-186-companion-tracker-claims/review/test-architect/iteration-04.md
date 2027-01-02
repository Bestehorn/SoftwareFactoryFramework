# Test-architect review — design, iteration 04 (delta), issue #186

## Iteration-03 findings and T1–T3

- B1 / T1 FIXED. Checked against the gate: every sample of `ALLOW_TEMPLATES`, `BLOCK_TEMPLATES`,
  `FAIL_OPEN_CREATE_TEMPLATES` and `UNSPLITTABLE_CREATE_TEMPLATES`, rendered and walked through
  `gate_filing._create_calls`' simple commands with `_create_arguments`: each template holding `GH_PLAIN`, `gh issue`
  or `glab issue` splits and holds a create call whose program is in `FORGE_CLIS` (the prefixed, nested and mixed rows
  included); each other splittable template holding a wrapper script holds create calls at wrapper scripts only; the
  unsplittable ones are `UNSPLITTABLE_CREATE_TEMPLATES` and three `BLOCK_TEMPLATES` rows; the one sample in no class,
  `create-issue-inside-a-longer-word-reads-all-words`, creates nothing. A C6 that takes the wrapper flag from
  `words[0]` now fails `gh-behind-env` (the provenance refusal, not `_no_commit_refusal`) and every `ALLOW_TEMPLATES`
  `gh`/`glab` row (allowed); one that judges a command by its first create call fails the mixed row.
- B2 / T3 FIXED for the exact comparison: `test_a_companion_named_in_other_case_runs_the_verb` gets exit 2 from a
  step 6 that compares the text as written, so it fails. A one-sided fold still passes it: new B1.
- T2 FIXED: the Companion bound texts at every place a row names are searched together, and each phrase of the five
  rows stands at one of them (`auto-work.md`: the claim span and `open issues` at non-negotiable 3, the release span at
  the drop; `close-session.md`: `open issues` at Step 2, `companion issue` in Step 7's AC-6.1 sentence).
- C1 FIXED: C3 and C4 step 6 judge equal `id`s before the name, so AC-3.2's former-name row has one expected line.
  C2 FIXED: "one case per AC-7.1 site (the first five C7 rows)"; "every such row".
- Grammar (spec-review C3): the property's condition holds "the host is not empty", as § Data reads.

### B1 — The other-case example names no direction, so a one-sided case fold passes it
Severity: B
Location: design.md § Correctness Properties AC-1.1; § C3 step 6; § C4 step 6
Defect: C3 step 6's words fold `full_name` alone ("whose `full_name` (...), case folded, is not the origin's
`<owner>/<repo>`"; C4 likewise `path_with_namespace`), and AC-1.1's example fixes no direction: written with a
lower-case `origin` answered with capitals it passes that build (the folded answer equals the origin), and written the
other way round it passes a build folding the origin alone.
Evidence: `src/payload/test/github_wrapper_fixtures.py` `OWNER = "o"`, `REPOSITORY = "r"`: the fixtures name
repositories in lower case, so `test_every_tracker_verb_runs_on_the_companion` folds nothing either way. The
answer-folding build refuses an `origin` `O/Companion` that the forge answers `O/Companion`: `o/companion` is not
`O/Companion`.
Material-because: AC-1.1: every companion whose owner or name holds a capital letter gets exit 2 on every tracker
verb, and no test of the mapping fails (wrong-behaviour).
Proposed-edit: in AC-1.1's property replace "in another case than its identity read answers them" with "in another
case than its identity read answers them, each way round: an `origin` with capitals answered in lower case, and a
lower-case `origin` answered with capitals"; in C3 step 6 replace "whose `full_name` (`FIELD_FULL_NAME`, a required
string, docs.github.com "Get a repository"), case folded, is not the origin's `<owner>/<repo>`" with "whose
`full_name` (`FIELD_FULL_NAME`, a required string, docs.github.com "Get a repository") and the origin's
`<owner>/<repo>`, each case folded, differ"; in C4 step 6 replace "whose `path_with_namespace`
(`issue.FIELD_PATH_WITH_NAMESPACE`), case folded, is not the companion path" with "whose `path_with_namespace`
(`issue.FIELD_PATH_WITH_NAMESPACE`) and the companion path, each case folded, differ".

### C1 — "never from the gate's parse" beside "one the lexer splits"
Severity: C
Location: design.md § Correctness Properties AC-4.2
Defect: The unsplittable and wrapper classes are read with the gate's lexer (`test_gate_filing.py` `lexer_splits`
calls `gate_filing._create_calls`), which the sentence before excludes.
Proposed-edit: "never from the rendered sample's first word or `CreateCall`" in place of "never from the rendered
sample's first word, `CreateCall` or the gate's parse"; "one `lexer_splits` splits" in place of "one the lexer
splits".

### C2 — The no-string name refusal is in no property
Severity: C
Location: design.md § Correctness Properties AC-3.2
Defect: C3 and C4 step 6 refuse an answer with no string `full_name` (`path_with_namespace`) with a problem text of
its own; the property lists only "a companion answer naming another `full_name`".
Proposed-edit: "a companion answer naming another `full_name`, or none as a string (GitLab `path_with_namespace`)".

### C3 — Nothing pins the name check outside `_compare_with_target`
Severity: C
Location: design.md § C3 step 6; § Acceptance Criteria Mapping UB-2
Defect: Every #191 team-claims case whose place is not the target answers its recorded `full_name`
(`src/payload/test/test_github_wrapper_team_claims.py` `PLACE_READ`), so a build that puts the name check inside the
shared helper passes UB-2's "pass before" tests and refuses a claims place recorded by a former name, which
`_refuse_the_target_as_claims` (ids only) accepts today.
Proposed-edit: add to UB-2's row "`test_a_claims_place_answering_another_name_runs_the_claims_verbs`
(`test_github_wrapper_team_claims.py`: a place whose `repos/get` answers another `full_name` and its own `id`)".

## Residuals
None.

## Coverage
| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_every_tracker_verb_runs_on_the_companion`; `test_a_companion_named_in_other_case_runs_the_verb` (both) | GAP (B1) |
| AC-1.2 | `test_the_claim_verbs_run_on_the_companion_whatever_claims_place` | COVERED |
| AC-1.3 | `test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named` | COVERED |
| AC-2.1 | `test_pull_request_verbs_address_the_target` (passes before); `test_every_subcommand_is_classified` | COVERED |
| AC-3.1 | `test_a_tracker_write_call_naming_another_is_refused` | COVERED |
| AC-3.2 | grammar property; no origin; unnamed; the target; uncompared; `..._on_the_target_origin_host_is_named` | COVERED |
| AC-4.1 | `test_the_intake_files_on_the_companion_naming_the_target_item` | COVERED |
| AC-4.2 | `test_companion_mode_judges_a_create_by_its_provenance` (classes from the template); agreement property | COVERED |
| AC-5.1 | `test_companion_mode_runs_one_claim_check`; agreement; `..._starts_no_process` | COVERED |
| AC-6.1 | `test_the_companion_issue_closes_at_the_end_state` | COVERED |
| AC-7.1 | `test_the_companion_tracker_at_each_site` (every place of a row, searched together) | COVERED |
| AC-7.2 | `test_the_pull_request_body_names_the_target_item` | COVERED |
| AC-7.3 | `test_the_rules_make_the_companion_the_record`; intake test | COVERED |
| AC-8.1 | `test_the_marker_refuses_a_companion_that_is_not_a_test_one` | COVERED |
| AC-9.1 | `forge_companion_session.py` (both), jobs `forge`, `forge-gitlab` | COVERED |
| UB-1 | committed, no-module, failing-import rows (both); `test_bound_companion_is_none_outside_no_commit` | COVERED |
| UB-2 | #172 and #191 wrapper, gate and text tests (pass before) | COVERED |
| UB-3 | `test_the_committed_start_cases_hold_on_the_companion`; AC-4.2's wrapper class | COVERED |
| UB-4 | `test_refused_pull_request_verbs_stay_refused_in_companion_mode` (passes before) | COVERED |
| UB-5 | `test_the_marker_refusal_comes_first` (companion-mode record; passes before) | COVERED |
| UB-6 | `test_no_commit_work_texts.py` end-state and close-out; `BOUND_BRANCH_ROWS` | COVERED |

COVERED 20, GAP 1.

Verdict: NOT-READY (0 A, 1 B)
