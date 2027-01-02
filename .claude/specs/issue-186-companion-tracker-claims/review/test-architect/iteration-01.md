# Test-architect review — design, iteration 01 (issue #186)

### B1 — No test for AC-3.2's failed identity read
Severity: B
Location: design.md § Correctness Properties AC-3.2; § Acceptance Criteria Mapping AC-3.2
Defect: § Error handling attributes "An identity read fails" to AC-3.2 (`COMPANION_UNCOMPARED_REFUSAL`, GitLab `COMPANION_UNCOMPARED_LINE`), but no property or mapped test exercises it, so a `_route` that continues after a failed `repos/get` or "Retrieve a project" passes every listed AC-3.2 test.
Evidence: AC-3.2's property covers no origin, another host, part counts, a local path, the target in other case and by a former name; no mapped test fails a read.
Material-because: AC-3.2 — with the companion the target under a former name and the target's read failing, a fail-open route writes to the target; "SHALL send no write request" is untested in that direction.
Proposed-edit: append to AC-3.2's property "; either identity read answered a 5xx, a 404 or a body with no integer `id` (GitLab: a `GitLabAPIError` or no integer `id`): every tracker verb exits 2 with the uncompared line, the failed read the last request recorded", and add `test_an_uncompared_companion_refuses_every_tracker_verb` (both new wrapper modules) to the AC-3.2 row.

### B2 — AC-4.2's test reaches one of C6's two sites
Severity: B
Location: design.md § Correctness Properties AC-4.2; § C6
Defect: C6 changes both `_no_commit_refusal` sites of `gate_filing.run` (the `UnsplittableCommandError` branch and the parsed calls), but AC-4.2's property judges "a create", so an implementation that changes only the parsed-call site passes while every unsplittable create in companion mode is still refused as no-commit.
Evidence: #172 needed two tests for the two sites (`test_no_commit_blocks_every_create_call`, `test_no_commit_blocks_an_unsplittable_create`).
Material-because: AC-4.2 ("every issue-create call") — the unsplittable creates are untested.
Proposed-edit: replace AC-4.2's property with "example: in companion mode every sample of `test_gate_filing.py`'s `ALLOW_TEMPLATES`, `BLOCK_TEMPLATES`, `FAIL_OPEN_CREATE_TEMPLATES` and `UNSPLITTABLE_CREATE_TEMPLATES` is decided exactly as with no mode record (the control of `test_committed_install_judges_provenance_as_before`); a provenance-complete create with a `Target:` line is allowed; no decision is `_no_commit_refusal`'s."

### B3 — AC-7.1's text oracle omits the backlog and the filing clauses
Severity: B
Location: design.md § Correctness Properties AC-7.1
Defect: The tokens each site must hold (`companion show`, `companion issue`, the claim and release spans, `Target:` and the read record) include neither the backlog nor the filing route, so a text that never says the companion's open issues or `issue-intake-agent` passes.
Evidence: AC-7.1 requires "that the backlog is the companion's open issues" and "filing through `issue-intake-agent`"; C7 carries them at the orchestrator, `auto-work.md`, `close-session.md` and work-issue.
Material-because: AC-7.1 — two of its clauses are untested.
Proposed-edit: replace "holds its companion tokens (...)" with "holds the phrases of its C7 row: every row `companion show` and `companion issue`; work-issue, the orchestrator, `auto-work.md` and `continue-work.md` the claim spans, the first three the release spans; the orchestrator, `auto-work.md` and `close-session.md` `open issues`; work-issue and the orchestrator `issue-intake-agent`; work-issue `Target:` and the read record".

### C1 — Three guards pass before but are not marked so
Severity: C
Location: design.md § Acceptance Criteria Mapping AC-2.1, UB-4, UB-5
Defect: `test_pull_request_verbs_address_the_target`, `test_refused_pull_request_verbs_stay_refused_in_companion_mode` and the companion row of `test_the_marker_refusal_comes_first` hold on today's code, yet § Testing Strategy runs every unmarked test red first.
Proposed-edit: mark the three "passes before"; AC-2.1's red is `test_every_subcommand_is_classified`'s tracker class.

