# Best-practice review — issue #194 design, iteration 02 (delta 01305d8..1def9d2)

No MCP documentation server covers git or Python. The official web documentation was read on 2027-01-01, and the git
behaviours were run against git 2.53.0.windows.2 in a throwaway repository with a linked worktree (since deleted).

## Iteration-01 findings

- BP-C1: CLOSED. E2E-2's `check-ignore` call now says its source field is "resolved against T's root". In the run,
  the main checkout printed `.git/info/exclude`, which git documents as "relative to the repository root" for that
  file (git-scm.com/docs/git-check-ignore, OUTPUT). The linked worktree printed the absolute
  `<common>/info/exclude`. Both resolve against the root to the same file, as `e2e_install_mode.py`
  `ignore_source_failures` already checks with `samefile`.
- BP-C2: CLOSED. § Residuals now says the probe also covers the agents' `file://.kiro/steering/**/*.md` resources.
  `requirements.md` is unchanged, as the freeze requires.

## Delta choices checked

- The restated search `git grep --untracked --no-exclude-standard -n -e <pattern> -- <framework path>` holds. A
  pathspec "limit[s] the search to paths matching at least one pattern" (git-scm.com/docs/git-grep, `<pathspec>`).
  With `/.kiro` and `/scripts/install_mode.py` in the exclude file:
  - `-- .kiro` and `-- scripts/install_mode.py` each found their file, exit 0, in the main checkout and in the
    linked worktree.
  - The same search without `--no-exclude-standard` found nothing, exit 1.
  - Naming only the framework path keeps `credentials/` out of the search.
- The `Path.read_text` newline claim holds.
  - pathlib says its "optional parameters have the same meaning as in `open()`", and `open()` with `newline` None
    translates `'\r\n'` and `'\r'` into `'\n'` when reading (docs.python.org/3/library/pathlib.html,
    /functions.html#open).
  - `newline=` became a `read_text` parameter only in 3.13. The design passes none, so this also holds on the
    job's Python 3.10.
  - Run: the worktree's CRLF checkout of `prompts/setup-kiro.txt` holds 5459 CRLF pairs, and `read_text` returned
    no CR.
- Rule 8's new guard sentence is setup-claude Rule 8's text, word for word. It agrees with `templates/githooks/pre-push`
  `excluded_path`, which takes only lines that start with `/` and have no wildcard.

### BP-C3 — The prompt read names no encoding, and the Windows leg's default codec cannot decode the file
Severity: C
Location: design.md § Testing Strategy, "The end-to-end check" (step 5)
Defect: with no `encoding`, Python decodes with the locale encoding (`locale.getencoding()`) unless UTF-8 Mode is on,
  and UTF-8 becomes the default only in 3.15 (docs.python.org/3/library/functions.html#open, PEP 686). The
  `installer-e2e` job pins Python 3.10 (`.github/workflows/ci.yml`). `prompts/setup-kiro.txt` does not decode as
  cp1252: "'charmap' codec can't decode byte 0x9d in position 15967" (run on this Windows host: locale cp1252,
  UTF-8 Mode 0).
Material-because: none. It restates the pattern the design already follows: every module in `test/e2e_installer/`,
  `e2e_install_mode.py` included, reads with `encoding=TEXT_ENCODING` (`"utf-8"`).
Proposed-edit: replace "The module reads the prompt with `Path.read_text`, whose universal newlines" with "The module
  reads the prompt with `Path.read_text(encoding="utf-8")`, whose universal newlines".

CLEAN
