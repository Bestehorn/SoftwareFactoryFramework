# Standards review — design iteration 02 (issue #84, delta 24483c7..dd945b8)

## Iteration-1 findings at their fix sites

- B1 (D10 copies `_push_branch`): resolved. D10 now has one `test/forge/ephemeral.py` `push_branch(*, git=,
  default_branch=, branch=)` that the search fixture and `forge_subcommands.py` `_push_branch` both call, as GitLab's
  `test/forge_gitlab/ephemeral.py` `push_branch` is called. What remains is C1 below.
- C1 (`usage_error` shape): resolved. It is `refuse_usage`, raising `ValueError` in D2, handler step 2, D3 and the
  AC-2.5 mapping row, matching `call.py` `refuse_gated` / `refuse_destructive`.
- C2 (imports): resolved in D2 "Imports inside a package".
- C3 (module-contract text): resolved in D9. The GitHub "Layout:" paragraph and the comment above
  `gitlab_wrapper.COMMAND_DEST` are named, and D2's row now says "usage docstring and module-contract text".
- C4 (property module name): resolved. The new name is used in the Testing Strategy and in the mapping.
- C5 (query-name check bypass): resolved under "Deviations, flagged".
- C6 ("pure"): resolved in the GitLab row of D2. GitHub's `github_item_hits` stays "pure", and that is correct: it
  sends nothing.
- C7: no spec text is owed. It goes to a findings-ledger row (review-latest).

Delta claims I checked against the worktree, all of them hold:
- D3's refusal codes: the `github_wrapper.py` docstring says "a credential refusal … exits 2", and the
  `gitlab_wrapper.py` Exit codes paragraph says "1 … a refused config/gitlab.json".
- D9: `docs/forLLMConsumption.md` names no subcommand but `call`.
- D10: `test/forge/forge_fixture.py` asserts that the seed holds nothing under `.github/workflows/`.
- D4: `docs/forge-suite.md` describes a fine-grained token.

## New in the delta

### B1 — D2's hit-iterator `searches` cannot keep D6's new round-one page rule
Severity: B
Location: design.md § D2 (`SearchForge.searches`); § D6 step 1; § Acceptance Criteria Mapping AC-3.1
Defect: The revision adds to D6 "A search asks for a page beyond its first only while the driver holds fewer than
`limit + 1` hits", while round one still sends every search. D2 still declares each search a "lazy hit iterator" that
fetches a page only when the previous one is used up. So in round one the driver can send a search only by asking it
for a hit. When every answer on that search's first page drops, the iterator goes on to fetch its second page, even
though the driver already holds `limit + 1` hits. The drops come from GitLab's local filters, and from its system,
commit and snippet notes. On GitHub they now come from `Filters.admits` as well. A concrete case: GitLab, no `--kind`,
`--limit 1`. The `issues` and `merge_requests` scopes give one hit each, the `notes` scope's first page drops every
note, and the driver then reads `notes` page 2.
Material-because: AC-3.1 is contradicted. The design's own AC-3.1 property runs over "searches (each a list of pages
of hits)" and admits an empty page. A driver built on D2's interface as declared fails that property, so D2 and D6
cannot both be implemented as written.
Proposed-edit: in D2, replace "`searches(request=)`: the forge's searches as lazy hit iterators in merge order. Each
fetches a page only when the previous one is used up." with "`searches(request=)`: the forge's searches in merge
order, each a lazy iterator over its pages, one list of hits per page (empty when every answer on the page drops).
Each fetches a page only when the previous one is used up."

### C1 — The GitHub `push_branch` has no run id for the file and message that `_push_branch` writes
Severity: C
Location: design.md § D10 (the PR/MR bullet of the module-scoped fixture)
Defect: The steps that move out of `_push_branch` write `BRANCH_FILE` (`forge-pull-request.md`), with
`BRANCH_FILE_TEXT` and `COMMIT_MESSAGE` both formatted with `repository.run_id`. The stated signature
`push_branch(*, git=, default_branch=, branch=)` takes no run id. GitLab's helper names its file and message from the
branch instead (`_branch_file`, `BRANCH_COMMIT_MESSAGE`). No assertion in `forge_subcommands.py` reads that file or
that message.
Proposed-edit: replace "with the branch as a parameter and `git checkout <default branch>` in a `finally`" with "with
the branch as a parameter, the file and the commit message named from the branch as GitLab's `_branch_file` and
`BRANCH_COMMIT_MESSAGE` name them, and `git checkout <default branch>` in a `finally`".

### C2 — The Testing Strategy's forge row omits the two existing test modules D10 now edits
Severity: C
Location: design.md § Testing Strategy ("forge" row)
Defect: D10 now edits `test/forge/ephemeral.py` (the new `push_branch`) and `test/forge/forge_subcommands.py`
(`_push_branch` calls it). The row names only the two new `forge_issue_search.py` modules.
Proposed-edit: in the row's "Where" cell, append "; `test/forge/ephemeral.py` `push_branch` and
`test/forge/forge_subcommands.py` `_push_branch` (D10)".

NOT-CLEAN (0 A, 1 B)
