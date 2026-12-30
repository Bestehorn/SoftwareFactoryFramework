# DevOps / IaC review — issue #177 design, iteration 01

Infrastructure: none touched — no CDK, IAM, AWS account or deploy stage; `## Operability: Not applicable` holds.

### C1 — the end-to-end fixture's own git calls carry no stated identity
Severity: C
Location: design.md § Testing Strategy, "End to end"
Defect: the paragraph says "every command a child `sys.executable`", but the world is built with git (`init`, the one
commit of A and of B, `worktree add`) and judged with git (`status --porcelain`, `check-ignore -q`, `ls-files`,
`rev-parse HEAD`), and it names no identity for those commits; the `installer-e2e` job of `.github/workflows/ci.yml`
configures none (its steps are the checkout, `setup-python`, the dev install and the one check command), so a fixture
commit made without identity options fails on both runners while it passes on a workstation with a global identity.
Proposed-edit: replace "every command a child `sys.executable` with a bounded timeout and no inherited `GIT_`
variable, as `test/e2e_installer/e2e_installer.py` runs its children" with "every child — the script under test as a
`sys.executable` child, and git — runs through `run_bounded` of `src/payload/test/test_framework_update_check_e2e.py`
(bounded, no inherited `GIT_` variable), and every fixture git call takes `UpdateProject.identity`'s options (hooks
off, a fixed user, no signing, no newline conversion, `main`), as `FixtureGit` of `test/e2e_installer/e2e_installer.py`
does".

### C2 — Rule 6 runs `get` where it exits 1, and names no branch for a non-zero exit
Severity: C
Location: design.md § D6 (Rule 6's discovery list and the branch paragraph after it)
Defect: the discovery list runs `install_mode.py get` for every target, yet `get` exits 1 outside a git repository
(§ Correctness Properties AC-5.3, unit: "a directory outside git exit 1") and on a malformed record (D2: "`get` never
falls back past a broken record"); the branch paragraph covers the three printed values and the not-a-repository
case, not the exit-1 outcome, so this new failure mode reaches standard error with no stated next step for setup.
Proposed-edit: in D6 replace "A target that is not a git repository takes the committed install, unasked, and no
record is written (DL-011)." with "Where the first discovery line finds no git repository, `get` is not run: the
committed install is taken, unasked, and no record is written (DL-011). Any other non-zero exit of `get` (D3) stops
setup before any write, its standard error quoted in the report."

## Residuals

- C3 — At the first promotion after this change, `scripts/toolchain_manifest.py` (its `LAYOUT` row `src/payload/` to
  the project root) maps `src/payload/test/test_install_mode.py` to `test/test_install_mode.py`, and no `not_installed`
  entry of `config/toolchain.json` names it (each sibling payload test has its own entry, such as
  `src/payload/test/test_framework_settings.py`); `scripts/install_mode.py` maps with no manifest edit. The manifest is
  toolchain, so the entry, or the decision to install the suite, belongs to that promotion's `framework-update-*`
  branch, not to this change.

CLEAN
