# spec-review-agent — iteration 01 (tier S, combined)

Checked: every AC-1 site holds its phrase and every named verb or record exists (`github_wrapper.py --help`,
`gitlab_wrapper.py issue|mr --help`, `checklist`/`label-remove` help, `actions/get-repo-variable`,
`verify#retrieve-a-single-variable`, `plan#update-an-issue`, `plan#list-all-issue-notes`,
`ai-coding#update-a-merge-request`, none in `GATED_OPERATIONS`); AC-2 to AC-5 implement as written in `ci.py`,
`claim.py`, `_common.py`; the wave's `Files:` are disjoint and none is in `config/toolchain.json` `files`;
`github_wrapper.py`'s usage lines need no edit; T4 needs `families/actions.py` (its "nine records" and
download-records paragraph go stale).

### B1 — AC-1.4 leaves two setup-prompt sentences that still require a GitLab checklist verb
Severity: B
Location: change.md § Acceptance criteria AC-1.4
Defect: `prompts/setup-claude.txt` "### Verification checklist" item 10 requires the subcommands of
`/close-session`'s gate, "the checklist toggle (mark one done)" included, to be IMPLEMENTED for the detected host,
and `prompts/setup-kiro.txt`'s PART 8A report line "Wrapper implements `issue reopen`/`reopen-issue` and the
checklist toggle" asks the same; `gitlab_wrapper.py issue --help` lists no checklist verb and AC-1.4 names neither
sentence, so both survive in files T7 edits.
Material-because: AC-1.4 ("no GitLab checklist verb required or promised") is contradicted by the same two files
after the change.
Proposed-edit: AC-1.4, replace "Part 5.3 and its "New wrapper subcommands" line, `prompts/setup-kiro.txt` Part 6.2,"
with "Part 5.3, Verification checklist item 10 and "New wrapper subcommands" line, `prompts/setup-kiro.txt` Part 6.2
and its PART 8A report line," (+56 B); AC-1.8, delete " (gitlab-org/gitlab
`MergeRequests::RefreshService#close_upon_missing_source_branch_ref`)" (-94 B; the citation is evidence and goes to
the decision log).

### B2 — No task owns `families/issues.py`, whose docstring AC-3 makes false
Severity: B
Location: change.md § Tasks T5; § Files
Defect: the module docstring of `src/payload/scripts/github_api/families/issues.py` maps `release-issue` to
"``issues/get``, ``issues/update``, ``issues/remove-assignees``"; after AC-3 it sends `issues/remove-label` and no
`issues/update`, § Files has the docstrings follow AC-2 to AC-5, but T5 owns only `claim.py` and `_common.py` (T4
owns `families/actions.py` for the same reason).
Material-because: regression — a correct record map becomes wrong, and an implementer writes only the files its
task owns (`agent-state-convention.md` §1c).
Proposed-edit: T5 Files, append ", `src/payload/scripts/github_api/families/issues.py`" (+53 B); header, replace
"the verb fixes' golden cases run the entry script against the fake host in CI's `verify (tests)` leg." with "the
verb fixes' golden cases run in CI's `verify (tests)` leg." (-39 B); Tests, delete "Example tests. " (-15 B).

### B3 — AC-5's named test passes before the fix
Severity: B
Location: change.md § Tests AC-5
Defect: "with one named deviation: the product's `--timeout-seconds` default" lets T2 exempt that default from the
comparison; product (`ci.py` `WAIT_RUN_DEFAULT_TIMEOUT_SECONDS`) and fork (`WAIT_RUN_DEFAULT_TIMEOUT_SECONDS = 3600`
at `v2026.11.10.1`) agree today, so an exemption is green before T4 and after it, and the Tests header claims red
only for AC-2 to AC-4, while issue #78 says "AC-2 to AC-5 each get a test failing before the fix".
Material-because: AC-5 not tested.
Proposed-edit: replace ", with one named deviation: the product's `--timeout-seconds` default." with ": its one
named deviation asserts the product's `--timeout-seconds` default is 540." (+13 B).

B1 to B3 together shrink change.md by 26 B (measured against the current 7,957 B).

### C1 — Residual names only AC-2 as forge-untested
Severity: C
Location: change.md § Residuals
Defect: AC-3 and AC-4 have no `sff-test-*` case either (`test/forge/forge_subcommands.py` sends neither
`release-issue` nor `--body-file`; `project-specific.md` rule 3).
Proposed-edit: "No `sff-test-*` forge case for AC-2 to AC-4 (AC-2 needs a red run there)." (-2 B)

### C2 — Step 6's "removal guard" outlives `--run-id`
Severity: C
Location: change.md § AC-1.1
Defect: both `close-session.md` Step 6 texts keep "the lock is the ownership evidence the removal guard reads";
no guard exists (no "removal guard" under `src/hooks/`; `docs/reports/parallel-issue-workers-research-2026-11-29.md`
item 5). Not a verb or option, so a Residuals line, unless T6 drops the clause with `--run-id`.

### C3 — The "New wrapper subcommands" line also lists GitLab metadata verbs
Severity: C
Location: change.md § AC-1.4
Defect: the line T7 rewrites names GitLab "spend/due-date/epic-link" as required; no wrapper verb serves them and
AC-1.5 makes them skip-cleanly. Mark them best-effort in the same rewrite, as its GitHub half already says.

### C4 — Where AC-2's unreadable-log refusal goes
Severity: C
Location: change.md § Tests AC-2
Defect: "refusal in `log`" is stated for `red-run-without-a-failed-job` only; `failed-job-log-unreadable` names
no place for "naming that job". Read it as the same `log` expectation.

### C5 — Kiro pointers to the toggle, and the missing `prompts.md`
Severity: C
Location: change.md § AC-1.4; spec directory
Defect: `prompts/setup-kiro.txt` 8A.5 and "Reusable prompts (PART 8A.5)" and `clients/kiro/README.md` say
close-session "needs the wrapper's ... checklist toggle (Part 6.2)"; they resolve to Part 6.2 once it is restated, so
no edit is owed. The spec directory has no `prompts.md` (`document-user-prompts.md` rule 2; the issue-72 spec has
one); the conductor's artefact.

## Coverage

| Criterion | Test | Fails before the fix |
|---|---|---|
| AC-1.1 to AC-1.10 | `test_a_site_names_no_missing_verb`, `test_a_site_names_the_forge_spelling` | yes (phrases present now); the B1 sentences uncovered |
| AC-2 | `get-logs/exit-0/failed-only`, `exit-1/failed-job-log-unreadable`, `exit-1/red-run-without-a-failed-job`, `exit-0/green-run-without-a-failed-job` (`c_only`) | yes: today's product requests the unrouted `/runs/4242/logs` |
| AC-3 | `release-issue` and `issue/release` `label-and-your-assignment-dropped`, `another-assignee-kept` (`c_only`) | yes: today sends `PATCH` |
| AC-4 | `comment-issue/exit-0/body-file-crlf` (`c_only`) | yes: `Path.read_text` folds CRLF on every platform; `Project.build` writes bytes |
| AC-5 | parser parity on `wait-run` | not as written (B3) |
| UB-1 | the other `CASES` rows, product and fork; parser parity | guards |
| UB-2 | `get-logs/exit-0/archive-from-the-storage-host` | guards |
| UB-3 | `test_the_wrapper_imports_only_the_standard_library`, `test_an_installed_file_equals_its_source_at_the_release` | guards |

No criterion quantifies over an input domain; no property test owed.

NOT-CLEAN (0 A, 3 B)
