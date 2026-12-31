# Standards review — iteration 02 (design, delta)

Lane: standards. Subject: the 6d82ad4..ce02d58 delta of `requirements.md` and `design.md`, and DL-010 to DL-012.

## Iteration-01 findings

- **B1 RESOLVED.** Design § Test plan § `test/test_check_profile_agreement.py` now reads `src/hooks/ruff.toml` and the
  `skips` line of the root `[tool.bandit]` as plain text, split as `test/test_mypy_baseline.py` `split_tables` does.
  Neither artefact names `tomli`. The one remaining `tomllib` mention (D3) explains the header-only scan. The ruff file's
  tables (`[lint]`, `[lint.mccabe]`, `[lint.isort]`) and the one-line `skips = ["B101"]` fit that reading.
- **B2 RESOLVED.** Design § End-to-end names `child_environment()` of `src/payload/test/test_framework_update_check_e2e.py`,
  loaded by path as `test/e2e_installer/e2e_installer.py` `_load_by_path` loads it, with `HOME`/`USERPROFILE` added. It
  passes the mapping as the child's `env=` and states that `os.environ` is never changed. `stdin=subprocess.DEVNULL` and
  `timeout=` follow `install_mode._is_tracked` (`timeout=framework_settings.GIT_TIMEOUT_SECONDS`).
- **C1 applied, conforms.** `InstallStateError` takes a message and `details=None` as `SettingsError.__init__` does
  (rule 5). Each script holds one error class, so rule 6 has nothing to group. A shared base cannot live in
  `install_mode.py`, because a failing import of that module is itself a refusal row. `run_checks.main` logs each detail
  through `logger`, as it does for `FrameworkRootError`.
- **C2 applied; judged against rule 3 in C4.** **C3 applied** (`bandit[toml]` in `PIP_PACKAGES` and the Part 4 row); see C5.

## New findings

### C4 — run_tests.py's new diagnostic line is specified as a print
Severity: C
Location: design § D1 step 2, last sentence
Defect: "`run_tests.py`, which has no logger, writes it to standard error as it writes its suite-slot warning" makes the
line a `print(..., file=sys.stderr)` (`run_tests.main`), but coding-standards rule 3 says "Logging, not print".
Iteration 01's C2 edit offered this channel.
Material-because: unmaintainable-by-rule `.claude/rules/coding-standards.md` rule 3. Graded C, not B: the project applies
the rule with print-to-stderr for CLI lines. `memory_compile.py` and `suite_semaphore.py` do this even though each has
its own module `logger`, `merge_steward.py` and `run_tests.py` do it too, and `src/hooks/ruff.toml` `select` holds no
`T20` rule.
Proposed-edit: replace the sentence with "`run_tests.py` writes it with `logger.warning` of a module logger it gains and
leaves unconfigured, so the `logging` module's last-resort handler writes the bare message to standard error and no
other logger's output changes (UB-1)." Evidence: `logging.lastResort` is `_StderrHandler (WARNING)`. A run printed the
warning bare on stderr and dropped an INFO line. Every `suite_semaphore` logger call is at warning level, so these lines
already reach stderr today.

### C5 — `bandit[toml]` is unquoted in commands an operator or agent runs
Severity: C
Location: design § D8, the `PIP_PACKAGES` SKIP reason and the Part 4 row (AC-7.1, AC-7.2)
Defect: `python -m pip install ruff mypy bandit[toml] …` and `install it with: <PY> -m pip install bandit[toml]` leave
the brackets unquoted. zsh's default `NOMATCH` option reports "no matches found" for an unmatched `[...]` pattern and
runs nothing. The project's texts quote every extra: `prompts/setup-claude.txt` writes `".[dev,cdk]"`, and
`run_tests.py` `require_pytest` writes `'.[dev]'`.
Material-because: wrong-behaviour. The Part 4 install fails under zsh, which `use-venv.md`'s Linux/Mac line covers.
Graded C, because Git Bash, bash, PowerShell and cmd pass the word through unchanged.
Proposed-edit: write `"bandit[toml]"` in the Part 4 row, and have the SKIP reason print the package in double quotes.
cmd, PowerShell, bash and zsh all strip double quotes, and `setup-claude.txt` writes `".[dev,cdk]"` the same way.

### C6 — `run_tests.main` "passes them to `sys.exit`" can print a tuple
Severity: C
Location: design § Error handling, the paragraph after the table
Defect: `details` is a tuple (`SettingsError.__init__`), and `sys.exit` prints a non-string argument's representation.
The module convention is one detail per line: the `SettingsError` docstring says the details are what "the command line
prints one per line".
Material-because: unmaintainable-by-rule `.claude/rules/coding-standards.md` rule 5 (exceptions with `details`, read as
the module defines them). Graded C as a clarification.
Proposed-edit: "`run_tests.main` passes its `details`, joined one per line, to `sys.exit`".

### C7 — DL-012 records an applied finding batch
Severity: C
Location: `decisions/decision-log.md` § DL-012
Defect: DL-012 decides that "Design iteration 01's nine root causes are closed by restatement". That is an applied
finding batch, which `agent-state-convention.md` §2 rule 4 says is owed no entry, and its first two items repeat DL-010.
Material-because: unmaintainable-by-rule `.claude/rules/agent-state-convention.md` §2 rule 4 ("a log that narrates the
run is a defect of the log"). Graded C: it is one entry, and design D4 cites it for the `lint.ignore` order, which is a
design choice.
Proposed-edit: no edit to DL-012 (append-only, §2 rule 1). The iteration-02 pass writes no batch entry. A design choice
that pass makes gets its own entry, with the alternative it rejected.

## Checked, no finding

- DL-010 and DL-011 carry `Supersedes: DL-005` and `Supersedes: DL-006`. DL-012 supersedes nothing. In DL-010 to DL-012
  each Decision, Driver and Evidence field is one line, and the IDs are monotonic.
- No environment-variable write: the E2E environment is a per-child `env=` mapping.
- Only product, test and docs files are listed. The Files list adds `src/payload/test/test_run_checks.py` (`isolate`)
  and `src/payload/test/test_install_mode.py`. No toolchain path is listed.
- Python 3.9 and the standard library: `configparser` reads `.bandit`, as bandit `parse_ini_file` does, and the
  `--exclude=` patterns are regex-escaped. There is no third-party import in shipped code or tests.
- `EXIT_MODE_REFUSED` (2) sits beside `EXIT_ROOT_REFUSED = 2`, one named exit constant per refusal.
- `requirements.md` and `design.md` are under the M caps.

Verdict line: CLEAN

Verdict: READY (A+B = 0)
