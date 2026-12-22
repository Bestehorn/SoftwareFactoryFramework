# Security review — issue #97, design iteration 02 (delta e142ca1..e9b61d1)

Fix sites: SEC-C1 applied in design.md § Security Considerations; SEC-C2 applied in § D1 (`carries_marker` docstring);
SEC-D1 applied in § D2 (docstring bullet; both `commands/call.py` name `marker_set`/`marker_exception`). The rest of
the delta (white-space-only text left unmarked, `COMMENT_FIELD_BODY`, the `wait_landed` excerpt, the Operability
refusal path, the snippet-note negative, the two new residuals) adds no input path, credential, grant or log line:
the appended text stays one constant, and the comment marker is already declared no identity, so a text left unmarked
weakens no control.

### D1 — The editing claim is forge-neutral but cites GitHub only
Severity: D
Location: design.md § Security Considerations
Defect: "a person who may edit others' comments can edit a marked comment" holds on GitLab too ("Anyone with the
Maintainer or Owner role can also edit a comment made by someone else", https://docs.gitlab.com/user/discussions/),
and the section cites only the GitHub page ("anyone with write access to a repository can edit comments on ... pull
requests").
Proposed-edit: after the GitHub Docs citation, add "; GitLab Docs, \"Comments and threads\": a Maintainer or Owner can
edit a comment made by someone else, https://docs.gitlab.com/user/discussions/".

CLEAN
