# Best-practice review — design iteration 01 — issue #178

No installed MCP documentation server covers git, Claude Code or the Python standard library; official web
documentation was used instead, fetched 2027-01-01 (sources named in each finding).

### C1 — D6 calls the per-worktree anchoring of `/` exclude entries undocumented; gitignore(5) documents it
Severity: C
Location: design.md § D6, the sentence "That anchored entries anchor at each linked worktree's top is not quoted in
git's documentation (research Open point 4)"
Defect: git-scm.com/docs/gitignore, PATTERN FORMAT (same text in git/git master `Documentation/gitignore.adoc`):
"Patterns read from exclude sources that are outside the working tree, such as $GIT_COMMON_DIR/info/exclude and
core.excludesFile, are treated as if they are specified at the root of the working tree, i.e. a leading "/" in such
patterns anchors the match at the root of the repository." Together with git-worktree DETAILS ("`$GIT_COMMON_DIR` is
set to point back to the main worktree's `$GIT_DIR`"), this documents what D6 calls unquoted.
Material-because: none. The design is correct and the end-to-end assertion stays; only the citation is wrong.
Proposed-edit: replace the sentence with "gitignore(5), PATTERN FORMAT: patterns of `$GIT_COMMON_DIR/info/exclude`
'are treated as if they are specified at the root of the working tree, i.e. a leading "/" in such patterns anchors
the match at the root', so each anchored entry anchors at the linked worktree's top; the end-to-end check asserts
it."

### C2 — D4's "serialized as `hooks.local_registration` writes the file" does not give the same bytes on Windows
Severity: C
Location: design.md § D4, the sentence beginning "It is serialized as `hooks.local_registration` writes the file"
Defect: `hooklib.write_json_atomic` writes through `tempfile.NamedTemporaryFile(mode="w", encoding="utf-8")` with
the `json.dump` defaults (`ensure_ascii` true). The Python 3.9 `open()` entry, under newline, says: "When writing
output to the stream, if newline is None, any '\n' characters written are translated to the system default line
separator, os.linesep". So that writer produces CRLF on Windows. `framework_settings.write_atomically` writes the
bytes it is given through `os.write`, so the step's file has LF line ends and keeps non-ASCII characters unescaped.
Both are the same JSON, and that is all `hooks.local_registration_check` (through `_read_local_settings`) and E4
compare.
Material-because: none for the ACs. A unit or E2E row that compared bytes against a file hooklib wrote would go red
on `windows-latest` only.
Proposed-edit: "It is serialized as JSON with indent 2, members unsorted and a final line feed, which is the object
`hooks.local_registration` writes. That writer's text mode gives CRLF line ends on Windows; every reader parses the
JSON, so the line ends do not matter, and the tests compare parsed objects."

### C3 — D3 cites the read-through of agents, commands and skills without its documented condition
Severity: C
Location: design.md § D3, bullet "Not carried, `.claude/agents`, `.claude/commands`, `.claude/skills`"
Defect: code.claude.com/docs/en/worktrees, "What worktrees share with the main checkout": the main checkout's skills
load "when the worktree checkout has no `.claude/skills` directory at its root … In a worktree with its own
`.claude/skills` directory, only that copy loads. The same read-through covers `.claude/agents` and
`.claude/commands`." The read-through holds only because the step creates `<wt>/.claude/` without any of those three
directories. A later change that carried one of them would turn the read-through off. A target branch that tracks
its own `.claude/agents` or `.claude/commands` already turns it off for a session started in the worktree. The flows
dispatch from the main checkout, so no AC is affected.
Material-because: none; it is a precondition the design relies on but does not state.
Proposed-edit: append to the bullet "(the read-through holds where the worktree has no such directory at its root:
the step creates none of them, and a branch that tracks one of them loads only its own copy, which is outside this
ask)".

### C4 — carried files are written owner-only and non-executable on POSIX, and the source's mode is not kept
Severity: C
Location: design.md § D5, `place_worktree`
Defect: `framework_settings.write_atomically` writes through `tempfile.mkstemp`. The Python 3.9 `tempfile` docs say
that file "is readable and writable only by the creating user ID. If the platform uses permission bits to indicate
whether a file is executable, the file is executable by no one." The repository's installer works around the same
writer with an `os.chmod` (`framework_installer/project.py` docstring, D12: "0o755 for an executable file and 0o644
otherwise, over the 0600 of `write_atomically`'s `mkstemp` file"). The design does not say that the carried mode
differs from the source's. Every carried file is started through an interpreter (`python scripts/…`, the launcher's
`-c`), and AC-2.3 compares bytes only, so nothing breaks.
Material-because: none; one sentence states a behaviour difference from the main install.
Proposed-edit: add to D5 "Each file is written owner-only (the mode `mkstemp` gives) and the source's mode is not
copied: no carried file is executed directly, and AC-2.3 compares bytes."

## Residuals

- A target branch that tracks its own `.claude/agents`, `.claude/commands` or `.claude/skills` loads only that copy
  in a session started in the worktree (worktrees page, as quoted in C3). Sessions started in a worktree are out of
  scope; this belongs in a findings-ledger row.

A+B: 0 (0 A, 0 B) — CLEAN
Verdict: READY
