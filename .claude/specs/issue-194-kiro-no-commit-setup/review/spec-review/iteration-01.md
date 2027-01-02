# Spec review — design, iteration 01 (combined spec lens)

### C1 — A disclosure answer asked alone has no `set` to follow
Severity: C
Location: design.md § D5, the disclosure paragraph (AC-6.1, AC-6.2)
Defect: The answer is recorded "right after Rule 7's `set`", but where `get` prints `no-commit` and
`get --disclosure` prints `unasked` the question is asked alone and Rule 7 runs no `set`
(D4: "`committed` or `no-commit`: ask nothing"), so the text names no point at which that answer is recorded.
Material-because: n/a (clarification).
Proposed-edit: "The answer is recorded with `install_mode.py set --mode no-commit --disclosure <answer>` right after
Rule 7's `set`, or, where Rule 7 runs none, before any other write, and the report's Summary names it."

### C2 — The Summary's disclosure line has no value for an unanswered question
Severity: C
Location: design.md § D7, the report's `## Summary` lines (AC-6.2)
Defect: Only the install-mode answer holds back the writes (D4), so a no-commit install can finish with the
disclosure question unanswered; its record then holds no `disclosure` member and `get --disclosure` prints `unasked`
(`src/payload/scripts/install_mode.py` `read_disclosure`, `STATE_UNASKED`), a value the line
`[required / not-required / none: committed install]` cannot report.
Material-because: n/a (clarification).
Proposed-edit: `- Disclosure answer: [required / not-required / unasked / none: committed install]`

### D1 — The header omits DL-016
Severity: D
Location: design.md § header ("Binding decisions")
Defect: DL-016 settles that the 8.37 search bullet reaches only the no-commit install through Rule 8, which D5
implements, yet the header lists DL-001 to DL-015.
Material-because: n/a (wording).
Proposed-edit: "Binding decisions: DL-001 to DL-016."

### D2 — Rule 8's staging sentence reads onto the session texts below it
Severity: D
Location: design.md § D5, Rule 8's opening paragraph
Defect: "Every `install_mode.py` command below and in PART 13 runs as `python <staging>/...`" also covers the Step A
remedy block below it, whose command a later session runs as `python scripts/install_mode.py exclude /<path>`
(TXT-12).
Material-because: n/a (wording).
Proposed-edit: "Every `install_mode.py` command this rule and PART 13 run during setup runs as
`python <staging>/src/payload/scripts/install_mode.py <command>` from the target root, as in Rule 7."

CLEAN
