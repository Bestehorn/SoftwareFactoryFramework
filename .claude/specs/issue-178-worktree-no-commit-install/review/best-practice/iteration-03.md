# Best-practice review — design iteration 03 (delta) — issue #178

Scope: `design.md` diff d045b4b..7aa746d and its fix sites. No installed MCP documentation server covers git or the
Python standard library; official documentation and upstream git sources, fetched 2027-01-01, are named at each point.

## Iteration-02 findings

- D1 CLOSED. D5 now reads "written owner-only on POSIX (the mode `mkstemp` gives)". That agrees with the CRT `_open`
  `pmode` text quoted in iteration 02 (Windows honours only the read-only bit).

## The delta's technical claims, checked

U5, R8's tracked-negation example (a hidden `scripts/` file entry re-included by a `!` line of a tracked `.gitignore`):
- Precedence. gitignore(5) DESCRIPTION ranks "a `.gitignore` file in the same directory as the path, or in any parent
  directory" above "`$GIT_COMMON_DIR/info/exclude`". So the tracked `!` line decides the path's outcome over the
  exclude file's anchored file entry.
- Re-inclusion is possible here. gitignore(5) PATTERN FORMAT says "It is not possible to re-include a file if a parent
  directory of that file is excluded". A hidden `scripts/` FILE entry such as `/scripts/install_mode.py` excludes no
  parent directory, so the `!` line re-includes the file. A `.claude/` file sits under the excluded `/.claude` and could
  not be re-included. That is the distinction DL-021 draws, and it is correct.
- Not reported. git-check-ignore(1) OUTPUT says "If no pattern matches a given path, nothing will be output for that
  path". In `builtin/check-ignore.c` (git/git master), `check_ignore` sets `pattern = NULL` when `!verbose` and the
  last match has `PATTERN_FLAG_NEGATIVE`, so the path is neither printed nor counted. `_unignored` therefore returns it
  and R8 refuses it, as U5 expects. For the git-version dependency of this behaviour, see C1.

U5's R5 examples:
- `Path.resolve` eliminates `..` parts and resolves links (docs.python.org/3.9/library/pathlib.html, checked in
  iteration 02). So `/scripts/../credentials` and a link inside `.claude/rules/` to `credentials/` both resolve to a
  path that is not their own, which R5 refuses.
- `test_install_mode_companion.py` `make_directory_link` exists and makes a junction through `_winapi.CreateJunction`
  on Windows and a symlink elsewhere.

`_unignored`, D1 (the factored request and parse):
- Exit codes. git-check-ignore(1) EXIT STATUS: "0 One or more of the provided paths is ignored", "1 None of the
  provided paths are ignored", "128 A fatal error was encountered". `cmd_check_ignore` ends `return !num_ignored`.
  Treating 0 and 1 (`GIT_SUCCESS`, `GIT_ANSWER_NO`, as `ignore_problems` does today) as answers and anything else as a
  failed run is the documented contract.
- Parse. With `-z`, "the pathnames in the output are delimited by the null character". `check_ignore` prints
  `pathspec.items[i].original`, which is the path exactly as it was given. So comparing the set of returned names with
  the strings that were sent is sound.

The rest of the delta changes no external API: the reads table split, the restated Behaviour step 2, the E2E
paragraph reflow and the Residuals wording.

No deprecated or unsupported API and no documented anti-pattern in the delta.

### C1 — the negation verdict that R8 relies on needs git 2.26 or later
Severity: C
Location: design.md § Error handling R8, and § Testing U5 (the tracked-negation example)
Defect: git 2.26.0 release notes, "Fixes since v2.25": "git check-ignore" did not work when the given path is
explicitly marked as not ignored with a negative entry in the .gitignore file". The `PATTERN_FLAG_NEGATIVE` test
quoted above is that fix. On an older git, a re-included destination is reported as ignored, so R8 places it. The
design states no minimum git version and checks none, and `ignore_problems` (`companion bind`) already has the same
dependency. CI's current runners are not affected.
Material-because: none for this ask; this is a residual risk on hosts with git older than 2.26.
Proposed-edit: add to § Residuals: "`_unignored` relies on `git check-ignore` leaving out a path whose last match is a
`!` line, which git does from 2.26 (RelNotes 2.26.0); no minimum git version is checked, here or in `companion bind`.
Not this ask: a ledger row."

Sources: git-scm.com/docs/gitignore; git-scm.com/docs/git-check-ignore;
raw.githubusercontent.com/git/git/master/builtin/check-ignore.c;
raw.githubusercontent.com/git/git/master/Documentation/RelNotes/2.26.0.adoc.

A+B: 0 (0 A, 0 B) — CLEAN
Verdict: CLEAN (0 A, 0 B)
