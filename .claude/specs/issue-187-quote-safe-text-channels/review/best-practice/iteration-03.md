# Best-practice review — design iteration 03 (delta d20f6dc..db75907)

No documentation MCP server covering these topics is installed in this session; official web documentation, the
installed code and read-only probes in Claude Code's Bash tool (Git Bash) through the venv's Python were used,
2026-12-29.

## Iteration-02 findings

- A3 resolved. End-to-end step 4's non-adjacent search runs in the GitLab module only. D6 states that GitHub does not
  require a quoted term's words to be adjacent, and the Requirement 1 user story now says what the wrapper sends. No
  remaining design text claims an exact or adjacent match on GitHub (searched design.md for `exact`, `adjacent`,
  `in order`). D6's GitLab sentence agrees with iteration 02's reading of `build_tsquery` (`<->`). The fuzzy path's
  `%term%` also needs the words adjacent, so the GitLab negative search exits 10 on either path.
- B2 partly resolved.
  - The path-rewrite statement is correct.
  - The `\x2F` spelling is sound. `'^\x2Fapi\x2F'` arrives unchanged, and `re.search(pattern=r'^\x2Fapi\x2F',
    string='/api/x')` matches `/api/`. Both wrappers compile `PATTERN` with `re.compile(pattern=text)`
    (`github_api/commands/_ci_contract.py`, `gitlab_api/commands/_ci_contract.py`).
  - The `//` spelling does not hold in general: B3 below.
- C3 resolved. The GitHub `dequeue-pr` parser registers `--reason` with `required=True` (`github_wrapper.py`,
  `STEWARD_REASON`), while the steward's `dequeue` gives `--reason` a default (`merge_steward.py`). So the three
  required-option cases the text names, and the `unrecognized arguments` case for the rest, match the code.
- D1 resolved: "only" is deleted.
- The iteration-02 residual is resolved inside the spec by D6's GitHub sentence and the restated user story.

## Findings

### B3 — The `//` spelling sends a wrong phrase when the phrase holds a second `/`
Severity: B
Location: design.md § D8, item 4 (AC-1.5, AC-5.1)
Defect: Git Bash removes the doubled leading slash only when the argument holds no other `/`, and it also rewrites
phrases that do not start with `/`. So "a phrase starting with `/` starts with `//`" passes a different phrase for a
whole class of phrases. Measured in Claude Code's Bash tool:
- `'//close-session note'` arrived as `/close-session note`, as the text says.
- `'//api/v1 endpoint'` arrived as `//api/v1 endpoint`. `'//close-session and /compile-memory'` arrived unchanged,
  with both slashes kept.
- `'/api/v1 endpoint'` arrived as `C:/Program Files/Git/api/v1 endpoint`. So no `--phrase` spelling carries that
  phrase from Git Bash.
- `'(/close-session)'` arrived as `(C:/Program Files/Git/close-session)`. A phrase that does not start with `/` is
  rewritten too, and the text gives no spelling for it.

Git for Windows documents only that doubling the first slash avoids the conversion, and its example
`//usr/bin/bash.exe` keeps both slashes (ReleaseNotes.md, Known issues). The msys2.org page that D8 cites says nothing
about `//`. The documented opt-out, `MSYS_NO_PATHCONV=1`, is an environment variable, which `no-environment-vars.md`
forbids. The file channel the design already has needs no shell-specific spelling: item 1 sends text holding `"`
through a file, and `--query-file` is `QUERY`'s file option in Requirement 2's table.
Material-because: AC-1.5 (Git Bash, cmd and PowerShell 5.1 pass the same phrase). An agent in Git Bash that follows
the text searches `"//api/v1 endpoint"` and gets no error. Only the document's `query` shows the change
(wrong-behaviour).
Proposed-edit: replace "a phrase starting with `/` starts with `//`, and a `/` in a `ci grep` pattern is spelled
`\x2F`." with "a phrase holding `/` is written, enclosed in `"`, to a file passed with `--query-file` (item 1), and a
`/` in a `ci grep` pattern is spelled `\x2F`." The `test_wrapper_verb_instructions.py` present tokens (`\x2F`, `Git
Bash`) are unaffected.

## Sources (fetched 2026-12-29)

- https://raw.githubusercontent.com/git-for-windows/build-extra/main/ReleaseNotes.md — Known issues: "you can double
  the first slash to avoid POSIX-to-Windows path conversion, e.g. `//usr/bin/bash.exe`"; `MSYS_NO_PATHCONV`
- https://www.msys2.org/docs/filesystem-paths/ — automatic conversion of "all the arguments that look like Unix
  paths"; `MSYS2_ARG_CONV_EXCL`; no mention of `//`

NOT-CLEAN (0 A, 1 B)
