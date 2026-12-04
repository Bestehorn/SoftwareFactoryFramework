# Change: issue #78, wrapper verbs the assets name, four GitHub verb defects

Tier: S. Kind: BUGFIX. E2E: not applicable for the prose; the verb fixes' golden cases run in CI's `verify (tests)` leg.

## User Prompts

> "File the three" — operator, 2026-11-30, on decision 11 of `docs/reports/forge-convenience-layer-2026-11-29.md`
> ("one small change for the section 4 gaps")

## Ask

Assets name verbs or options no product wrapper has, or GitHub spellings that exit 2 on GitLab; four GitHub verbs
misbehave. A missing verb points at an existing verb or a `call` record (DL-001); no new verb.

## Acceptance criteria

"(both)": the `clients/claude/` file and its `clients/kiro/` twin; "A / B": GitHub's A, GitLab's B.

- AC-1: Each site SHALL name only verbs and options its forge's wrapper has, or say how on the other forge:
  1. `close-session.md` Step 6: `label-remove <N> --label` / `issue label-remove <iid> --labels`, no `remove-label`
     or `--run-id` (Claude); no "removal guard" (both).
  2. `docs/ci-capacity-ladder.md` Rung 1 and its `prompts/setup-kiro.txt` copy: read with
     `call actions/get-repo-variable` / `call verify#retrieve-a-single-variable`; no `get-variable`.
  3. `merge_steward.py`'s docstring, `templates/README.md`: `check-pr` only as
     `python scripts/merge_steward.py check-pr`.
  4. `prompts/setup-claude.txt` Part 5.3, Verification checklist item 10 and "New wrapper subcommands" line (GitLab
     spend, due date, epic link best-effort), `prompts/setup-kiro.txt` Part 6.2 and its PART 8A report line,
     `close-session.md` (both) Step 2: ticking is `checklist <n> --tick` / `call plan#update-an-issue` with the edited
     description, no GitLab checklist verb required or promised; `gitlab_wrapper.py` drops "#15 builds them".
  5. The orchestrator's (both) "Subcommands you rely on": one rule, a missing listed verb reported and stopped on and
     only dates, time spent and parent link skipped; each GitHub verb beside its GitLab spelling or `call` record.
  6. The orchestrator's (both) PR step, `work-issue.md` Step 7: GitLab `mr create`, then
     `call ai-coding#update-a-merge-request` with a `description` carrying `Refs #X`.
  7. `create-issue` in `issue-filing-discipline.md` and `prompts/setup-kiro.txt`'s filing rule, `delete-remote-branch`
     in `delivery.md`, `work-issue.md`, `close-session.md` (both), the orchestrator (both): beside `issue create` /
     `delete-branch`.
  8. `work-issue.md`, `close-session.md` (both): a deleted head branch closes the GitLab MR; no "without its source".
  9. The housekeeping agent's (both) Discovery Step 3: the origin host's `scripts/github_wrapper.py` /
     `scripts/gitlab_wrapper.py` first, `gh`/`glab` only where the project allows them; no `*issue*` glob.
  10. Both setup prompts' GitLab minimum set, `close-session.md` (Claude) Step 2: notes read with
      `call plan#list-all-issue-notes`.
- AC-2: WHEN `get-logs <run_id> --failed-only` runs, the wrapper SHALL read one page of
  `actions/list-jobs-for-workflow-run` as `get-jobs` reads it and, per job whose conclusion is in
  `FAILED_JOB_CONCLUSIONS`, print `==== <name> (job <id>) ====` and its log
  (`actions/download-job-logs-for-workflow-run`, `Transport.download`) decoded as `_entry_text` decodes, then
  exit 0. IF a failed job's log cannot be read, THEN it SHALL print the others and exit 1 naming that job. IF no job
  failed, THEN it SHALL read the run (`actions/get-workflow-run`) and exit 1 naming the run, its conclusion and
  `get-jobs <run_id> --show-steps` when the conclusion is `failure`, `cancelled`, `timed_out` or `startup_failure`,
  else exit 0, printing nothing.
- AC-3: WHEN `release-issue` or `issue release` drops `in-progress`, the wrapper SHALL send one `DELETE` of
  `issues/remove-label`, no `issues/update`, its verdict listing the labels the `DELETE` returns.
- AC-4: WHEN `--body-file` names a file, the body sent SHALL be the file's bytes decoded as UTF-8, line ends unchanged.
- AC-5: `wait-run`'s `--timeout-seconds` SHALL default to 540.

