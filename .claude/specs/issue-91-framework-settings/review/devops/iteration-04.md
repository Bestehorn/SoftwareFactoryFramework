# Iteration 04 — VERIFY of the implemented diff

Scope: PR 151, head `42f3a5814206551015248d4dd16a0cab35c06791` against base `de87cc60dd4be099da0cbce332476021b7da3373`, `.claude/specs` excluded. Lens: deployment and operability.

## Lens areas

- **The toolchain is untouched: CLEAN.** `git diff <base> HEAD --name-only` over `config/toolchain.json scripts .claude/hooks .claude/rules .claude/agents .claude/commands .claude/docs CLAUDE.md .githooks .github/workflows test/test_instruction_corpus_budget.py` prints nothing.
- **`not_installed` covers the template: CLEAN.**
  - The `not_installed` entry `"templates/config/*"` in `config/toolchain.json` names `templates/config/framework.json.template`, because `toolchain_manifest.names` matches it with `fnmatch.fnmatchcase`.
  - At the next promotion, the LAYOUT row `src/payload/` → `` installs `scripts/framework_settings.py` beside the wrappers and hooks that import it.
  - The install of the test modules is the residual already recorded in § Residuals.
- **The CI templates change comments only (AC-7.6): CLEAN.**
  - Every changed line of `github-merge-steward.yml.template`, `github-steward-wake.yml.template` and `gitlab-delivery.gitlab-ci.yml.template` starts with `#`. No step, trigger, permission or `--config` argument changes.
  - Every steward job checks out the whole default branch: GitHub `tick`, the deploy job's guard, `verdict`, and GitLab `merge-steward` and `delivery-verdict`. So the `scripts/framework_settings.py` that `merge_steward.py` now imports at load is always there.
  - Every job passes `--token-stdin` or `--token-file`, so `gitlab_token` and its `git check-ignore` never run in CI.
- **CI runs the E2E check: CLEAN.**
  - The `tests` entry of `scripts/run_checks.py` runs `run_tests.py --workers auto --coverage --junit reports/junit.xml` with no path. Pytest therefore collects the `pyproject.toml` `testpaths`, which include `src/payload/test`.
  - The `verify` matrix in `.github/workflows/ci.yml` holds `tests`.
  - The three rows of `src/payload/test/test_framework_settings_e2e.py` use local bare repositories only. They need no token, no tracker and no human step.
  - Local run in the verify tree: `python scripts/run_tests.py src/payload/test/test_framework_settings_e2e.py test/test_framework_settings_texts.py test/test_framework_settings_readers.py test/test_layout.py` gave `92 passed`.
  - CI: run 51345209261 (ci #191) on the head SHA ended `completed` with conclusion `success`. The `report` job fails unless `verify`, `forge` and `forge-gitlab` all succeed.
- **The migration path runs without a person and can be run again: CLEAN.**
  - An agent can run every part of `prompts/update.txt` that this concerns: the opening clause of step 5, items 1 and 2 of `## Settings: config/framework.json (issue 91)`, and step 9. Step 9 runs the fast-forward, then `migrate`, then `registration --local`, then `selftest`, and names `python3` for hosts without `python`. Each part is a command or a file copy.
  - `framework_settings.migrate` is safe to run again:
    - With no old file it prints `nothing to migrate` and exits 0 (`test_migrate_without_old_files_is_a_no_op`).
    - A refusal of the strict read or of the invariant writes nothing (`test_migrate_refuses_an_unknown_key_and_changes_nothing`).
    - A failed read-back keeps both old files and exits 1 (`test_migrate_keeps_every_resolved_value_and_the_token`).
    - A run again after a partial write keeps the project file it finds (`_MigrationPlan.write_project` is false) and the token the token file holds (`moved` is None), so it ends in the same state.
    - A run again after a partial delete deletes only the old file that remains (`_delete_old_files` skips an absent one).
- **Rollback and the one-release fallback: CLEAN.**
  - Reading the legacy `config/delivery.json` is exercised by `test_deploy_guard_reads_a_legacy_delivery_json`, which passes.
  - The `forge-gitlab` job runs the product GitLab wrapper in a clone whose only settings file is a `config/gitlab.json` excluded by `.git/info/exclude` (`test/forge_gitlab/ephemeral.py` `prepare_clone`). It passed in run 51345209261, so the fallback to an ignored `config/gitlab.json` served live gitlab.com calls.
  - § Operability "Rollback" has not changed since iteration 2 (DO1-C3 applied).
- **New failure modes are observable: CLEAN.**
  - `_value_problems` and `_member_problems` write each problem as `<file>: <key>: ...`.
  - `main` logs each line of `SettingsError.details` and exits 1 with no traceback.
  - `merge_steward._read_delivery` passes the accessor's message into `ConfigError`, which is exit 2 in the steward's CI jobs.
  - `github_wrapper.steward_delegate` logs `<verb>: <message>` and exits 2. The GitLab wrapper turns the error into a `GitLabAPIError`.
  - The output of `migrate` names paths only, and `test_migrate_writes_the_token_owner_only_and_never_prints_it` asserts that no stream holds the token.
  - The hooks fail open without a record, as UB-3 and § Residuals state.

## Findings

None.

READY

CLEAN
