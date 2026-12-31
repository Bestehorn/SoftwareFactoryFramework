# Best-practice review — design iteration 01 (issue #169)

Sources, fetched 2026-12-31 (no documentation server covers git or the Python standard library):
git-scm.com `git-cat-file`, `git-ls-tree`, `git-merge-base`, `git-merge-file`, `git-for-each-ref`; docs.python.org
3.9 `difflib`. Every choice in the dispatch agrees with them, apart from the two items below. The research's open item
on `merge-file` is settled: with git 2.53, `merge-file -p -q <current> <base> <other>` exits 0 and prints `<other>`
both when `<current>` equals `<base>` and when both sides make the same change. D5's object name
`refs/tags/<tag>^{commit}:<path>` resolves in `cat-file --batch` (checked on `v2026.12.26`).

### C1 — One `for-each-ref --merged` call does what D3 does with one `merge-base` call per tag
Severity: C
Location: design.md § D3 "Release tags"
Defect: D3 lists the cached `v*` tags, then runs `IsolatedGit.is_ancestor` (`merge-base --is-ancestor`) once per tag
to keep the tags whose commit the target's commit contains. git-for-each-ref documents
`--merged[=<object>]`: "Only list refs whose tips are reachable from the specified commit". That gives the same set in
the listing call itself. On this clone, `for-each-ref --merged='refs/tags/v2026.12.05^{commit}' 'refs/tags/v*'`
lists the six annotated tags up to `v2026.12.05`, and `merge-base --is-ancestor` of `v2026.12.20` against
`v2026.12.05` exits 1: the two methods select the same tags.
Citation: https://git-scm.com/docs/git-for-each-ref, OPTIONS `--merged`.
Proposed-edit: In D3 "Release tags", replace "`for-each-ref --format=%(refname:strip=2) refs/tags/v*` in the cache,
each name `framework_update_check.release_tag_key` accepts, that orders before the target, and whose commit the
target's commit contains (`IsolatedGit.is_ancestor` of the two `tag_commit` revisions)" with "`for-each-ref
--merged=<tag_commit(TAG)> --format=%(refname:lstrip=2) refs/tags/v*` in the cache, which lists only the tags whose
commit the target's commit contains, each name `framework_update_check.release_tag_key` accepts and that orders
before the target". In § Data flow step 4, delete "`is_ancestor`, ".

### D1 — `strip` is the synonym; `lstrip` is the name git documents
Severity: D
Location: design.md § D3 "Release tags"
Defect: git-for-each-ref documents the modifier `lstrip=<n>` and adds "`strip` can be used as a synonym to
`lstrip`".
Citation: https://git-scm.com/docs/git-for-each-ref, FIELD NAMES `refname`.
Proposed-edit: Replace `%(refname:strip=2)` with `%(refname:lstrip=2)`. C1's edit already includes this change.

CLEAN
Verdict: READY
