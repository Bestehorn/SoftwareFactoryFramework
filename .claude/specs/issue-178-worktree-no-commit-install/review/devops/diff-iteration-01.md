# Diff review — devops lane — VERIFY iteration 01 (origin/main 397ac99...HEAD 3347aab, issue #178)

Scope: the implemented diff, excluding `.claude/specs`. `git diff --name-only origin/main...HEAD` over `.github`,
`templates`, `config`, `scripts`, `.claude/hooks`, `.githooks` and `cdk` lists nothing. No CI file, no toolchain file and
no AWS resource is touched, so there is nothing to synth or diff. `git diff --name-only e9720d7 3347aab` lists only three
spec files, so the code at HEAD is the code CI run 53108784789 verified.

## Lens items checked (no finding)

- **The job runs the check on both legs with no workflow edit.** The `installer-e2e` job in `.github/workflows/ci.yml`
  has the matrix `os: [ubuntu-latest, windows-latest]` and `fail-fast: false`, and runs
  `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`. The file `test/e2e_installer/pytest.ini`
  has `python_files = e2e_*.py`, so it collects the new module with no edit. `evidence/ci-verdict.txt` quotes both
  legs of run 53108784789 on e9720d7: `test/e2e_installer/e2e_worktree_install.py .....` and
  `53 passed` on each. The `report` job fails unless `needs.installer-e2e.result` is `success`.
- **The subprocesses are bounded.** `run_child` passes `timeout=` on every child and turns `TimeoutExpired` into an
  assertion that names the argv and the working directory. The fixture's git calls use `GIT_TIMEOUT_SECONDS`, which is
  60. The other children use `CHILD_TIMEOUT_SECONDS`, which is 120. Both self-tests use `SELFTEST_TIMEOUT_SECONDS`,
  which is 300. Each child runs with no shell. The product step's git calls (`_working_trees`, `_tracked` and
  `_unignored`) all go through `install_mode.run_git`, which `framework_settings.GIT_TIMEOUT_SECONDS` bounds and which
  never raises on a timeout. The unit file's own git helper passes `timeout=CHILD_TIMEOUT_SECONDS`. Measured wall time
  in CI: 123.08 s on Windows and 36.97 s on Ubuntu.
- **A failure is visible and names the failing path.** Three places report it:
  - A row that fails quotes `Step.described()`: the argv, the working directory, the exit code and both streams.
  - The product's refusals and place failures are `worktree-install:` lines that name the path, logged one per line
    on standard error by `install_mode.main`, exit 1.
  - `scripts/run_tests.py` adds `-ra --tb=short` itself, so `-o addopts=` does not remove the short summary.

  `evidence/verify/mutant-02-42-e2e.txt` shows a real failing run: it names every changed path and lists three
  `FAILED` rows. In the flows (`work-issue.md` Step 3 and orchestrator `## PREPARE` step 2), a non-zero `get` or step
  means no further command, removal of the worktree and its branch, and one escalation that quotes standard error on
  the issue.
- **The change rolls back.** It is additive. The subcommand is new, and the flow step runs only when `get` prints
  `no-commit`. `committed` and `not-installed` take no step. The step writes nothing in the git common directory, and
  E7 checks this on both legs by comparing the UB-3 records and the local `core.hooksPath` before and after. Every
  carried path is excluded, and E7 shows that a plain `git worktree remove` exits 0 and leaves no directory. So a
  revert of the merge leaves no record behind, and an existing worktree that holds copies still removes plainly.
- **The toolchain arrives in order.** `config/toolchain.json` (release v2026.12.26) lists no `scripts/install_mode.py`,
  and `git ls-tree refs/tags/v2026.12.26 -- src/payload/scripts/install_mode.py` is empty. The `not_installed` section
  does not name it. So the next promotion's `toolchain_manifest.py` derivation maps it under LAYOUT `src/payload/`,
  and it arrives in this repository together with the flow texts that call it. In this clone, the product
  `install_mode.py get` prints `committed` (exit 0), so the step is not taken here after promotion. In a target,
  Part 5.3 installs `scripts/install_mode.py` in every mode, beside the flow texts of the same release.

## Findings

None.

## Residuals

None new. The recurring-refusal and minimum-git rows this change routes are already in `docs/findings-ledger.md`.

CLEAN
