# Standards review — verify iteration 01 (implementation)

Lane: standards. Subject: `git diff origin/main...4b2e174 -- . ':!.claude/specs'`, every file read at 4b2e174.

## Findings

### B1 — `hidden_paths` applies a containment rule that the spec says it lacks, and no decision records it
Severity: B
Location: `src/payload/scripts/install_mode.py` `_is_under`, `_resolved` and `hidden_paths`; design.md § D2, third
bullet; requirements.md § Residuals, "Hidden paths"
Defect: `_is_under` drops an existing entry whose resolved path is not strictly below the resolved root (`/..`,
`/a/../..`, `//x`, a link that resolves outside), and `_resolved` raises `InstallModeError` for a path that cannot be
resolved. D2 keeps "an existing file or directory under `clone.root`", and § Residuals says "D2 keeps `..`, symbolic
links". No entry from DL-001 to DL-016 records the choice, and tasks.md does not name it. The code arrived in fdb4095.
Material-because: unmaintainable-by-rule `.claude/rules/post-activity.md` item 4, because a deviation between the docs
and the implementation is left unflagged. Also `.claude/rules/agent-state-convention.md` §2 rule 4: a design choice
between alternatives owes an entry. The residual, and the ledger row that points to it ("D2 keeps .., links"), now
misstate what ships.
Proposed-edit: keep the code, whose module docstring already states the rule, and restate the text:
- design § D2, third bullet: "it drops the leading `/` and one trailing `/`, and keeps the rest where it is not empty,
  has no drive or root of its own, and names an existing file or directory whose resolved path lies strictly below the
  resolved `clone.root`; a path that cannot be resolved raises `InstallModeError`;"
- requirements § Residuals, "Hidden paths": "D2 keeps `..` and symbolic links that resolve below the root, `,` and
  trailing spaces; …" (the rest unchanged);
- append DL-017. Decision: an entry is a hidden path only where it resolves strictly below the root. Alternative: keep
  `..` and outward links, as the residual stated. Evidence: `install_mode.py` `_is_under`.

Once the residual is restated, the ledger row is again a valid pointer. The other fix is to delete `_resolved` and the
`base in … .parents` test from `_is_under`, so that D2 and the residual hold as they are written. That also clears the
finding.

### C1 — no test reaches the containment rule
Severity: C
Location: `src/payload/test/test_install_mode.py` § "AC-2.3 (issue #180, design D2): the hidden paths"
Defect: the property's `CANDIDATE_PATHS` hold no `..`, no `//` and no link, and no example has one either, so
`_is_under` never returns `False` for an existing path and `_resolved` never raises. A Grep of the changed tests for
`/..`, `symlink`, `_is_under` and `cannot be resolved` finds nothing.
Material-because: an untested branch of shipped code. Test coverage is the test-architect's lane, so this is noted in
one sentence.
Proposed-edit: if B1 keeps the code, add one example. Over a root that holds `inside`, an exclude file
`/..\n/inside\n` gives `("inside",)`.

### D1 — design D1 step 1 is written two ways
Severity: D
Location: `run_checks.py` `install_state`; `run_tests.py` `install_mode_module`
Defect: `run_checks.py` imports inline (`import install_mode` inside a `try`). `run_tests.py` imports through
`install_mode_module()` with `importlib.import_module(name=INSTALL_MODE_MODULE)`. The step and its refusals are the
same in both scripts.
Proposed-edit: use one shape in both scripts, for example an `install_mode_module()` in `run_checks.py`.

### D2 — the check names are spelled two ways in `run_checks.py`
Severity: D
Location: `run_checks.py` `inventory` (its committed rows), `RELAYED_REPORTS` and `FILE_LIST_FIXED_ARGS`
Defect: the committed rows keep the literals `"ruff-check"`, `"bandit"` and `"detect-secrets"`. The two dicts those
rows are looked up in are now keyed by the `CHECK_*` constants of the same value.
Proposed-edit: use `CHECK_RUFF_CHECK`, `CHECK_RUFF_FORMAT`, `CHECK_MYPY`, `CHECK_BANDIT` and `CHECK_DETECT_SECRETS`
in the committed rows.

