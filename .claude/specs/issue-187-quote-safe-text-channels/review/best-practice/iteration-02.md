# Best-practice review — design iteration 02 (delta 65c1f93..d20f6dc)

No documentation MCP server covering these topics is installed in this session; official web documentation, the
installed libraries and read-only probes were used, 2026-12-29.

## Iteration-01 findings

- A1 resolved: `(?:\A|(?<= ))"[^"]+"(?= |\Z)` compiles in the venv's Python and yields `"a b"`, `"c d"` on
  `free "a b" "c d"`, and only `"a b"`, `"g h"` on `"a b" x"c d" "e f"y "g h"`.
- A2 resolved: `exclude_categories`. The new keyword spellings match the installed signatures: Hypothesis `filter`
  (`condition`), `sampled_from` (`elements`), pytest `TempPathFactory.mktemp` (`basename`), `Path.write_bytes` (`data`).
- B1 resolved as proposed; its sentence carries B2 below.
- C1 resolved: with `default=argparse.SUPPRESS` on `--reason-file`, a bare `dequeue` gets `--reason`'s default whichever
  option is registered first, and both given exit 2 `argument --reason-file: not allowed with argument --reason`.
- C2 resolved as proposed. The residual is now in design.md § Residuals.
- New `TextReader` `typing.Protocol`: `mypy --strict` accepts `read_text(text=path)` through it with both readers. The
  same call through `Callable[[str], str]` fails `Unexpected keyword argument "text"`, so the Protocol is the right
  form (a callback protocol).

## Findings

### A3 — The forge case's non-adjacent phrase search cannot exit 10 on GitHub
Severity: A
Location: design.md § End-to-end check, step 4 (AC-1.1, AC-4.3)
Defect: GitHub's issue search matches a quoted pair whose words are neither adjacent nor in order. Through the installed
wrapper on this repository, `issue search '"forge intact"'`, `'"intact forge"'`, `'"free shell"'` and
`'"both intact" in:title'` each printed #187 as a `title_or_body` hit, exit 0. #187's title is "Let free text holding
quotes reach both forge wrappers intact from any shell", and neither its body nor its comments hold those pairs. The
quotes did reach GitHub: unquoted `forge intact` also printed #79, and none of the quoted searches did. GitLab is
different. Its full-text path joins a quoted term's words with `<->` (`pg_full_text_searchable.rb` `build_tsquery`), and
its fuzzy path matches `%term%`, so the step holds on GitLab only.
Material-because: regression. The GitHub module's `test_quote_bearing_text_and_a_phrase_cross_no_argv` expects exit 10
for `"<first> <third>"` against a title holding `<first> <second> <third>`. That is the `"forge intact"` shape, which
GitHub answered with the issue, so the end-to-end job is red on every run.
Proposed-edit: replace "Then, with no wait, `issue search --phrase '<first> <third>'`" with "GitLab only: then, with no
wait, `issue search --phrase '<first> <third>'`". Append to the step: "The GitHub module does not run this search,
because GitHub's search matches a quoted pair whose words are neither adjacent nor in order."

### B2 — Git Bash does not pass an argument that looks like a Unix path intact
Severity: B
Location: design.md § D8, item 4 (AC-1.5, AC-5.1)
Defect: "Git Bash passes them intact" is false for an argument that looks like a path. Git Bash's MSYS2 runtime
converts "all the arguments that look like Unix paths" for a native program (msys2.org/docs/filesystem-paths). Measured
in Claude Code's Bash tool:
- `'/close-session note'` reached Python as `C:/Program Files/Git/close-session note`.
- `'^/api/'` reached Python as `^C:/Program Files/Git/api/`.
- `'//compile-memory command'` reached Python as `/compile-memory command`.
- `'^\x2Fapi/'` and `'see /close-session now'` arrived unchanged.
- `^\x2Fapi/` matches `/api/x` under `re.search`, which is what `ci grep` uses (`_ci_contract.py`, `re.compile`).
Material-because: AC-1.5. A phrase starting with `/`, such as a slash command, reaches the wrapper from Git Bash as a
Windows path, while cmd and PowerShell pass it unchanged. The search then runs on the wrong text with no error
(wrong-behaviour), and AC-5.1's shell statement is contradicted.
Proposed-edit: replace "Git Bash passes them intact;" with "Git Bash passes them intact, except an argument that looks
like a Unix path, which it rewrites as a Windows path (msys2.org/docs/filesystem-paths): there a phrase starting with `/`
is written starting with `//`, and a regular expression spells `/` as `\x2F`;".

### C3 — An earlier release reports a missing required option, not always `unrecognized arguments`
Severity: C
Location: design.md § Operations
Defect: Sometimes the new file option stands in for an option the earlier parser requires (`create-issue --title`,
`dequeue-pr --reason`, GitLab `issue create --title`). The earlier parser then stops on the required check first. A
parser with a required `--title`, given `--title-file t.txt --body-file b.txt`, exits 2 with `the following arguments
are required: --title` (measured).
Material-because: n/a (C). The exit 2 before any request holds; only the quoted message is wrong.
Proposed-edit: replace "exits 2 with argparse's `unrecognized arguments` before any request" with "exits 2 before any
request, with argparse's `unrecognized arguments` or, where the file option stands in for a required option, `the
following arguments are required`".

### D1 — cmd also passes a `"` written as `""` inside quotes
Severity: D
Location: design.md § D8, item 4
Defect: The text says cmd passes a `"` only when it is written as `\"`. In fact `"a""b"` through `cmd.exe /d /s /c`
reaches Python as `a"b` (measured), so `\"` is not the only way.
Material-because: n/a (D). The shared text's forms put no `"` in an argument.
Proposed-edit: in "passes a `"` only written as `\"`", delete "only".

## Residuals

- C — Requirement 1's user story ("search an exact phrase") holds on GitLab. On GitHub the quotes still change the
  result: #79 drops out, and #159's probe found 1 item quoted against 3 unquoted. But GitHub did not require the words
  to be adjacent or in order (A3's probes). That contradicts the report's Layer 4 line "`"a b"` is a phrase on both
  forges". This is outside this delta, which leaves the requests unchanged.

## Sources (fetched 2026-12-29)

- https://www.msys2.org/docs/filesystem-paths/ — automatic Unix-to-Windows argument conversion
- https://gitlab.com/gitlab-org/gitlab/-/raw/master/app/models/concerns/pg_full_text_searchable.rb — `build_tsquery`
- https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/filtering-and-searching-issues-and-pull-requests
  — documents no adjacency for quoted free text
- https://docs.python.org/3.9/library/argparse.html — `default`, `add_mutually_exclusive_group`
- https://mypy.readthedocs.io/en/stable/protocols.html — callback protocols

NOT-CLEAN (1 A, 1 B)
