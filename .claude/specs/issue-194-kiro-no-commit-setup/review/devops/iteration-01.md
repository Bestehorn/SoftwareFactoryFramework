# DevOps / IaC review — issue #194 design, iteration 01

### C1 — The Windows leg checks `prompts/setup-kiro.txt` out with CRLF; step 5's Step A replacement crosses a line break
Severity: C
Location: design.md § Testing Strategy, "The end-to-end check", step 5
Defect: Step 5 builds 8.37's and 9.4's steering files from the prompt's text and replaces Step A's paragraph, which
spans two lines of `prompts/setup-kiro.txt`. On the `windows-latest` leg of `installer-e2e` that file is checked out
with CRLF: the runner sets `core.autocrlf=true` (github.com/actions/checkout/issues/135), and `.gitattributes` pins LF
only for `.githooks/**`, `*.sh`, `src/hooks/**`, `.claude/hooks/**` and `templates/githooks/**`. So a cut or a
replacement over bytes joined with `\n` matches on the Ubuntu leg and fails on the Windows leg.
Proposed-edit: append to step 5: "The module reads `prompts/setup-kiro.txt` with `Path.read_text` (universal
newlines), as the modules of `test/e2e_installer/` already read text, so the Windows leg's CRLF checkout yields the
same cuts and the same replacement."

### D1 — Operability says an error is one line on standard error
Severity: D
Location: design.md § Operability
Defect: `install_mode.main` logs each entry of `InstallModeError.details` on its own line. An `exclude` refusal prints
one `exclude: refused ...` line per refused entry, then `exclude: no entry was written`.
Proposed-edit: replace "an error is one line on standard error, exit 1" with "an error is one line per problem on
standard error, exit 1; a usage error is argparse's, exit 2".

## Residuals

- C — Rules 7 and 8 give an outcome only for a non-zero exit of `get` (AC-1.3). A refused `set`, `exclude` or
  `marker --client kiro` (exit 1) has no stated outcome, the same as in setup-claude's Rules 6 and 8. PART 13 item 14
  catches a created path that was left without an entry. A sentence that stops setup on any refusal would add
  behaviour the acceptance criteria do not ask for: ledger.
- C — Rolling an install back from no-commit to committed: neither setup prompt has this switch. `set --mode
  committed` is accepted, but `install_mode.py` has no command that removes an exclude entry (see its USAGE). So
  `/.kiro` and the per-file entries keep hiding files that a committed re-run would commit, and `git add` fails on an
  ignored path named on its command line (git-scm.com/docs/git-add). This is outside the ask (#195 is the update):
  ledger. Rolling back the change itself is a revert. Nothing reaches a target until a release is tagged and promoted.

CLEAN
