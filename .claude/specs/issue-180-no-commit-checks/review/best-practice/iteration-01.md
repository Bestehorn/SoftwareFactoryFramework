# Best-practice review — issue #180 design, iteration 01

No documentation MCP server covers these tools. Sources: official docs (2026-12-30) and the venv's packages (ruff
0.17.8, bandit 1.9.4, detect-secrets 1.5.0, pytest 9.2.0, pytest-cov 7.1.0); each behaviour reproduced in a scratch repo.

### A1 — The scan against the copy reports the tracked baseline's own hashes as new secrets
Severity: A
Location: design.md § D5 (the `detect-secrets` row; "The baseline copy (DL-005)")
Defect: `--baseline R/secrets.baseline` sets the hook's `is_baseline_file` filter to that path, and the filter compares
  it with each scanned file's basename (`detect_secrets/settings.py` `configure_settings_from_baseline`,
  `detect_secrets/filters/common.py` `is_baseline_file`), so the tracked `.secrets.baseline` in `<tracked files>` is
  scanned. Reproduced: `--baseline .secrets.baseline app.py .secrets.baseline` exit 0; `--baseline
  reports/secrets.baseline app.py .secrets.baseline` exit 1, "Hex High Entropy String" and "Secret Keyword" at
  `.secrets.baseline`; with `.secrets.baseline` left out of the list, exit 0.
Material-because: wrong-behaviour — `security/detect-secrets` fails on every run of every target whose baseline holds a
  result (AC-2.1).
Proposed-edit: in the `detect-secrets` row replace `<tracked files>` with `<tracked files except each one named
  .secrets.baseline>`; add to the baseline-copy bullet: "The hook skips a scanned file only when its basename equals
  the `--baseline` value (`detect_secrets/filters/common.py` `is_baseline_file`), which the copy's path never does,
  so the command leaves out the files that filter skips in the committed install."; and
  `test_detect_secrets_scans_a_copy_of_the_target_baseline` asserts that no `.secrets.baseline` appears in the file list.

### A2 — bandit's `-x` replaces a `.bandit` file's `exclude` instead of adding to it
Severity: A
Location: design.md § D3 (the bandit row), § D5 (the `bandit` row; the bullet "The target's own exclusions stay whole")
Defect: bandit merges a `.bandit` file through `_log_option_source`. When the command-line `-x` differs from the
  default, it returns `-x` and drops the INI's `exclude` (bandit 1.9.4 `bandit/cli/main.py` `_log_option_source`,
  `main`). The help text's "in addition to" applies only to the `-c` file's `exclude_dirs`
  (`bandit/core/manager.py` `discover_files`). Reproduced with a `.bandit` holding `exclude = src/vendored`:
  `--ini .bandit -r src` reports only `src/hidden.py`; `--ini .bandit -r src -x src/hidden.py` reports
  `src/vendored/legacy.py`.
Material-because: AC-2.1 — `H(BANDIT_PATHS)` is never empty in the no-commit mode (the copies under `scripts/`), so
  a `.bandit` target's own exclusions never apply to the target half.