### D3 — the reason helper is public in one module and private in the others
Severity: D
Location: `run_checks.py` `os_reason`
Defect: `install_mode.py` and `framework_settings.py` each keep this three-line helper private, as `_reason`.
Proposed-edit: rename it `_reason`.

### D4 — the module's message prefix is not used
Severity: D
Location: `run_tests.py` `missing_pytest_message`
Defect: it hard-codes `"run_tests: "`, but the module now defines `MESSAGE_PREFIX`.
Proposed-edit: open the message with `f"{MESSAGE_PREFIX}pytest is not installed …"`.

## Checked, no finding

- **coding-standards.md:**
  - No JSON is read through a literal key. The e2e baseline uses `FIELD_*` constants, and the remaining subscripts are
    regex groups.
  - Imports are absolute: `import install_mode` from the script's own directory, as `framework_settings` is imported.
  - New output follows each file's existing convention. `run_checks.py` prints its report lines (`--- ERROR`, the
    skipped sentence), as `invoke` and `emit_summary` do. `run_tests.py` writes its diagnostics through
    `logger.warning`.
  - Every new call to a Python-level function names its arguments. The positional calls are builtins and C methods,
    `logger` %-arguments, and a `glob`, which the module already writes that way (`summarize_from`).
  - `InstallStateError(message, details=None)` has the same shape as `SettingsError` and `InstallModeError`.
  - Filesystem code uses `pathlib` (`PurePosixPath`, `rglob(pattern=)`), plus `shutil.copyfile(src=, dst=)`.
  - The code stays Python 3.9: both scripts have `from __future__ import annotations`, and `install_mode.py` keeps
    its `typing` spelling.
- **Lint:** `ruff check --no-fix` and `ruff format --check` on the nine changed Python files, exported at 4b2e174,
  printed "All checks passed!" and "9 files already formatted". No line is longer than 120 columns.
- **tech-stack.md and dependencies.md:**
  - The new shipped imports (`configparser`, `re`, `importlib`) are all standard library.
  - The tests need pytest and hypothesis, and the e2e module needs ruff, `bandit[toml]`, detect-secrets and
    pytest-xdist. All of these are already in the root `pyproject.toml` dev extras, so `pyproject.toml` is not
    changed.
- **project-specific.md:**
  - No key of `config/toolchain.json` `files` appears in the diff, and neither `.claude/` nor `.github/` is touched.
  - `layout.json` is unchanged, so the new test modules are not installed, the same as `test_run_checks.py`.
- **file-organization.md:**
  - The new tests are in `src/payload/test/` and `test/`.
  - The e2e module sits beside `test_framework_update_check_e2e.py` (DL-009).
  - `prompts/` holds no Python.
- **Docs and ledger:**
  - `docs/forLLMConsumption.md` is 24,813 B, under its 40,000 B cap.
  - The six new ledger rows are 150 to 237 B each (cap 240) and have the column shape `memory_compile.py ledger add`
    writes. DL-016 exists, so the sixth row's pointer resolves.
- **no-ai-attribution.md:** neither the branch name nor any commit message from `origin/main..4b2e174` carries an
  attribution or a tool trailer.
- **`.secrets.baseline`:** the new keys use the backslash form that the issue-171 entries already use.
- **Duplication is by design or by convention:**
  - The per-script `InstallStateError`, `NoCommitInstall` and `install_state` follow design D1. Iteration-02 C1 found
    that no shared base can live in `install_mode.py`.
  - The `split_tables` copy in `test/test_check_profile_agreement.py` follows the per-module helper convention of
    `test/`: `_load_by_path` is copied into more than twenty modules.
  - The no-commit note commands reuse the `PY -c print(...)` form of `e2e_argv`.

Verdict line: NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
