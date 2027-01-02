# Test architect — tasks review, iteration 02 (delta, issue #229)

## Iteration 01 findings

- B1 — FIXED. 3.3 now runs `test_the_gate_hands_on_both_lines_of_the_setup_child` with `lib.hook_interpreter`
  replaced through `monkeypatch`, and that replacement reaches the gate. `load_gate` loads `src/hooks/gate_git_hooks.py`
  under a name of its own, but its `import hooklib as lib` binds the same `hooklib` module the test module imports.
  `_interpreter_line` also looks `lib.hook_interpreter` up at call time. A fake that raises
  `lib.HookInterpreterNotFoundError` with `details={"python": None}` therefore lands in its `except` branch.
  `_describe_resolution(path=None)` returns `not found`, and `_with_interpreter_line` appends `INTERPRETER_LINE` after
  the child's two lines, so the row is red. After 3.6, `run` hands on `completed.stdout` and calls no lookup, so the
  same row goes green. The patch target still exists after 3.6: 3.6 restates only the docstring of `hook_interpreter`,
  and `hooks.py` `_resolve_hook_interpreter` still calls it. Inside the row nothing else calls `lib.hook_interpreter`.
  The setup child is a subprocess, and the row never runs `hooks.py`.
- C1 — FIXED. 2.1 now names AC-4.1's row and `--replace-all framework.gitHookCommand`.
- C2 — FIXED. 1.1 says that P1 drives `_write_config(git=, common=, arguments=)`. Today's signature is
  `_write_config(*, git, arguments)`, so `common` is a new keyword, asserted first under § Every wave
  (`require_keyword`).
- C3 — FIXED. In 2.1, `host_command()` is read inside a row. `MALFORMED_RECORDS` already exists in
  `src/payload/test/test_setup_hooks.py`, so 2.4's load at import does not depend on 2.1.
- C4 — FIXED. 3.4 builds the foreign hooks from `RECORD_KEY` and `HOOK_COMMANDS[0]`. That gives the line quoted in
  design § The header, which Python parses as one string statement.

## New findings

### C1 — AC-3.4's trace leaves out the gate row and the gate change
Severity: C
Location: tasks.md § Wave 3, tasks 3.3 and 3.6 `Validates:`; § Coverage, row AC-3.4
Defect: The trace for AC-3.4 names only 2.1, 2.3 and 2.6. It leaves out the one row that fails while the gate still
judges an interpreter (3.3) and the change that removes that judgement (3.6). On a host where `python` is not found,
those two are what make AC-3.4 hold at session start.
Proposed-edit: in 3.3 replace "Validates: AC-3.2, UB-1, UB-6" with "Validates: AC-3.2, AC-3.4, UB-1, UB-6". In 3.6
replace "Validates: AC-3.2, AC-3.3, UB-6" with "Validates: AC-3.2, AC-3.3, AC-3.4, UB-6". In § Coverage replace
"| AC-3.4 | 2.1, 2.3 | 2.6 |" with "| AC-3.4 | 2.1, 2.3, 3.3 | 2.6, 3.6 |". These edits add no new criterion id.

## Checked in the revised text, no finding

- 2.3's own `host_command()`. DL-014's evidence holds: `src/payload/scripts/framework_installer/layout.json` installs
  `src/hooks/`, which includes the gate module's tests, and has no `src/payload/test/test_setup_hooks.py` row.
  `setup_source()` already picks either the product or the installed `scripts/setup_hooks.py` (`SETUP_SOURCES`).
  Design § Testing Strategy builds both helpers on `select_command`, so they cannot name different commands on one
  host. 2.3 no longer reads 2.1's file, so no task in wave 2 depends on another. Its red is the `select_command` /
  `PROBE_TIMEOUT_SECONDS` assertion, raised when the row runs, not at collection.
- 2.2's red. `src/payload/test/test_framework_installer_commands.py` already loads modules by path
  (`importlib.util`) and defines `require_keywords`, so the seam assertion can be written.
- 3.4's "as `test_the_first_two_lines_are_the_header` builds them". This names a method, not a file. 3.4 imports
  nothing from 3.1's module, and design § The header and its "The tests" bullet state how to build the line. This is
  not a dependency inside wave 3.
- 3.3's "Passes before: every other row". Once `patch_which` is gone, the exact-output rows do a real lookup of
  `python`. That lookup resolves in the project venv (`venv/Scripts/python.exe`) and on both CI legs, whose jobs start
  `python scripts/run_checks.py` and `python scripts/run_tests.py` (`.github/workflows/ci.yml`).
- Each wave's files are still disjoint. In wave 3, 3.3 owns `src/hooks/tests/test_gate_git_hooks.py` and
  `src/hooks/tests/test_hook_interpreter.py`, and 3.6 owns `src/hooks/gate_git_hooks.py` and `src/hooks/hooklib.py`.
  Wave 3's first command includes `src/hooks/tests`, so both edited test modules run in the red capture and in the
  green capture.

## Coverage

| Criterion | Task ids | Status |
|---|---|---|
| AC-1.1 | 2.1 (P2, `--get-all` over three forms), 2.4, 3.4 | COVERED |
| AC-1.2 | 2.1 (P2, `find_command`, `run_probe`), 2.4 (`test_both_path_lookups_agree`) | COVERED |
| AC-1.3 | 2.1 (`COMMAND_CASES`), 2.5 | COVERED |
| AC-2.1 | 3.1, 3.2, 3.4, F.1 | COVERED |
| AC-2.2 | 2.1 | COVERED |
| AC-3.1 | 2.1 (P2), 2.2 | COVERED |
| AC-3.2 | 2.1, 3.3 | COVERED |
| AC-3.3 | 2.1 | COVERED |
| AC-3.4 | 2.1, 2.3; gate path 3.3 (the `hook_interpreter` fake) | COVERED (C1) |
| AC-4.1 | 1.1, 2.1 (the record write) | COVERED |
| AC-4.2 | 1.1 (P1 on `_write_config`), 2.1 (the record write) | COVERED |
| AC-5.1 | 3.4, F.1 | COVERED |
| AC-5.2 | 3.4, F.1 | COVERED |
| UB-1 | 2.1, 2.3, 3.3 | COVERED |
| UB-2 | 3.1, 3.4 | COVERED |
| UB-3 | 2.5, 3.1 | COVERED |
| UB-4 | 3.1, 3.2, F.1 step 4 | COVERED |
| UB-5 | 1.2 | COVERED |
| UB-6 | 2.3, 3.3 | COVERED |

19 criteria: 19 COVERED, 0 GAP. 0 A, 0 B, 1 C, 0 D.

Verdict: READY
