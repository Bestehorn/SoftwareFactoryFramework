# Best-practice review — issue #79 design, iteration 2 (delta)

No documentation MCP server covers GitHub or GitLab; the official pages were fetched on 2026-12-07.

### D1 — The Residuals' marker line names a rename only; the design's sentence names a rename or a transfer
Severity: D
Location: requirements.md § Residuals, "Marker"
Defect: GitHub redirects a transferred repository's former location as it does a renamed one's ("All links to the
  previous repository location are automatically redirected to the new location",
  https://docs.github.com/en/repositories/creating-and-managing-repositories/transferring-a-repository; API requests
  "receive either a `301` or `307` HTTP redirect, depending on the type of request being made",
  https://developer.github.com/changes/2015-04-17-preview-repository-redirects/), and design.md § Security
  Considerations says "a renamed or transferred repository's old name", but the Residuals line says "a renamed
  repository's former name".
Material-because: none (wording).
Proposed-edit: in requirements.md § Residuals replace "from a renamed repository's former name" with "from a renamed
  or transferred repository's former name".

CLEAN