### C2 — The grammar property's "local paths" meets the scp rule
Severity: C
Location: design.md Hypothesis `test_remote_location_reads_the_url_grammar`; § Data
Defect: `C:/a/b` holds no `/` before its first `:`, so § Data reads it as the scp form (host `c`, parts `a`, `b`), while the property expects None for a local path.
Proposed-edit: "local paths (`/a/b`, `./a/b`, `a/b`, `a\b`); a drive-letter path is drawn as the scp form, with its answer".

### C3 — Test names without their GitLab twin or file
Severity: C
Location: design.md § Acceptance Criteria Mapping UB-1, AC-5.1
Defect: UB-1 names GitHub tests only (GitLab: `test_no_install_mode_beside_the_script_sends_as_before`, `test_an_import_of_install_mode_that_raises_refuses_naming_it`); `test_bound_companion_is_none_outside_no_commit` and `test_the_companion_mode_reader_starts_no_process` name no file.
Proposed-edit: add the GitLab names; put the first in `test_install_mode_companion.py`, the second in `test/test_install_mode_agreement.py`.

### C4 — S1 is read once after a just-opened pull request
Severity: C
Location: design.md § C8 step 9
Defect: `forge_no_commit_session.py` re-lists because a listing left a just-opened pull request out; S1 read once can miss it.
Proposed-edit: "S1 read again every `LIST_PAUSE_SECONDS` until it holds the pull request's number, within `LIST_DEADLINE_SECONDS`".

### C5 — AC-5.1's one-process clause is proven through the reader only
Severity: C
Location: design.md § Correctness Properties AC-5.1
Defect: The stub counts wrapper runs; a `git` process the gate starts is seen by no gate test.
Proposed-edit: "the gate test records every `subprocess.run` of `gate_claim` and finds one, the claim check".

### C6 — AC-7.3's intake row lacks the companion search and filing
Severity: C
Location: design.md § Correctness Properties AC-7.3
Defect: The phrases `gh`, `glab`, `never` do not show the duplicate search and the filing on the companion.
Proposed-edit: add `issue search` and `create-issue` (GitLab `issue create`) to the intake row.

## Residuals
None.

## Coverage
| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_every_tracker_verb_runs_on_the_companion` | COVERED |
| AC-1.2 | `test_the_claim_verbs_run_on_the_companion_whatever_claims_place` | COVERED |
| AC-1.3 | `test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named` | COVERED |
| AC-2.1 | `test_pull_request_verbs_address_the_target`; classification test | COVERED |
| AC-3.1 | `test_a_tracker_write_call_naming_another_is_refused` | COVERED |
| AC-3.2 | grammar property; no origin; unnamed; the target | GAP (B1) |
| AC-4.1 | `test_the_intake_files_on_the_companion_naming_the_target_item` | COVERED |
| AC-4.2 | `test_companion_mode_judges_a_create_by_its_provenance` | GAP (B2) |
| AC-5.1 | `test_companion_mode_runs_one_claim_check`; agreement | COVERED |
| AC-6.1 | `test_the_companion_issue_closes_at_the_end_state` | COVERED |
| AC-7.1 | `test_the_companion_tracker_at_each_site` | GAP (B3) |
| AC-7.2 | `test_the_pull_request_body_names_the_target_item` | COVERED |
| AC-7.3 | `test_the_rules_make_the_companion_the_record`; intake test | COVERED |
| AC-8.1 | `test_the_marker_refuses_a_companion_that_is_not_a_test_one` | COVERED |
| AC-9.1 | `forge_companion_session.py` (both), collected by each `pytest.ini`, run by `forge`, `forge-gitlab` | COVERED |
| UB-1 | committed, no-module, failing-import rows; `bound_companion` test | COVERED |
| UB-2 | #172 and #191 tests (pass before) | COVERED |
| UB-3 | `test_the_committed_start_cases_hold_on_the_companion`; AC-4.2's test | COVERED |
| UB-4 | `test_refused_pull_request_verbs_stay_refused_in_companion_mode` | COVERED |
| UB-5 | `test_the_marker_refusal_comes_first` | COVERED |
| UB-6 | `test_no_commit_work_texts.py`; `BOUND_BRANCH_ROWS` | COVERED |

COVERED 18, GAP 3.

Verdict: NOT-READY (0 A, 3 B)
