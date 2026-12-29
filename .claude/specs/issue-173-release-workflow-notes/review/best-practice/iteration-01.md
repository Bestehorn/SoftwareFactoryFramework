# Best-practice review — issue #173 design, iteration 01

Sources: official web documentation fetched 2026-12-29 (docs.github.com, github.com/actions, git-scm.com); no MCP
documentation server covers GitHub Actions or git.

### P1 — The `v*` tag filter starts no run for a `v` tag holding a `/`
Severity: B
Location: design.md § D9 (`on.push.tags`, "Triggers" bullet); § Testing Strategy, `test/test_release_workflow.py`
Defect: GitHub's `*` does not match `/`, so a pushed tag such as `v2026/12/30` starts no run of `release.yml`. That
contradicts AC-1.1 and D9's claim that "every `v`-tag runs".
Source: docs.github.com "Workflow syntax for GitHub Actions" § Filter pattern cheat sheet: "`*`: Matches zero or more
characters, but does not match the `/` character." and "`**`: Matches zero or more of any character."
Material-because: AC-1.1 ("WHEN a tag whose name starts with `v` is pushed … THE workflow SHALL run the release step")
is contradicted. The failure class is wrong-behaviour: such a misnamed tag fails silently, which is exactly the case
D9 chose the broad filter to rule out. The static test would also pin the wrong value.
Proposed-edit: in D9's YAML replace `tags: ['v*']` with `tags: ['v**']`. In the "Triggers" bullet replace "`v*` is
deliberately broad: every `v`-tag runs" with "`v**` is deliberately broad: every tag starting with `v`, a `/`
included, runs". In Testing Strategy replace "`on` is exactly `push.tags ['v*']`" with "`on` is exactly
`push.tags ['v**']`". The conductor appends a DL entry superseding DL-012's filter value. `release_tag_key` still
refuses any such name in step 1, so nothing else changes.

### P2 — The create call's GITHUB_TOKEN workflow-file condition is never exercised by the token that meets it
Severity: C
Location: design.md § D6 step 10; § D12; § Residuals
Defect: "Create a release" makes the call depend on the resolved target commit and names the GITHUB_TOKEN. The design
justifies omitting `target_commitish` only with "Unused if the Git tag already exists". D12, the only live create,
authenticates with the forge suite's token, which holds Workflows write (`docs/forge-suite.md`, token table). So the
production token's path is first run by the first real release.
Source: docs.github.com "REST API endpoints for releases" § Create a release: "If the commit identified by
target_commitish (or, when target_commitish is omitted, the latest commit on the default branch) adds or modifies any
file under .github/workflows/ relative to the repository's default branch, the authenticating token must be authorized
to modify workflows" and "The GITHUB_TOKEN available to GitHub Actions cannot be authorized for this."
Proposed-edit: in D6 step 10, after the `target_commitish` quote, add: "Omitted, the target resolves to the latest
commit on the default branch, which modifies nothing relative to the default branch, so the documented workflow-file
condition does not apply to the job's token." In both `## Residuals` sections, add: "The create call under the job's
GITHUB_TOKEN first runs at the first real release; D12 creates with a token that holds Workflows write." Do not pass
`target_commitish=<C>`: for an ancestor of the tip, the documented condition could then apply.

### P3 — The new workflow pins two Node 20 actions
Severity: C
Location: design.md § D9 (`actions/checkout@v4`, `actions/setup-python@v5`)
Defect: Both majors run on Node 20. GitHub made Node 24 the runner default on 2026-06-16, removed Node 20 on
2026-09-23, and tells users to move to the Node 24 versions. The new file copies `ci.yml`'s pins instead.
Source: github.blog changelog 2025-09-19 "Deprecation of Node 20 on GitHub Actions runners": "Actions users: Update
your workflows with latest versions of the actions that run on Node24". github.com/actions/checkout README: v5
"Updated to the node24 runtime"; v6 "`persist-credentials` now stores credentials in a separate file" under
`$RUNNER_TEMP`. github.com/actions/setup-python README, V6: "Upgraded action from node20 to node24".
Proposed-edit: in D9 replace `actions/checkout@v4` with `actions/checkout@v5` and `actions/setup-python@v5` with
`actions/setup-python@v6`. v5 of checkout still keeps D8's `.git/config` statement true, which v6 would not. Or keep
`ci.yml`'s pins and say so in D9's "Python" bullet. `ci.yml` itself stays unedited (UB-5).

### P4 — Two citations lag the current documentation
Severity: D
Location: design.md § D8 (page title); § D9 "Concurrency" bullet
Defect: The script-injection quote now lives on "Secure use reference"
(docs.github.com/en/actions/reference/security/secure-use), not "Security hardening for GitHub Actions"; the quoted
sentence itself is verbatim. The concurrency sentence now reads "By default, any existing `pending` job or workflow
in the same concurrency group will be canceled …", and the page documents an optional `queue` property.
Proposed-edit: in D8 replace "Security hardening for GitHub Actions" with "Secure use reference". In D9's
"Concurrency" bullet quote "By default, any existing `pending` job …" and keep the default queue.

Verdict: NOT-READY
NOT-CLEAN (0 A, 1 B)
A=0 B=1 C=2 D=1