Proposed-edit: in D5's `bandit` row replace `[-x <H(BANDIT_PATHS), comma-joined>]` with `[-x <the .bandit file's
  exclude, then H(BANDIT_PATHS), comma-joined>]`, and restate the bullet's bandit clause as "in bandit's one `-x`
  list, which adds to the `-c` file's `exclude_dirs` but replaces a `.bandit` file's `exclude` (bandit
  `cli/main.py` `_log_option_source`), so with `--ini .bandit` the list begins with the `exclude` value of that
  file's `[bandit]` section". (The removal alternative: delete `; a .bandit file` from D3 and `[--ini .bandit]` from
  D5, and add the `.bandit`-only target to Residuals.)

### A3 — `--no-fix` does not override a target configuration that sets `fix-only = true`
Severity: A
Location: design.md § D5 (the `ruff-check` row; the bullet "`--no-fix` overrides a target configuration that turns
  fixes on")
Defect: per `ruff check --help` (0.17.8), `--fix-only` "Implies `--fix`. Use `--no-fix-only` to disable", and
  `--no-fix` does not turn it off. Reproduced: with `[tool.ruff] fix-only = true`, `ruff check --no-fix scripts`
  printed "Fixed 1 error." and rewrote the file; `ruff check --no-fix --no-fix-only scripts` reported F401 and left
  the file byte-identical.
Material-because: AC-1.2 — where the target's ruff configuration turns fixes on, the target half writes a tracked file.
Proposed-edit: write the `ruff-check` row as `PY -m ruff check --no-fix --no-fix-only --extend-exclude=<h> … <existing
  LINT_PATHS>`; restate the bullet as "`--no-fix --no-fix-only` overrides a target configuration that sets `fix` or
  `fix-only` (ruff `check --help`: `--fix-only` implies `--fix`; `--no-fix-only` disables it)"; and
  `test_target_ruff_halves_never_write` asserts both flags.

### B1 — The check fails on every run when the installed detect-secrets would rewrite the baseline
Severity: B
Location: design.md § D5 ("The baseline copy (DL-005)"); § Error handling
Defect: the hook rewrites the baseline it is given and exits 3 whenever the baseline's `version` differs from the
  installed release or its line numbers have moved (`detect_secrets/pre_commit_hook.py` `main`,
  `should_update_baseline`). Reproduced with a copy whose `version` is `1.4.0`: exit 3, "Please `git add
  reports/secrets.baseline`". `run_check` replaces the copy from the tracked file before each run, so the exit 3
  repeats on every run. In the committed install it stops once the updated baseline is committed. D8 installs
  `detect-secrets` unpinned, so any target baseline written by another release hits this.
Material-because: wrong-behaviour — `security/detect-secrets` fails on every run with no finding, and its message
  names a hidden file to `git add`.
Proposed-edit: add to the baseline-copy bullet: "In the no-commit mode the hook's exit 3 (it rewrote the copy and found
  no secret missing from it) is the check's PASS, with the hook's message relayed; exit 1 and every other non-zero
  code stay a FAIL"; `test_detect_secrets_scans_a_copy_of_the_target_baseline` covers the exit-3 case.

### C1 — DL-006 cites a pytest-cov fact that is wrong
Severity: C
Location: decisions/decision-log.md § DL-006 (Alternatives considered)
Defect: pytest-cov does read the coverage configuration's `fail_under` whenever `--cov` is active and
  `--cov-fail-under` is not given (pytest-cov 7.1.0 `pytest_cov/plugin.py`, `cov_config.fail_under`). DL-006's
  decision still stands.
Proposed-edit: a superseding entry whose alternative line reads "a gate from the target's `fail_under` — pytest-cov
  applies it whenever the target's own options start coverage".

### C2 — Leaving `pytest-cov` out of the Part 4 install fails a target that declares coverage in `addopts`
Severity: C
Location: design.md § D8 (the Part 4 row; the sentence "`pytest-cov` is not among them…")
Defect: a target's own `addopts` can carry `--cov`. With `addopts = --cov=src --cov-fail-under=90` and the plugin
  absent, pytest exits 4 with "unrecognized arguments: --cov=src --cov-fail-under=90" (reproduced with
  `-p no:pytest_cov`), so the gate AC-4.2 leaves to the target cannot run.
Proposed-edit: add `pytest-cov` to the row's `pip install` list and delete that sentence.

### C3 — D2 keeps trailing spaces, which git ignores
Severity: C
Location: design.md § D2 (the third bullet)
Defect: "Trailing spaces are ignored unless they are quoted with backslash" (git-scm.com/docs/gitignore); a
  hand-edited `/scripts/x.py ` hides `scripts/x.py`, but D2 looks up `scripts/x.py ` (`exclude` refuses such entries).
Proposed-edit: "it drops trailing spaces, the leading `/` and one trailing `/`, …".

### C4 — A hidden path that is itself a name of `LINT_PATHS` is still linted by the target half
Severity: C
Location: design.md § D5 (the `ruff-check` and `ruff-format` rows)
Defect: ruff analyzes a command-line path "regardless of" `extend-exclude` unless `force-exclude` is set
  (docs.astral.sh/ruff/configuration/); Rule 8 never hides `scripts/`, `test/`, `src/` whole, but an operator's `/cdk`
  entry would be passed and linted.
Proposed-edit: `<existing LINT_PATHS that are not hidden paths>` in both rows.

NOT-CLEAN (3 A, 1 B)

Verdict: NOT-READY (A+B = 4)
