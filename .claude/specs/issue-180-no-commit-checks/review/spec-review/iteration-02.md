# Spec review, lane spec-review, iteration 02 (DELTA, issue #180, tier M)

Reviewed: the diff 6d82ad4..ce02d58 of `requirements.md` and `design.md`, DL-010 to DL-012, the brief. Caps hold
(requirements and design both under their tier-M caps). The revision adds no line number and no measurement.

## Iteration-01 findings

- **A1 RESOLVED.** `detect_secrets/filters/common.py` `is_baseline_file` is `os.path.basename(filename) ==
  _get_baseline_filename()`, and `settings.py` `configure_settings_from_baseline` stores the whole `--baseline` value
  (`core/usage/baseline.py` `parse_args`: `args.baseline_filename = args.baseline[0]`). With `--baseline .secrets.baseline`
  (`run_checks.py` `DETECT_SECRETS_ARGS`) the filter skips every file named `.secrets.baseline` at any depth, which is
  exactly what D5's `<tracked files not named .secrets.baseline>` and the Glossary now leave out. The copy lies under
  the hidden `reports/`, so `tracked_files` (`git ls-files`) never lists it.
- **A2 RESOLVED.** `pre_commit_hook.py` `main` returns 1 on any new secret before it reaches `should_update_baseline`,
  and returns 3 only after `baseline.save_to_file`; `parse_args` failures return 1. So exit 3 means "no new secret, the
  copy was rewritten", and D5's "takes a command's exit 3 as 0" admits nothing else. The Error-handling row, the unit
  test (exit 3 PASS, exit 1 FAIL) and the E2E baseline with an earlier `version` (`should_update_baseline`:
  `baseline_version != VERSION` returns True; `baseline.load` upgrades older formats) cover it.
- **B1 RESOLVED for discovery.** `mypy/modulefinder.py` `matches_exclude` tests `re.search(pattern,
  relpath(subpath).replace(os.sep, "/") + ("/" if dir))`, so `^<h>/?$` matches a hidden file and a hidden directory;
  `find_sources.py` `find_sources_in_dir` calls it for every entry below `src`. `--exclude` is `action="append"`
  (`mypy/main.py`), and `split_namespace.py` `SplitNamespace.__getattr__` reads `options`, which `parse_config_file`
  filled first, so argparse appends to the target's `exclude` instead of resetting it. The import-following gap that
  remains is C1 below.

## New defects

### B1 — The revision's `bandit[toml]` is unquoted, so the Part 4 install and the SKIP command fail under zsh
Severity: B
Location: design.md § D8, `run_checks.py` bullet (`PIP_PACKAGES`, the SKIP reason) and the Part 4 row of Rule 8
Defect: the row's `python -m pip install ruff mypy bandit[toml] detect-secrets pytest pytest-xdist` and the SKIP reason
`install it with: <PY> -m pip install <package>` with `<package>` = `bandit[toml]` pass a bracket glob unquoted; zsh's
`NOMATCH`, on by default in zsh emulation ("If a pattern for filename generation has no matches, print an error",
zsh.sourceforge.io/Doc/Release/Options.html), stops the command before pip starts. The prompt quotes every other
extra (`prompts/setup-claude.txt` Part 2.1, `pip install -e ".[dev,cdk]"`; `run_tests.py` `require_pytest`,
`'.[dev]'`), as packaging.python.org's "Installing extras" does.
Material-because: AC-7.2 (the check tools installed into `venv/` by name) and AC-7.1 (the named `-m pip install`
command): as written, neither installs anything in zsh (wrong-behaviour).
Proposed-edit: in the Part 4 row write `python -m pip install ruff mypy "bandit[toml]" detect-secrets pytest
pytest-xdist`; in the `run_checks.py` bullet write "a SKIP reason ends with `install it with: <PY> -m pip install
"<package>"`"; `test_a_missing_tool_names_its_pip_command` asserts `"bandit[toml]"` in the bandit SKIP reason.

### C1 — mypy's `--exclude` does not stop import following, so a target module that imports `aws_config` still has the framework file judged
Severity: C
Location: design.md § D4, mypy bullet; requirements.md § Residuals
Defect: mypy's command-line reference, `--exclude`: "only affects recursive directory tree discovery ... `--exclude`
does not affect mypy's discovery of files via import following". `src/aws_config.py` exists to be imported ("Profiles
are resolved through `src/aws_config.py`", `prompts/setup-claude.txt` Part 0), so for an AWS target the mypy target
half still reports that file's errors under the target's configuration. A flag-only fix (`--follow-imports`) would
override the target's configuration (AC-2.1).
Proposed-edit: append to the D4 mypy bullet: "mypy still checks a hidden file that a target module imports, because
`--exclude` does not affect import following (mypy command-line reference, `--exclude`)." Add to Residuals under
"Hidden paths": "mypy checks a hidden file a target module imports (`src/aws_config.py`)."

### C2 — D2's restated sentence makes the secret-scan list wider than the Glossary's target's source
Severity: C
Location: design.md § D2, last paragraph; requirements.md § Glossary, "Target's source"; design.md § D5,
`detect-secrets` row
Defect: D2 now says an operator's anchored entry can name a tracked file. The Glossary's target's source for the secret
scan excludes hidden paths, but D5's list is every tracked file not named `.secrets.baseline`, so such a file is
scanned against the target's baseline, and "judged as a framework file" does not hold for the secret scan.
Proposed-edit: restate D2's clause as "where it names a tracked file, the ruff, bandit and mypy checks judge it as a
framework file, and the secret scan, whose list is the tracked files, still scans it".

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
