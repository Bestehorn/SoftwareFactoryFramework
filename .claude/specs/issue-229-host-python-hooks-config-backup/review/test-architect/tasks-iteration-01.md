# Test architect — tasks review, iteration 01 (issue #229)

### B1 — No row of wave 3 fails while the gate still judges an interpreter
Severity: B
Location: tasks.md § Wave 3, task 3.3
Defect: 3.3 drops every `patch_which`, so each gate row runs the real `shutil.which("python")`, which resolves wherever the suite runs (every CI leg starts `python scripts/run_checks.py`). A 3.6 that leaves `run` returning `lib.allow(stdout=_with_interpreter_line(text=completed.stdout))` therefore passes every row of the wave, as 3.3's "Passes before: every row" states.
Material-because: AC-3.4 (Glossary "Session start" includes the gate). On the host this change is for, where `python` is not found and the recorded `python3` works, that gate still prints `GIT HOOKS CANNOT RUN: the git hooks start with "python" ...`: wrong-behaviour that no test catches.
Proposed-edit: replace "Passes before: every row (today's gate adds a line only where `python` does not resolve)." with "`test_the_gate_hands_on_both_lines_of_the_setup_child` runs with the gate's `lib.hook_interpreter` replaced, through `monkeypatch`, by a fake that raises `HookInterpreterNotFoundError` naming `python` as not found, so a gate that still judges an interpreter prints a third line. Red: that row (today's `run` appends `INTERPRETER_LINE`). Passes before: every other row."

### C1 — AC-4.1's row does not cover the record write
Severity: C
Location: tasks.md § Wave 2, task 2.1
Defect: 2.1 adds the record write to AC-4.2's row and to P1, but not to `test_each_write_copies_the_config_file_first`. If 1.1's `CopyCheckingGit` lists the writes it expects, 2.6's `write_record` fails it at wave 2's green run. If it matches writes by key, the record write is never checked. (AC-4.2's record case still shows that this write has a copy, so this is not a gap.)
Proposed-edit: after "AC-4.2's row and P1 gain the record write" insert ", and so does AC-4.1's row (its `CopyCheckingGit` counts `--replace-all framework.gitHookCommand` as a write)".

### C2 — P1 does not name what it drives
Severity: C
Location: tasks.md § Wave 1, task 1.1 (P1)
Defect: Suppose a P1 draw removes the written key's own line. By design § Data "Prior settings" that is no damage (the written key is left out of the comparison), so `_write_config` returns. If P1 runs through `enable` or `main`, the read-back that follows (`_write_and_verify`, `set_push_default`) then raises `SetupHooksError`. Neither branch of P1 names that outcome, so correct code fails the property.
Proposed-edit: after "and over the three forms" insert "; P1 drives `_write_config(git=, common=, arguments=)` with a `DamagingGit`, the step C3 defines, never a form".

### C3 — A `host_command()` at import turns wave 2's red into collection errors
Severity: C
Location: tasks.md § Wave 2, task 2.1
Defect: `test/test_git_hooks.py` loads `src/payload/test/test_setup_hooks.py` at import (`SETUP_HOOKS_TESTS`, for `MALFORMED_RECORDS`), and `COMMAND_CASES` is a module constant. An expected `LINE_COMMAND` built there calls `host_command()` at import, so before 2.6 both modules fail at collection. That breaks § Every wave "never on import or collection".
Proposed-edit: after "`World.project()` writes the record `host_command()` first" insert "; `host_command()` and every `setup_hooks` name these rows add are read inside a row, never at import (`test/test_git_hooks.py` loads this module at import)".

### C4 — The restated foreign hooks follow the template's current lines
Severity: C
Location: tasks.md § Wave 3, task 3.4 (`e2e_git_hooks.py`)
Defect: Read from `templates/githooks/pre-commit` before 3.5, "the template's first two lines" are `#!/usr/bin/env python` and the opening `"""` of its docstring. Each foreign hook is then a file Python cannot parse, so during the wave's red capture `test_git_never_chose_the_foreign_hooks` cannot see a run.
Proposed-edit: after "`e2e_git_hooks.py` as \"Pins this change restates or removes\" states" insert "(the foreign hooks' two lines built from `setup_hooks.RECORD_KEY` and `HOOK_COMMANDS[0]`, as `test_the_first_two_lines_are_the_header` builds them)".

## The five noted places

1. The gate change C5 (3.3): a defect, B1.
2. AC-5.2's end-to-end row (3.4): acceptable. Its assertions (exit 1, `restored`, the snapshot bytes, the copy's bytes) can hold together only after a detected damage and a restore, so the row fails on code that lacks either. Its unit twin, 1.1's truncation case over the same `_write_config`, goes red in wave 1. It cannot be written earlier, because "In that clone" needs 2.4's `python3_only_path`.
3. Wave 2's project fixtures (2.1 `World.project()`, 2.3): acceptable. The red comes from the precondition assertion that § Every wave prescribes. Each new row's own oracle reads state today's code never writes: the record through `--get-all`, `LINE_COMMAND`, `SESSION_COMMAND_SET`, `PROBE_TIMEOUT_SECONDS`. See C3.
4. The AC-4.2 row split across waves: acceptable. Wave 1's cases go red in wave 1 (no write makes a copy today). The record case goes red in wave 2 on the `write_record` and `select_command` assertions. P1 follows the same split, each part placed where its code exists.
5. `e2e_git_hooks.py` (3.4): acceptable. C5 forces the restatement: `write_isolation` reads `GIT_HOOK_INTERPRETER` from `GATE_SOURCE`, which is an `AssertionError` once 3.6 lands. After 3.5 each foreign hook still starts a working command on its own file and writes its marker, so the row can fail. See C4.

No finding on: test-before-implementation order in each wave; disjoint files within each wave (wave 2: six files across six tasks; wave 3: 3.1 to 3.8). The wave commands: wave 1's holds every module that loads or runs `setup_hooks.py` or `git_hook_stubs.py`, and wave 3's unit command holds all of those plus every reader of the templates, the gate, `hooklib.py` and the texts under `test/`, `src/hooks/tests/` and `src/payload/test/`. The end-to-end module runs in wave 3's second command and in CI's `installer-e2e` (`ci.yml` matrix `ubuntu-latest`, `windows-latest`, the same command; `pytest.ini` `python_files = e2e_*.py`). AC-5.1's red: `#!/usr/bin/env python` on `python3_only_path`. Also clean: 2.4's red through the `ast` reads (`hooklib`'s `HOOK_INTERPRETERS` and `STORE_ALIAS_MARK` are literals), 1.2 as a guard of UB-5, F.1 steps 3, 4 and 6, and the coverage table.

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
| AC-3.4 | 2.1, 2.3; gate path 3.3 | GAP (B1) |
| AC-4.1 | 1.1 | COVERED (C1) |
| AC-4.2 | 1.1 (P1), 2.1 (the record write) | COVERED (C2) |
| AC-5.1 | 3.4, F.1 | COVERED |
| AC-5.2 | 3.4, F.1 | COVERED |
| UB-1 | 2.1, 2.3, 3.3 | COVERED |
| UB-2 | 3.1, 3.4 | COVERED |
| UB-3 | 2.5, 3.1 | COVERED |
| UB-4 | 3.1, 3.2, F.1 step 4 | COVERED |
| UB-5 | 1.2 | COVERED |
| UB-6 | 2.3, 3.3 | COVERED |

COVERED 18, GAP 1 (AC-3.4).

Verdict: NOT-READY (0 A, 1 B)
