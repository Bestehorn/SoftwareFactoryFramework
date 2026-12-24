# Security review — issue #100 implementation, verify iteration 01

Lane: security. Reviewed: `git diff origin/main...issue-100-steward-solo-retry-exempt-files` (part 1, d602260) and
`git diff issue-100-steward-solo-retry-exempt-files issue-100-steward-forge-test` (part 2, 44a59b8), against
design.md § Security Considerations and `review/security/iteration-01.md`.

### SEC-V-C1 — the token's new grants let whoever holds it run a workflow of its own in the test organization; the setup note does not say what such a run reaches
Severity: C
Location: `docs/forge-suite.md` § The test credential file (the permission table and the new paragraph after "Not
needed"); design.md § Security Considerations ("The forge test's token")
Defect: With Workflows write (pushing a file under `.github/workflows/`) and Actions write (`workflow_dispatch`),
whoever holds `SFF_TEST_TOKEN` can now push and dispatch a workflow of its own in any repository of
`bestehorn-sff-test`, because the token covers "All repositories" of the organization. The holders are the operator's
credential file and this repository's `forge` job, which runs the pushed branch's code with the secret on `push`,
`pull_request` and `workflow_dispatch`. Such a run reads every Actions secret and variable the organization shares
with that repository. The new paragraph names the hosted-runner setting, but not that the organization must share no
such secret. Only that condition keeps the design's "gets no secret" true for a workflow the test did not write.
Evidence: docs.github.com "Using secrets in GitHub Actions": an organization secret may be granted to "all
repositories, or limit access to only private repositories or a specified list of repositories", and
"Organization-level secrets and variables are not accessible by private repositories for GitHub Free".
`.github/workflows/ci.yml` job `forge` (`env: SFF_TEST_TOKEN`, the workflow's `on:`). `test/test_forge_suite_layout.py`
`REPOSITORY_ACCESS`, `TOKEN_PERMISSIONS` (Administration write already granted).
Material-because: not A/B. Both grants are the documented minimum for AC-5 (design D12: dispatch needs Actions write,
a workflow-file push needs Workflows write), every holder already has Administration write on the organization, and
the change adds no secret. The sentence only puts the boundary in writing.
Proposed-edit: after the paragraph "The merge steward's test also needs `bestehorn-sff-test` to run GitHub-hosted
Actions jobs … naming the trains it waited for." add: "With Workflows write and Actions write the token can run any
workflow in any repository of the organization, so `bestehorn-sff-test` holds no organization Actions secret or
variable." If the conductor treats this as a new requirement, record it under design.md § Residuals instead.

CLEAN

A: 0, B: 0, C: 1, D: 0
Verdict: READY
