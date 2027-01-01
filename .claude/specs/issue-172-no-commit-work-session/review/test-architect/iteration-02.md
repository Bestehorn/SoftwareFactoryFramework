# Test architect — design review, iteration 02 (delta, issue #172)

## Iteration-01 findings

| Id | Status | Evidence |
|---|---|---|
| B1 | FIXED | AC-1.1: a control run, exit 2, empty `Run.requests`, no steward start, one log record naming verb, `no-commit`, record; `call` row neither gated nor destructive; E2E 4, 6 assert the line; UB-5 asserts the marker's line and no no-commit line. |
| B2 | FIXED | AC-1.3 message tokens; AC-2.1 `ALLOW` line; AC-6.3 other value and non-JSON record. |
| B3 | FIXED | AC-6.4 restated to DL-014; the `required` message holds `the disclosure answer required`. The new wording leaves N1. |
| B4 | FIXED | Each phrase test finds its section by heading or bold lead and fails when it is missing; sites are named per criterion. Restated clauses not bound: N2, N3. |
| B5 | FIXED | `test_a_committed_record_sends_as_before`, both wrappers. |
| B6 | FIXED | See the helper check below. |

## The E2E helpers

- `_invoke_together(*, argv_lists, directory, directories=None)` is in `test/forge/ephemeral.py`, with the precedent `forge_framework_update.py` `_run_steps` (`support._invoke_together(..., directories=[...])`). GitLab: `_REUSED` is an attribute of `test/forge_gitlab/ephemeral.py`, called as `support._REUSED._invoke_together` there.
- `create_issue` and `create_pull_request` exist. For a refused create (exit 2), `_server_error` sees no exit-1 5xx and raises `_failure` at once: `ForgeCommandError("... failed: the product wrapper exited 2: <stderr>")`, with no read-back.
- `module_problems` and `gitlab_module_problems` bar a `subprocess` import, a read of `main`, the fixture modules, `urllib` patches, naming `product_wrapper` or `PRODUCT_WRAPPER`, and the lifecycle and targeting strings. The steps use none of them. `install_mode.py set` only writes the record (`record_mode`).
- `test_no_forge_module_spells_a_creation_command` bars the exact constants `create-pr` and `create-issue` in `test/forge/forge_*.py` alone. The GitLab layout has no such check, so `issue create` and `mr create` may go through `run`. `test_each_creation_site_calls_its_helper` runs over the closed `CREATION_SITES`; a new module breaks no row.
- `SubprocessWrapperRunner`, `prepare_clone`, `fetch_seed`, `push_branch`, `read_test_token` and `repository.clone.parent` all exist for both forges, as do `mr list --source-branch` and `provision`'s `remove_tree(path=workspace)`.

## New findings

### N1 — AC-6.4's "names its answer" cannot tell `required` from `unasked`
Severity: B
Location: design.md § Correctness Properties, AC-6.4; § Testing Strategy, E2E step 7
Defect: The `unasked` refusal holds `--disclosure <required|not-required>`, so the token `required` is in it, and no message holds `unasked` (C3 step 4). A `required` row asserting its answer passes on the `unasked` message, and an `unasked` row asserting `unasked` fails against the design.
Material-because: AC-6.4. A wrapper that sends the `unasked` line and its `set` command for a target recorded `required` passes both rows and E2E step 7.
Proposed-edit: AC-6.4: "`test_required_and_unasked_refuse_naming_the_answer`: the `required` refusal holds `the disclosure answer required`; the `unasked` one holds `no disclosure answer` and `install_mode.py set --mode no-commit --disclosure`; E2E step 7 asserts `the disclosure answer required`."

### N2 — AC-5.2's loop clause is asserted at no site
Severity: B
Location: design.md § Correctness Properties, the AC-3.1 to AC-3.3, AC-5.1 to AC-5.4, AC-6.5 bullet
Defect: The bullet says the work-issue block "holds every token of each criterion". But `work-issue.md` is `MODE: SINGLE_ISSUE`, and its block has no loop clause. The orchestrator's list ("… PR step 5 not run, the end state") leaves out the `issue_queue.md` mark and "continues at refresh → LOAD_ISSUES".
Material-because: AC-5.2, "a loop run goes on to its next issue". This is the R7 defect (a loop ends after one issue), and it can come back with every named test green.
Proposed-edit: "the work-issue block, which holds every token of each criterion but AC-5.2's loop clause; the orchestrator section, for what it maps (…, PR step 5 not run, the end state, the single-issue `Phase: DONE` and `Status: COMPLETED`, and the loop's `pull request open` in `issue_queue.md` and refresh → LOAD_ISSUES)".

