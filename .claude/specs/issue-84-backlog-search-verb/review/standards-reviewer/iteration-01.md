# Standards review — design iteration 01 (issue #84)

### B1 — The GitHub forge case copies `_push_branch`'s git steps instead of reusing one push helper
Severity: B
Location: design.md § D10 (the PR/MR bullet of the module-scoped fixture)
Defect: D10 has GitHub push `forge-search-pull-request` "with the git steps of `forge_subcommands.py` `_push_branch`", a private function that hard-codes its branch and file (`BRANCH`, `BRANCH_FILE`), so `test/forge/forge_issue_search.py` re-implements its checkout, file write, add, commit, `rev-parse`, authenticated push and restore of the default branch. The established route is the GitLab suite's one `test/forge_gitlab/ephemeral.py` `push_branch(*, git=, default_branch=, branch=)`, which `forge_records.py`, `forge_request_forms.py` and `forge_subcommands.py` all call; `test/forge/ephemeral.py` already holds the `GitRunner` and `_run_git` such a helper needs.
Material-because: unmaintainable-by-rule `design-principles.md` 2 (reuse before adding): two copies of the GitHub push steps, each with its own restore of the clone to the seed, must then be kept in step by hand.
Proposed-edit: replace "GitHub pushes it with the git steps of `forge_subcommands.py` `_push_branch`; GitLab with `test/forge_gitlab/ephemeral.py` `push_branch`." with "Each suite pushes it with its `ephemeral.py` `push_branch(*, git=, default_branch=, branch=)`: GitLab's as it is; on GitHub, the steps of `forge_subcommands.py` `_push_branch` move into `test/forge/ephemeral.py` `push_branch` with the branch as a parameter, and `_push_branch` calls it with `forge-pull-request`."

### C1 — `usage_error`'s shape is unstated; as a returned message it would signal an error by value
Severity: C
Location: design.md § D2 (the contract's contents; handler step 2); § D3 (the handler check); § Acceptance Criteria Mapping AC-2.5
Defect: The handler "refuses a `usage_error`", but nothing says whether `usage_error(request=)` returns a message (`None` when clean: a sentinel, `coding-standards.md` 5) or raises. The package precedent is `commands/call.py`'s `refuse_*` checks, which raise `ValueError` that `cmd_call` logs and returns as `EXIT_REFUSED`.
Proposed-edit: D2 "`usage_error(request=)` (D3)" → "`refuse_usage(request=)`, which raises `ValueError` naming a filter given with `--kind commit` (D3), as `call.py`'s `refuse_*` checks do"; handler step 2 → "catches its `ValueError`: logged, `EXIT_USAGE`"; `usage_error` → `refuse_usage` in D3 and in the AC-2.5 mapping row.

### C2 — Which existing names the adapters import and which they define again is left open
Severity: C
Location: design.md § D2 "Imports inside a package"
Defect: The paragraph settles the record ids and `_common.py`'s printers, not the keys. GitHub `_common.py` holds `FIELD_NUMBER`, `FIELD_STATE`, `FIELD_TITLE`, `FIELD_LABELS`, while `FIELD_PULL_REQUEST` and `GITHUB_MAX_PER_PAGE` sit in `issues.py`, `FIELD_ID` and `FIELD_HTML_URL` in `ci.py`, `FIELD_SHA` in `pulls.py`. GitLab `_common.py`'s docstring puts there every `FIELD_*` key more than one command module reads, yet `FIELD_IID`, `FIELD_STATE`, `FIELD_LABELS`, `FIELD_USERNAME` sit in `issue.py` (which imports `_issue_search.py`) and `FIELD_SCOPE`, `FIELD_WEB_URL` in `pipeline.py`, and UB-1's oracle keeps `issue.py` to D1's diff. No command module of either package imports another; all import only `_common.py`.
Proposed-edit: append: "It imports every `FIELD_*` and `PATH_*` name its package's `_common.py` defines; a key held only by another command module is defined again in `_issue_search.py`, as the record ids are, because no command module imports another and UB-1 keeps `issue.py` to D1's diff."

### C3 — The entry scripts' module-contract text does not cover a group verb in a `_` module
Severity: C
Location: design.md § D1 "Registration"; § D9 "Usage docstrings"
Defect: `github_wrapper.py`'s "Layout:" paragraph says "A subcommand is added as a module of `github_api/commands/` that defines `register(subparsers)`", and the comment above `gitlab_wrapper.COMMAND_DEST` names `_common` as the one `_` helper; neither will describe how `issue search` is registered, and D9 edits only the usage entries (`post-activity.md` 4: flag doc/implementation deviations).
Proposed-edit: add to D9 "Usage docstrings": "The GitHub "Layout:" paragraph and the comment above `gitlab_wrapper.COMMAND_DEST` each gain one sentence: a verb of an existing group is added by that group's module, as `claim.py` and `issue.py` add `issue search` from `_issue_search.py`."

### C4 — The property module's name is off the `test/` convention
Severity: C
Location: design.md § Testing Strategy ("properties" row); § Acceptance Criteria Mapping AC-1.3
Defect: `test/test_issue_search_properties.py` names no package; the `test/` property modules are `test_github_api_call_properties.py`, `test_gitlab_api_call_properties.py` and `test_gitlab_api_properties.py` (`testing.md` 3), and this design names its contract test after the GitHub copy (`test_github_api_search_contract.py`).
Proposed-edit: rename it throughout to `test/test_github_api_issue_search_properties.py`.

### C5 — An unflagged deviation: the two searches skip the registry's query-name check
Severity: C
Location: design.md § D2 (`Transport.page_responses`); § D4; § "Patterns followed and deviations"
Defect: Every other record send goes through `registry.send` or `registry.pages`, which refuse a query name the record does not document (`registry._check_names`). D4's searches go `registry.lookup`, `registry.expand`, `Transport.page_responses`, so they skip it (`_check_names` is private, as D2's rejected `_next_url` is), and the deviations list does not name this.
Proposed-edit: add to "Deviations, flagged": "the two searches sent through `Transport.page_responses` skip `registry.pages`' query-name check; they send only `q` and `per_page`, both in their record's `query_params` (D4)."

### C6 — `gitlab_note_chunk_hits` is called pure but sends requests
Severity: C
Location: design.md § D2 table (GitLab `_issue_search.py` row); § D5 "Notes"
Defect: D2 lists "the pure `gitlab_note_chunk_hits`"; D5 has it read each chunk's parents with `plan#list-all-project-issues` and `ai-coding#list-project-merge-requests`.
Proposed-edit: in D2's row, "the pure `gitlab_note_chunk_hits`" → "`gitlab_note_chunk_hits`".

## Residuals

- C7 — Once #85 lands, each package's `commands/` holds two contract modules that each define `positive_count` and an ISO-instant reader (#85 D4 `positive_count`, `instant`; here `positive_count`, `start_instant`, `end_instant`). Outside this ask (#85 is unmerged and may not be imported here): a findings-ledger row.

NOT-CLEAN (0 A, 1 B)
