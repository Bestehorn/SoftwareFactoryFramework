# Standards review — issue #194 implemented diff, iteration 01

Lane: standards. Scope: `git diff origin/main...HEAD` at cc99e45 (the product, test and doc files of the diff).

### B1 — `_rule_6_staging_paragraph` passes `str.split`'s separator positionally
Severity: B
Location: test/test_kiro_no_commit_texts.py § `_rule_6_staging_paragraph` (TXT-18, the Rule 6 staging-paragraph pin, AC-1.1, UB-3)
Defect: `RULE_6_SECTION.found().split(texts.PARAGRAPH_BREAK)` passes `sep` positionally. The rule says every call site
  names its parameters, and the neighbouring helper module `test/test_install_mode_texts.py` passes `sep=` at every
  `str.split` call (`_prose`, `_lines`, `_table_rows`). So does this diff's own `test/e2e_installer/e2e_kiro_no_commit.py`
  (`text_lines`, `state_of`, `front_matter`).
Material-because: unmaintainable-by-rule `.claude/rules/coding-standards.md` rule 4, "Named parameters at all call
  sites" (NO EXCEPTIONS). This is the only call in the diff where a keyword-capable parameter is passed by position.
Proposed-edit: replace `for paragraph in RULE_6_SECTION.found().split(texts.PARAGRAPH_BREAK)` with
  `for paragraph in RULE_6_SECTION.found().split(sep=texts.PARAGRAPH_BREAK)`.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
