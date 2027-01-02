# DevOps review — issue #229 design, iteration 01

### A1 — On Linux the PATH helper turns `python3` into the stand-in as well
Severity: A
Location: design.md § Testing Strategy, "The PATH with one working candidate" (`python3_only_path`, first bullet)
Defect: In a POSIX venv `bin/python3` is a relative link to the file named after the creating interpreter — `bin/python`
  when the suite runs as `python scripts/run_tests.py` (every ci.yml job; `run_tests.py` starts pytest with
  `sys.executable`) — so keeping `bin/python3` and replacing `bin/python` with the exit-1 script leaves `python3`
  resolving to that script, and a write through the existing `bin/python` link lands on the base interpreter (CPython
  3.10 `Lib/venv/__init__.py`: `setup_python` POSIX branch `copier(context.env_exe, path, relative_symlinks_ok=True)`
  for `python3` and `python3.<minor>`; `symlink_or_copy` `os.symlink(os.path.basename(src), dst)`;
  `ensure_directories` `context.env_exe = os.path.join(binpath, exename)` from `sys._base_executable`; `main`
  `use_symlinks = True` off Windows).
Material-because: AC-5.1 — on `ubuntu-latest` no candidate is a working candidate on that PATH, so `install` fails
  (AC-3.1) and neither the AC-5.1 row in `installer-e2e` nor the AC-2.1 row in the ubuntu `verify` tests leg can pass;
  the write-through reading of "replaces" overwrites the host's interpreter (data-loss on a developer machine).
Proposed-edit: replace the bullet with: "Outside Windows it reads `os.path.realpath` of `bin/python3`, removes
  `bin/python`, `bin/python3` and `bin/python3.<minor>` (a POSIX venv makes `python3` and `python3.<minor>` relative
  links to the file named after the creating interpreter, CPython `Lib/venv/__init__.py` `setup_python`), makes
  `bin/python3` a link to that real path, and writes `bin/python` as a new executable `#!/bin/sh` script that exits 1."

### C1 — The hook-time failure names no remedy
Severity: C
Location: design.md § Error handling (the "At hook time" paragraph); C6 (the map sentence)
Defect: A recorded command that no longer starts fails every commit and push with the shell's
  `exec: <command>: not found`, and no planned text says that the next session start or a fresh run of the setup step
  (which rewrites the record on every run, § Data "The record") repairs it, so an operator outside a session sees only
  `--no-verify` as a way out. (A defect in the header itself is undone by writing fixed `.githooks/` files into the
  working tree, which the fixing commit itself runs because `.githooks` resolves per working tree; the setup step does
  not rewrite `.githooks/` in a committed install, so it is not that remedy.)
Proposed-edit: C6, the map's added sentence ends with: "; a commit that fails with `exec: <command>: not found` is
  repaired by the next session start or by running the setup step again, which selects anew."

### C2 — The bound row covers the probes, not the guarded writes around them
Severity: C
Location: design.md C2 (the `<bound>` paragraph); § Testing Strategy, UB-6 row
Defect: `test_the_setup_childs_probes_fit_within_its_bound` compares only `len(HOOK_COMMANDS)` times
  `PROBE_TIMEOUT_SECONDS` with `gate_git_hooks.SETUP_TIMEOUT_SECONDS`, while the hooks-path write before the probes and
  the record write after them (copy, two listings, write) run inside the same gate bound; the gate's timeout kills the
  child (`subprocess.run` with `timeout`), and a kill inside `_write_config` leaves its copy, inside `_restore` leaves
  `<common>/config.lock`, over which git refuses every later config write.
Proposed-edit: § Residuals, add: "A gate timeout that kills the setup child inside a guarded write leaves its copy, and
  inside `_restore` leaves `<common>/config.lock`. Findings-ledger row."

### C3 — Copies of refused writes are never removed
Severity: C
Location: design.md § Data "The copy"; C3 step 6
Defect: A write git refuses without changing the file (non-zero exit under a held `config.lock`) is a damaging write, so
  its byte-identical copy is kept; while the refusal persists, each session start that needs a write keeps one more
  `config.framework-backup-*` in the common directory, each holding the config's bytes, and no step removes them.
Proposed-edit: § Residuals, add: "Copies kept after a damaging write (`config.framework-backup-*`) are removed by no
  framework step. Findings-ledger row."

### D1 — "Failure line" is not defined for the command part
Severity: D
Location: design.md C4, `session_start` bullet "It exits 1 where either line is a failure line"
Defect: Which command-part lines count as failure lines is left to § Error handling and the AC-3.3 row.
Proposed-edit: "It exits 1 where either line is a failure line (`SESSION_FAILED` or `SESSION_NO_COMMAND`), 0 where it
  judged otherwise, and 3 where it did not judge (only the top level is judged, UB-6)."

## Areas checked with no A/B finding

- CI wiring: `test/e2e_installer/pytest.ini` `python_files = e2e_*.py` collects `e2e_hook_command.py`; ci.yml
  `installer-e2e` (ubuntu-latest, windows-latest, `fail-fast: false`) runs it and `report` fails unless the job
  succeeded; no workflow (toolchain) edit is needed. Both rows are scripted, with no `--no-verify` and no human step.
- Mixed versions: the new child keeps exit statuses 0, 1 and 3, which the old gate maps, and the old hook program
  never reads `framework.gitHookCommand`, so update.txt step 3 writing the record before step 5, this repository before
  promotion, and a rollback to an older release all keep working hooks.
- Time bound: at most `len(HOOK_COMMANDS)` probes per session start (C4 reuses the recorded probe); the gate keeps
  `SETUP_TIMEOUT_SECONDS` and its own timeout line, so the session start still never blocks (UB-6).
- Observability: every new failure reaches the agent as a session-start line or the command line's standard error,
  names the write and the copy, and maps to the existing exit statuses.

NOT-CLEAN (1 A, 0 B)
Verdict: NOT-READY (A+B = 1)
