# DevOps / IaC review — verify iteration 01, the implemented diff (issue #169)

Reviewed at 932f43a (`git diff origin/main...HEAD`). The change has no IaC and no deploy stage, and it leaves
`.github/workflows/ci.yml` unchanged. Its runtime check is the existing `installer-e2e` job.

## The end-to-end check runs in CI: CLEAN

- **The job.** `installer-e2e` has the matrix `os: [ubuntu-latest, windows-latest]` and `fail-fast: false`. Its one
  step is `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`. `report` lists the job in `needs`
  and sets `status=1` unless `needs.installer-e2e.result` is `success`. `test/test_framework_install_ci_job.py` pins
  the command (`E2E_COMMAND`) and the verdict lines (`E2E_RESULT_EXPRESSION`).
- **Collection.** `scripts/run_tests.py` `build_command` passes the directory to `python -m pytest` with no `-c`,
  `--rootdir` or `--ignore`. So pytest takes `test/e2e_installer/pytest.ini` (`python_files = e2e_*.py`) as its
  configfile, and `e2e_adopt.py` matches. Its five rows are top-level `test_*` functions, with no skip, no xfail and no
  `__test__`. With that command, `evidence/wave-4-green.txt` shows `test\e2e_installer\e2e_adopt.py .....` and
  `29 passed`.
- **The real adoptee's path.** The project holds none of the engine rows' files.
  - `AdoptSequence.adopt` runs `adopt` with the export's entry script (`script=str(e2e.ENTRY_SCRIPT)`) from the root of
    a `framework-update-<YYYYMMDD>` worktree.
  - `AdoptSequence.update` then runs `plan` and `apply` at the same release on `framework-update-<tag>`, and
    `verify --offline` with the engine `apply` installed.
  - It uses git only: no network, no credential and no human step.
  - The file modes agree on both runners. The fixture releases and the hand install both write through
    `fx.write_bytes`, and no adopt layout row sets `executable`.
- **No CI run yet.** The branch is not pushed: `git rev-parse --verify origin/issue-169-adopt-into-lock` exits 1. So
  the Ubuntu leg has no run yet. The CI run on the pushed SHA is that evidence.

## Operability of adopt: CLEAN

- **Exit statuses.** `templates/docs/framework-adoption.md` § "When adopt stops" matches the module docstrings of
  `cli.py` and `framework_install.py`:
  - 22 for every refusal (`NewLockCommand.refusals`);
  - 1 for an `InstallerError` outside that tuple (settings and git);
  - 2 for usage.

  `test_adopt_refusals` has a case for each of D1 steps 1 to 10, and for `--group` and `--plan-only`.
- **A partial failure.** `AdoptCommand.write_adoption` judges every path with `target_on_disk` before the first
  write. A failure after the first write is a `WriteError` that names `config/framework.json` and each lock file
  written. The document's re-run paragraph says what to discard.
- **Rollback.** PR A is a normal pull request, and reverting its merge undoes it. § 6 "Undo" gives the order that
  iteration 02 verified against `RollbackCommand` and `held_lock`.
- **The `framework-verify` residual.** It holds for every release tag:
  `git grep framework-verify v2026.12.26 -- src/payload/scripts/run_checks.py templates/` finds nothing. So in a
  project at any released version, PR A's CI never runs `verify` without an engine.

## The update path from the adopted lock: CLEAN

- **Both readers.** `commands.merge_bases` (`apply`) and `VerifyCommand.release_report` (`verify`) both apply
  `with_bases` to the lock's release before `overlaid`. An unreadable base drops its file, which makes it a conflict
  for `merged_content` and `release differs` for `check_release`, as the document's § 5 says. `apply` reads the marker
  at step 5, before `prompts/update.txt` step 7 rewrites it.
- **UB-1.** With empty `bases`, `with_bases` reads no marker, and `IsolatedGit.read_objects(names=[])` returns `[]`
  without starting a process. So a lock without bases runs `apply` and `verify` as it did before.
- **AC-5.** `UpdatePlan.new_lock` writes no `bases`. The e2e's `applied_lock_failures` asserts that the lock `apply`
  wrote has no `bases` member.

## Findings

### C1 — No automated check covers the undo after adoption
Severity: C
Location: design.md § D6 ("rolling back a first update at a later release restores the adopted lock with its
`bases`"); `templates/docs/framework-adoption.md` § 6 "Undo"
Defect: No test runs `rollback --merge` of a first update from an adopted lock, or the revert of PR A after it.
`test_framework_installer_adoption.py` has no rollback case, and `e2e_adopt.py` merges PR A with `--ff-only` and stops
at `verify --offline`. D6's claim rests only on reading the code (`UpdateMerge.held_lock` is `dataclasses.replace` of
the parent lock).
Proposed-edit: none in this change, because the undo is not an acceptance criterion of the ask. Record one line under
Residuals and one findings-ledger row: "installer adopt undo | rollback of a first update from an adopted lock is not
under test | issue-169 review/devops/verify-iteration-01.md C1 | not an acceptance criterion of #169 | open".

CLEAN
Verdict: READY
