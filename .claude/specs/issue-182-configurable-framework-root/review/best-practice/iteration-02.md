# Best-practice review — issue #182 design, iteration 02 (delta)

No installed MCP documentation server covers git, Claude Code, Python, POSIX or Windows. I used the official web
documentation, fetched 2026-12-29. I measured the GNU sed behaviour with this machine's Git for Windows `sh` and
`sed (GNU sed) 4.9`.

## Iteration-01 findings

- **P1 (B): RESOLVED.** D1 Grammar now reads: "every carriage return and line feed is removed; what remains is
  printable ASCII only … the first, third and fifth compared after stripping spaces (U+0020) only". D6 has
  `.decode('latin-1')…replace(chr(13),'').replace(chr(10),'')`, `all(' '<=x<='~' for x in b)` and `.strip(' ')`. D10
  has `LC_ALL=C sed -n -E '/^[[:print:]]*$/s/^ *\{ *"root" *: *"([^"\\]*)" *\} *$/\1/p'`. I ran the D6 expression and
  the D10 pipeline on the same bytes. Both return `C:/x` for `{"root":"C:/x"}` and for `{ "root" : "C:/x" }` CR LF.
  Both refuse a UTF-8 `ü`, a lone `0xFC`, U+00A0 before the value, a BOM, a tab, `0x7F` and (Python) a NUL.
  `LC_ALL=C locale charmap` gives `ANSI_X3.4-1968` under Git for Windows.
- **P2 (C): RESOLVED.** AC-3.3 now reads: "the launcher SHALL exit 1 without starting a dispatcher, with a message on
  standard error that names the root record". The second bullet of D6 states the same, and the unreadable-file case
  now exits 1 too.
- **P3 (C): RESOLVED.** The second bullet of D10 now says: "Windows defines `OS=Windows_NT` as a default system
  variable …, and a child process inherits its parent's variables …; a hook started with an environment that lacks
  it refuses a drive-letter record."
- **P4 (C): RESOLVED by another route (DL-018).** Step 6 now runs `git -c core.excludesFile=<an empty file> -C target
  status --porcelain --untracked-files=all`. git-scm.com/docs/gitignore lists `core.excludesFile` as the source of
  the global patterns: "Its default value is `$XDG_CONFIG_HOME/git/ignore`". Setting it therefore replaces both the
  global file and the default. git-scm.com/docs/git-config, ENVIRONMENT: configuration values are "overridden by any
  explicit options passed via `git -c`". A fresh `git init` target's `info/exclude` holds only the template's comment
  lines.

## Checked in the delta, no finding

- **`LC_ALL=C sed` and `[[:print:]]`.** In the POSIX locale, `print` is the `graph` class plus `<space>`
  (pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap07.html §7.3.1). `LC_ALL` "has precedence over any of
  the other environment variables starting with LC_ … and over the LANG environment variable" (V1_chap08.html §8.2).
  A variable assignment before a pipeline's simple command is passed to that command only (XCU §2.9.1). Measured
  above.
- **latin-1 then printable ASCII.** Python's `latin-1` codec maps code points 0–255 one-to-one to the bytes 0x00–0xFF
  (docs.python.org/3/library/codecs.html, "Encodings and Unicode"). The test therefore runs on the bytes. Measured
  above.
- **Exit 1 from the launcher.** Any exit code other than 0 or 2 is a non-blocking error: "The action proceeds unless
  the hook is configured with `onFailure: "block"`". The user sees "a `<hook name> hook failed` notice with your
  hook's stderr under it", and the stderr is not cut to its first line (code.claude.com/docs/en/hooks).
  - On Windows without Git Bash, only a hook that is "a shell-form `PreToolUse`, `PermissionRequest`, or
    `PreSkillShellCommand` command hook that fails with `onFailure` unset can instead block". `registration_block`
    writes `args` (exec form), and `src/hooks/hooks.py` sets no `onFailure`, so D6's "the session is not wedged"
    holds.
  - `sys.exit(str)` prints the string to standard error and exits 1 (docs.python.org/3/library/sys.html).
  - `Py_RunMain` returns "`1` for any other unhandled exception" (docs.python.org/3/c-api/interp-lifecycle.html).
    Both of D6's citations resolve and say what D6 claims.
- **`OS` on Windows.** It is inherited, as P3 above records. Measured `OS=Windows_NT` with `LANG` and `LC_*` unset
  in the hook's `sh`.

### P5 — D1 refuses a root path that Windows documents as valid, and the scripts' message names the wrong cause
Severity: C
Location: design.md § D1 Grammar, § D2, § D3; decisions DL-014
Defect: D1 refuses any value with a byte outside printable ASCII. Windows documents such names as valid: "Use any
character in the current code page for a name, including Unicode characters and characters in the extended character
set (128–255)" (learn.microsoft.com/windows/win32/fileio/naming-a-file). So a root such as `C:/Users/Jörg/fw` is not
usable, and D3 reports it as "`<record>`: does not hold `{"root": "<absolute path>"}`", although the record holds an
absolute path.
Material-because: none of A/B. The requirements Glossary defines "usable" by D1's grammar. Every reader refuses this
case alike (AC-4.3 holds, measured under P1), and each refusal is visible. I found no vendor document that calls
ASCII-only path validation an anti-pattern. The consequence is concrete but stated: no root can be configured under a
profile or workspace path that contains a non-ASCII letter. The scripts' message then sends the operator looking at
the path's form instead of its characters.
Proposed-edit:
- D3: replace "`<record>`: does not hold `{"root": "<absolute path>"}`" with "`<record>`: does not hold
  `{"root": "<absolute path>"}` in printable ASCII".
- D2: append "Its writer names a printable-ASCII path: D1 refuses any other, a valid Windows path such as
  `C:/Users/Jörg/fw` included."

Verdict: READY
A=0 B=0 C=1 D=0
CLEAN
