# Standards review — issue #96 design, iteration 01

### B1 — D3 step 5 specifies a third atomic JSON writer
Severity: B
Location: design.md § D3 step 5
Defect: Step 5 copies the inline temp-file + `os.replace` write of `gate_scoped_temp.run`, while
`hooklib.write_json_atomic` already performs the same write (same-directory temp file, `os.replace`, `indent=2`) for
`gate_session_register`, `gate_stop_failure`, `supervisor` and `hooklib.framework_stale_cached`; it differs only in
`sort_keys=True` and in leaving its temp file behind when `os.replace` fails.
Material-because: unmaintainable-by-rule `design-principles.md` (rule 2, "reuse before adding new abstractions") and
`coding-standards.md` (rule 10, reusable units) — a third copy of one write, aimed at the very file
`gate_scoped_temp` already writes.
Proposed-edit: replace step 5 with "5. Write only when the content changed, through
`lib.write_json_atomic(path=..., data=..., sort_keys=False)`: the helper gains a `sort_keys: bool = True` keyword
(every current caller unchanged) and removes its temp file when the dump or `os.replace` fails, the handling
`gate_scoped_temp` carries inline; a `False` return exits 2 naming the file. Exit 0, the message naming the
interpreter and what changed."

### C1 — the "resolves on PATH on every machine" claim survives where D8 and D1 do not look
Severity: C
Location: design.md § D8, § D1; requirements.md AC-4.3
Defect: The claim is in `prompts/setup-kiro.txt` (the "Why `python`" paragraph) and in the `hooklib.py` module
docstring (WHY PYTHON); D8 aims the drop at `prompts/setup-claude.txt`, whose Part 6.2 paragraph does not contain the
phrase (it says "`python` is resolved on PATH and spawned directly"), and D1 leaves the hooklib header, so the AC-4.3
phrase test fails on `setup-kiro.txt` as designed.
Proposed-edit: D8 `setup-kiro.txt` bullet, append "Its 'Why `python`' paragraph drops 'and resolves on PATH on every
machine'."; D8 `setup-claude.txt` bullet, replace "drops 'resolves on PATH on every machine'" with "replaces '`python`
is resolved on PATH and spawned directly' with the hook interpreter resolved on PATH"; D1, append "The module
docstring's WHY PYTHON drops 'resolves on PATH on every machine'."

### C2 — D5 renames two self-test lines that AC-2.4 keeps
Severity: C
Location: design.md § D5 (`_selftest_checks`); requirements.md AC-2.4
Defect: D5 replaces "`python` resolves on PATH" and "`python` on PATH is a working interpreter" with new labels, while
AC-2.4 has a python host report "the lines it reports today"; nothing reads the labels (they occur only in
`hooks.py` `_selftest_checks`), so nothing breaks, but the design contradicts the criterion's letter.
Proposed-edit: D5 first bullet, replace the two quoted labels with "today's labels with the hook interpreter's name in
place of `python` (`` `<name>` resolves on PATH ``, `` `<name>` on PATH is a working interpreter ``), so a python
host prints today's lines; on `InterpreterNotFound` the FAIL line names both names".

### C3 — the new settings-field reads have only literal precedent
Severity: C
Location: design.md § D2, § D3, § D5
Defect: The per-host block, `local_registration` and `per_host_check` read and write the settings fields `hooks`,
`type`, `command`, `args`, `timeout` and `matcher`; `coding-standards.md` rule 1 requires constants, and the functions
they extend (`registration_block`, `_is_framework_entry`, `_launch_fields`) use string literals.
Proposed-edit: D2, append "The settings field names the new code reads and writes are module constants of `hooks.py`
(`coding-standards.md` rule 1)."

### C4 — `e2e` reads as a pytest marker that does not exist
Severity: C
Location: design.md § Test plan
Defect: No `e2e` marker is registered (`pyproject.toml` `[tool.pytest.ini_options]`, `src/hooks/tests/pytest.ini`),
and this repository's `e2e` check group (`scripts/run_checks.py` `E2E_DIR`, `ON_REQUEST_GROUPS`) runs `test/e2e/`,
not the `tests` group the `verify` job runs.
Proposed-edit: replace "`e2e` marks a real subprocess" with "`e2e` labels a row that spawns a real subprocess; it is no
pytest marker, and the rows run in the `tests` group".

### C5 — the usage text does not learn the two new subcommands
Severity: C
Location: design.md § D2, § D6
Defect: `main()` prints the module docstring as its usage and its unknown-event message lists `selftest |
registration`; D3 adds `registration --local` and D6 adds `interpreter` without naming either text, and the
docstring's "HOW IT IS REGISTERED (exec form, `python`, ...)" omits the per-host entry.
Proposed-edit: D6, append "The module docstring's Usage and HOW IT IS REGISTERED name `interpreter`,
`registration --local` and the per-host entry; the unknown-event message names `interpreter`."

### D1 — `InterpreterNotFound` departs from the `...Error` naming of the project's exceptions
Severity: D
Location: design.md § D1
Defect: `GitHubAPIError`, `CiError`, `ConfigError`, `GitError`, `HostError` and `RowError` end in `Error` (one outlier,
`SuiteSlotTimeout`); `src/hooks/ruff.toml` selects no `N` rules, so lint does not flag it.
Proposed-edit: `InterpreterNotFoundError`.

### D2 — prompt phrase tests in a module named for the Kiro descriptors
Severity: D
Location: design.md § Test plan (AC-4.1..AC-4.3)
Defect: The `setup-claude.txt` and `update.txt` phrase tests land in `test/test_kiro_hook_commands.py`; the
repository names prompt-phrase modules `test_setup_prompts_<topic>.py` or `test_<topic>_prompts.py`.
Proposed-edit: the AC-4 phrase tests go in `test/test_setup_prompts_hook_interpreter.py`.

### D3 — the Windows scratch venv is built through the name the test restricts
Severity: D
Location: design.md § Test plan (the restricted PATHs)
Defect: "a `python -m venv --without-pip`" names `python` from PATH.
Proposed-edit: "a `sys.executable -m venv --without-pip`".

Verdict: NOT-READY (A+B = 1)
NOT-CLEAN (0 A, 1 B)
