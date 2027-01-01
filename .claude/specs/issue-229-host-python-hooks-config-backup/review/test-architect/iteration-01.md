# Test architect — design review, iteration 01 (issue #229)

### A1 — The POSIX one-candidate PATH leaves no working candidate
Severity: A
Location: design.md § Testing Strategy "The PATH with one working candidate", the outside-Windows bullet
Defect: In a POSIX venv `bin/<exename>` (the base executable's file name) is the one absolute link, and `python`, `python3`, `python3.<minor>` are relative links to it; the suite runs as `python` (CI `python scripts/run_tests.py`, whose pytest is `sys.executable -m pytest`), so `bin/python3` links to `python`, and replacing `bin/python` with the exit-1 script makes `python3` that script; written through the link instead, it overwrites the runner's interpreter.
Evidence: CPython `Lib/venv/__init__.py` `ensure_directories` (`env_exe = join(binpath, exename)`, `exename` from `sys._base_executable`), POSIX `setup_python` (`copier(context.env_exe, path, relative_symlinks_ok=True)` per suffix) and `symlink_or_copy` (`os.symlink(os.path.basename(src), dst)`); `src/payload/scripts/run_tests.py` `cmd = [sys.executable, "-m", "pytest", ...]`.
Material-because: AC-5.1 (a PATH on which exactly one other candidate works) and AC-2.1's row: on `ubuntu-latest` no candidate works, so `install` fails and both rows stay red whatever the product does; the write-through form is data-loss.
Proposed-edit: replace "It creates a venv with `sys.executable -I -m venv --without-pip`, as `recording_venv` does:" and its first bullet with "- Outside Windows it makes no venv: in a new directory, `python3` is a new symlink to `Path(sys.executable).resolve()` and `python` a new executable `#!/bin/sh` script that exits 1, so neither resolves through the other and nothing is written through a link. - On Windows it creates a venv with `sys.executable -I -m venv --without-pip`, as `recording_venv` does, and"; in the next paragraph read "that scripts directory" as "that directory".

### B1 — No row reads the record the no-commit form or `enable` writes
Severity: B
Location: design.md § Testing Strategy, the AC-1.1 row; § Correctness Properties P2
Defect: P2's oracle is `select_command`'s return and, where none works, no write; the only rows that read `framework.gitHookCommand` after a successful run are `test_the_command_line_replaces_an_earlier_record` (no mode named) and AC-5.1 (committed, through `install`). The AC-1.3 rows and the restated `e2e_no_commit_git_hooks.py` lines judge output only, so a no-commit command line or an `enable` that prints `LINE_COMMAND` and skips `write_record` passes every row.
Material-because: AC-1.1 ("from its command line in either install mode or from the installer's in-process call ... SHALL record the first working candidate ..., replacing any earlier record") is untested for the no-commit mode and for `enable` (DL-002's python3-only no-commit host).
Proposed-edit: restate the AC-1.1 row as "`test_the_command_line_replaces_an_earlier_record` runs over three forms: the committed command line and the no-commit command line given `--hook-source`, each in process through `main`, and `enable`; each over an earlier `python3` record and over a key with two values. Afterwards `git config --local --get-all framework.gitHookCommand` prints exactly the first working fake candidate. P2 runs through `main` in each mode and through `enable`, and for each assignment with a working member asserts that same read."

### C1 — The one-candidate PATH check has no name, and the local Windows run is not CI's Python
Severity: C
Location: design.md § Testing Strategy "The PATH with one working candidate"
Defect: "(a row asserts this)" names no row or file. The first wave's Windows run is the local paired run of `test/test_git_hooks.py` (the `verify` job runs on `ubuntu-latest` only) on this host's Python 3.14 (`venv/pyvenv.cfg` `version = 3.14.2`), so it proves the `PC/venvlauncher.c` copy. CI's 3.10 `PC/launcher.c` copy is proven only by AC-5.1's `windows-latest` leg.
Proposed-edit: "`test/test_git_hooks.py` `test_the_one_candidate_path_runs_only_python3`: on `python3_only_path`'s PATH, `shutil.which(cmd="python3", path=...)` started under `-I` prints this interpreter's `<major>.<minor>`, and `python` is not found on Windows and exits 1 elsewhere. It uses no setup-step name, so the wave's red capture shows the fixture working and the AC-2.1 row failing on the header alone. The local Windows run proves the copy for the host's Python, and the `installer-e2e` `windows-latest` leg proves it for CI's 3.10."

### C2 — The install row of AC-3.1 checks names, not what each candidate did
Severity: C
Location: design.md § Testing Strategy, AC-3.1 (`test_framework_installer_commands.py`)
Defect: AC-3.1 requires each candidate tried "and what it did". `test_install_fails_where_no_candidate_works` asserts the names only. `apply` is covered only through the shared `enable_tracked_hooks` (`framework_installer/commands.py`).
Proposed-edit: "... exits 1 with one reason `<name>: <did>` per candidate, the fakes' `did` texts. `apply` takes the same `enable_tracked_hooks`, whose `SetupHooksError` the existing `test_apply_enables_the_tracked_hooks` locked case shows failing `apply`."

No finding on: the wiring (`pytest.ini` `python_files = e2e_*.py` collects the module; `ci.yml` `installer-e2e` runs `test/e2e_installer` on both OSes); today's code (it fails AC-5.1, AC-2.1 and AC-5.2); the pins (each is replaced, or its removal is documented: DL-003, DL-006); the property tests (P1 and P2 only where an AC quantifies over an input domain).

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | P2 via `main`/`enable`; `test_the_command_line_replaces_an_earlier_record`; AC-5.1 | GAP (B1) |
| AC-1.2 | P2 over the eight `probe` outcomes; `test_find_command_searches_absolute_path_entries_only`; `test_run_probe_reports_this_interpreter` | COVERED |
| AC-1.3 | `COMMAND_CASES`, no-commit command-line rows expect `LINE_COMMAND` | COVERED |
| AC-2.1 | `test_the_hooks_start_with_the_recorded_command` + no-record control; `test_the_first_two_lines_are_the_header` | GAP (A1) |
| AC-2.2 | `test_selecting_and_recording_change_no_tracked_file` | COVERED |
| AC-3.1 | `test_no_working_candidate_fails_before_any_write`; `test_install_fails_where_no_candidate_works`; P2 | COVERED (C2) |
| AC-3.2 | in-process `session_start` (three record states); `test_the_gate_hands_on_both_lines_of_the_setup_child` | COVERED |
| AC-3.3 | in-process no-working row: `SESSION_NO_COMMAND`, exit 1, config bytes | COVERED |
| AC-3.4 | recorded-and-working row: silent, one probe, config bytes | COVERED |
| AC-4.1 | `test_each_write_copies_the_config_file_first` | COVERED |
| AC-4.2 | `test_a_damaging_write_is_restored_and_fails`; `test_a_failed_restore_names_the_copy`; `test_an_undamaged_write_leaves_no_copy`; P1; install/apply `config.lock` rows | COVERED |
| AC-5.1 | `e2e_hook_command.py` `test_install_records_the_one_working_command_and_the_hooks_run_under_it` | GAP (A1) |
| AC-5.2 | `e2e_hook_command.py` `test_a_damaging_write_leaves_the_config_file_as_it_was` | COVERED |
| UB-1 | existing setup-step and gate rows, record written first | COVERED |
| UB-2 | `test_git_hooks.py` hook rows; `e2e_git_hooks.py` foreign hooks | COVERED |
| UB-3 | `test_git_hooks.py` no-commit and chained-argument rows; `e2e_no_commit_git_hooks.py` | COVERED |
| UB-4 | byte-identity, parse and standard-library rows; `test_each_githooks_template_starts_with_the_header`; restated layout row; `test_the_row_ships_in_the_shared_tree` | COVERED |
| UB-5 | `test_plan_and_plan_only_write_no_git_config` (+ no backup); `test_install_plan_only_writes_nothing` | COVERED |
| UB-6 | existing top-level and timeout rows; `test_the_setup_childs_probes_fit_within_its_bound` | COVERED |

COVERED 16, GAP 3 (AC-1.1, AC-2.1, AC-5.1).

Verdict: NOT-READY (1 A, 1 B; A+B = 2)
