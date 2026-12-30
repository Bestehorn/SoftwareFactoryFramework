# DevOps / operability review — design iteration 01 (issue #181)

Not applicable: IaC, AWS and a deploy stage (the change ships as a release and its promotion). The E2E check has no
human step and is run by `.github/workflows/ci.yml` job `verify` (`runs-on: ubuntu-latest`, matrix group `tests`,
`scripts/run_checks.py --group tests`; `pyproject.toml` `testpaths` holds `src/hooks/tests`). No shipped script or CI
template reads the exit codes of `selftest` or `--check` (`src/payload/scripts`, `templates/ci`); only prompt texts
name them. Mixed fleet: the local settings file is per machine, so release skew meets only through the tracked
`settings.json` (UB-1); per-machine skew is O2 and O4(b).

### O1 — Setup Part 12.1's zero-failure self-test fails in its written order; Operability names one changed verdict
Severity: B
Location: design.md § Operability; § D5
Defect: `prompts/setup-claude.txt` Part 12.1 runs `registration --local` then `selftest` and requires "The suite and
the self-test must both report zero failures" before Part 12.2 pastes the block into a `.claude/settings.json` that
holds only Part 5.1's permissions. Today that run exits 0 with one WARN on both host kinds (`_hooks_start_line`
passes a `python` host without reading a file; `per_host_check` passes the `python3` host's fresh per-host record).
Under D4 it FAILs on both ("Nothing registers"; "Local drift" for the per-host hook), and the report's remedy is the
`--no-commit` command, which an agent following it writes into a committed setup (removed again only by Part 12.2's
plain `registration --local`). § Operability lists only the `python` case and no operator text the change
invalidates.
Material-because: regression — a documented operator path that passes today (setup Part 12.1's acceptance, followed
in its written order) fails after the change, and the design does not record it.
Proposed-edit: in § Operability replace the bullet "The one verdict that changes for an existing install: …" with
"Verdicts that change where `.claude/settings.json` holds no framework entry: `selftest` FAILs `LABEL_HOOKS_START`
on a `python` host, and on a `python3` host whose local file holds only the per-host record, where today both pass
with one WARN; `--check` exits as the Local rows of the D3 table. `prompts/setup-claude.txt` Part 12.1 runs the
self-test before Part 12.2's paste." Add to § D5: "`prompts/setup-claude.txt` Part 12.1: 'The suite and the
self-test must both report zero failures.' becomes 'The suite must report zero failures, and the self-test does once
Part 12.2's block is pasted.'" (If the conductor keeps the prompts out of this change, the same sentence goes to
`## Residuals`, routed to #177.)

### O2 — The Rollback line holds only on this release
Severity: B
Location: design.md § Operability, "Rollback"
Defect: "plain `registration --local` removes the no-commit form" is true of this release only. An older release's
`_remove_per_host_hooks` removes only hooks ending with `PER_HOST_MARKER` (`_is_per_host_hook`), its
`per_host_check` and `registration_check` read no no-commit hook, and its `main` still dispatches one: it strips
only `PER_HOST_MARKER`, then dispatches `argv[1]`. An operator who installs the older release first and then runs
plain `registration --local` on a `python3` host is left with a no-commit hook and a per-host hook for each event.
That is the state DL-003 calls drift. The older `selftest` passes it, and the older `--check` does not name it,
reporting only the absent `settings.json`.
Material-because: wrong-behaviour — the rollback as written leaves each event with two launcher hooks, and no check
of the rolled-back release reports them.
Proposed-edit: replace "Rollback: plain `registration --local` removes the no-commit form." with "Rollback: run plain
`registration --local` with this release before an older one is installed; it removes the no-commit form. An older
release's `registration --local` keeps no-commit hooks, its checks do not read them and its dispatcher still runs
them, so after a downgrade they are removed from the local settings file by hand."

### O3 — The Windows branch of E2E step 4 never runs in the pipeline
Severity: C
Location: design.md § Residuals, the `verify (tests)` bullet
Defect: The residual is accurate: `verify` is `ubuntu-latest` only, and the one Windows leg of `ci.yml` is
`installer-e2e` (`test/e2e_installer`). But it does not say what covers AC-4.1's Windows clause in CI.
Proposed-edit: append to that residual: "In CI the Windows clause of AC-4.1 rests on
`test_the_check_judges_the_full_local_registration` run with `hooks.lib.local_settings_file` patched to return the
worktree's own file."

### O4 — Two hand-offs to #177 that the residuals do not name
Severity: C
Location: design.md § Residuals, the `prompts/setup-claude.txt` / `prompts/update.txt` bullet
Defect: (a) `prompts/update.txt` step 9 has every machine run plain `registration --local`, which under D2 removes a
no-commit registration. On a `python` host the install is then unregistered until `--no-commit` runs again, and
the self-test that follows FAILs (AC-4.2). (b) An older release reads `registration --local --no-commit` as plain
`--local`, because `_registration_command` tests only `--check` and `--local`, and exits 0 having written no full
form. Its `--check` then exits 2 on the absent `settings.json`.
Proposed-edit: append to that residual: "#177's no-commit texts replace update step 9's plain `registration --local`
with `--no-commit`, and follow `--no-commit` with `--check` exit 0, which an older release that ignores `--no-commit`
fails with exit 2."

NOT-CLEAN (0 A, 2 B)
