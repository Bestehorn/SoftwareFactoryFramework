# Standards review — design iteration 03 (issue #84, delta b74ea62..affd6c6)

## Iteration-2 findings at their fix sites

- B1 (hit-iterator `searches`): resolved. D2 now declares each search "a lazy iterator over its pages, one list of
  hits per page (empty when every answer on the page drops)", the text proposed. D6 step 1 (a page beyond a search's
  first only while fewer than `limit + 1` hits are held) and step 2 can both be built on it, and the AC-3.1 property
  ("searches (each a list of pages of hits)") now models the declared interface. The GitHub adapter gets page
  boundaries from `Transport.page_responses`. GitLab's `Transport.pages` yields items, each page fetched only when the
  previous one is used up (`gitlab_api/transport.py` `Transport.pages` docstring), so the adapter's per-page list is
  the `MAX_PER_PAGE` chunk that D5's Notes paragraph already uses.
- C1 (GitHub `push_branch` naming): resolved in D10. The file and the commit message are named from the branch, as
  GitLab's helper names them, and both GitLab names exist (`test/forge_gitlab/ephemeral.py` `_branch_file`,
  `BRANCH_COMMIT_MESSAGE`).
- C2 (Testing Strategy forge row): resolved. The row names `test/forge/ephemeral.py` `push_branch` and
  `test/forge/forge_subcommands.py` `_push_branch`.

## The delta's other changes, checked against the project's rules

- `is:pull-request`: no `is:pr` is left in `requirements.md` or `design.md`. D4 (two sites), AC-1.2's parenthesis and
  the AC-1.1, AC-1.2 and AC-3.2 entries agree. `--kind pr` and the `pr` hit kind are unchanged (D3, D8), as
  iteration 2's B3 asked.
- `Filters.admits(..., fold_labels=)`: the forge difference is an argument the adapter passes by name, so
  `_search_contract.py` stays standard-library-only and identical in both packages (D2, AC-2.1). D5's GitLab rule
  matches the GitLab command module: `gitlab_api/commands/issue.py` `_verify_claim` tests `label in labels` and
  `claim_check_issue` tests `in_progress_label in _labels(...)`, both exact. Usernames stay casefolded, as
  `_named_user_id` folds them. The AC-1.4 entry and its property both take the per-forge label rule.
- The requirements' DL-006 sentence names an entry that exists in `decisions/decision-log.md`.

### D1 — D5 names no symbol for "as `issue.py` compares labels"
Severity: D
Location: design.md § D5 (`Filters.admits`, the label bullet)
Defect: The author bullet next to it cites `issue.py` `_named_user_id`, but the label bullet gives only the module.
The exact comparison it relies on is in `_verify_claim`.
Proposed-edit: replace "as `issue.py` compares labels" with "as `issue.py` `_verify_claim` compares labels".

CLEAN
