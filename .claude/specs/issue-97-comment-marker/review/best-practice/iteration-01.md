# Best-practice review — issue #97, design iteration 01

No documentation MCP server covers GitHub, GitLab or the Python standard library; the sources below are the project's
API reference and the official web documentation, fetched 2026-12-22.

### C1 — A text ending inside an unclosed code fence shows the marker
Severity: C
Location: design.md § Overview ("no inline Markdown sees it"); design.md § Residuals
Defect: The marker is hidden only where it is parsed as an HTML block, and when the text ends inside a fenced code
  block with no closing fence the marker line becomes part of that code block: "If the end of the containing block (or
  document) is reached and no closing code fence has been found, the code block contains all of the lines after the
  opening code fence until the end of the containing block (or document)" (https://github.github.com/gfm/ §4.5
  Fenced code blocks), and GitLab documents that "HTML comments inside code blocks are treated as literal text and
  are displayed" (https://docs.gitlab.com/user/markdown/, HTML comments).
Material-because: no acceptance criterion breaks (AC-4.3 judges the suite's own comment, which opens no fence); it is
  a risk to Requirement 4's "marking changes nothing a person sees" for that one input shape.
Proposed-edit: append to design.md `## Residuals`: "- A text that ends inside an unclosed fenced code block shows the
  comment marker as code on both forges (GFM spec, fenced code blocks; GitLab Markdown, HTML comments inside code
  blocks are displayed)."

### C2 — The visible-text oracle names `feed` but not `close`
Severity: C
Location: design.md § Testing Strategy (Forge, the end-to-end check — the rendering)
Defect: `HTMLParser.feed` processes input "insofar as it consists of complete elements; incomplete data is buffered
  until more data is fed or close() is called", and `close()` will "Force processing of all buffered data as if it
  were followed by an end-of-file mark" (https://docs.python.org/3.9/library/html.parser.html, `feed`, `close`), so
  "the data an `HTMLParser` ... collects" is complete only after `close()`.
Material-because: clarification; both forges' renderings end in a tag, so AC-4.3's oracle holds as written.
Proposed-edit: replace "its visible text is the data an `html.parser.HTMLParser` with `convert_charrefs=True`
  collects, comments and tags dropped" with "its visible text is the data an `html.parser.HTMLParser` with
  `convert_charrefs=True` collects over `feed` and `close`, comments (the default `handle_comment`) and tags dropped".

### C3 — The quick-action residual can state the half the documentation settles
Severity: C
Location: requirements.md § Residuals ("Whether a comment marker line changes a GitLab quick-action note is
  unverified.")
Defect: GitLab documents that a quick action "starts with a forward slash (`/`) and must be entered on a separate
  line" (https://docs.gitlab.com/user/project/quick_actions/), so the marker line, which starts with `<!--` after a
  blank line, is neither a quick action nor a change to any quick-action line; what the Notes API page
  (https://docs.gitlab.com/api/notes/, Create an issue note) leaves undocumented is what GitLab keeps of a note made
  only of quick actions once a marker line follows them.
Material-because: clarification of a residual; no framework verb sends a quick action today (`gitlab_wrapper.py`
  records time spent with `add_spent_time`, not `/spend`).
Proposed-edit: replace that residual with "- The comment marker line is not a quick action (GitLab: each quick action
  starts with `/` on a separate line); what GitLab keeps of a note made only of quick actions once the marker follows
  them is unverified."

CLEAN
