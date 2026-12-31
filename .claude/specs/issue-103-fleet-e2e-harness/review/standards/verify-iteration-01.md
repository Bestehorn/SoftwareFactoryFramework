# Standards review — issue #103 implemented diff, verify iteration 01 (origin/main...d4e0bee)

## A/B findings

### B1 — Thirteen new call sites pass by position an argument their callee takes by name
Severity: B
Location: `test/e2e/fake_claude.py` `load_script`, `_group_entries`, `_source_entries`; `test/test_e2e_layout.py`
`verdict_problems`, `scenario_modules`, `e2e_python_files`,
`test_no_path_under_the_e2e_suite_is_named_for_the_default_collection`; `test/test_fake_claude.py` `_refusal_problems`,
`_names_any_path`, `_transcript_problems`, `_imports`,
`test_the_turn_limit_ends_a_session_its_stop_entry_keeps_going_with_an_error`
Defect: these calls pass their argument by position although each callee takes it by name: `enumerate(raw_steps)`,
`enumerate(handlers)`, `enumerate(groups)`; `enumerate(lines)`, `enumerate(before)`,
`E2E_DIRECTORY.glob(SCENARIO_FILES)`, `E2E_DIRECTORY.rglob(PYTHON_FILES)`, `E2E_DIRECTORY.rglob(EVERY_PATH)`;
`naming.search(run.stderr)`, `_path_naming(path=path).search(text)`, `counter.with_name(counter.name + OFFSET_SUFFIX)`,
`ast.walk(tree)`, `LIMIT_NAMING.search(text)`. For the fake, design.md § Components also states "every call names its
arguments".
Evidence: the same change names these callees elsewhere (`test_fake_claude.py` `_events`
`enumerate(iterable=…, start=1)`; `test_e2e_layout.py` `scenario_call_problems` `ast.walk(node=…)`; `fake_claude.py`
`matches` `re.search(pattern=…, string=…)`). On the venv's Python 3.14.2, `enumerate(iterable=…)`,
`Pattern.search(string=…)`, `Path.glob(pattern=…)`, `Path.rglob(pattern=…)`, `Path.with_name(name=…)` and
`ast.walk(node=…)` all run. Callees that have no keyword form are not counted: `add_argument`'s `*name_or_flags`,
`st.one_of`, `ImportError`, `Path.relative_to` and the `str`, `dict` and `list` methods.
Material-because: unmaintainable-by-rule `coding-standards.md` (rule 4, "Named parameters at all call sites"). The
three sites in the fake also contradict design.md § Components.
Proposed-edit: `enumerate(iterable=raw_steps)`, `enumerate(iterable=handlers)`, `enumerate(iterable=groups)`,
`enumerate(iterable=lines)`, `enumerate(iterable=before)`, `E2E_DIRECTORY.glob(pattern=SCENARIO_FILES)`,
`E2E_DIRECTORY.rglob(pattern=PYTHON_FILES)`, `E2E_DIRECTORY.rglob(pattern=EVERY_PATH)`,
`naming.search(string=run.stderr)`, `_path_naming(path=path).search(string=text)`,
`counter.with_name(name=counter.name + OFFSET_SUFFIX)`, `ast.walk(node=tree)`, `LIMIT_NAMING.search(string=text)`.

## C/D findings

### C1 — `test/test_e2e_layout.py` imports `pluggy`, which `pyproject.toml` does not declare
Severity: C
Location: `test/test_e2e_layout.py` module imports; `test_an_e2e_run_is_one_process`
Defect: this is the only `import pluggy` under `src/` and `test/`. The `dev` extra lists `pytest`, `pytest-cov`,
`pytest-xdist` and `hypothesis` but not `pluggy`, so the import depends on pytest requiring it. Neither the design nor
a commit flags the import.
Evidence: `dependencies.md` items 2 and 3 ("Review `pyproject.toml` for needed changes", "Flag every dependency change
explicitly").
Proposed-edit: add `"pluggy",  # test/test_e2e_layout.py reads the conftest's hookimpl options` to
`[project.optional-dependencies] dev`, or record in the spec's decision log that the import relies on pytest's own
`pluggy` requirement.

### C2 — design.md D3's `hang` row says `threading.Event().wait()`, but the fake waits in one-second steps
Severity: C
Location: design.md § D3 table, `hang` row; `test/e2e/fake_claude.py` `SessionLeg._hang`, `HANG_STEP_SECONDS`
Defect: the design says the fake "blocks on `threading.Event().wait()` until a signal ends the process". The code
loops on `never_set.wait(timeout=HANG_STEP_SECONDS)` (commit 80efdb4: "waits out a hang in one-second steps"). Neither
design.md nor the decision log records this deviation.
Evidence: `post-activity.md` item 4 ("Flag deviations between docs and implementation").
Proposed-edit: in § D3's `hang` row, replace "blocks on `threading.Event().wait()` until a signal ends the process"
with "waits on a `threading.Event` no one sets, `HANG_STEP_SECONDS` at a time, until a signal ends the process".

### D1 — The scenario re-declares constants that the fake exports
Severity: D
Location: `test/e2e/e2e_session_hooks.py` `TYPE_RESULT`, `RESUME_STATE_NAME`, `RUN_KEY_LENGTH`
Defect: `fake_claude` exports all three with the same values, and the module already reads `KEY_TYPE`, `KEY_IS_ERROR`,
`TEXT_ENCODING` and `DECODE_ERRORS` from it.
Proposed-edit: use `fake_claude.TYPE_RESULT`, `fake_claude.RESUME_STATE_NAME` and `fake_claude.RUN_KEY_LENGTH`, and
delete the three local definitions.

No finding on the following: ruff check and ruff format pass on the eight changed `.py` files. The JSON keys are named
constants. Nothing calls `print`, `os.path` or a relative import. `FakeClientError` takes `details=None`, and its three
subclasses group under it. The fake imports the standard library only. No child-only environment variable leaks. The
diff touches no `src/` file and no file in `config/toolchain.json` `files` (`ci.yml` is listed as the project's own).
Branch and commit subjects and bodies carry no attribution. `docs/aws-runner.md` "Verify", `docs/forLLMConsumption.md`
(24,827 B) and `docs/forge-suite.md` agree with the code and with `ci.yml`.

A: 0, B: 1, C: 2, D: 1

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
