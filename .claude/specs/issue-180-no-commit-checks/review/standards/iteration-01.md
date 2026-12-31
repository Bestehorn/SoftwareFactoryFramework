# Standards review — iteration 01 (design)

Lane: standards. Subject: `requirements.md`, `design.md`, `decisions/decision-log.md` of issue #180.

### B1 — The profile-agreement test imports an undeclared third-party package
Severity: B
Location: design § Test plan § `test/test_check_profile_agreement.py`, `test_the_framework_ruff_settings_are_the_hooks_profile` (AC-3.2)
Defect: on CI's Python (`.github/workflows/ci.yml`, `python-version: '3.10'`) the test imports `tomli`. The root
`pyproject.toml` `[project.optional-dependencies].dev` does not declare it. The design relies on it arriving as a
dependency of pytest ("`tomli` below Python 3.11, where pytest depends on it"), so the suite depends on a package the
project never declares or flags. The repository already settled this case without a parser: `test/test_mypy_baseline.py`
reads its TOML as plain text, split into tables at each header line (`split_tables`, `normalised_header`), because "the
CI Python (3.10) has no `tomllib`".
Material-because: unmaintainable-by-rule `.claude/rules/dependencies.md` ("Review `pyproject.toml` for needed changes …
Dev tools -> `[project.optional-dependencies.dev]`"; "Flag every dependency change explicitly"); `design-principles.md`
("Use established patterns").
Proposed-edit: restate the bullet as follows: "the pairs of `FRAMEWORK_RUFF_SETTINGS` equal the `KEY = VALUE` lines of
`src/hooks/ruff.toml`, read as plain text and split into tables at each header line as `test/test_mypy_baseline.py`
`split_tables` does, each key prefixed with its table (`lint.`, `lint.mccabe.`, `lint.isort.`), comments and blank lines
dropped". Delete the clause "with `tomllib`, or `tomli` below Python 3.11, where pytest depends on it (…)". Restate
`test_the_framework_bandit_skips_are_the_framework_skips` the same way, reading the `skips` line of `[tool.bandit]`.

### B2 — The E2E child environment re-implements the established helper and diverges from it
Severity: B
Location: design § Test plan § End-to-end — `src/payload/test/test_run_checks_no_commit_e2e.py` (AC-1.2, AC-5.1; DL-009)
Defect: "Every child runs with this process's environment minus every `GIT_` variable" restates in new words a helper
the payload suite already has. `src/payload/test/test_framework_update_check_e2e.py` `child_environment()` removes every
`GIT_` variable and also `CHILD_ENVIRONMENT_REMOVED` (`CLAUDE_PROJECT_DIR`, `KIRO_PROJECT_DIR`, `PYTHONPATH`).
`run_bounded` passes the result as the child's `env=`, and `test/e2e_installer/e2e_installer.py` loads that module by
path to reuse it. The design already reuses `FixtureGit` for the git options but specifies a second, narrower
environment, so the new E2E keeps `PYTHONPATH` and the project-dir variables that the existing E2E removes. The text also
does not say that the `HOME` and `USERPROFILE` override is only the child's `env=` mapping, never a change to `os.environ`.
Material-because: unmaintainable-by-rule `.claude/rules/design-principles.md` ("reuse before adding new abstractions";
"Use established patterns"); `.claude/rules/no-environment-vars.md` (no environment variable that outlives one
invocation).
Proposed-edit: replace the sentence with: "Every child runs with `child_environment()` of
`src/payload/test/test_framework_update_check_e2e.py`, loaded by path as `test/e2e_installer/e2e_installer.py` loads it,
with `HOME` and `USERPROFILE` added naming a directory under `tmp_path`. The mapping is passed as that child's `env=`, and
`os.environ` is never changed." Keep the rest of the paragraph (the `suite_semaphore` `default_lock_dir` reasoning).

### C1 — No exception class is named for the run_checks refusals
Severity: C
Location: design § D3 (last sentence); § Error handling, rows "a configuration file of D3 exists and cannot be read" and
"its import raises anything else"
Defect: the design gives the message and exit code for each refusal but not the error that carries it to `main`. The
module's convention is a custom exception with `details`, which `main` catches and logs (`framework_settings.FrameworkRootError`,
whose `details` `run_checks.main` logs). Coding standards 5 and 6 require errors as exceptions with `details=None`,
grouped under a base.
Material-because: unmaintainable-by-rule `.claude/rules/coding-standards.md` (rules 5 and 6). It is graded C because the
table can be read as describing only the observable behaviour.
Proposed-edit: add to § Error handling one sentence: "`install_state` raises one named error with `details` for every
refusal row, and `main` catches it and logs each of its `details`, as it does for `FrameworkRootError`."

