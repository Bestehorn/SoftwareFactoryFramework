# Design review — devops lane — iteration 01 (issue #178, commit 070620f)

No CDK or AWS resource is touched; nothing to synth or diff.

CI wiring has no finding. `e2e_worktree_install.py` matches `test/e2e_installer/pytest.ini` `python_files = e2e_*.py`, and T7 keeps it matching. The `installer-e2e` job (matrix `ubuntu-latest`, `windows-latest`, `fail-fast: false`) runs `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`, which `test/test_framework_install_ci_job.py` pins as `E2E_COMMAND`. The `report` job already fails on a non-success `installer-e2e`. No workflow edit, credential, network or person is needed: `child_environment` drops `CLAUDE_PROJECT_DIR` and every `GIT_` variable.

The fixture's preconditions hold:
- `install_mode.py` imports only `framework_settings`, `framework_update_check` and `suite_semaphore`, the three scripts the fixture copies beside it.
- `selftest`'s local judgement reads the main checkout's file on Linux and the worktree's on Windows (`hooklib._local_settings_root`), which is what E4 and E5 rely on.
- With no root record, `hooks.LAUNCHER` reaches `<CLAUDE_PROJECT_DIR>/.claude/hooks/hooks.py` through the worktree's `gitdir:` and `commondir` files. So E2 exits 0, and E6 is the block `selftest` asserts (exit 2, "forbidden").
- `hypothesis` is in `pyproject.toml` `[dev]`.

Observability has no finding. The exit codes are the module's (0, 1, 2), each reason is one `worktree-install:` standard-error line naming its path, and D7 quotes standard error on the issue.

Rollback has no finding:
- A failed step: D5 judges every destination before writing anything, and `_undo` reverses its own writes. The flow then removes the worktree, using `--force` only for a killed step's temporary file.
- A bad release: the step is shipped as one release. `src/payload/scripts/framework_installer/layout.json` installs `scripts/install_mode.py` in the same update as the commands, so the verb and the texts that call it arrive and roll back together.

Toolchain promotion has no finding beyond C2. `scripts/install_mode.py` is in neither release v2026.12.26 (`git ls-tree`) nor `config/toolchain.json`. At the next promotion, `scripts/toolchain_manifest.py` `LAYOUT` row `("src/payload/", "")` adds it with no hand edit. Nothing under `.github/workflows/`, `templates/ci/` or the toolchain is written (§ Files). D10's map edit has room under the map's cap.

### C1 — D6 calls documented git behaviour unquoted
Severity: C
Location: design.md § D6 "Teardown: a plain `git worktree remove`, no verb"
Defect: D6 says "That anchored entries anchor at each linked worktree's top is not quoted in git's documentation". git-scm.com/docs/gitignore does state it: "Patterns read from exclude sources that are outside the working tree, such as $GIT_COMMON_DIR/info/exclude and core.excludesFile, are treated as if they are specified at the root of the working tree, i.e. a leading "/" in such patterns anchors the match at the root of the repository."
Proposed-edit: replace that sentence with: "Patterns of `$GIT_COMMON_DIR/info/exclude` \"are treated as if they are specified at the root of the working tree, i.e. a leading \"/\" in such patterns anchors the match at the root of the repository\" (git-scm.com/docs/gitignore); the end-to-end check asserts it for a linked worktree."

### C2 — The manifest step will install the new unit test into this repository's `test/` (Residual)
Severity: C
Location: design.md § Files "Not written: ... any toolchain path"; § Residuals
Defect: The statement is correct for this change. At promotion, though, `toolchain_manifest.py` `installed_files` refuses only unmapped sources. `LAYOUT` maps `src/payload/test/test_install_mode_worktree.py` to `test/test_install_mode_worktree.py`, and it maps its siblings `test_install_mode.py` and `test_install_mode_companion.py` the same way (v2026.12.26 has neither). Each becomes a toolchain file unless the promoter names it under `not_installed`, as `config/toolchain.json` already names `src/payload/test/test_framework_settings.py` and the other product tests.
Proposed-edit: add to Residuals: "The promotion that first carries this change maps `src/payload/test/test_install_mode*.py` into `test/` (`scripts/toolchain_manifest.py` `LAYOUT`). Naming them under `not_installed` is a promotion step (`prompts/update.txt`), not this change's."

### C3 — A refusal that does not depend on the issue repeats for every issue the loop selects (Residual)
Severity: C
Location: design.md § D7 the failure path; § Error handling R1 to R9; requirements.md AC-4.2
Defect: Every refusal R1 to R9 depends on the main checkout or on `origin/<main>`, not on the issue. After an escalation, `issue-work-orchestrator.md` `# Escalation` says to "continue with everything that does not depend on the answer, including other workable issues". So under `/auto-work` each next issue's PREPARE claims it, adds the worktree, hits the same refusal, removes the worktree and escalates again with the same standard error. Stopping selection after such a refusal would be a mechanism the ask does not call for.
Proposed-edit: add to Residuals: "A step refusal caused by the main checkout or the trunk recurs for every issue the orchestrator selects next, each escalated on its own issue: a findings-ledger row."

Verdict: READY (0 A, 0 B)

CLEAN
