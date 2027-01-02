# Test-architect review — design, iteration 02 (delta), issue #186

## Iteration-01 findings and the test side of R1, R9, R10

- B1 FIXED: AC-3.2's property fails either identity read, the failed read the last request;
  `test_an_uncompared_companion_refuses_every_tracker_verb` is mapped in both new wrapper modules.
- B2 / R1 FIXED: AC-4.2's property splits the samples. The wrapper creates of `ALLOW_TEMPLATES`, `BLOCK_TEMPLATES` and
  `FAIL_OPEN_CREATE_TEMPLATES` are decided as with no mode record (the control compares whole `Decision`s). The
  `gh`/`glab` creates and `UNSPLITTABLE_CREATE_TEMPLATES` are held to `_no_commit_refusal`'s answer. Both `run` sites
  are reached. `_create_arguments` finds only `gh`/`glab` creates and wrapper creates, so the two classes cover every
  create sample.
- B3 / R5 FIXED: the phrase table is in place (DL-010 gave each site its text). Where it searches is new B1.
- C1 to C6 FIXED.
- R9 FIXED: C8 steps 4 and 9 key the snapshot by kind and number and read only GitLab notes whose `system` is false.
- R10, grammar side, FIXED: § Data and the property both answer None for a drive-letter path, and the property draws
  the scp form with user information and the scheme form with a port. R10's wrapper side has no test: new B2.

### B1 — AC-7.1's phrases are searched for where they already stand
Severity: B
Location: design.md § Correctness Properties AC-7.1
Defect: The phrases are searched for across the whole site found by its heading. Today's text already holds the claim
span at three sites: work-issue's No-commit install block, the orchestrator's "# The no-commit install" and
`auto-work.md` non-negotiable 3. It holds the release span at the block and at `auto-work.md`'s ambiguous-issue drop,
and `issue-intake-agent` and `companion show` at the block. So a Companion bound bullet that leaves out the claim, the
release or the filing still passes.
Evidence: `clients/claude/commands/work-issue.md` **No-commit install**: the Step 2 claims-place bullet
(`start-issue <X> --run-id <run id>`, `release-issue <X> --run-id <run id>`), the Unbound bullet (`companion show`) and
"A defect for `issue-intake-agent`". `clients/claude/agents/issue-work-orchestrator.md` "# The no-commit install": the
SELECT bullet (`start-issue <N> --run-id <run id>`). `clients/claude/commands/auto-work.md`: non-negotiable 3 and the
ambiguous-issue escalation (`release-issue <N> --run-id <run id>`). Today `companion issue`, `Target:` and the read
record appear nowhere under `clients/claude/`.
Material-because: AC-7.1: its claim, release and filing clauses are untested at three of its five sites.
Proposed-edit: replace "each site, found by its heading, holds the phrases of its C7 row" with "each site, found by
its heading, holds C7's **Companion bound** text (each sentence or bullet, from its `Companion bound` lead to its end),
and only that text, never the rest of the site, is searched for the phrases of its C7 row".

### B2 — C4 step 3's second host has no test
Severity: B
Location: design.md § Correctness Properties AC-3.2; § Acceptance Criteria Mapping AC-3.2
Defect: R10 names a GitLab companion whose host equals the host of the working directory's `origin` rather than the
host of `gitlab.hostname`. Every listed test puts the companion's `origin` either on `gitlab.hostname` (AC-1.1's fake
companion) or on "another host" (AC-3.2). So iteration 01's step 3, which compares with `gitlab.hostname` alone,
passes every test.
Evidence: review-latest.md R10 and design.md § C4 step 3 ("or that of the working directory's own `origin`"). Neither
AC-3.2's example nor its mapping row puts an `origin` on the host of the target's `origin`.
Material-because: AC-1.1, AC-3.2: Rule 9 binds a companion on the forge's SSH host, and that companion gets exit 2 on
every tracker verb while no test fails (wrong-behaviour).
Proposed-edit: append to AC-3.2's property "; GitLab: with `gitlab.hostname` `<h>` and the working directory's
`origin` `git@ssh.<h>:<group>/<target>`, a companion whose `origin` is `git@ssh.<h>:<group>/sff-test-<x>` is named and
the verb's requests address its path, and a companion on a third host exits 2". Add
`test_a_companion_on_the_target_origin_host_is_named` (`test_gitlab_wrapper_companion.py`) to the AC-3.2 row.