## Unchanged behaviour

- UB-1: Every existing verb SHALL CONTINUE TO accept its argv and return its exit codes; every `CASES` and parser row
  Tests does not name SHALL CONTINUE TO match, unedited, on the product and the fork.
- UB-2: `get-logs` without `--failed-only` SHALL CONTINUE TO print every archive entry.
- UB-3: Shipped code SHALL CONTINUE TO import the standard library only; no `config/toolchain.json` file SHALL change.

## Files

The Tasks' `Files:`, their docstrings following AC-2 to AC-5.

## Tests

AC-2 to AC-4: `c_only` golden cases in `CASES` (`src/payload/test/github_wrapper_fixtures.py`, run by
`test_a_subcommand_matches_its_golden_case`), red before the fix.

- AC-1: `test/test_wrapper_verb_instructions.py`, by file and phrase, whitespace runs collapsed: `test_a_site_names_no_missing_verb`
  (each wrong phrase absent) and `test_a_site_names_the_forge_spelling` (each named verb or record present).
- AC-2: `get-logs/exit-0/failed-only` (replaces the entry-name case), `.../exit-0/green-run-without-a-failed-job`,
  `.../exit-1/failed-job-log-unreadable`, `.../exit-1/red-run-without-a-failed-job` (`startup_failure`); each
  refusal in `log`.
- AC-3: `release-issue/exit-0/label-and-your-assignment-dropped`, `.../another-assignee-kept`, both spellings: the
  `DELETE` of `labels/in-progress` in `writes`, not the `PATCH`.
- AC-4: `comment-issue/exit-0/body-file-crlf`: the `POST` body keeps the file's CRLF.
- AC-5: `test_the_parsers_match_option_by_option` (`test/test_github_wrapper_fork_parity.py`) on `wait-run`: its one
  named deviation asserts the product's `--timeout-seconds` default is 540.
- UB-1: the other rows, both sides (`test_the_fork_produces_the_golden_case` too).
- UB-2: `get-logs/exit-0/archive-from-the-storage-host`, unedited.
- UB-3: `test_the_wrapper_imports_only_the_standard_library` (`test/test_github_wrapper_coverage.py`),
  `test_an_installed_file_equals_its_source_at_the_release` (`test/test_toolchain_integrity.py`).

## Tasks

Wave 1 (red: T1-T3, then green: T4-T7; one commit).

- [x] T1 TEST: the golden cases. Files: `src/payload/test/github_wrapper_fixtures.py`. Validates: AC-2 to AC-4, UB-2.
- [x] T2 TEST: the `wait-run` deviation. Files: `test/test_github_wrapper_fork_parity.py`. Validates: AC-5, UB-1.
- [x] T3 TEST: the phrase tests. Files: `test/test_wrapper_verb_instructions.py`. Validates: AC-1.
- [x] T4 IMPL: `get-logs`, `wait-run`. Files: `src/payload/scripts/github_api/commands/ci.py`,
  `src/payload/scripts/github_api/families/actions.py`. Validates: AC-2, AC-5, UB-1 to UB-3.
- [x] T5 IMPL: the label `DELETE`, the body bytes. Files: `src/payload/scripts/github_api/commands/claim.py`,
  `src/payload/scripts/github_api/commands/_common.py`, `src/payload/scripts/github_api/families/issues.py`.
  Validates: AC-3, AC-4, UB-1, UB-3.
- [x] T6 IMPL: Claude prose. Files: `clients/claude/commands/close-session.md`, `clients/claude/commands/work-issue.md`,
  `clients/claude/agents/issue-work-orchestrator.md`, `clients/claude/agents/issue-housekeeping-agent.md`,
  `clients/claude/rules/issue-filing-discipline.md`, `clients/common/docs/delivery.md`. Validates: AC-1.
- [x] T7 IMPL: the other prose. Files: `clients/kiro/prompts/close-session.md`,
  `clients/kiro/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-housekeeping-agent.json`,
  `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `docs/ci-capacity-ladder.md`, `templates/README.md`,
  `src/payload/scripts/merge_steward.py`, `src/payload/scripts/gitlab_wrapper.py`. Validates: AC-1, UB-3.

## Residuals

- GitLab `issue start`/`assign`/`release` replace the assignees: not a GitHub defect (findings ledger).
- A test that every verb the assets name exists: convenience-layer principle 9.
- The same `*issue*` glob in the intake and product-management agents (both): not a work item.
- No `sff-test-*` forge case for AC-2 to AC-4 (AC-2 needs a red run there).
