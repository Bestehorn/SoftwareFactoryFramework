# Security review — issue #187 design, iteration 01

Scope: the file reads (D1, D4, D5), the `call` file members (D4), the `--reason-file` hand-off (D5), the
`--query-file` / `--phrase` composition (D6) and the filing gate's view of file-sourced titles and descriptions (D3).
I found no A or B finding.

### C1 — The phrase-qualifier sentence holds only for the phrase's own quote
Severity: C
Location: design.md § Security Considerations (the `--phrase` bullet); § D6 `search_text`
Defect: `search_text` puts the phrases after a free query whose `"` nothing counts, and GitHub's
`_issue_search._item_query` adds `repo:<owner>/<repo>` after that. With `QUERY` `a "b` and `--phrase 'x repo:o/r'`
the composed `q` is `a "b "x repo:o/r" repo:<owner>/<repo> ...`, so the phrase's two `"` no longer mark where the
phrase begins and ends. Stating "it cannot ... add a forge qualifier" is therefore broader than the design ensures. No
new capability results: the same caller can already put a qualifier in `QUERY` (report F3, measured; out of scope).
Proposed-edit: replace the bullet with "A phrase cannot hold `"`, so it cannot close its own quote. A free query keeps
its forge syntax, an unpaired `"` and a qualifier included (report F3), and comes from the same caller as the phrase."

### C2 — An abbreviated `--description-file` decides for argparse and not for the filing gate
Severity: C
Location: design.md § D3 (the filing-gate paragraph); § Residuals
Defect: The wrapper parsers keep argparse's default `allow_abbrev` (the `github_api/commands/issues.py` and `pulls.py`
docstrings say so, and no parser in `src/payload/scripts/` sets it), and a mutually exclusive group does not refuse
one action given twice. So in `issue create --description-file a.md --description-fil b.md` the wrapper sends `b.md`,
while `gate_filing._bodyfile_argument` matches only the exact `BODYFILE_FLAGS` spellings and judges `a.md`. GitHub
`create-issue --body-file a.md --body-fil b.md` already behaves this way. The gate fails open by design (heredocs,
substitution, unreadable files) and passes provenance text found anywhere in the command, so this adds no capability.
An honest call with one `--description-file` is judged on the file the wrapper sends, as D3 says.
Proposed-edit: append to design.md `## Residuals`: "The filing gate reads only the exact `--description-file`
spelling; an abbreviated later spelling decides for argparse and not for the gate, as GitHub `--body-fil` does today
(the filing hook is out of scope)."

CLEAN
