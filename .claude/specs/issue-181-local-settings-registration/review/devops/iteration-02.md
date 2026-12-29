# DevOps / operability review — design iteration 02 (issue #181)

| Iteration-01 finding | resolved? | evidence |
|---|---|---|
| O1 (B) | partly | § Operability now names both `selftest` cases and the `--check` changes (checked against `registration_check`: no `hooks` framework entry → 1, missing file → 2). § D5 restates Part 12.1's "The suite and the self-test must both report zero failures." Part 12.1 has a second sentence of the same kind, which the delta leaves unchanged: O5. |
| O2 (B) | yes | § Operability "Rollback" is now the proposed text, word for word. |
| O3 (C) | yes | § Residuals, CI bullet: "in CI, AC-4.1's Windows clause rests on the patched `local_settings_file` row". |
| O4 (C) | yes | § Residuals, #177 bullet: update step 9's plain `registration --local` becomes `--no-commit`, then `--check`, which exits 2 where an older release ignored `--no-commit`. |

### O5 — § D5 restates only one of Part 12.1's two zero-failure sentences
Severity: B
Location: design.md § D5, the `prompts/setup-claude.txt` Part 12.1 paragraph; § Operability, the verdicts bullet
Defect: After its module list, Part 12.1 also says "Zero failures across every module AND the self-test is the
acceptance criterion for this Part". § D5 leaves that sentence as it is. So Part 12.1 still makes a zero-failure
self-test its acceptance criterion before Part 12.2's paste (Part 12.2 runs `registration --local` and the self-test
only after the paste). Under D4 the self-test at that point FAILs `LABEL_HOOKS_START`, on a `python` host and on a
`python3` host alike, and its report names the `--no-commit` remedy.
Material-because: regression — the setup path O1 named still fails the acceptance criterion Part 12.1 states when it is
followed in its written order, and that criterion now sits beside a sentence of the same Part that contradicts it.
Proposed-edit: replace the § D5 paragraph with "`prompts/setup-claude.txt` Part 12.1: 'The suite and the self-test
must both report zero failures.' becomes 'The suite must report zero failures, and the self-test does once Part
12.2's block is pasted.', and 'Zero failures across every module AND the self-test is the acceptance criterion for
this Part' becomes 'Zero failures across every module, and across the self-test once Part 12.2's block is pasted, is
the acceptance criterion for this Part'." In § Operability, replace "so § D5 restates its sentence" with "so § D5
restates its two zero-failure sentences". (DL-008 says "The one sentence"; superseding it is the conductor's job.)

### O6 — The `--check` change is stated for project hooks only
Severity: D
Location: design.md § Operability, the verdicts bullet
Defect: "2 where `.claude/settings.json` holds only project hooks and nothing registers (today 1)" does not cover a file
with no `hooks` object, such as Part 5.1's permissions-only file. `registration_check` also answers that file with 1
today (every event "no framework entry"), and the D3 "Nothing registers" row answers it with 2.
Proposed-edit: replace "holds only project hooks and nothing registers" with "holds no framework entry and nothing
registers".

### O7 — An update-prompt sentence on `--check` exit codes becomes wrong
Severity: C
Location: design.md § Residuals, the #177 bullet
Defect: `prompts/update.txt` § The memory compile, item 6, says `registration --check` exits "2 when
`.claude/settings.json` is missing or does not parse". After this change, a missing file goes to the Local rows of
§ D3 (exit 0, 1 or 2). No update step reaches a missing file, so no step fails, but the shipped text misstates what
the release does.
Proposed-edit: append to the #177 bullet: "; and update.txt § The memory compile, item 6's `--check` exit-code
sentence, where a missing `.claude/settings.json` now takes the Local rows of § D3".

NOT-CLEAN (0 A, 1 B)
