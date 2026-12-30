# Spec review, lane spec-review, iteration 01 (issue #180, tier M)

### A1 — The baseline copy stops the hook leaving the target's `.secrets.baseline` out of its own scan
Severity: A
Location: design.md § D5, `detect-secrets` row and "The baseline copy (DL-005)"; decision-log DL-005
Defect: detect-secrets recognises its baseline by name only. `filters/common.py` `is_baseline_file` is `os.path.basename(filename) == <the --baseline value as given>`, which `settings.py` `configure_settings_from_baseline` sets from `core/usage/baseline.py` `parse_args`. So with `--baseline R/secrets.baseline`, the tracked `.secrets.baseline` that `<tracked files>` lists is scanned as an ordinary file, and the hashes it records are scanned with it.
Material-because: AC-2.1. The target's own hook run (`--baseline .secrets.baseline`) never scans its baseline, so the check no longer judges by the target's configuration (wrong-behaviour).
Proposed-edit: in the D5 row, replace `<tracked files>` with `<tracked files other than .secrets.baseline>`. Append to the baseline-copy bullet: "The tracked `.secrets.baseline` is left out of the file list, because the hook leaves out only a file whose name is the `--baseline` value (`is_baseline_file`)." `test_detect_secrets_scans_a_copy_of_the_target_baseline` asserts that the list leaves the file out.

### A2 — A baseline written by another detect-secrets version fails the secret scan on every run
Severity: A
Location: design.md § D5 "The baseline copy (DL-005)"; § Error handling
Defect: `pre_commit_hook.py` `should_update_baseline` returns True whenever the baseline's `version` differs from the installed `VERSION`, or a recorded line has moved. `main` then saves the baseline and returns 3, but only after it has found no new secret. D5 copies the unchanged tracked baseline again before every run, so for such a target `security/detect-secrets` exits 3 on every run with no finding. The no-commit mode allows nothing that would clear it.
Material-because: wrong-behaviour. The check fails permanently with no secret found. D8 installs the tool by name (`pip install … detect-secrets`), so its version is not the one the target's baseline records.
Proposed-edit: in the baseline-copy bullet, replace "and exits 3 (…), so the tracked file is never written (AC-1.2)" with "and exits 3, which it returns only after finding no new secret (`pre_commit_hook.py` `main`); in the no-commit mode the check takes exit 3 as a pass, and the tracked file is never written (AC-1.2)". Add the exit-3 case to `test_detect_secrets_scans_a_copy_of_the_target_baseline`.

### B1 — The mypy check judges `src/aws_config.py`, a framework file, by the target's configuration
Severity: B
Location: design.md § D4, mypy bullet; § D5, `types`/`mypy` row
Defect: D4 says the hidden install writes no file under `src` ("`layout.json` has no row under `src/`"). But the no-commit install is the one setup performs, and `prompts/setup-claude.txt` Part 5.2 copies `src/payload/src/aws_config.py` to `src/aws_config.py` for an AWS target. Rule 8's table does not list that step, so its anchored entry makes the file a hidden path. `PY -m mypy src` excludes nothing, while the ruff and bandit target halves exclude the file through H(P).
Material-because: AC-2.3. A check that judges the target's source judges a framework file.
Proposed-edit: replace the D4 mypy bullet with "**mypy.** No framework half. Its path is `src`, where Part 5.2 writes `src/aws_config.py` for an AWS target, so the target half passes one `--exclude ^<path, regex-escaped>$` for each path of H((`src`,)). mypy's `--exclude` is `action="append"` and is parsed into the options the configuration file already filled (`mypy/main.py` `process_options`, `SplitNamespace`), so the target's own `exclude` stays whole." Change the D5 mypy command to `PY -m mypy src [--exclude ^<h>$ …]`. `test_target_halves_exclude_every_hidden_path_under_their_paths` covers mypy as well.

### C1 — An anchored exclude entry for a tracked file makes that file a framework file
Severity: C
Location: requirements.md § Glossary, "Hidden path"; design.md § D2, last paragraph
Defect: D2 says an operator's anchored entry names an untracked file ("it is untracked, so it is not the target's source either"). That does not hold for a tracked file: an exclude entry does not untrack it (git-scm.com/docs/gitignore: "Files already tracked by Git are not affected"). Such a file leaves the target half and is judged by the framework's profile.
Proposed-edit: replace that clause with "where it names a tracked file, that file is judged as a framework file", and add one line under Residuals.

### C2 — D3's header rule misses a table header that carries a comment
Severity: C
Location: design.md § D3, the paragraph after the table
Defect: `[tool.ruff]  # profile` is valid TOML. With only whitespace trimmed it is neither `[tool.ruff]` nor a line starting with `[tool.ruff.`, so a configured tool is treated as unconfigured and gets a note instead of AC-2.1's check.
Proposed-edit: "one of its lines, with surrounding whitespace and a trailing `#` comment removed, is `[tool.<name>]` or starts with …".

### C3 — A batched `bandit-framework` shows only its last batch's report
Severity: C
Location: design.md § D5, bullet "The framework halves end in their file list"
Defect: every batch writes the same `-o R/bandit-framework.txt`, and `run_checks.py` `run_check` relays the report once, after the last command. A finding in an earlier batch fails the check without being shown.
Proposed-edit: add to that bullet: "`run_check` relays a relayed report after each command of a batched check". Otherwise, record it under Residuals.

### C4 — AC-6.2 requires `run_tests.py` to refuse on a configuration file it never reads
Severity: C
Location: requirements.md § AC-6.2; design.md § Error handling (row "a configuration file of D3": `run_tests.py` "not read")
Defect: AC-6.2 names "THE script" (either script) for "a target configuration file cannot be read". The design reads those files in `run_checks.py` only.
Proposed-edit: "…the exclude file or, for `run_checks.py`, a target configuration file cannot be read…".

### C5 — Residual: `tests/pytest` fails for a target that has no test of its own
Severity: C
Location: requirements.md § Residuals
Defect: once the hidden framework tests are ignored, pytest exits 5 ("no tests collected", docs.pytest.org/en/stable/reference/exit-codes.html) for a target without a pytest test. The committed install collected the framework's tests there and passed.
Proposed-edit: add to Residuals: "A target with no pytest test of its own fails `tests/pytest` with pytest's exit 5 in the no-commit mode: a findings-ledger row."

### D1 — AC-7.2 gives item 5 seeded failures it does not have
Severity: D
Location: requirements.md § AC-7.2; design.md § D8, the Part 11 row
Defect: "items 4 and 5 run with their seeded failures in framework files". Item 5 seeds nothing, and D8 leaves out its `addopts` bullet.
Proposed-edit: "item 4 runs with its seeded failures in framework files, and item 5 without its `addopts` bullet".

Verdict: NOT-READY — NOT-CLEAN (2 A, 1 B)
