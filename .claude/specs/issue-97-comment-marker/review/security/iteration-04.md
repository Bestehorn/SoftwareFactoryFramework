# Security review — issue #97, design iteration 04 (delta 78dba56..4fe8de2)

The delta only shortens requirements.md § Residuals. No acceptance criterion, design section or Security Considerations
text changes.

What the shortened residuals still say:
- The unmarked comment writers are the same list as before: review bodies, review-request comments, draft notes,
  commit/gist/advisory/snippet/epic comments, `graphql/addDiscussionComment`, descriptions.
- The quick-action residual still says that GitLab runs and removes quick actions before it saves a note, and that no
  wrapper or steward code composes a quick action. Removing the line-of-its-own citation does not change how the
  marker is placed: AC-2.1 and design.md `SEPARATOR` still put it after `"\n\n"`, so it still cannot become a
  quick-action argument.
- The unclosed-fence residual still names the display effect. "The forge suites post a plain body" was a test-plan
  note, not a control, so dropping it removes no control.
- The non-string `-F` body, pre-release comments and writer-inventory residuals keep their meaning.

The delta adds no input path, credential, scope, grant or log line. The marker is still declared not to be an
identity.

No findings.

CLEAN
