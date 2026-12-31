# Design review — devops — iteration 01

### B1 — The order of the ruff `--config` pairs decides the framework profile, and D4 leaves it open
Severity: B
Location: design.md § D4 (ruff bullet); design.md § Test plan, `test/test_check_profile_agreement.py`; requirements.md AC-3.2
Defect: D4 passes one `--config` pair per setting of `src/hooks/ruff.toml` without fixing their order, and when the
`lint.select` pair comes before the `lint.ignore` pair (the file's own order) ruff applies the select over the ignore,
so the framework half reports the PLR rules the hooks profile ignores.
Evidence: ruff 0.17.8 (project venv), `ruff check --no-fix --isolated` with the six pairs in the file's order over the
six scripts the E2E copies: `PLR0913` in `framework_settings.py` `Key.__init__` and `_add_command` and in
`framework_update_check.py` `decide`, exit 1. The same pairs with `lint.ignore` before `lint.select`: "All checks
passed!", exit 0. Plain `ruff check` through the root `ruff.toml` (extends the hooks profile): passed. The planned
agreement test parses and merges the pairs as TOML, so it passes in either order.
Material-because: AC-3.2 — in the file's order the profile passed by flag does not equal `src/hooks/ruff.toml` in
effect, and its designated test cannot detect it; every no-commit `lint/ruff-check-framework` then fails on shipped
framework files, and the E2E's "no other framework file" assertion turns CI's `tests` leg red.
Proposed-edit: in D4's ruff bullet, after "each is passed as `--config <pair>` after `--isolated`", insert "; the
`lint.ignore` pair comes before the `lint.select` pair, because ruff applies a `lint.select` pair given before a
`lint.ignore` pair over it and reports the ignored rules". In the test bullet
`test_the_framework_ruff_settings_are_the_hooks_profile`, after "equal `src/hooks/ruff.toml` parsed", insert "; and
the `lint.ignore` pair precedes the `lint.select` pair".

### C1 — The E2E compares tool output with `/` paths; ruff and bandit print the OS separator on Windows
Severity: C
Location: design.md § Test plan, End-to-end, step 4
Defect: on Windows ruff names a file passed as `src/payload/scripts/framework_update_check.py` as
`src\payload\scripts\framework_update_check.py`, and bandit names `scripts/probe.py` as `.\scripts/probe.py` (measured,
ruff 0.17.8, bandit 1.9.4); the positive path assertions then fail and the negative ones ("no path under `scripts/`")
pass vacuously on the Windows host where the suite runs locally. CI's `verify` job is `ubuntu-latest` only, so CI
alone never shows it.
Proposed-edit: append to step 4: "Paths in tool output are compared after each `\` is replaced by `/` and a leading
`./` is removed."

### C2 — The child runs carry no bound
Severity: C
Location: design.md § Test plan, End-to-end (the paragraph on the child environment)
Defect: no `timeout=` is stated for the child calls; `suite_semaphore` `SuiteSlot` waits with no timeout by default and
`.github/workflows/ci.yml` job `verify` sets no `timeout-minutes`, so a child that hangs holds the `tests` leg until the
runner's job limit instead of failing the test.
Proposed-edit: append to that paragraph: "Every child runs with `stdin=subprocess.DEVNULL` and a `timeout=`, as
`install_mode._is_tracked` bounds its git call."

### C3 — The child's tests row runs `pytest -n auto` in a slot no other suite sees (residual)
Severity: C
Location: design.md § Test plan, End-to-end, step 3
Defect: the `tests/pytest` row of `run_checks.py` `inventory` is `pytest_argv` (`--workers auto`), so every local run
of the E2E starts an xdist `-n auto` suite under the private home, outside the host-wide cap. The cause predates this
change and is recorded: findings-ledger row "run_checks tests workers" (open).
Proposed-edit: none; the ledger row covers it.

### C4 — A note row reads as an ordinary pass in the summary block (residual)
Severity: C
Location: design.md § D5, Notes; requirements.md AC-2.2
Defect: a note is a `PY -c print(...)` command, so `emit_summary` and `--summary-from` show `[PASS] types/mypy  exit 0`
for a tool the target does not configure; the note text appears only in the `--- RUN` stream and the JSON `command`
field. AC-2.2 is met, and the `e2e`, `hook-suite` and `framework-verify` notes behave the same way; a separate
summary mark would add scope.
Proposed-edit: add to requirements.md § Residuals: "A note row is shown as PASS in the summary block, like the existing
notes: a findings-ledger row."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
