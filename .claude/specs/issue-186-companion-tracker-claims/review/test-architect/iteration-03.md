# Test-architect review — design, iteration 03 (delta), issue #186

## Iteration-02 findings and the test side of S1, S5

- B1 / S2 FIXED: only C7's **Companion bound** text is searched, and DL-013 puts that text at each place a row names,
  so every row's phrases have a place. A bullet that leaves out the claim, the release or the filing now fails.
- B2 / S3 FIXED: `test_a_companion_on_the_target_origin_host_is_named` fails a step 3 on `gitlab.hostname` alone (the
  named clause), one admitting any host (the third host) and one sending to `ssh.<h>` (requests on `gitlab.hostname`).
- C1 FIXED. C2 FIXED as I proposed it, but that wording does not fit the sample tables: new B1.
- S1, test side: the unsplittable samples FIXED (`UNSPLITTABLE_CREATE_TEMPLATES` and the `BLOCK_TEMPLATES` rows the
  lexer cannot split get `_no_commit_refusal`); the class rule is new B1.
- S5, test side: FIXED for the refusal. A step 6 that skips the name comparison runs the verb, so the row fails. The
  acceptance side is new B2.
- Grammar: the property still fails a grammar that reads a local path as a location. Its oracle is keyed on § Data,
  which reads every drawn local path as neither form, so the property expects None. A grammar that reads `C:/o/r` as
  the scp form answers `RemoteLocation(host="c", parts=("o", "r"))` and fails.

### B1 — The classes, read from the program word, miss the prefixed `gh`/`glab` creates
Severity: B
Location: design.md § Correctness Properties AC-4.2
Defect: Several `gh`/`glab` samples have a rendered program word that is not `gh`/`glab`: `eval`, `env`, `nohup`,
`exec`, `true`, or none (an assignment holding a substitution). Those samples fall in no class. One sample puts a
wrapper create before a `gh` create, so a reading based on the first create call holds it to the committed control,
and C6 refuses it.
Evidence: `src/hooks/tests/test_gate_filing.py` `BLOCK_TEMPLATES`: `gh-inside-an-eval`, `gh-behind-env`,
`gh-behind-env-with-an-option-value`, `gh-behind-nohup-time-and-command`, `glab-behind-exec-with-a-name`,
`inside-a-backtick-substitution`, `inside-a-double-quoted-parameter-default`,
`a-command-of-only-a-redirection-from-a-process-substitution`; and
`second-create-call-in-the-eval-string-of-a-create-call` (`eval <wrapper create> ';' gh issue create ...`), which C6
refuses as "a command holding a `gh` or `glab` create call". `gate_filing._create_arguments` finds `gh` at
`_argv(...)[0]`, past the assignments, reserved words and prefix commands. A C6 that takes the wrapper flag from
`words[0]` judges `env gh issue create` by its provenance, and every classified sample still passes.
Material-because: AC-4.2 ("SHALL CONTINUE TO refuse a `gh` or `glab` issue-create call ... with `_no_commit_refusal`")
is untested for the prefixed and nested spellings the gate's tables hold. A `gh` create judged by its provenance files
on the target's tracker (security).
Proposed-edit: replace "The classes are read from each rendered sample's program word (`gh`/`glab`, or a
`*_wrapper.py` script), never from `CreateCall`." with "The classes are read from each sample's template, never from
`CreateCall` or the gate's parse. A template holding a `gh` or `glab` word (`GH_PLAIN`, `gh issue`, `glab issue`) is a
`gh`/`glab` sample wherever that word stands: behind an assignment, a prefix command, `eval` or a reserved word, inside
a substitution, or after a wrapper create. Every other template the lexer splits that holds a wrapper script is a
wrapper sample."

### B2 — The name comparison's case fold has no test
Severity: B
Location: design.md § Correctness Properties AC-1.1; § Acceptance Criteria Mapping AC-1.1
Defect: C3 and C4 step 6 compare the answered `full_name` (GitLab `path_with_namespace`) with the origin's name case
folded. Every listed test gives the companion's answer in its origin's own spelling, so a step 6 that compares the
exact text passes every test.
Evidence: design.md § C3 step 6 ("`full_name` ..., case folded, is not the origin's `<owner>/<repo>`") and § C4 step
6. AC-3.2's "in other case" clause covers step 6's text comparison with the target, not the name check.
`docs/api-reference/github/conventions.md`: "`owner` and `repo` are not case sensitive".
Material-because: AC-1.1: a companion whose `origin` spells its owner or name in another case than the forge answers
gets exit 2 on every tracker verb, and no test fails (wrong-behaviour).
Proposed-edit: append to AC-1.1's property "; and so for a companion whose `origin` spells its owner and repository
(GitLab its path) in another case than its identity read answers them". Add
`test_a_companion_named_in_other_case_runs_the_verb` (both new wrapper modules) to the AC-1.1 row.

### C1 — A former name of the target meets both step-6 refusals
Severity: C
Location: design.md § C3 step 6, § C4 step 6; § Correctness Properties AC-3.2
Defect: A companion `origin` that holds a former name of the target reads the target's `id` and answers the target's
current name, so the target condition and the uncompared condition both hold. Step 6 orders neither, so AC-3.2's
"by a former name, the two reads only" row admits either line.
Proposed-edit: after "Equal `id`s are `COMPANION_TARGET_REFUSAL`" (C4: "Equal is `COMPANION_TARGET_LINE`") insert
", judged before the answered name".

### C2 — AC-7.1's cases reach the rule and intake rows
Severity: C
Location: design.md § Acceptance Criteria Mapping AC-7.1; § Correctness Properties AC-7.1
Defect: "one case per C7 row", together with "every row `companion show` and `companion issue`", asks
`companion issue` of the `issue-intake-agent.md` row, and its C7 text names none. AC-7.1's sites are the first five
rows.
Proposed-edit: "one case per AC-7.1 site (the first five C7 rows)"; in the property, "every such row".

## Residuals
None.

## Coverage
| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | `test_every_tracker_verb_runs_on_the_companion` (both) | GAP (B2) |
| AC-1.2 | `test_the_claim_verbs_run_on_the_companion_whatever_claims_place` | COVERED |
| AC-1.3 | `test_a_tracker_record_call_defaults_to_the_companion_and_a_read_goes_where_named` | COVERED |
| AC-2.1 | `test_pull_request_verbs_address_the_target` (passes before); `test_every_subcommand_is_classified` | COVERED |
| AC-3.1 | `test_a_tracker_write_call_naming_another_is_refused` | COVERED |
| AC-3.2 | grammar property; no origin; unnamed; the target; uncompared; `..._on_the_target_origin_host_is_named` | COVERED |
| AC-4.1 | `test_the_intake_files_on_the_companion_naming_the_target_item` | COVERED |
| AC-4.2 | `test_companion_mode_judges_a_create_by_its_provenance`; agreement property | GAP (B1) |
| AC-5.1 | `test_companion_mode_runs_one_claim_check`; agreement; `..._starts_no_process` | COVERED |
| AC-6.1 | `test_the_companion_issue_closes_at_the_end_state` | COVERED |
| AC-7.1 | `test_the_companion_tracker_at_each_site` (Companion bound text only) | COVERED |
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

COVERED 19, GAP 2.

Verdict: NOT-READY (0 A, 2 B)
