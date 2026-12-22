# Spec review — issue-97-comment-marker — design iteration 02 (spec-review-agent, report-only, delta e142ca1..e9b61d1)

### C1 — No listed test pins D1's white-space-only rule (DL-004)
Severity: C
Location: design.md § Testing Strategy (`test_github_api_comment_marker.py`, "examples of ... `marked_text`");
  § Correctness Properties rows AC-2.1, AC-2.3
Defect: The delta adds `or not text.strip()` to `marked_text` (D1; D3 "with D1's rule") and drops white-space-only
  text from AC-2.1, AC-2.2 and AC-3.1. But no listed example or oracle passes such a text. AC-2.1's property covers only
  text with a character other than white space, and AC-2.3's idempotence holds whether `marked_text(text=" ")` returns
  `" "` or `" \n\n" + MARKER`. So an implementation that marks `""` passes every listed test.
Material-because: the DL-004 behaviour (a white-space-only body is sent as given, as `cmd_comment_issue` and
  `comment_issue` send it today) has no test that can fail. No acceptance criterion of the ask covers it, so this
  does not gate.
Proposed-edit: Correctness Properties row AC-2.3, append "; `""`, `" "` and `"\n\t"` are returned as they are by both
  `comment_marker.py` copies and by `ms.marked_text`." Testing Strategy, `test_github_api_comment_marker.py`:
  "examples of `carries_marker`, `marked_text` (a text of only white space returned as it is among them),
  `marked_members`".

### D1 — Two summaries state the marking rule loosely
Severity: D
Location: requirements.md § Overview; design.md § Operability
Defect: The delta (Glossary "Marked text of T", AC-2.1, AC-2.2, AC-3.1) leaves white-space-only text unmarked. The
  unchanged Overview still says every comment the three writers post or edit gets the marker "exactly once". The
  revised Operability says each such posted comment "gains the hidden last line exactly once". But an already-marked
  text gains no line (AC-2.3, AC-3.2), and that sentence leaves out edits.
Material-because: wording.
Proposed-edit: Overview: "This change adds one hidden comment marker, exactly once, to every issue, pull-request and
  merge-request comment that holds a character other than white space and that the GitHub wrapper, the GitLab wrapper
  or the merge steward posts or edits, ...". Operability: "Every comment either wrapper or the steward posts or edits
  that holds a character other than white space carries the comment marker exactly once, appended as its last line
  unless the text already carries it; nothing new is logged or configured."

### D2 — The "never a bare marker" clause of D2 binds an unclear set of docstrings
Severity: D
Location: design.md § D2 (the "Docstrings name the marking" bullet)
Defect: "... and both `commands/call.py`, which say "comment marker", never a bare "marker" (each already names the
  test marker of `marker_exception`)" does not say whether the rule binds all six docstrings or only the two `call.py`
  ones. The parenthetical is true only of `github_api/commands/call.py` and `gitlab_api/commands/call.py`. Neither
  `registry.py`, nor `github_api/commands/issues.py`, nor `gitlab_api/commands/issue.py` contains "marker".
Material-because: wording.
Proposed-edit: "Docstrings name the marking and say "comment marker", never a bare "marker": both `registry.py`
  modules, `github_api/commands/issues.py` (`comment-issue`), `gitlab_api/commands/issue.py` (`issue comment`) and
  both `commands/call.py`, whose docstrings already name the test marker of `marker_exception`."

### D3 — Security Considerations says an edited comment keeps its marker
Severity: D
Location: design.md § Security Considerations (the "Nor is the author login" sentence)
Defect: "can edit a marked comment, which keeps its author and its marker". The cited GitHub page says "Anyone with
  moderate access to a repository can edit comments on issues, and anyone with write access to a repository can edit
  comments on discussions, pull requests, and commits". An edit replaces the text, so the marker stays only when the
  editor leaves it in.
Material-because: wording.
Proposed-edit: "... can edit a marked comment, which keeps its author and, unless the edit removes it, its comment
  marker (GitHub Docs, ...)".

CLEAN
