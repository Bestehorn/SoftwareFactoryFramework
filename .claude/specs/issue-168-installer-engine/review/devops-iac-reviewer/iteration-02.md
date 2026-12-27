# devops-iac-reviewer — iteration 02 (delta fecdaf5..a2c6c0d)

B1 (F7): fixed. Git calls → Process now names the step, git's exit status and git's folded standard error, with the source replaced by `<source>`. The AC-10.1 property asserts that reason line and that the source is absent. Operability → The cache carries the tag-rejection sentence.

### C1 — The cache runbook sentence contradicts the Security bullet added beside it
Severity: C
Location: design.md § Operability, The cache; § Security, The cache
Defect: Operability says "Running again does not cure a fetch that git rejects because a tag differs from the cached one". The Security bullet added in this revision says the opposite: that fetch "still updates the other refs" and "a re-run finds the tag cached". D8 Fetch fetches only for an uncached tag, so the re-run starts no fetch and completes. What a re-run does not cure is the next fetch, which fails the same way. Git source confirms the Security bullet. In `builtin/fetch.c`, `update_local_ref` returns 1 with "would clobber existing tag" and the loop goes on (`rc |= update_local_ref(...)`). The non-atomic transaction is opened with `REF_TRANSACTION_ALLOW_FAILURE`. `display_ref_update` returns early on `verbosity < 0`, so under `--quiet` this failure prints nothing, while ref-lock contention still prints through `error()` (https://raw.githubusercontent.com/git/git/master/builtin/fetch.c). The two exit-1 cases that the bullet tells apart therefore differ in their reason lines: one carries a git message and the other carries none.
Proposed-edit: In Operability → The cache, replace "Running again does not cure a fetch that git rejects because a tag differs from the cached one: check the source, then delete the cache." with "A fetch that exits 1 with no git message met a tag that differs from its cached commit (Security, The cache). Running again completes that call, but every later fetch fails the same way: check the source, then delete the cache."

CLEAN
