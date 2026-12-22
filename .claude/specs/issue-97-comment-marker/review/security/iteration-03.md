# Security review — issue #97, design iteration 03 (delta e9b61d1..78dba56)

Fix sites: SEC-D1 is applied in design.md § Security Considerations. The GitLab citation now sits beside the GitHub
one, and its wording matches the page ("Anyone with the Maintainer or Owner role can also edit a comment made by
someone else", https://docs.gitlab.com/user/discussions/, "Edit a comment", fetched 2026-12-22). SR-D3 is applied in
the same section: an edited marked comment "keeps its author and, unless the edit removes it, its comment marker". That
is accurate, and it does not weaken the existing statement that the author login and the comment marker together prove
nothing about who wrote the current text.

Rest of the delta:
- The restated Overview and Operability rule says text that already carries the marker is sent unchanged. That rule
  was already in D1.
- The AC-2.1 white-space-only examples and the `--body " "` unit cases add no input path.
- The quick-action residual now cites GitLab's note normalization. The marker stays on a line of its own after
  `"\n\n"`, so it cannot become an argument of a quick action. A quick action still runs with the poster's own
  permissions, as it does today.
- The rest is reflowed text with the same words.

None of it adds an input path, credential, scope, grant or log line. The appended text is still one constant, and the
comment marker is still declared not to be an identity.

No findings.

CLEAN
