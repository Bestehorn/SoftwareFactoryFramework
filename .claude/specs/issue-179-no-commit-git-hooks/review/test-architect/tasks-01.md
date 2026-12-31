# Test architect: issue #179, tasks iteration 01

Verdict: NOT-TEST-READY (0 A, 1 B). COVERED 45, GAP 1.

## Findings

### B1 — T-8 drops the committed-record run of the existing hook rows (UB-1)
Severity: B
Location: tasks.md § Wave 2, T-8
Defect: T-8 says "The existing rows hold unchanged (UB-1)". Design § Correctness Properties UB-1 runs the existing rows of
  `test_git_hooks.py` "with no record and with a `committed` record". No row of `test/test_git_hooks.py` writes an
  install-mode record today: its only record constant is `ROOT_RECORD_NAME`. Rule 6 runs
  `install_mode.py set --mode <answer>` first, so every committed install that the prompt sets up holds a `committed`
  record.
Material-because: UB-1 ("absent or holds `committed`"). Under a `committed` record, no hook row runs the pre-commit
  stage, the pre-push type check or the outage-marker suite. Only AC-2.8's mirror-copy row starts the program under that
  record.
Proposed-edit: in T-8, replace "The existing rows hold unchanged (UB-1)" with "The existing hook rows run with no
  record and, parametrised, under a `committed` record, with their oracles unchanged (UB-1; these rows pass on today's
  code)".

### C1 — Platform-bound rows must not skip
Severity: C
Location: tasks.md § Wave 2, T-8
Defect: AC-2.7, and AC-2.4's case of a file without the execute bit, hold only where `os.name != "nt"`. T-8 says what
  runs where, but it does not say how such a row behaves on the other OS. No test under `src/` or `test/` carries
  `skipif` or `pytest.skip` except the guard in `test/test_forge_suite_layout.py`, which forbids them.
Proposed-edit: append to T-8: "A row whose oracle holds on one OS only carries its other-OS branch under `ON_WINDOWS`,
  as `test_enable_sets_the_execute_bits_only_on_posix` does, and has no skip mark and no empty parameter set."

### C2 — The hook-files row keeps its step and absent phrases
Severity: C
Location: tasks.md § Wave 2, T-9
Defect: In `DIVERGING_STEPS`, today's hook-files row also pins #209's deletion through
  `absent=(DELETED_HOOK_FILES_ITEMS, DELETED_SETUP_SCRIPT)`. T-9 names the change to its branch and to its names only,
  so a rewrite of the row could drop that guard.
Proposed-edit: in T-9, after "name `--hook-source`", insert ", their `step` and the hook-files row's `absent` unchanged".

### C3 — The `-c` half of AC-7.5's row can pass on an allowed command
Severity: C
Location: tasks.md § Wave 1, T-4
Defect: `gate_tdd._classify_simple` refuses `-c core.hooksPath=` only before a `commit` or `push`. For any other
  command, `run` allows, and its stderr is empty, so "holds no `.githooks`" passes on it.
Proposed-edit: replace "(the reason `run` gives for `git config core.hooksPath x` and for `-c core.hooksPath=x` holds no
  `.githooks`)" with "(for `git config core.hooksPath x` and for `git -c core.hooksPath=x commit -m x`, `run` exits 2, and
  its reason holds no `.githooks`)".

### C4 — Wave 1 does not run the committed e2e that T-1 and T-5 reach
Severity: C
Location: tasks.md § Notes
Defect: T-1 claims that `test/e2e_installer/e2e_git_hooks.py` stays green. T-5 changes `enable`, which that module's
  `framework_install.py install` calls. The module first runs in wave 2's run, after wave 1 has been committed.
Proposed-edit: in Notes, wave 1's list, after "`src/payload/test/test_framework_installer_commands.py` (UB-3)", add ",
  and `test/e2e_installer/e2e_git_hooks.py` (T-1, UB-2)".

## Checks that hold

The red claims match today's code:

- **T-2.** `setup_hooks._parser` defines only `--session-start`, so `--hook-source` exits 2. `session_start` returns
  `EXIT_NOT_JUDGED` on a no-commit install.