### N3 — AC-5.5 asks keep-git-clean for the watchdog, and its sites have no tokens
Severity: B
Location: requirements.md § AC-5.5; design.md § C5 `keep-git-clean.md`; § Correctness Properties, AC-5.5
Defect: AC-5.5 has "the work texts and `keep-git-clean.md`" state that the close-out "deletes its run watchdog". The designed keep-git-clean worktree bullet names no watchdog. The close-session Step 6 bullet says only "keeps what work-issue's close-out keeps", and the orchestrator bullet has no `CronDelete`. So a test of AC-5.5's tokens at these sites fails against the design, or it drops the clause.
Material-because: AC-5.5 is contradicted for `keep-git-clean.md`, and the oracle is undefined at three of its four sites.
Proposed-edit: requirements AC-5.5 first sentence: "The work texts SHALL state that the close-out of a no-commit issue keeps its worktree, its local branch, its remote branch where one exists and its local lock, pushes nothing, and deletes its run watchdog, and `keep-git-clean.md` SHALL state the same but the watchdog." Design AC-5.5 entry: "the work-issue block (every token, `CronDelete` and Step 2's lock stop included); the orchestrator section (the four kept items, `pushes nothing`, SELECT's `.locks/issue-<N>.lock` skip); the close-session Step 6 bullet (`keeps what work-issue's close-out keeps`, `releases no claim`); the keep-git-clean worktree bullet (the four kept items, `pushes nothing`)".

### C findings
- C1 (E2E 4, 6, GitHub): to assert that the line names `create-issue`, the module reads `support.CREATE_ISSUE_SUBCOMMAND`, because a literal fails `test_no_forge_module_spells_a_creation_command`. R15 named this, but the design does not.
- C2 (AC-5.8, unchanged text): the `run-identity.md` §5 sentence says "at the end state", not `pull request open`, so that site's test can assert only "end state".

## Coverage

| Criterion | Test(s) | State |
|---|---|---|
| AC-1.1 | verb rows + control, classifier, call, companion, MR-update, steward, E2E 4, 6 | COVERED |
| AC-1.2, AC-1.3 | unreadable-record rows; create rows + message | COVERED |
| AC-1.4 | phrase tests incl. `issue-tracking.md` | COVERED |
| AC-2.1, AC-2.2 | no wrapper run + `ALLOW`; Hypothesis agreement | COVERED |
| AC-3.1 to AC-3.3 | phrase tests incl. `issue-filing-discipline.md` | COVERED |
| AC-4.1, AC-4.2 | excluded tree; keep-git-clean, close-session Step 4 | COVERED |
| AC-5.1, AC-5.3, AC-5.4 | phrase tests, work-issue block | COVERED |
| AC-5.2 | loop clause unbound | GAP (N2) |
| AC-5.5 | watchdog, site tokens | GAP (N3) |
| AC-5.6, AC-5.7 | verdict rows + archive; DONE under steward | COVERED |
| AC-5.8 | seven sites | COVERED (C2) |
| AC-6.1 to AC-6.3 | set, get, bad-member rows | COVERED |
| AC-6.4 | open-pull rows, E2E 7 | GAP (N1) |
| AC-6.5 | phrase tests, work-issue block | COVERED |
| AC-6.6, AC-6.7 | `test_rule_8_keeps_its_text` pin, disclosure question | COVERED |
| UB-1 | committed-record rows, gates' committed rows | COVERED |
| UB-2 to UB-5 | named rows; marker first | COVERED |
| UB-6, UB-7 | Rule 6/7 pin, template, selftest; leak-guard rows | COVERED |
| E2E | both `forge_no_commit_session.py` | COVERED |

Verdict: NOT-READY (0 A, 3 B)
