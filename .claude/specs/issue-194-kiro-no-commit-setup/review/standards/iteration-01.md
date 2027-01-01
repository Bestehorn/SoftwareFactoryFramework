# Standards review — design, iteration 01 (issue #194)

Lane: conformance to `.claude/rules/`, `CLAUDE.md` and the conventions of the files the design changes.

### C1 — Rule 8's opening sentence also covers the steering texts that name the installed script
Severity: C
Location: design.md § D5 (Rule 8's opening block; "Step A's remedy")
Defect: The opening says "Every `install_mode.py` command below and in PART 13 runs as
`python <staging>/src/payload/scripts/install_mode.py <command>`". Step A's remedy, later in the same rule, names
`python scripts/install_mode.py exclude /<path>`. That command is text for a later session to run, where no
`<staging>` exists. As written, the two sentences of one rule give that command two different forms.
Proposed-edit: in D5's opening block, replace "Every `install_mode.py` command below and in PART 13 runs as" with
"Every `install_mode.py` command setup runs below and in PART 13 runs as", and after "as in Rule 7." add "The
steering texts below name the installed `scripts/install_mode.py`, which a later session runs."

### C2 — D2 leaves `MARKER_ENTRY` with no reader
Severity: C
Location: design.md § D2 (`write_marker`)
Defect: `install_mode.MARKER_ENTRY` has exactly one reader today, `write_marker` (`add_excludes(...,
entries=(MARKER_ENTRY,))`). D2's `write_marker` builds its entry as `/<relative>`, so the constant loses that reader,
and D2 does not say whether it stays or goes.
Proposed-edit: append to D2's `write_marker` bullet: "`MARKER_ENTRY` is removed: its one reader now forms the entry
from `ENTRY_ANCHOR` and `relative`."

### D1 — The design's header does not name DL-016
Severity: D
Location: design.md § header ("Binding decisions: DL-001 to DL-015")
Defect: DL-016 settles the author's open question about the 8.37 search bullet, and the design depends on that
answer. The header's range stops at DL-015.
Proposed-edit: "Binding decisions: DL-001 to DL-016."

### D2 — `KIRO_MARKER_RELATIVE` restates a path `framework_update_check.MARKER_PATHS` already holds
Severity: D
Location: design.md § D2 (Constants)
Defect: D1 reads `MARKER_PATHS` directly, but D2 builds the Kiro marker again from `KIRO_DIR_NAME`, and UNIT-6
then has to keep the two in step. This follows the module's own pattern (`MARKER_RELATIVE` is built from
`CLAUDE_DIR_NAME`), so it is a preference, not a rule violation.
Proposed-edit: none required. Optionally build `MARKER_OF` from `MARKER_PATHS`, as
`framework_installer/lock.py` `BASE_MARKERS` does.

Checked and conforming (no finding):
- Project split: the Files table changes only product files (`src/payload/`, `prompts/`, `templates/README.md`),
  tests (`src/payload/test/`, `test/`, `test/e2e_installer/`) and this repository's map. No toolchain file
  (`config/toolchain.json`, `.github/workflows/ci.yml`, `CLAUDE.md`, `.claude/`, `scripts/`) and nothing under the
  repository's own `.kiro/`.
- `tech-stack.md`: the shipped change is standard library only, adds no new import and uses nothing beyond
  Python 3.9.
- `coding-standards.md`:
  - D2 uses constants (`OPTION_CLIENT`, `CLIENT_*`, `CLIENTS`, `MARKER_OF`).
  - `write_marker` keeps keyword-only parameters, and call sites use named parameters.
  - D2 adds no exception class, and its refusals reuse `MarkerLineError` and `TrackedPathError` (`details=None`).
  - `choices=CLIENTS` keeps argparse's exit 2 (`EXIT_USAGE`).
- The Rule 7 and Rule 8 shape matches `setup-claude.txt` Rules 6 and 8:
  - the branch vocabulary and the one-line table rows;
  - the question and disclosure blocks, byte for byte (checked against the source);
  - the `### Rule N:` headings, inserted before the global rules' closing `---` (DL-007, UB-3).
- Test layout (`testing.md`) follows existing practice:
  - UNIT rows go in `src/payload/test/test_install_mode.py`;
  - text pins go in a `test/*_texts.py` module with its own section and fold helpers, as every existing
    `*_texts.py` module has;
  - the end-to-end module is `e2e_*.py` with its own `FixtureGit`, as `e2e_install_mode.py` and
    `e2e_companion.py` are, and it is collected by `test/e2e_installer/pytest.ini`.
- `design-principles.md` §3: the one change in behaviour for other callers, `read_mode` reading a Kiro marker, is
  flagged under "Deviations flagged". The grep confirms every other caller compares only with `MODE_NO_COMMIT`:
  `github_wrapper.py`, `gitlab_wrapper.py`, `run_checks.py`, `run_tests.py` and `_refuse_mode`.
- `proportionality.md`:
  - neither requirements.md nor design.md carries a line number or measurement;
  - both are under the tier-M caps;
  - `docs/forLLMConsumption.md` has room under its 40,000-byte cap for D8.
- `document-user-prompts.md`: both artefacts carry "User Prompts", and `prompts.md` exists.
- `no-environment-vars.md`: no setup step and no test sets a variable. The headless Kiro probe is ruled out on that
  ground (DL-003).

Verdict: CLEAN
