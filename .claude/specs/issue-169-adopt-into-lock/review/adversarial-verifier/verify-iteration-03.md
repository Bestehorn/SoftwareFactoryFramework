# Adversarial verification, iteration 03: issue #169 (HEAD bbae952)

Each mutant run is `scripts/run_tests.py --workers 1 <paths>`. The e2e run is `test/e2e_installer/e2e_adopt.py -o addopts=`.
Each capture is `evidence/verify/reverify-03-<id>.txt` and holds, in order:

- the mutant's diff and the complete output of each run;
- the restore (`git -c core.autocrlf=false checkout -- <file>`), then `git diff --stat` and `git status --porcelain` of
  `src templates prompts test`, both of which printed nothing after every restore;
- the green run after the restore: the whole adoption file (`run_tests.py`, 2 workers) and `e2e_adopt.py`.

All 13 green runs: 25 passed and 5 passed.

## 1. Whole suite

Not run, by instruction. `git log origin/issue-169-adopt-into-lock..HEAD` fails with `unknown revision`, so the branch
is unpushed. CI verdict PENDING.

## 2. Iteration 02's survivors, re-applied (whole adoption file)

| id | mutation (blob as in iteration 02) | result |
|---|---|---|
| W3-M19d | `record_source` re-raises bare (`d84bcca`) | killed: `source_it_cannot_record[url-source]` and `[directory-source]` fail `assert run is not None` ("SettingsError / UpdateCheckError left cli.main as it was raised"); 2 failed, 23 passed |
| W3-M19e | `record_mode` re-raises bare (`a31a934`) | killed: `names_the_settings_file_after_a_failed_mode_write`, same assertion; 1 failed, 24 passed |
| S3-M1 | `enable_tracked_hooks` after the lock (`01c7b2b`) | killed: `adopt_runs_no_setup_step` names the process `config --local core.hooksPath .githooks` and the `.git/config` change; 1 failed, 24 passed. `e2e_adopt.py` 5 passed: e2e does not pin it, the unit row does |

## 3. Further variants (12: 10 killed, 2 survived)

| id | mutation | rows | result |
|---|---|---|---|
| R3d-V1 | `record_source` raises `RuntimeError(message)` | R3d (2) | killed: both items fail on the `RuntimeError`, which `escaped_adopt` does not catch |
| R3d-V2 | the error is swallowed and `SOURCE_RECORDED_LINE` printed | R3d | killed: exit 0, not 1; 13 lines printed; both details missing; 4 paths changed |
| R3d-V3 | the conversion is kept, plus `logger.exception` | R3d, file | **SURVIVED**: 2 passed; whole file 25 passed |
| R3d-V4 | `InstallerError(message)`, details dropped | R3d | killed: "the reasons hold no line 'update.source_url: a second problem of the same record'" (both) |
| R3d-V5 | `SettingsError` alone converted | R3d | killed: `[directory-source]` alone ("UpdateCheckError left cli.main"); `[url-source]` passed |
| R3e-V1 | `WriteError` lists the checksum file, not `config/framework.json` | R3e | killed: "the reasons list ['written: config/framework-lock.sha256'], not ['written: config/framework.json']" |
| R3e-V2 | the mode written before the source | R3e | killed: printed `[]`; listed `[]`; changed `[]`; settings `None` |
| R3e-V3 | `recorded` not set after the source | R3e | killed: "the reasons list [], not ['written: config/framework.json']" |
| R3e-V4 | `MODE_RECORDED_LINE` printed before its write | R3e | killed: "adopt printed [source line, mode line], not [source line]" |
| F3-V1 | `setup_hooks.enable` through `setup_hooks.LocalGit`, in `run()` after the lines | F3 | killed: the process `git config --local core.hooksPath .githooks` (no isolation prefix) and `.git/config` changed |
| F3-V2 | `setup_hooks._add_execute_bits` on `.githooks/`, whatever `os.name`; no git config | F3, file, e2e | **SURVIVED**: 1 passed; 25 passed; 5 passed |
| F3-V3 | `hooksPath` appended to `.git/config` by the engine itself, starting no process | F3 | killed: "adopt changed .git/config" |

