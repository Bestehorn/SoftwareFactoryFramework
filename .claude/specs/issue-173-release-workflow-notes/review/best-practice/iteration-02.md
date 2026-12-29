# Best-practice review — issue #173 design, iteration 02 (delta baf101a..7f81659)

Sources: official web documentation fetched 2026-12-29 (docs.github.com, docs.python.org, learn.microsoft.com); no MCP
documentation server covers GitHub Actions, git, Python or PowerShell.

## Iteration-01 findings

- **P1 — RESOLVED.** D9's YAML reads `tags: ['v**']`; the "Triggers" bullet quotes the cheat sheet (`*` "does not
  match the `/` character", `**` "Matches zero or more of any character"); Testing Strategy pins "`on` is exactly
  `push.tags ['v**']`"; DL-016 supersedes DL-012's filter value.
- **P2 — RESOLVED.** D6 step 10: "Omitted, the commit the page's workflow-file condition reads is the default
  branch's latest, which modifies no `.github/workflows/` file relative to the default branch, so that condition …
  does not apply"; both `## Residuals` sections carry the first-real-release sentence.
- **P3 — RESOLVED** (the edit's alternative). D9's "Python" bullet names `ci.yml`'s pins, DL-018 records why, and the
  Node 24 move is a residual. Those pins run on today's runners: `ci.yml` push run 52485950325 on `main`
  (2026-12-29T08:55:13Z) is `success` (`github_wrapper.py ci runs --workflow ci.yml --branch main --event push`).
- **P4 — RESOLVED.** D8 cites "Secure use reference"; D9 quotes "By default, any existing `pending` job …" with "no
  `queue` key, so the default queue" (docs.github.com "Workflow syntax": `single` "(default)").

Checked in the delta with no defect: `inputs` is allowed in workflow-level `concurrency` (`github, inputs, vars`) and
in `steps.env` (Contexts, availability table); the workflow-version quote is verbatim (docs.github.com "Workflows");
`workflow_dispatch` "will only trigger a workflow run if the workflow file exists on the default branch"; the
"Restrict deletions" quotes are verbatim ("only users with bypass permissions … This rule is selected by default");
Out-File 5.1 `-Encoding` "The default value is `unicode`"; `os.open` mode bits other than read-only are ignored on
Windows (docs.python.org `os.chmod` note), but the token file is only written on `ubuntu-latest` and the tests assert
the bits only where the platform has them.

## New findings

### P5 — The draft redirected from Git Bash is written in the ANSI code page, not UTF-8
Severity: B
Location: design.md § D4 "Command line" (`notes`, "the draft on standard output"); § D11 step 4 (the DL-017 fix site)
Defect: D11 now runs step 4 from Git Bash, whose `>` keeps Python's bytes as written, but before Python 3.15 a
redirected standard output on Windows is encoded in the ANSI code page. The draft file is therefore cp1252, not the
UTF-8 that `git tag -F` stores verbatim and that `publish` decodes.
Source: docs.python.org `sys.stdout`: "On Windows, UTF-8 is used for the console device. Non-character devices such
as disk files and pipes use the system locale encoding (i.e. the ANSI codepage)." docs.python.org `os`, Python UTF-8
Mode: "Changed in version 3.15: Python UTF-8 mode is now enabled by default (PEP 686)." Measured on this host: the
venv is Python 3.14.2, `sys.flags.utf8_mode` 0, `locale.getpreferredencoding(False)` `cp1252`. Piped,
`print('a \u2014 b')` arrives as `b'cp1252\r\na \x97 b\r\n'`, and `sys.stdout.buffer.write('a \u2014 b\n'.encode('utf-8'))`
arrives as `b'a \xe2\x80\x94 b\n'`. `framework_update_check.TEXT_ENCODING = "utf-8"`, `DECODE_ERRORS = "replace"`.
Of the 164 first-parent items on `origin/main` that D5 step 4 would render, 15 are non-ASCII, all inside cp1252. One
is 71fb48d's subject, which holds "—". The 22 items since `v2026.12.26` are ASCII.
Material-because: wrong-behaviour. A non-ASCII character in a draft (a subject, a pull request title, or the
operator's own edit) reaches the tag as a cp1252 byte. `check_notes` still passes because its markers are ASCII.
Then the release body (AC-2.1, "whose body is the notes") and every project's update issue (AC-4.1) show U+FFFD in
that character's place. A character outside cp1252 makes `notes` raise `UnicodeEncodeError` instead of drafting. So
DL-017's purpose, a draft that git and `check_notes` read as UTF-8, is not met.
Proposed-edit: in D4, after the command-line block, add: "`notes` writes the draft's `TEXT_ENCODING` bytes to
`sys.stdout.buffer`, as `framework_update_issue._body_file` writes a body, so the file a redirect creates holds UTF-8
with `\n` line ends under every interpreter and shell." In Testing Strategy, `test/test_framework_release.py`, "The
draft" bullet, append: "a subject holding `—` reaches standard output as its UTF-8 bytes (`capsysbinary`)." Or, with
no tool change, write D11 step 4's command as `python -X utf8 scripts/framework_release.py notes …`. The
`sys.stdout.buffer` form is preferred: it needs nothing from the operator, and the text layer's `\r\n` stays out of
the verbatim tag.

### P6 — "the default branch's for a dispatch" holds only for a dispatch on `main`
Severity: D
Location: design.md § D9 "Checkout" bullet
Defect: The workflow version a dispatch uses depends on the dispatched ref, not on the default branch. For
`workflow_dispatch`, `GITHUB_REF` is the "Branch or tag that received dispatch" (docs.github.com "Events that trigger
workflows"), so a dispatch on a tag runs that tag's `release.yml`.
Proposed-edit: replace "and the default branch's for a dispatch" with "and `main`'s for a dispatch on `main` (D11
step 7's `ref=main`)".

Verdict: NOT-READY
NOT-CLEAN (0 A, 1 B)
A=0 B=1 C=0 D=1
