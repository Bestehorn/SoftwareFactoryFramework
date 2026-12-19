# DevOps / IaC review — design iteration 01 (issue #84)

### A1 — Without `--kind`, GitHub refuses the item search for the forge suite's fine-grained token, so D10's cases exit 1
Severity: A
Location: design.md § D4 (first sentence, the `q` list, `forge_cuts`), § D6 step 1, § D10 (the pause sentence and the
cases without `--kind`), § Correctness Properties AC-1.1 and AC-1.2, § Residuals (the "GitHub refuses (422)" line)
Defect: with no `--kind`, D4 sends `search/issues-and-pull-requests` with neither `is:issue` nor `is:pr`. GitHub
answers that query with 422 "Query must include 'is:issue' or 'is:pull-request'". This happens for a GitHub App user
access token (docs.github.com/en/rest/search/search, the Note under "Search issues and pull requests"). It also
happens for a fine-grained personal access token: symfony/flex#974 got the 422 with a `github_pat_` token and lost it
on a classic token, and a JetBrains support community post of 2026-05-20 quotes the same message for a fine-grained
PAT. The forge suite's credential is a fine-grained personal access token (`docs/forge-suite.md` "The token";
`test/forge/forge_ci_security.py` docstring). So the comment-word, closed-word, four-filter and absent-word cases each
exit 1, and D10 fails them at once ("Any other exit fails at once"). The Residuals line assumes a personal access
token is unaffected, but the suite's own token is one.
Material-because: AC-6.1, which requires exit 0. It also breaks AC-1.2 ("WHEN it is not given, both"): the `forge`
job goes red, the `report` job then fails the pull request's run (`.github/workflows/ci.yml` `report`), and every
search without `--kind` exits 1 for a project whose `credentials/github-pat.txt` is fine-grained.
Proposed-edit:
- D4, first sentence, becomes: "The item search is one search per kind searched: `is:issue`, then `is:pr`, when no
  `--kind` is given, and the one search of that kind with `--kind issue|pr`. Each sends
  `search/issues-and-pull-requests` once per page. GitHub answers 422 to a query that names neither kind, both for a
  GitHub App user access token (docs.github.com/en/rest/search/search, "Search issues and pull requests", Note) and for
  a fine-grained personal access token, which is the forge suite's kind (`docs/forge-suite.md`)."
- The `q` list item "`is:issue` or `is:pr`;" becomes "the search's kind, `is:issue` or `is:pr`, always;".
- `forge_cuts`' `result_cap` bullet becomes "`result_cap` when a search's read ran to its end (no next page, or the
  cap page read) and that search's last `total_count` is greater than the number of items it answered."
- D6 step 1: "(D5's table; GitHub has one search)" becomes "(D5's table; on GitHub, D4's order)".
- D10's pause sentence becomes "The pause keeps the module's GitHub search requests (two per try without `--kind`)
  within GitHub's search rate limit."
- Correctness AC-1.1, GitHub, becomes: "two searches, with `q` `QUERY repo:o/r is:issue` and `QUERY repo:o/r is:pr`.
  Both are sent even with `--limit 1` while the first holds more hits. Each sends the text-match `Accept` and
  `per_page`."
- Correctness AC-1.2, GitHub, becomes: "only the kind's search, `is:issue` or `is:pr` in `q`."
- Delete the Residuals line "GitHub refuses (422) a search with no `is:` qualifier from a GitHub App user access token,
  so with no `--kind` such a token exits 1; the wrappers' credential is a personal access token."

### C1 — The GitHub branch push names a helper the search module cannot call
Severity: C
Location: design.md § D10, the PR/MR bullet
Defect: `test/forge/forge_subcommands.py` `_push_branch` is private and fixes its branch to `BRANCH`
(`forge-pull-request`). Under `--import-mode=importlib` a forge module cannot import a sibling by name
(`test/forge/conftest.py` docstring, DL-005), so "the git steps of" can only mean a copy. That copy must also restore
the checkout: `test/forge/forge_repos_git.py` `test_the_repository_record_names_the_seed_branch`, collected after
`forge_issue_search.py`, asserts that the clone has the default branch checked out.
Proposed-edit: "GitHub pushes it through `repository.git` with `_push_branch`'s steps: `checkout -b` from `seed_sha`,
one file, a commit, an authenticated push, and `git checkout <default branch>` in a `finally`."

### C2 — On GitHub the no-workflow check runs before this module pushes
Severity: C
Location: design.md § D10, last paragraph
Defect: pytest collects a directory's modules in name order. `test/forge/forge_ci_security.py`
`test_no_workflow_has_run` therefore runs before `forge_issue_search.py` pushes its branch, and its `[]` says nothing
about that branch. On GitLab, `forge_subcommands.py` `test_no_pipeline_has_run` runs after the module, so it does
check the push.
Proposed-edit: the paragraph's second sentence becomes "So `test/forge_gitlab/forge_subcommands.py`
`test_no_pipeline_has_run`, collected after this module, still holds. On GitHub the branch is cut from the seed, which
`test/forge/forge_fixture.py` asserts holds nothing under `.github/workflows/`, so no workflow can run, as for
`forge_subcommands.py`'s own branch."

NOT-CLEAN (1 A, 0 B)
