# Spec review — issue-97-comment-marker — design iteration 01 (spec-review-agent, report-only)

### C1 — An unclosed fenced code block shows the marker as code
Severity: C
Location: design.md § Overview ("so no ... inline Markdown sees it"); requirements.md § Residuals
Defect: The marker is appended after the text, and CommonMark 0.31.2 §4.5 says "If the end of the containing block
  (or document) is reached and no closing code fence has been found, the code block contains all of the lines after
  the opening code fence until the end of the containing block (or document)", so a body whose last fence is not
  closed renders `<!-- software-factory-framework -->` as visible code; AC-4.3 exercises a plain body only.
Material-because: risk to the ask's "hidden" goal for one class of bodies; a fix (fence detection) adds a mechanism,
  so it is a residual, not an edit.
Proposed-edit: append to requirements.md `## Residuals`: "- A body whose last fenced code block is not closed shows
  the comment marker inside that code block (CommonMark: an unclosed fence runs to the end of the document); the
  forge suites post a plain body."

### C2 — An empty body becomes a marker-only comment instead of the forge's refusal
Severity: C
Location: requirements.md § Glossary "Marked text of T"; design.md § D1 `marked_text`; design.md § Residuals
Defect: `cmd_comment_issue` refuses only a `None` body and `comment_issue` sends `args.body` as given, so
  `--body ""` reaches the forge as `""` today; D1 marks `""` to `SEPARATOR + MARKER`, a comment with no visible
  text, and the design's own residual records the forge's answer to it as unverified.
Material-because: risk of posting an invisible comment where today the forge decides on an empty body; restating
  the rule removes the risk without adding scope.
Proposed-edit: Glossary: "**Marked text of T** — T itself when T carries the comment marker or holds only white
  space; otherwise ..."; D1: "`marked_text(*, text: str) -> str` — `text` when `carries_marker(body=text)` or
  `not text.strip()`, else `text + SEPARATOR + MARKER`"; delete the design `## Residuals` bullet "An empty body is
  marked to `SEPARATOR + MARKER`; ...".

### D1 — UB-5 names a mark no steward code reads
Severity: D
Location: requirements.md § Unchanged behaviour UB-5
Defect: `RETRY_MARK` is only written (`after_red_train`'s retry comment); the repeat check there reads
  `CULPRIT_MARK`, so "find its ... `RETRY_MARK` marks ... and so to skip" states a read that does not exist.
Material-because: wording.
Proposed-edit: "UB-5 The steward SHALL CONTINUE TO find its `STREAK_MARK`, `CULPRIT_MARK` and `VERDICT_MARK` marks
  and its `merge-steward: landed <sha>` lines in a marked comment, ..."

### D2 — Requirement 3's parenthetical omits the steward's own queued line
Severity: D
Location: requirements.md § Requirement 3 (story parenthetical)
Defect: `Steward.enqueue` posts `QUEUED_LINE` (`merge-steward: queued PR #<n>`) on the PR through `pr_comment`; the
  parenthetical says agents post it through the wrappers.
Material-because: wording.
Proposed-edit: "(The steward's `enqueue` posts `merge-steward: queued PR #<n>` on the PR; agents post that line and
  the `merge-steward: claim-started` line in their hand-off note through the wrappers.)"

### D3 — AC-1.2's oracle "names the framework" is not an assertion
Severity: D
Location: design.md § Correctness Properties row AC-1.2
Defect: "its inner text names the framework" gives the test no value to compare, while D1 fixes the literal.
Material-because: wording (testability of the oracle).
Proposed-edit: "... holds `<!--` and `-->` once each, and its text between them is ` software-factory-framework `."

CLEAN
