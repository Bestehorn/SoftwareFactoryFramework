# DevOps review — issue #229 design, iteration 02 (delta)

## Iteration-01 findings

- **A1 — FIXED.** § Testing Strategy, "The PATH with one working candidate": "Outside Windows it makes no venv: in a new
  directory, `python3` is a new symlink to `Path(sys.executable).resolve()` and `python` a new executable `#!/bin/sh`
  script that exits 1, so neither resolves through the other and nothing is written through a link." With no venv,
  there is no `bin/python3` relative link to the stand-in, and nothing is written through an existing link.
- **C1 — FIXED.** C6, last bullet: "... ending: a commit that fails with `exec: <command>: not found` is repaired by the
  next session start or by running the setup step again, which selects anew."
- **C2 — FIXED.** § Residuals: "A gate timeout that kills the setup child inside a guarded write leaves its copy, and
  inside `_restore` leaves `<common>/config.lock` → findings-ledger row."
- **C3 — FIXED.** § Residuals: "No framework step removes the copies kept after a damaging write
  (`config.framework-backup-*`) → findings-ledger row". For refused writes it is settled by § Data "The copy": "It is
  removed after every write that is not damaging, a refused one included", and C3 step 3.
- **D1 — FIXED.** C4 `session_start`: "It exits 1 where either line is a failure line (`SESSION_FAILED` or
  `SESSION_NO_COMMAND`), 0 where it judged otherwise, and 3 where it did not judge (only the top level is judged, UB-6)."

## The revised fixture in CI (no A/B)

- **How the jobs run.** `.github/workflows/ci.yml` `verify` (ubuntu-latest, `tests` leg) and `installer-e2e`
  (ubuntu-latest, windows-latest) run `actions/setup-python@v5` 3.10, then `pip install -e ".[dev]"` with no venv. So
  `sys.executable` is the setup-python interpreter, and `Path(sys.executable).resolve()` is its real binary.
- **Linux link.** A `python3` link to that binary in a new directory starts a working interpreter. CPython 3.10
  `Modules/getpath.c` `calculate_argv0_path` calls `resolve_symlinks` before `reduce`, so the prefix search starts
  from the real binary's directory. `calculate_open_pyenv` looks for `pyvenv.cfg` "first in the executable's directory
  and then in the parent directory", and a new directory under `tmp_path` has none.
- **Loader variables.** Both row environments copy `os.environ`: `e2e_git_hooks.py` `Isolation.environment` uses
  `child_environment()` without `GIT_*`, the project-dir variables and `PYTHONPATH`, and `test_git_hooks.py`
  `environment()` does the same. So whatever setup-python exported still reaches the linked binary.
- **What the linked interpreter must run.** The hook program imports only the standard library
  (`templates/githooks/pre-commit` imports) and never starts `sys.executable`. It starts `<root>/venv/bin/<tool>`, the
  recording launchers whose `#!` line names the recording venv's own `python` (`git_hook_stubs.copy_tools`). A base
  interpreter outside any venv therefore runs it in full. On a venv-based developer machine the link goes to the base
  interpreter, which is enough for the same reason.
- **Which `python` and `python3` the restricted PATH finds.** The fixture directory comes first on the PATH, so its
  `python` (exits 1 → `exited 1`) and `python3` (working) shadow `/usr/bin`, the directory git lives in on
  ubuntu-latest. `select_command` records `python3`. The header's `exec python3` resolves to the link. The AC-2.1
  control with no record runs the exit-1 `python`, so the commit fails.
- **AC-5.1 install on that PATH.** The installer runs as `sys.executable` (`e2e_git_hooks.py` `HooksSequence.on_a`).
  By bare name it starts only `git` (`framework_installer/git.py` `GIT_PROGRAM`), which the PATH holds. On POSIX the
  hook program also starts only `git` by bare name.
- **AC-5.2 trigger.** `setup_hooks._enable_committed` → `_write_and_verify` → `write_local` writes `core.hooksPath`
  on every command-line run. The driver's truncation after that write therefore fires in the installed clone. With
  either PATH the selection finds a working candidate before the write.
- **Windows branch.** Unchanged from iteration 01: the venv copy `Scripts/python3.exe` and no `os.symlink` on Windows.

## The restated refused-write path (no A/B)

- **Mixed versions.** The conclusion holds. A refused write now removes its copy and raises today's `GitWriteError`
  with today's `MESSAGE_WRITE_FAILED` (C3 step 3). So the session start prints today's `SESSION_FAILED` with exit 1,
  which the installed gate maps as it does now. Every construction passes named arguments
  (`GitWriteError(message=...)` in `_write_config`), so putting `restored` and `copy` before `details=None` breaks no
  caller. `enable_tracked_hooks` reads only `message` and `details`.
- **Time bound.** The conclusion holds, and the revision tightens it. A refusal no longer enters `_restore`, so the
  case where git refuses because `config.lock` is held runs no lock-retry loop. What it adds per write is the copy, one
  `--list -z` child and an unlink. `GIT_TIMEOUT_SECONDS` is above `gate_git_hooks.SETUP_TIMEOUT_SECONDS`, so a hung git
  at session start is still cut off by the gate's own bound and timeout line (UB-6). A kill there is the recorded C2
  residual.

### D1 — "that directory" has no Windows antecedent
Severity: D
Location: design.md § Testing Strategy, "The PATH with one working candidate" ("It returns a `PATH` value")
Defect: On POSIX the directory is "a new directory". The Windows bullet names the venv, `Scripts/` and "one level
  above `Scripts/`", so "that directory" does not say that the entry is `Scripts/`.
Proposed-edit: "It returns a `PATH` value: that directory (on Windows the venv's `Scripts/`), then the directory of the
  git that `shutil.which` finds, then on Windows `%SystemRoot%\System32`."

CLEAN
Verdict: READY
