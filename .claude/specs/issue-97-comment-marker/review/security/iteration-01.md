# Security review — issue #97, design iteration 01

### C1 — Security Considerations does not say that an author login plus the marker proves nothing about who wrote the current text
Severity: C
Location: design.md § Security Considerations
Defect: The section names the author login as the only identity, but on GitHub a collaborator with write access can edit another user's comment and the comment keeps both its author login and its marker (GitHub Docs, "Managing disruptive comments", https://github.com/github/docs/blob/main/content/communities/moderating-comments-and-conversations/managing-disruptive-comments.md), and AC-2.2 marks a person's comment that the framework edits through `issues/update-comment` or `plan#update-an-issue-note` (D2 `COMMENT_WRITE_OPERATIONS`), so a later consumer that reads login plus marker would take either for a framework text.
Proposed-edit: append to the section: "The marker records that a wrapper or the steward last wrote the text; it does not prove who wrote the text that is there now: a collaborator who may edit others' comments can edit a marked comment and keep its author and its marker, and a person's comment edited through a wrapper gains the marker. How a consumer treats both is that consumer's spec (`requirements.md` § Residuals)."

### C2 — The not-an-identity rule lives only in the spec, not where consumers will read it
Severity: C
Location: design.md § D1 (`carries_marker`); § D2 "Docstrings name the marking"
Defect: The later consumers (claim records, the board) will call `carries_marker` and read its docstring, and neither D1 nor D2 says that docstring states that the marker is no proof of authorship.
Proposed-edit: in D1, replace "`MARKER in body`; the reader of AC-1.1;" with "`MARKER in body`; the reader of AC-1.1, whose docstring says the marker is no proof of authorship and the author login is the identity (§ Security Considerations);".

### D1 — "marker" means two things in `commands/call.py`
Severity: D
Location: design.md § D2 "Docstrings name the marking" (both `commands/call.py`)
Defect: Both `call.py` modules already say "the test marker" (`marker_set`, `marker_exception`) for the `-X sff_test_marker` guard that lets `DESTRUCTIVE_OPERATIONS` through, so a new docstring line that says just "the marker" for the comment marker next to that guard reads as the same thing.
Proposed-edit: at the end of D2's docstring bullet, add: "each says 'the comment marker', never 'the marker'."

CLEAN