### C1 — A one-letter scp host is the drive prefix
Severity: C
Location: design.md § Correctness Properties, Hypothesis `test_remote_location_reads_the_url_grammar`
Defect: § Data reads a leading `<letter>:` as a drive prefix, never as the scp form. The property's scp draw does not
exclude a one-letter host without user information (`x:o/r`), and for that URL it expects a `RemoteLocation`, so the
property fails on a correct grammar.
Proposed-edit: "the scp form (optional user; a host of two or more characters, since a one-letter host without user
information is the drive prefix)".

### C2 — Read the sample classes from the sample, not from the gate
Severity: C
Location: design.md § Correctness Properties AC-4.2
Defect: C6 adds to `CreateCall` whether its program is a wrapper script. Suppose a test takes the classes from that
record and the gate records a `gh` create as a wrapper. The test then holds that create to the committed decision and
passes.
Proposed-edit: "the classes are read from each rendered sample's program word (`gh`/`glab`, or a `*_wrapper.py`
script), never from `CreateCall`".

## Residuals
None.

## Coverage
| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_every_tracker_verb_runs_on_the_companion` (both) | COVERED |
| AC-1.2 | `test_the_claim_verbs_run_on_the_companion_whatever_claims_place` | COVERED |
| AC-1.3 | `test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named` | COVERED |
| AC-2.1 | `test_pull_request_verbs_address_the_target` (passes before); `test_every_subcommand_is_classified` (red) | COVERED |
| AC-3.1 | `test_a_tracker_write_call_naming_another_is_refused` | COVERED |
| AC-3.2 | grammar property; no origin; unnamed; the target; uncompared | GAP (B2) |
| AC-4.1 | `test_the_intake_files_on_the_companion_naming_the_target_item` | COVERED |
| AC-4.2 | `test_companion_mode_judges_a_create_by_its_provenance`; agreement property | COVERED |
| AC-5.1 | `test_companion_mode_runs_one_claim_check`; agreement; `..._starts_no_process` | COVERED |
| AC-6.1 | `test_the_companion_issue_closes_at_the_end_state` | COVERED |
| AC-7.1 | `test_the_companion_tracker_at_each_site` | GAP (B1) |
| AC-7.2 | `test_the_pull_request_body_names_the_target_item` | COVERED |
| AC-7.3 | `test_the_rules_make_the_companion_the_record`; intake test | COVERED |
| AC-8.1 | `test_the_marker_refuses_a_companion_that_is_not_a_test_one` | COVERED |
| AC-9.1 | `forge_companion_session.py` (both), jobs `forge`, `forge-gitlab` | COVERED |
| UB-1 | committed, no-module, failing-import rows (both); `test_bound_companion_is_none_outside_no_commit` | COVERED |
| UB-2 | #172 and #191 wrapper, gate and text tests (pass before) | COVERED |
| UB-3 | `test_the_committed_start_cases_hold_on_the_companion`; AC-4.2's test | COVERED |
| UB-4 | `test_refused_pull_request_verbs_stay_refused_in_companion_mode` (passes before) | COVERED |
| UB-5 | `test_the_marker_refusal_comes_first` (companion-mode record; passes before) | COVERED |
| UB-6 | `test_no_commit_work_texts.py` end-state and close-out; `BOUND_BRANCH_ROWS` | COVERED |

COVERED 19, GAP 2.

Verdict: NOT-READY (0 A, 2 B)
