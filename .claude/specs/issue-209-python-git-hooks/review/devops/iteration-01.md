# DevOps / IaC review: issue 209, design iteration 01 (whole artefact)

Checked and clean, one line each:

- IaC: no CDK app, AWS resource or deploy stage is touched.
- CI wiring: `installer-e2e` already collects `e2e_*.py` (`test/e2e_installer/pytest.ini`) on both runners under
  setup-python 3.10. `report` fails unless the whole matrix succeeded. No workflow edit is needed. `recording_venv`
  needs no index (ensurepip, `pip --no-index`).
- Existing e2e: the fixture git calls in `e2e_installer.py` carry `UpdateProject.identity`
  (`-c core.hooksPath=<no_hooks>`). That outranks the local value `install` and `apply` now write, so its commits
  still run no hook.
- Promotion here: the `toolchain_manifest.py` `LAYOUT` prefix row `src/payload/` maps `scripts/setup_hooks.py`. The
  template's exact row does nothing once the release lacks its source, so DL-012 holds.
- Rollback: `setup_hooks` is loaded with the engine's D9 siblings. An `apply` of a revert release that deletes
  `scripts/setup_hooks.py` therefore still completes, and the local `.githooks` serves both implementations.
- No human step: AC-5.1 to AC-5.3 are automated in the CI job.

### B1 — The lock-project migration is described and tested with an engine it does not run
Severity: B
Location: design.md § Operability "Release and promotion" (lock-project bullet); § Correctness Properties AC-4.3
Defect: An update from a release with the bash hooks runs that release's installed `scripts/framework_install.py apply`
  (`prompts/update.txt` step 5; `e2e_installer.py` docstring: "every call after install runs the project's own
  installed scripts/framework_install.py"), and that engine's `ApplyCommand.run` runs no setup step. So "Then it runs
  the setup step" is false for exactly this migration. The AC-4.3 property drives the checkout's `apply` and passes
  through a call the migration never makes. The clause "effective `core.hooksPath` resolves to `.githooks`" is
  delivered by update step 3 alone, and nothing tests it on that path.
Material-because: AC-4.3 — its `core.hooksPath` clause is not tested on the path that delivers it.
Proposed-edit: In the Operability lock bullet, replace "Then it runs the setup step." with "On the update from a
  release with the bash hooks, the `apply` that runs is that release's engine, which runs no setup step; step 3's
  `python <staging>/src/payload/scripts/setup_hooks.py` sets `core.hooksPath`. From the next update on, `apply` runs
  it as well." In the AC-4.3 property, replace "`apply` of a release with the checkout's hooks then leaves the
  template bytes in `.githooks/`, no `scripts/setup-hooks.sh`, and a listing that ends with `local .githooks`." with
  "In the update worktree, update step 3's command `python <checkout>/src/payload/scripts/setup_hooks.py` exits 0 and
  the listing then ends with `local .githooks`; `apply` of a release with the checkout's hooks then leaves the
  template bytes in `.githooks/` and no `scripts/setup-hooks.sh`."

### B2 — The E2E's foreign value is relative, so "the foreign hooks did not run" cannot fail
Severity: B
Location: design.md § Testing Strategy "Foreign value"; requirements.md AC-5.1
Defect: `foreign.gitconfig` sets `core.hooksPath` to `foreign-hooks/`. Git takes a relative value "as relative to the
  directory where the hooks are run" (git-scm git-config, `core.hooksPath`; the design's own `resolves` relies on
  this), which is `<clone>/foreign-hooks/`. That directory holds no hook, so no marker appears whether or not git
  chose the foreign value.
Material-because: AC-5.1 — the assertion "that the foreign hooks did not [run]" is not tested.
Proposed-edit: Replace "sets `core.hooksPath` to `foreign-hooks/`" with "sets `core.hooksPath` to the absolute path,
  in forward slashes, of the world's `foreign-hooks/` directory, which lies outside both clones".

### C1 — The Q001 consequence is missing from the rollout
Severity: C
Location: design.md § Operability "Release and promotion"
Defect: Q001 is still open. On a host where `python` is not a usable interpreter (`prompts/update.txt` step 9 names
  hosts "without `python`"), the update run cannot commit once the Python hooks are in its worktree. The gate also
  judges the hook runtime's PATH, not the venv-activated shell that commits run from (update.txt memory compile
  item 6 draws the same distinction).
Proposed-edit: Add to the bullet: "Until Q001 is answered, the release notes' `Operator action needed`
  (`docs/releasing.md`) names the hook interpreter: a host where it is not a usable interpreter cannot commit after
  the update."

### C2 — This repository's map names a missing file until promotion
Severity: C
Location: design.md § C6 `docs/forLLMConsumption.md`
Defect: This repository holds no `scripts/setup_hooks.py` until the promotion run installs it. A once-per-clone line
  that names the setup step therefore points at a missing file between merge and promotion.
Proposed-edit: Move the `docs/forLLMConsumption.md` bullet under "Two things stay as they are until the promotion run".

### C3 — UB-11's premise does not hold under the scoped temp directory
Severity: C
Location: requirements.md UB-11 (the parenthetical); design.md § Correctness Properties UB-11
Defect: `gate_scoped_temp.py` points TMPDIR, TEMP and TMP at `<tree>/tmp/os-temp`. As a result, the scratch project
  that `hooks.py` `selftest` creates with `tempfile.TemporaryDirectory()` lies inside the clone's work tree, and the
  gate judges, and may repair, the enclosing clone.
Proposed-edit: Restate the parenthetical as "(`hooks.py selftest` with a temp directory outside any work tree, as on
  the CI runners)".

### C4 — No recovery is named for a setup-step failure inside the engine
Severity: C
Location: design.md § C3 "Failure"
Defect: Once the files are written, a failed step blocks both re-runs. A second `install` is refused because the lock
  exists (`MESSAGE_LOCK_EXISTS`), and a second `apply` is refused because the worktree is no longer clean
  (`MESSAGE_NOT_CLEAN`).
Proposed-edit: Append to "Failure": "The written files stand; the remedy is `python scripts/setup_hooks.py` once the
  named cause is gone, never a second `install` or `apply`."

### C5 — The E2E's diagnostics in the job log are unstated
Severity: C
Location: design.md § Testing Strategy "End to end"
Defect: The design does not say what the job log shows when a judged command or the dispatcher fails.
Proposed-edit: Add: "A judged command or dispatcher run that does not give the expected result fails the row with its
  argv, exit status and both streams, as `e2e_installer.py` `Step.described` does."

### Residuals (C, ledger rows, not this change)
- C6: When sessions start at the same time in worktrees of one clone, the second writer meets `config.lock` and, per
  AC-2.2, prints NOT ENABLED although the first write took effect. The printed command is idempotent, so the cost is a
  false message.
- C7: The repair line and the failure line reach only the session context, with no `.hook-decisions/` entry. Many gates
  log through `ctx.log` (`gate_claim.py`), but the precedent `gate_scoped_temp.py` does not.

Counts: 0 A, 2 B, 7 C, 0 D.

NOT-CLEAN (0 A, 2 B)

Readiness: NOT-READY
