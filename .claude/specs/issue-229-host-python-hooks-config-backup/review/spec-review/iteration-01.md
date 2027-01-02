# Spec review — lane spec-review — design iteration 01 — issue #229

### A1 — The POSIX branch of `python3_only_path` takes `python3` down with `python`
Severity: A
Location: design.md § Testing Strategy, "The PATH with one working candidate"
Defect: "Outside Windows it keeps `bin/python3` and replaces `bin/python` with an executable `#!/bin/sh` script that
exits 1". In the venv that `sys.executable -I -m venv` makes, `bin/python3` is a relative symlink to `python`
whenever the creating interpreter's file name is `python`. So replacing `bin/python` leaves no working candidate, and
writing through the link instead overwrites the base interpreter.
Evidence: CPython `Lib/venv/__init__.py`. `EnvBuilder.ensure_directories` takes `exename` from
`os.path.split(os.path.abspath(executable))` and sets `context.env_exe = os.path.join(binpath, exename)`. `setup_python`,
non-Windows branch: `copier(context.executable, path)` for `env_exe`, then `copier(context.env_exe, path,
relative_symlinks_ok=True)` for each of `python`, `python3` and `python3.X`. `.github/workflows/ci.yml` job
`installer-e2e` runs `python scripts/run_tests.py ...` after `actions/setup-python`, and `src/payload/scripts/run_tests.py`
starts pytest as `[sys.executable, "-m", "pytest", ...]`, so `exename` is `python` on `ubuntu-latest`.
Material-because: AC-2.1 and AC-5.1. The AC-2.1 row's commit with `python3` recorded runs the exit-1 stub, and
`install` fails with `NoHookCommandError` (AC-3.1), so neither row can pass on Linux. The write-through variant is
data-loss on the runner or a developer host.
Proposed-edit: replace the bullet with "Outside Windows it removes `bin/python` and `bin/python3` (each a link, never
written through), makes `bin/python3` a symbolic link to `Path(sys.executable).resolve()`, and writes `bin/python`
anew as an executable `#!/bin/sh` script that exits 1."

### B1 — A write git refused is "restored", which reverts the writer whose lock caused the refusal
Severity: B
Location: requirements.md § Glossary "Damaging write"; design.md C3 step 4 (first bullet) and step 6
Defect: A write that exits non-zero counts as damaging, so `_restore` runs after it. By C3's own words, git leaves the
file as the copy after a write it refused. So the restore writes only when another process changed the file in the
meantime. The most common refusal is exactly that case: another writer holds `config.lock`. When that lock is freed,
the restore takes it and puts the copy back over the other writer's committed change.
Evidence: design.md C3, the `_restore` paragraph ("which is what git leaves after a write it refused"). Git replaces
`config` only by renaming `config.lock` after a complete write: `lockfile.h` `commit_lock_file`, the last file step of
`config.c` `git_config_set_multivar_in_file_gently`. So a `git config` write that exits non-zero never changed the file.
Requirement 4's user story says "many linked worktrees" and "no repair costs the clone its remote or its settings".
Answer A1 says "restores it if the write damages it".
Material-because: data-loss. A concurrent writer's setting (a remote, an upstream) is reverted by the very repair that
is meant to protect it.
Proposed-edit:
- Glossary: "**Damaging write** — a config write that exits 0, and after which git cannot read the config file or a
  prior setting is missing or holds another value. A write git refuses (a non-zero exit) changed nothing: it fails
  with git's error and is not restored."
- C3 step 4: delete the bullet "the write exited non-zero: git's error;". Before step 4, add "3a. If the write exited
  non-zero, the step removes the copy and raises today's `GitWriteError` (`MESSAGE_WRITE_FAILED`, git's error);
  nothing is restored."
- § Error handling, `<damage>`: delete "git's error text, or `exit status <n>` where it printed none;".
- § Testing Strategy, AC-4.2: replace "A planted `config.lock` gives the non-zero case." with "A planted `config.lock`
  fails the write with git's error and leaves the config bytes unchanged and no copy."

### C1 — AC-3.2 and AC-3.3 fire where the design's re-selection never runs
Severity: C
Location: requirements.md AC-3.2, AC-3.3; design.md C4 `session_start`
Defect: The design judges the command only "Where that part succeeded" (the hooks-path part). It keeps one-line rows
such as `test_session_start_reports_a_write_git_refuses_and_changes_nothing` (`len(lines) == 1`). AC-3.2 and AC-3.3,
by contrast, fire at every top-level session start, a failed hooks-path repair included. No behaviour is wrong,
because the hooks-path failure line already names the setup command, which selects. But a test written from the AC
text contradicts the design.
Proposed-edit: AC-3.2: "WHEN a session starts at the top level of a working tree, its hooks-path part does not fail,
and the clone has no record or ...". AC-3.3: "IF a session starts at the top level of a working tree, its hooks-path
part does not fail, and no candidate command is a working candidate, THEN ...".

### D1 — The Python reading of the header has one quote too many
Severity: D
Location: design.md § The header, "Python."
Defect: The text reads "`'''` then `':; c=...$@" # '` then `'''`". The header line ends with `# '''`, exactly three
quotes, so the string's content ends with `# ` (a space), not with `# '`.
Proposed-edit: "`'''` then `':; c=...$@" # ` then `'''`".

### D2 — A figure that a CI commit invalidates
Severity: D
Location: design.md § Testing Strategy, "The PATH with one working candidate"
Defect: "which CI's 3.10 uses" ties the spec to `ci.yml`'s `python-version` (`proportionality.md`, "Specs state
behaviour, not measurements").
Proposed-edit: replace with "which the Python that the `installer-e2e` job sets up uses where it is older than 3.13".

### D3 — hooklib's `hook_interpreter` docstring goes stale
Severity: D
Location: design.md C2, the file line naming `src/hooks/hooklib.py`
Defect: C5 removes the gate's call. After that, `hooklib.hook_interpreter`'s sentence "The git-hook gate passes its
one interpreter (issue #209, design C4)" describes a caller that no longer exists, and C2 changes only one comment
line in hooklib.
Proposed-edit: "one comment line in `src/hooks/hooklib.py` names the copy, and `hook_interpreter`'s docstring drops
its sentence on the git-hook gate."

Checked with no finding: the header under `sh` (`''''` then `:`, `exec` of one quoted word, the trailing comment) and
under Python 3.9 (`ast.parse`; no `__future__` import; no reader of the template's `__doc__`). The `--local` reads and
writes, and the `-z` list layout. Git for Windows `parse_interpreter` (an `env` shebang already starts MSYS2 `env.exe`,
so DL-006 holds). Every test, symbol and file the pins name exists. The installer's in-process call goes through
`enable_tracked_hooks`. `plan` and `install --plan-only` never reach `enable` (UB-5).

Verdict: NOT-READY — NOT-CLEAN (1 A, 1 B)
