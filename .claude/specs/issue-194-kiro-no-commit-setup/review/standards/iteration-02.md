# Standards review — design, iteration 02 (delta, issue #194)

Lane: conformance of the delta 01305d8..1def9d2 (design.md, decisions/decision-log.md) and its fix sites to
`.claude/rules/`, `CLAUDE.md` and the conventions of the files the design changes.

## Iteration-01 findings

- C1 (Rule 8's opening covers the commands setup runs): CLOSED. D5's opening reads "Every `install_mode.py` command
  setup runs under this rule and in PART 13 runs as ...". Step A's installed `python scripts/install_mode.py exclude`
  is therefore not read as run from `<staging>`, which is the scope the consolidation gave this finding.
- C2 (`MARKER_ENTRY` left with no reader): CLOSED. D2's `write_marker` bullet removes it. Its one module reader is
  `install_mode.write_marker`. `src/payload/test/test_install_mode.py`, `test/e2e_installer/e2e_install_mode.py` and
  `test/test_git_hooks.py` each define their own `MARKER_ENTRY`, and none reads the module attribute, so removing it
  breaks no test.
- D1 (header range): CLOSED. The header reads "Binding decisions: DL-001 to DL-017", and DL-017 is the log's last
  entry.
- D2 (`KIRO_MARKER_RELATIVE`): CLOSED. It was not applied, as the consolidation recorded, and no rule requires it.

## Delta

### C1 — E2E step 5 does not say where its section cuts come from
Severity: C
Location: design.md § Testing Strategy (the end-to-end check, step 5)
Defect: The steering files are "taken from `prompts/setup-kiro.txt` with the cuts of TXT-11, TXT-12 and TXT-17".
Those cuts are helpers of `test/test_kiro_no_commit_texts.py`. No existing `test/e2e_installer/e2e_*.py` module loads
a `*_texts.py` module, so an implementer can read the sentence as a call for a second section cutter inside the e2e
module, which would duplicate code (`coding-standards.md` §10).
Proposed-edit: replace "with the cuts of TXT-11, TXT-12 and TXT-17" with "with the section cuts of
`test/test_kiro_no_commit_texts.py` (TXT-11, TXT-12, TXT-17), that module loaded by path as the update check's
end-to-end module is".

## Judged at the fix sites (no finding)

- The TXT-18 table row past 120 columns conforms. The 120-column limit is ruff's line length for Python
  (`coding-standards.md` §7, `tech-stack.md` § Quality). No rule, lint or test bounds a spec's Markdown width, and 44
  other `.claude/specs/*/design.md` files hold table rows that run past it.
- The pre-push guard sentence after Rule 8's table matches setup-claude Rule 8's sentence word for word (only the
  wrapping differs), so the Rule 8 shape still mirrors `prompts/setup-claude.txt`.
- The disclosure timing "or, where Rule 7 runs none, before any other write" covers a case setup-claude's sentence
  leaves unstated. setup-claude is not in the diff (UB-4), and the disclosure block stays byte for byte (DL-015).
- § Operability's "one line per problem on standard error, exit 1; a usage error is argparse's, exit 2" matches
  `install_mode.main` (its docstring and its `logger.error` loop over `error.details`) and `EXIT_USAGE`.
- TXT-18's name and its `RULE_8_TEXT` and `ITEM_14_TEXT` constants follow `test/test_install_mode_texts.py`
  (`test_rules_6_and_7_keep_their_reviewed_text`, `RULE_7_TEXT`, `_first_differing_sentences`). Step 5 reads the
  prompt with `Path.read_text` (`coding-standards.md` §8).
- DL-017 follows `agent-state-convention.md` §2: the next monotonic id, the fixed schema, one line each for Decision,
  Driver and Evidence, and evidence cited by path and symbol, never by line number.
- `proportionality.md`:
  - the delta carries no line number and no measurement (R1 to R27 are row ids);
  - it adds no acceptance-criterion id;
  - both artefacts stay under the tier-M caps;
  - § Residuals stays within its ten-line cap, and each item is routed to #195, #196 or the ledger.
- Project split: the Files table still names only product files, tests and the map, and no toolchain path.

Verdict: CLEAN