- **T-3.** The gate's child exits 3, so the gate prints nothing. `INTERPRETER_LINE` reads "the tracked hooks start with".
- **T-4.** `gate_tdd.run` names ".githooks/".
- **T-8.** The template's `GitHook.run` reads no install-mode record, and `HOOKS` holds only the two stages.
- **T-9.** Rule 8 holds "skipped: #179" three times. The bullet in Part 12.1 is one prose sentence that names both
  `gate_git_hooks.py` and "a no-commit install is skipped", so `_units` sees it.
- **T-10.** Today's `PreCommitHook.check` raises `MissingToolError` when the venv holds `python` only.

T-1 keeps its consumers green:

- `test_git_hooks.py` and `e2e_git_hooks.py` read `RecordedCall` by attribute.
- `test_framework_root_agreement.calls_in` ignores any line that is not `STUB|`, `ARG|` or `END|`.
- `refuse_unknown_programs` refuses the `python <script>` key today, as T-1 states.

Order and dependencies:

- The files of each wave are disjoint, and every TEST task comes before its IMPL.
- The cross-wave dependencies all point to earlier waves: T-8 and T-10 on T-1 and T-5.
- `git_hook_stubs.py` belongs to T-1 alone.
- `installer-e2e` runs on `[ubuntu-latest, windows-latest]`, and `test/e2e_installer/pytest.ini` collects `e2e_*.py`.
- T-14 names the `tests` leg as the verdict on the whole suite.

The removed rows, `test_a_no_commit_install_is_left_untouched` and the gate's no-commit row, pin behaviour that the
spec changes: Deviation 2 and § Existing tests that change.

## Coverage

| ID | Test task(s) | Status |
|---|---|---|
| AC-1.1 | T-2 | COVERED |
| AC-1.2 | T-2 (property, empty-global example, failed record write) | COVERED |
| AC-1.3 | T-2, T-10 | COVERED |
| AC-1.4 | T-2 (`AnsweringGit`) | COVERED |
| AC-1.5 | T-2 | COVERED |
| AC-1.6 | T-2, T-10 | COVERED |
| AC-1.7 | T-2 | COVERED |
| AC-1.8 | T-2 | COVERED |
| AC-1.9 | T-2, T-10 | COVERED |
| AC-2.1 | T-8 (incl. `<common>` mirror row, rules agree), T-10 | COVERED |
| AC-2.2 | T-8, T-10 | COVERED |
| AC-2.3 | T-8, T-10 | COVERED |
| AC-2.4 | T-8 | COVERED |
| AC-2.5 | T-8 (pure, `windows=True`) | COVERED |
| AC-2.6 | T-8 | COVERED |
| AC-2.7 | T-8 | COVERED |
| AC-2.8 | T-8, T-10 | COVERED |
| AC-3.1 | T-8, T-10 | COVERED |
| AC-3.2 | T-8, T-10 | COVERED |
| AC-3.3 | T-8 | COVERED |
| AC-4.1 | T-8, T-10 (with T-1 `cwd`) | COVERED |
| AC-4.2 | T-8 (with T-1 status key) | COVERED |
| AC-4.3 | T-8, T-10 | COVERED |
| AC-4.4 | T-8 | COVERED |
| AC-4.5 | T-8 | COVERED |
| AC-5.1 | T-2 | COVERED |
| AC-5.2 | T-2, T-10 | COVERED |
| AC-5.3 | T-2 | COVERED |
| AC-5.4 | T-3 | COVERED |
| AC-5.5 | T-2 | COVERED |
| AC-5.6 | T-2 | COVERED |
| AC-6.1 | T-8, T-10 | COVERED |
| AC-6.2 | T-2 | COVERED |
| AC-7.1 | T-9 | COVERED |
| AC-7.2 | T-9 | COVERED |
| AC-7.3 | T-9 | COVERED |
| AC-7.4 | T-9 | COVERED |
| AC-7.5 | T-4 | COVERED |
| UB-1 | T-8: no record, and AC-2.8's committed row only | GAP (B1) |
| UB-2 | T-2 | COVERED |
| UB-3 | T-2; `test_framework_installer_commands.py` in wave 1 | COVERED |
| UB-4 | T-8; `test_framework_root_agreement.py` | COVERED |
| UB-5 | T-2 | COVERED |
| UB-6 | T-9; `test_git_hooks_texts.py`, `test_run_checks.py` | COVERED |
| UB-7 | T-4 | COVERED |
| UB-8 | T-2, T-3 | COVERED |

NOT-TEST-READY (0 A, 1 B)
