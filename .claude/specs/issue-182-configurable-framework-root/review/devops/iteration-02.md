# DevOps / IaC review — design iteration 02 (issue #182), delta 28b51c0..5321048

## Iteration-01 findings

- **O1 (B) — RESOLVED.** § Operability now reads "Rollout: a release, then `prompts/update.txt` (D6). Rollback: revert
  the promotion. An older release recognises only its own `LAUNCHER` (`hooks._is_launcher_hook`), so its
  `registration --local` neither removes nor replaces this release's entries; before it runs, delete this release's
  `--per-host` and `--no-commit` entries from `.claude/settings.local.json`". § Documentation to update gives the
  `MIGRATION.md` §8 bullet "after a rollback, remove this release's per-host and no-commit entries before the older
  `registration --local` runs". The cited facts hold in `src/hooks/hooks.py`: `_is_launcher_hook` tests
  `LAUNCHER in hook[FIELD_ARGS]`, and `_remove_marked_hooks` removes only what `_is_marked_hook` selects.
- **O2 (C) — RESOLVED.** The agreement-test row now ends "CI runs the module on Linux (`verify`); its Windows rows run
  in the local paired run on Windows, captured as evidence". `verify` installs `.[dev]`, and `hypothesis` is in
  `[project.optional-dependencies] dev`, so the new property runs there.
- **O3 (C) — RESOLVED.** The row reads "the accessor from either layout, as `test_delivery_gates.ACCESSOR_SOURCES`"
  (the tuple exists). The `templates/README.md` line reads "no new row and no new shipped script; the new hook-suite
  module ships with `src/hooks/`, and the next promotion gives `src/payload/test/test_memory_compile_root.py` a
  `not_installed` entry". That matches `scripts/toolchain_manifest.py`, which carries `not_installed` forward from
  the previous manifest; no pattern in `config/toolchain.json` names the file yet.
- **O4 (C) — RESOLVED, superseded.** DL-015 and the restated AC-3.3 make the launcher exit 1 with one line naming the
  record whether or not the target holds a dispatcher, so a companion target no longer fails silently.
- **O5 (C) — RESOLVED.** D5 now lists "remedy text built on `Host.hooks_dir` (`gate_no_sleep`'s `wait_for.py`), which
  stays relative".
- **O6 (D) — RESOLVED.** D6 now reads "items 6 and 8 of its § The memory compile … and its step 9 runs
  `registration --local`". `prompts/update.txt` § The memory compile item 6 ("The hooks are Python", the block) and
  item 8 ("Prove it", `registration --check`), and main-list step 9 (`registration --local`), are where it says.

## New findings

### O7 — The revert removes the rollback step from the installed `MIGRATION.md`
Severity: C
Location: design.md § Operability; § Documentation to update (`src/hooks/MIGRATION.md` §8)
Defect: `src/hooks/MIGRATION.md` installs as `.claude/hooks/MIGRATION.md` (`config/toolchain.json` `files`), so
reverting the promotion restores the older file without the new §8 sentence. The step has to run after the revert,
and the older selftest's remedy is a bare `registration --local`, so after the revert the installed docs no longer
say to delete the entries first.
Proposed-edit: in § Operability, replace "Rollback: revert the promotion." with "Rollback: revert the promotion,
taking the step below from this release's `MIGRATION.md` §8, which the revert replaces with the older file."

### O8 — The rollback names the local settings file without saying which checkout holds it
Severity: D
Location: design.md § Operability
Defect: "`.claude/settings.local.json`" does not say which checkout's file. For a linked worktree on macOS and Linux,
`registration --local` writes the main checkout's file (`hooklib.local_settings_file`, `_local_settings_root`).
Proposed-edit: "from the local settings file `registration --local` wrote (`hooklib.local_settings_file`: the main
checkout's `.claude/settings.local.json` for a linked worktree on macOS and Linux)".

### O9 — The end-to-end check's empty excludes file has no stated place
Severity: D
Location: design.md § End-to-end check, step 6
Defect: "`core.excludesFile=<an empty file>`" does not say where the file goes. Created inside the target, it would
be the untracked file the step reports. `e2e_installer.FixtureGit` puts its file beside the repositories, not in one.
Proposed-edit: "`core.excludesFile=<an empty file in tmp_path, outside the target>`".

## Checked, no finding

- New failure mode: `sys.exit('no usable framework root in '+f)` prints to standard error and exits 1. Per
  code.claude.com/docs/en/hooks, an exit other than 0 and 2 shows a "`<hook name> hook failed` notice" with the
  hook's stderr "under the notice", and "The action proceeds unless `onFailure: "block"`" is set. `onFailure`
  does not apply to `Stop`, so no event wedges a session. Every event names the record, so the failure is visible
  without a gate log. At rollout nothing can trigger it: no command writes a record (DL-006).
- Rollout ordering: the new `LAUNCHER` changes only when a record is present. Until step 9 re-registers a host, a
  previous-launcher per-host entry keeps starting the in-tree dispatcher (`PREVIOUS_LAUNCHERS`, unchanged since
  iteration 01).
- CI placement: `verify`'s `tests` leg (ubuntu-latest) runs `src/hooks/tests`, `src/payload/test` and `test`
  (`pyproject.toml` `testpaths`), which includes the agreement test and the new hook-suite module.
  `installer-e2e` runs `test/e2e_installer` on `ubuntu-latest` and `windows-latest` with `fail-fast: false` on
  `pull_request` and on `push` to main, and `report` fails unless it succeeded. The property's process-spawning
  examples follow the suite's `@settings(deadline=None, …)` precedent (`test/test_forge_support.py`).
- E2E step 3: `run_bounded` takes no `env`, so a direct `subprocess.run` with `CHILD_TIMEOUT_SECONDS` (120) is
  needed. `child_environment` removes `CHILD_ENVIRONMENT_REMOVED` (`CLAUDE_PROJECT_DIR`, `KIRO_PROJECT_DIR`,
  `PYTHONPATH`) and every `GIT_` variable, so the check is hermetic on both runners. It is fully automated and has
  no human step (`always-test-e2e.md`).
- Git hooks: the `LC_ALL=C` prefix scopes the locale to one `sed` and sets nothing global (`no-environment-vars.md`
  CLARIFICATION 2 shape). Windows runner temp paths, which include the 8.3 `~` form, are inside space through tilde.
- IaC/CDK: none involved.

Verdict: READY — CLEAN (0 A, 0 B)
A=0 B=0 C=1 D=2
