# Verify 01: issue #78, tier S, combined lenses

Subject: `git diff 99b5bd0` (c1cab13 plus the uncommitted test-only rework) against change.md AC-1 to AC-5 and UB-1 to UB-3.
I checked every verb, option and `call` record the edited prose names against both product wrappers' `--help` and
the `families/` records. All of them exist, and no named GitLab record is in `call`'s `GATED_OPERATIONS`.

### C1: Rung 1 promises an `updated_at` that the GitLab variable record does not return
Severity: C
Location: docs/ci-capacity-ladder.md § Rung 1, check 1; prompts/setup-kiro.txt § Rung 1 copy (AC-1.2)
Defect: The edited sentence names `call verify#retrieve-a-single-variable` and then calls "its `updated_at`" evidence.
  GitLab's "Retrieve a single variable" response has key, variable_type, value, protected, masked, hidden, raw,
  environment_scope and description, and no timestamp (docs.gitlab.com/api/project_level_variables).
Material-because: a clarification. An agent on GitLab would look for a field that never arrives.
Proposed-edit: in both copies, "Its presence (and, on GitHub, its `updated_at`) is evidence."

### C2: Four AC-1.4 sites and the AC-1.5 skip rule are pinned only by absent rows
Severity: C
Location: test/test_wrapper_verb_instructions.py § PRESENT_ROWS (AC-1.4, AC-1.5)
Defect: CHECK_10, NEW_SUBCOMMANDS, REPORT_8A and GITLAB_WRAPPER_FILE have no present row, so deleting the tick
  instruction at those sites still passes. The orchestrators' "only dates, time spent, parent link skipped" sentence is
  pinned only by "skip cleanly what it does not" being absent. The prose itself is correct at every one of these sites.
Material-because: test strength only; no acceptance criterion is broken today.
Proposed-edit: add `(CHECK_10, "call plan#update-an-issue")`, `(NEW_SUBCOMMANDS, "call plan#update-an-issue")`,
  `(REPORT_8A, "call plan#update-an-issue")`, `(GITLAB_WRAPPER_FILE, "call plan#update-an-issue")`,
  `(SUBCOMMANDS_CLAUDE, "parent/epic link are skipped where the host lacks them")` and the same row for SUBCOMMANDS_KIRO.

### C3: A concurrent mutation run is editing the worktree's shipped files
Severity: C
Location: src/payload/scripts/github_api/commands/ci.py § RED_RUN_CONCLUSIONS; claim.py § cmd_release_issue;
  clients/*/agents/issue-housekeeping-agent.* § Discovery Step 3
Defect: During this review, `git status` / `git diff HEAD` showed these changes one after another:
  `RED_RUN_CONCLUSIONS = (RUN_CONCLUSION_STARTUP_FAILURE,)` in ci.py, four lines deleted from claim.py, and then both
  housekeeping agents modified. They match the S1/S2/S3 mutants in evidence/verify/refutation-report.md. Committing any
  of them breaks AC-2, AC-3 or AC-1.9. HEAD c1cab13 holds the correct code.
Material-because: a risk at commit time only.
Proposed-edit: none to an artefact. Stage the rework only once `git diff HEAD -- src/ clients/` is empty.

### D1: `get-logs` help still says "zip archive, extracted"
Severity: D
Location: src/payload/scripts/github_api/commands/ci.py § register, `get-logs`
Defect: With `--failed-only`, no archive is read (AC-2), and the option has no help text of its own. The parity test
  compares no `help`, so editing the text leaves UB-1 intact.
Proposed-edit: help "Fetch logs for a run: every archive entry, or with --failed-only each failed job's own log".

### D2: Verification item 10 calls a `call` record an implemented subcommand
Severity: D
Location: prompts/setup-claude.txt § Verification checklist item 10
Defect: "subcommands ... are IMPLEMENTED ... A `NotImplementedError` from either" now covers
  `call plan#update-an-issue`. That is a declared record, not a subcommand a project implements.
Proposed-edit: "... and the tick (GitHub `checklist <n> --tick`; GitLab `call plan#update-an-issue`, a record `call`
  already sends). A `NotImplementedError` from `reopen-issue` / `issue reopen` or `checklist` means ..."

## Coverage (combined mode)

| Criterion | Test that can fail | Kind |
|---|---|---|
| AC-1.1 to AC-1.10 | `test_a_site_names_no_missing_verb`, `test_a_site_names_the_forge_spelling`; AC-1.9 also `test_the_housekeeping_agent_tries_the_wrapper_before_a_cli`, `test_the_housekeeping_agent_allows_a_cli_only_where_the_project_does` | phrase and order, by site |
| AC-2 | `get-logs/exit-0/failed-only`, `.../exit-0/green-run-without-a-failed-job`, `.../exit-1/failed-job-log-unreadable`, `.../exit-1/red-run-without-a-failed-job` (`startup_failure`), `.../exit-1/{failure,cancelled,timed-out}-run-without-a-failed-job` | golden, `c_only` |
| AC-3 | `release-issue/exit-0/label-and-your-assignment-dropped`, `.../another-assignee-kept`, `.../exit-1/label-delete-not-a-list`, both spellings | golden, `c_only` |
| AC-4 | `comment-issue/exit-0/body-file-crlf` | golden, `c_only` |
| AC-5 | `test_the_parsers_match_option_by_option[wait-run]` through `PARSER_DEVIATIONS` | parser parity |
| UB-1 | every other `CASES` row, on the product and the fork; parser parity for every other spelling | golden, parity |
| UB-2 | `get-logs/exit-0/archive-from-the-storage-host`, unedited | golden |
| UB-3 | `test_the_wrapper_imports_only_the_standard_library`, `test_an_installed_file_equals_its_source_at_the_release`; the diff touches no toolchain path | static |

No criterion ranges over an input domain, so no property-based test is owed.

Security lens: `--body-file` keeps `read_text`'s strict UTF-8 decode. The job log goes through `Transport.download`,
which sends the credential only to the API origin and follows the storage redirect without it. No finding.

Operability lens: every product caller of `wait-run` passes `--timeout-seconds 540` (the hooks and the wrapper
docstring), so the new default changes no caller. No finding.

## Residuals

- `release-issue` now exits 1 before `issues/remove-assignees` when `in-progress` disappears between the read and
  the `DELETE` (GitHub answers 404 for an absent label). The old `PATCH` exited 0. AC-3 sets no outcome for this race.
- `clients/kiro/README.md` (close-session paragraph) and `docs/design/agents/issue-work-orchestrator.md` still say
  "checklist toggle". Neither file is an AC-1 site.
- The orchestrators pair `get-logs <run_id>` with GitLab `pipeline log`. `pipeline log` reads the project's newest
  pipeline (`gitlab_api/commands/pipeline.py`), not the one `pipeline wait <id>` waited on. That is an existing wrapper
  gap; the convenience-layer report lists it as "latest pipeline only".
- The Claude orchestrator's PR-step verdict read (`get-pr-checks` / `get-logs`) has no GitLab spelling, while its Kiro
  twin gained `mr checks` / `pipeline log`. AC-1.6 does not ask for it.

CLEAN