Every kill but R3d-V1 is an `AssertionError` at the row's final assertion. R3d-V1 fails both items on the escaped
`RuntimeError` itself.

**R3d-V3 does not violate D7.** Design D7 "Errors" fixes two things: the conversion
`InstallerError(message=error.message, details=error.details)` and the error status. V3 keeps both.
`requirements.md`, `design.md` and `tasks.md` name no traceback (Grep `traceback`: no match). `reason_failures` asserts
that each detail is a line of the reasons, not that the reasons hold nothing else. → O1.

**F3-V2 is equivalent on this host.** The capture prints `os.name = nt`, and on Windows `os.chmod` sets only the
read-only flag (Python `os.chmod` documentation). The row's three checks (exit, `git config` processes, `.git/config`
bytes) and `fx.snapshot` ("mapped to its bytes") read no file mode, and `fx.write_bytes` gives the adoption project's
`.githooks/` files no mode. So the execute-bit half of the setup step is not observable on win32 and is in no row's
oracle. DL-026 is not an AC, and iteration 02 scoped F3's candidate row to the `git config` write. → O2.

## 4. Audit of bbae952 (`reverify-03-audit.txt`)

FAILED-TO-REFUTE (no dodge).

- **Numstat.** `test_framework_installer_adoption.py` 209/0 and `evidence/green/rework-2.txt` 13/0. No line was
  removed, so no assertion was weakened.
- **No production or config change.** `--name-only` over `src/payload/scripts`, `src/hooks`, `templates`, `prompts`,
  `clients`, `pyproject.toml`, `pytest.ini`, `conftest.py`, `run_tests.py` and `run_checks.py` is empty.
- **Vacuity.** The added lines hold no skip, xfail, deselect, `importorskip`, `assume`, `reject` or `no cover`. Grep of
  the whole file finds none either. The 3 added functions (4 items) each end in `assert failures == []`.
- **`escaped_adopt`.** It catches only the tuple each row passes: `(SettingsError, UpdateCheckError)` and
  `(SettingsError,)`. An escape becomes `run is None`, and the row's next statement fails on it (W3-M19d, W3-M19e,
  R3d-V5). Any other exception passes through (R3d-V1). It never yields a passing run for an escape, and it masks no
  failure: at HEAD both rows pass, so the handler is not entered.
- **The patches reach the engine.** The escaped errors carry the rows' own `SOURCE_FAILURE` and `MODE_FAILURE` texts.
- **The F3 row's oracles.** The process oracle catches the engine's isolated git (S3-M1) and a plain
  `subprocess.run` git (F3-V1). The `.git/config` oracle catches a write that starts no process (F3-V3).

## 5. Criteria

| AC | mutants | result |
|---|---|---|
| AC-1 | S3-M1, F3-V1..V3 | FAILED-TO-REFUTE (F3 closed for the `git config` write; O2) |
| AC-3 | W3-M19d, W3-M19e, R3d-V1..V5, R3e-V1..V4 | FAILED-TO-REFUTE (R3d, R3e closed; O1) |
| AC-2, AC-4, AC-5, UB-1, UB-2 | bbae952 changes no production line | FAILED-TO-REFUTE (as iteration 02) |

## Observations (ledger candidates, not findings)

- **O1 (AC-3, D7 "Errors").** No row asserts that a converted settings error logs nothing beyond its details (R3d-V3).
  No spec line requires it.
- **O2 (DL-026).** No row on any host reads a file mode after `adopt`. On POSIX a setup step that only adds execute
  bits to `.githooks/` passes every adoption row. This is a deduction from the oracles' code; this host cannot run it.

## Tree restored

Nothing was committed. HEAD is bbae952.

- After every restore, `git diff --stat` and `git status --porcelain` of `src templates prompts test` print nothing.
- The final whole-tree `git status --porcelain` lists only the 16 `reverify-03-*.txt` captures, untracked, plus this
  report.
- `adoption.py` is `i/lf w/lf`.
- `tmp/` is empty, there is no `.coverage`, and the stash list is empty.

Verdict: VERIFIED
