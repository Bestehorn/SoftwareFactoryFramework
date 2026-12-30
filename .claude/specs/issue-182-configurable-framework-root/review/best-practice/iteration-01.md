# Best-practice review — issue #182 design, iteration 01

No installed MCP documentation server covers git, Claude Code, Python or POSIX: official web documentation, fetched
2026-12-29. gnu.org (sed and bash manuals) refused every fetch (connection reset, timeout, robots); GNU sed behaviour
below is measured with the Git for Windows `sed (GNU sed) 4.9` in this machine's Git Bash. The other choices the lane
was asked to check (gitfile and `commondir` resolution, `CLAUDE_PROJECT_DIR`, exec form, exit codes, `isabs` on
Windows, `json.dumps` text, `--untracked-files=all`) match their documentation.

### P1 — The Python and the `tr`/`sed` readers of D1 return different values for the same record
Severity: B
Location: design.md § D1 Grammar; § D6 `LAUNCHER`; § D10; requirements.md AC-4.3
Defect: D1 strips "whitespace" with Python's `str.strip()` (Unicode whitespace) and keeps a carriage return or line
feed inside the value, while D10 deletes every CR and LF (`tr -d '\r\n'`) and matches `[[:space:]]` (the locale's
`space` class), so D1's sentence "the raw text and the decoded value are the same string for every reader, the bash
ones included" is false.
Source: docs.python.org/3/library/stdtypes.html, `str.strip`: "defaults to removing whitespace. The whitespace
characters removed are those defined as whitespace by Unicode"; pubs.opengroup.org/onlinepubs/9799919799/basedefs/
V1_chap07.html §7.3.1 LC_CTYPE `space`: "In the POSIX locale, exactly <space>, <form-feed>, <newline>,
<carriage-return>, <tab>, and <vertical-tab> shall be included", and other locales add the `blank` characters.
Measured (the D6 expressions against the D10 pipeline, Git Bash): `{"root":`U+00A0`"C:/x"}` gives launcher `C:/x`, hook
empty (refused); `{"root":"C:/x"}`U+001C gives `C:/x` against empty; `{"root": "C:/a`LF`b"}` gives `C:/a\nb` against
`C:/ab`. The `json.dumps` form and a byte-order mark agree (`C:/x` both; refused both).
Material-because: AC-4.3 (the same record gives the same root, or all find it not usable) is contradicted. D2 ships no
writer, so every real record in this change is written by hand: a copied non-breaking space makes the git hooks refuse
every commit while the hooks and scripts use the root. A stray line break inside the value sends the git hooks to a
different directory from the launcher's.
Proposed-edit: D1 Grammar, first sentence → "The record's bytes decoded as UTF-8 (an undecodable byte replaced), with
every carriage return and line feed removed, hold no backslash, and split at the double quote they give, in order: a
part that is `{` after stripping spaces (U+0020 only), `root`, a part that is `:` after stripping spaces, the value,
and a part that is `}` after stripping spaces — and nothing else." D6: append `.replace(chr(13),'').replace(chr(10),'')`
after `.decode('utf-8','replace')` in the `s=` expression, and use `.strip(' ')` for `s[0]`, `s[2]` and `s[4]`. D10:
replace each `[[:space:]]*` with ` *`. Neither side then depends on a locale, the launcher keeps single quotes only and
no backslash, and the agreement test's "spaced but valid" row (spaces and a line end) still matches.

### P2 — An unreadable record ends the launcher before any dispatcher runs, which AC-3.3 calls "not configured"
Severity: C
Location: design.md § D6, second bullet; requirements.md AC-3.3
Defect: D6 lets `open()` raise for a record, `.git` file or `commondir` file that exists but cannot be read. Claude
Code then proceeds with no gate run for the event (the push gate included), not with the in-tree dispatcher AC-3.3
names ("resolve every path as for a directory that is not configured").
Source: code.claude.com/docs/en/hooks, exit codes: "Non-blocking error: your hook exits with any other code … The
action proceeds"; `src/hooks/hooks.py` module docstring: exit 1 leaves "every gate silently inert". A `-c` program
joined by `;` cannot hold a `try` (docs.python.org/3/reference/compound_stmts.html: a statement list holds simple
statements only).
Proposed-edit: restate AC-3.3 to match D6: "…, and no gate SHALL block for that reason; a root record, `.git` file or
`commondir` file that exists but cannot be read ends the launcher with a non-blocking error."

### P3 — `OS=Windows_NT` comes from the Windows system environment, not from Git for Windows
Severity: C
Location: design.md § D10, first bullet
Defect: "Git for Windows sets `OS=Windows_NT` in the shell it runs hooks with" misnames the source. `OS` is a default
Windows system variable (devblogs.microsoft.com/scripting, "Accessing Environmental Variables": `$env:os` →
`Windows_NT`, listed in `Win32_Environment`), and it reaches the hook only by inheritance. A parent that starts git
with an explicit environment that lacks `OS` makes D10 refuse every drive-letter record that `os.name == "nt"`
accepts. Measured here: `OS=Windows_NT OSTYPE=msys`. `child_environment()` keeps `OS`, so the tests are unaffected.
Proposed-edit: "Windows defines `OS=Windows_NT` as a default system variable and Git for Windows passes it to the hook;
a hook started with an environment that lacks it refuses a drive-letter record."

### P4 — AC-5.2's status check cannot see a leaked file that an exclude pattern ignores
Severity: C
Location: design.md § End-to-end check, step 6; requirements.md AC-5.2
Defect: git-status lists ignored files only with `--ignored`. Claude Code adds `**/.claude/settings.local.json` to the
user's global excludes file the first time it writes that file. On such a machine the check passes even when the
target holds a leaked local settings file, which is the file D5 says `gate_scoped_temp` writes in the target. A fresh
CI runner has no such excludes file, so the CI verdict is unaffected.
Source: git-scm.com/docs/git-status: "Ignored files are not listed unless `--ignored` is used";
code.claude.com/docs/en/settings, "Keep personal settings out of a repository": "it adds
`**/.claude/settings.local.json` to your global git excludes file".
Proposed-edit: step 6 and AC-5.2 read `git -C target status --porcelain --untracked-files=all --ignored`. If the
conductor counts that as scope, record it as one line under Residuals.

Verdict: NOT-READY
A=0 B=1 C=3 D=0
NOT-CLEAN (0 A, 1 B)
