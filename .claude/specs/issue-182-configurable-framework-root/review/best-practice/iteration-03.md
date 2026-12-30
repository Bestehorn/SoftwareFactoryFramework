# Best-practice review — issue #182 design, iteration 03 (delta)

No installed MCP documentation server covers Windows paths, POSIX sh or Git for Windows. I used the official web
documentation, fetched 2026-12-29. I measured with the main checkout's venv Python and
`C:/Program Files/Git/usr/bin/sh.exe` (GNU bash 5.2.37, `set -o posix` on, `OS=Windows_NT`). The test directories were
created and removed under the main checkout's `tmp/`; nothing was written to the worktree except this file.

## Iteration-02 finding

- **P5 (C): RESOLVED.** D3 now reads: "`<record>`: does not hold `{"root": "<absolute path>"}` in printable ASCII".
  The D2 half is now the #174 residual "a record writer refusing a root path outside printable ASCII (D1)" (DL-020).
  That is the same content, stated once.

## Checked in the delta, no finding

- **The part rule against "Trim characters"** (learn.microsoft.com/dotnet/standard/io/file-path-formats). The page
  says: "If a segment ends in a single period, that period is removed", and "If the path doesn't end in a separator,
  all trailing periods and spaces (U+0020) are removed". Cygwin says: "Cygwin applications can create and access files
  with trailing dots and spaces without problems" (cygwin.com/cygwin-ug-net/using-specialnames.html), so Git Bash
  trims nothing. Measured on NTFS, with a directory `fw` that holds `.claude/hooks/hooks.py`:
  - `fw ` gives Python `isdir` True, Python's joined dispatcher not found, and `sh` `[ -d ]` false. This is T13's
    silent exit, and every reader now refuses it.
  - `fw.` gives Python `isdir` True and the dispatcher found, but `sh` false. The readers disagreed; now they refuse.
  - `dot./y` (a literal `dot.` created through `\\?\`) gives Python false and `sh` true. They disagreed; now they
    refuse.
  - ` lead/y` (a leading space) gives true in both. They agree, so no rule is needed. Cygwin maps a leading space only
    on NetApp/NWFS under the `dos` mount option.
  - I ran the D10 block verbatim under `set -e` on each value. Every refusal exits 1 with "names no usable framework
    root" and the record's path. `/fw` exits 0 with `FRAMEWORK_ROOT` set to it. A `case` with no matching pattern does
    not trip `set -e`.
- **The D10 `case "$ROOT_VALUE/" in *' /'* | *'./'*)` against POSIX** (pubs.opengroup.org/onlinepubs/9799919799,
  XCU §2.9.4.3 and §2.14):
  - Each pattern is expanded, and "the result of these expansions shall be compared against the expansion of word,
    according to the rules described in 2.14 Pattern Matching Notation". "Multiple patterns with the same
    compound-list shall be delimited by the '|' symbol".
  - A quoted character "shall match the character itself", and "The <asterisk> ('*') shall match any string of zero
    or more characters". The slash restriction applies only "when used for filename expansion".
  - The word is double-quoted, so the value's own `*`, `?`, `[` or `'` is never a pattern.
  - Measured on 33 values: `*`, `?`, `[ab]`, `'`, `$HOME`, backquotes, `//`, `.hidden`, `a.b`, `...`, a leading
    space, `C:/`, `/` and the empty value, among others. The launcher's `' /' not in v+'/' and './' not in v+'/'` and
    the `sh` `case` gave the same keep/refuse verdict on all 33.
- **Rollback text.** `hooklib.local_settings_file` exists. Its docstring says "`<root>` is the main checkout for a
  linked worktree on macOS and Linux, else project_dir", which matches § Operability.

### P6 — D1 says Windows trims a trailing space from every part; it trims one only from the last part
Severity: D
Location: design.md § D1 Usable
Defect: The cited page removes a trailing period from every segment, but removes trailing spaces only at the end of a
path that does not end in a separator. I measured `<base>/sp /y`, with a literal `sp ` directory: Python and Git Bash
alike see a directory and find the file under it. So "trims both" overstates the reason for an inner part that ends in
a space. The rule itself is sound: it is stricter than needed, and every reader applies it the same way.
Material-because: none of A/B. The readers agree (measured above), and DL-019 chose to apply the rule on every
platform.
Proposed-edit: replace "(Windows path normalization trims both, learn.microsoft.com/dotnet/standard/io/file-path-formats
"Trim characters", and Git Bash does not)" with "(Windows path normalization removes a part's final period, and the
last part's trailing spaces and periods, learn.microsoft.com/dotnet/standard/io/file-path-formats "Trim characters";
Git Bash removes neither)".

Verdict: READY
A=0 B=0 C=0 D=1
CLEAN
