# Spec review — design, iteration 02 (DELTA, combined spec lens)

Delta reviewed: `git diff 01305d8 1def9d2` of design.md and decisions/decision-log.md, and the fix sites.

## Iteration-01 findings

- C1 (disclosure asked alone has no `set` to follow): CLOSED. D5's disclosure paragraph now reads "right after
  Rule 7's `set`, or, where Rule 7 runs none, before any other write".
- C2 (Summary has no value for an unanswered disclosure): CLOSED. D7's line is
  `- Disclosure answer: [required / not-required / unasked / none: committed install]`.
- D1 (header omits DL-016): CLOSED. The header reads "DL-001 to DL-017", and the log holds DL-016 and DL-017.
- D2 (Rule 8's staging sentence reads onto the session texts): CLOSED. The sentence now reads "Every `install_mode.py`
  command setup runs under this rule and in PART 13", which leaves out the Step A remedy a later session runs.

## Delta checks (no finding)

- D2's `MARKER_ENTRY` removal is sound. `src/payload/scripts/install_mode.py` defines it once and reads it only in
  `write_marker` (`add_excludes(clone=clone, entries=(MARKER_ENTRY,))`). No module reads `install_mode.MARKER_ENTRY`.
  `src/payload/test/test_install_mode.py`, `test/test_git_hooks.py` and `test/e2e_installer/e2e_install_mode.py`
  each define their own constant, and `test_git_hooks.py` `EXCLUDE_COPIES` compares `ENTRY_ANCHOR`, which stays.
  That is why UB-4's tests stay unchanged.
- The guard sentence after the table matches the wording of `prompts/setup-claude.txt` Rule 8's sentence ("The pre-push
  hook's guard does not cover a person's `git push --no-verify`, ...").
- Operability's "one line per problem on standard error, exit 1; a usage error is argparse's, exit 2" agrees with the
  `install_mode.py` `main` docstring and its `for detail in error.details: logger.error(...)`.
- TXT-18's model, `test/test_install_mode_texts.py` `test_rules_6_and_7_keep_their_reviewed_text` with `RULE_6_TEXT`,
  `RULE_7_TEXT` and `_first_differing_sentences`, exists as DL-017 cites it. Pinning the whole text of Rule 8
  (R5, R6, R25) and item 14 gives AC-2.6 and AC-2.9 a test that fails on the opposite text.
- The guards are right. UNIT-2 passes today, because `read_mode` reads the record first. UNIT-5 passes today, because
  argparse exits 2 on an unknown `--client`. TXT-17 passes today: 8.37's block holds "Search with the search tools"
  and no `git grep`, 9.4's Step A holds "add an entry to .gitignore", and Part 2.3 holds
  `git config --local core.hooksPath .githooks`. Their red partners are red today: UNIT-1 (only `.claude/` is read),
  UNIT-3 (no `--client`) and TXT-1 (Rule 6 has no staging sentence).
- E2E step 5 builds the steering files from the prompt, which can be done. 8.37's block is one ```` ```markdown ````
  fence with `inclusion: always` front matter and a one-line "Search with the search tools" bullet. 9.4's block has
  no nested fence, and its Step A paragraph is the text D5 quotes.
- The narrowed search bullet keeps every phrase TXT-11 names. P-1.4's restatement matches the sentences in D3, D4
  and D5.
- The agents' `file://.kiro/steering` resources that the residual names are in all 13 `clients/kiro/agents/*.json`.

## Findings

### D1 — The #196 residual puts `-o merge_request.create` into Step E
Severity: D
Location: design.md § Residuals, the first bullet (work-session texts → #196)
Defect: The bullet says Step E is "where `-o merge_request.create` opens a GitLab merge request unrefused". But
`prompts/setup-kiro.txt` 9.4 Step E pushes with `git push origin <branch>` and
`git push --set-upstream origin <branch>`, and no text of the prompt names that push option.
Material-because: n/a (wording).
Proposed-edit: "- Work-session texts of a no-commit install → #196: 9.1's SKIPPED remedy edits `pyproject.toml`;
9.4's Steps C to F commit and push, Step E under `required` too, and a push that carries GitLab's
`-o merge_request.create` opens a merge request with no wrapper call."

CLEAN
