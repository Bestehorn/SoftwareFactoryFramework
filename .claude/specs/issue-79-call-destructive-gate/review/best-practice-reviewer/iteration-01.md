# Best-practice review — issue #79 design, iteration 1

No documentation MCP server covers GitHub or GitLab; the official pages were fetched on 2026-12-07.

### C1 — GitLab `pages_access_level=public` opens a private project's Pages site, outside the class
Severity: C
Location: requirements.md § Residuals
Defect: `tenant-scale#update-a-project` and `tenant-scale#upload-a-project-avatar` (both `PUT /projects/:id`) take
  `pages_access_level` with the value `public` (`docs/api-reference/gitlab/rest/tenant-scale.md` "Update a project",
  "Upload a project avatar"), and GitLab documents that value as "Everyone, both logged into and logged out of GitLab,
  can browse the website, no matter their project membership", private projects included
  (https://docs.gitlab.com/user/project/pages/pages_access_control/). Q2 fixed the gated member as `visibility` only,
  and AC-4.1 (c) does not match this member, so `call` sends it. This is outside the frozen ask: record it, do not gate it.
Material-because: none for this change (a residual outside the ask; `proportionality.md` scope freeze).
Proposed-edit: append to requirements.md `## Residuals`: "- GitLab `tenant-scale#update-a-project` and
  `tenant-scale#upload-a-project-avatar` with `pages_access_level=public`: the Pages site becomes browsable by
  everyone, whatever the project's visibility; outside Q2's members and AC-4.1 (c)."

CLEAN
