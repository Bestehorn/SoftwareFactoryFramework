# Iteration 04 — VERIFY of the implemented diff

Standards lane. PR 151, head 42f3a5814206551015248d4dd16a0cab35c06791 against base
de87cc60dd4be099da0cbce332476021b7da3373, the diff outside `.claude/specs`.

Verdict: READY

### ST4-C1 — `TokenMissingError` is missing from design D1, and its name hides its base
Severity: C
Location: src/payload/scripts/framework_settings.py § `TokenMissingError`; design.md § D1 (the public surface and
"`SettingsError` is the only exception class")
Rule: post-activity.md rule 4 (flag deviations between docs and implementation); coding-standards.md rule 9 (the
inheritance hierarchy must be visible from class names). Conformance with rule 9 is ambiguous here.
Evidence: `class TokenMissingError(SettingsError)` is raised by `gitlab_token` and caught by `_token_or_none`, which
`migrate` and `_verify_read_back` use. These three sites are its only references. D1 lists `SettingsError` alone and
calls it the only exception class, and the decision log has no entry for the subclass. Rule 6 holds: the subclass sits
under the base and inherits `details=None`. Every reader catches `SettingsError`, so behaviour is unchanged. The
sibling pattern names the base in a subclass's name: `gitlab_api/errors.py` derives `GitLabProjectRefusedError` from
`GitLabAPIError`.
Remedy: In design.md § D1, replace "`SettingsError` is the only exception class." with "`SettingsError` is the base of
every exception the module raises. Its one subclass, `TokenMissingError` (no source holds a GitLab token), is what
`migrate` reads as 'no token'." The orchestrator may also rename the class to `SettingsTokenMissingError` at its three
sites. Only `framework_settings.py` holds them.

## Conformance checked (no finding)

- Toolchain: `git diff --name-only <base> HEAD -- scripts .claude CLAUDE.md .githooks .github config/toolchain.json
  test/test_instruction_corpus_budget.py` lists only `.claude/specs/issue-91-framework-settings/` files. The four
  commit messages carry no attribution trailer. No branch or file name holds a forbidden word.
- Lint: `python -m ruff check` on every changed Python file prints "All checks passed!". `ruff format --check`
  prints "18 files already formatted".
- Tests: `python scripts/run_tests.py` on the readers, texts, layout, mypy-baseline, corpus-budget,
  `test_framework_settings.py`, `_e2e.py`, `test_delivery_gates.py` and `test_wrapper_delivery.py` modules gives
  `350 passed`.
- Standard library and 3.9: the accessor imports stdlib only, and `test_the_accessor_imports_only_the_standard_library`
  passes. No shipped changed module uses a 3.10-only name (`stdlib_module_names`, `pairwise`, `match`, `strict=`).
  No dataclass or NamedTuple is in the accessor: `Key`, `Settings`, `_Source` and the rest are `__slots__` classes, so
  the module loads unregistered. `hooklib._settings_module` loads it by path with no `sys.modules` entry and caches
  loaded modules only (ST-B3 as resolved). `delivery_settings` fails open inside one `except Exception: # noqa:
  BLE001`.
- Coding standards: JSON members go through constants (`COMMENT_MEMBER`, `TOKEN_MEMBER`, `FIELD_*`, `NAMESPACE_*`,
  `KEY_*`), and the readers use them too: `gitlab_wrapper._load_config` builds its mapping from transport `FIELD_*`.
  Every new function is keyword-only. Every new call site of the accessor, `delivery_settings`, `steward_delegate`
  and the test helpers names its arguments. A grep of `accessor.<fn>(` without `=` in `test_framework_settings.py`
  finds nothing. Errors are `SettingsError(message, details=None)`, translated to `GitLabAPIError(message=...)` and
  `ConfigError` at the reader boundaries, with no sentinel returns. The CLI logs errors and writes its data to
  stdout through `_emit`, as `github_api/commands/_common.print_line` and `gitlab_api/commands/_common.print_json` do.
  Files are handled through `pathlib`, with `os.replace`/`os.fsync` only for the atomic write.
- Reuse: `merge_steward.STEWARD_DEFAULTS` is `defaults_under(prefix=PREFIX_STEWARD)`, `GIT_LOCAL_ENV` and
  `isolated_git_env` are bound from the accessor, and `CONFIG_PATH = ROOT / framework_settings.PROJECT_FILE` (ST-D3 as
  proposed). The steward keeping its own `MERGE_MODES`/`VERIFICATION_MODES`/`HOSTS` is what design D2 states. The
  literal `steward["train_prefix"]` in `_refuse_steward_shapes` follows that file's 23 existing accesses.
- File organization and dependencies: the new Python sits in `src/payload/scripts/`, `src/payload/test/` and
  `test/`. `templates/config/framework.json.template` is JSON. `pyproject.toml` is untouched. No added diff line sets
  an environment variable. The module-level `NO_HOOKS = tempfile.mkdtemp(...)` mirrors `test_merge_steward.py`.
  `docs/forLLMConsumption.md` names the accessor.

## Residuals

None.

CLEAN