### C2 — The channel for the new standard-error lines is unstated
Severity: C
Location: design § D1 step 2; § D6 (the coverage note); § Error handling
Defect: "one line on standard error" does not say whether the line goes through `run_checks`'s module `logger`, as
`main`'s existing refusals do, or through `print(..., file=sys.stderr)` and `sys.exit(message)`, which `run_tests.py`
uses today (`reject_failfast`, `require_pytest`). Both conventions exist, so this is not a violation.
Material-because: unmaintainable-by-rule `.claude/rules/coding-standards.md` rule 3 ("Logging, not print"). Graded C,
because `run_tests.py`'s existing convention is the other one.
Proposed-edit: in D1, state "through `run_checks`'s `logger`; in `run_tests.py`, as `require_pytest` reports, through
`sys.exit` or standard error".

### C3 — The pip command names `bandit` where the project's convention is `bandit[toml]`
Severity: C
Location: design § D8, `PIP_PACKAGES` and the Part 4 row "`python -m pip install ruff mypy bandit detect-secrets pytest
pytest-xdist`" (AC-7.1, AC-7.2)
Defect: the target half passes `-c pyproject.toml` when the target declares `tool.bandit` (D3). bandit's
`bandit/core/config.py` `BanditConfig.__init__` reads TOML through `tomllib`, else `tomli`, and otherwise raises "toml
parser not available, reinstall with toml extra". The root `pyproject.toml` declares `bandit[toml]`. The full Part 4
command works on Python 3.10, because pytest and mypy bring `tomli` in. A SKIP reason that names bandit alone does not
work in a venv that lacks both.
Material-because: wrong-behaviour (the bandit check errors in a venv with neither pytest nor mypy). Graded C, because
the Part 4 command installs them.
Proposed-edit: name `bandit[toml]` in D8's Part 4 row and as `PIP_PACKAGES`' package for `bandit`.

## Conformance checked and found clean

- Keyword-only signatures for every new function (`install_state`, `hidden_paths`, `build_command`, `require_pytest`).
- `install_mode` is imported through the `sys.path` insertion that `run_checks.py` uses for `framework_settings`, which
  is not a relative import.
- `pathlib`, and Python 3.9 compatibility: D3's header-only scan exists because the stdlib before Python 3.11 has no TOML
  parser.
- No JSON field literal is introduced.
- The mode comes from the record file and the profile from module constants, never from an environment variable.
- `run_tests.py` keeps its bounded workers, `REPORT_ARGS`, `reject_failfast` and `needs_slot` (UB-2, D6).
- Only product, `test/` and `docs/` files change, and no `config/toolchain.json` path does.
- No `layout.json` row is owed: the new `src/payload/test/` modules are not shipped rows, and
  `test/test_framework_install_layout.py` is unchanged.
- The Files list holds `prompts/setup-claude.txt` and `test/test_install_mode_texts.py`.
- The E2E name follows the `*_e2e.py` convention.
- The spec has no line numbers, and its artefacts are under the M caps.

## Verdict

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY (A+B = 2)
