READY

# Best-practice lane, design iteration 2, delta (issue #91)

No MCP documentation server covers docs.python.org or git-scm.com. The sources are the official pages, fetched on
2026-12-23. "Measured" means a probe run under `python -I` with Python 3.14.2 and git 2.53.0.windows.1 on this
Windows host. The probe was written under `tmp/` and deleted afterwards.

## Iteration-1 findings

- **BP-A1: RESOLVED.** The `sys.stdlib_module_names` scan is now `test_the_accessor_imports_only_the_standard_library`
  in `test/test_framework_settings_readers.py` (design § Testing Strategy; § Correctness Properties AC-2.5/AC-2.6;
  tasks T1; DL-007). The shipped `src/payload/test/test_framework_settings.py` keeps only the dataclass and
  `NamedTuple` scan, which is 3.9-safe. `test/` is framework-only: no row of `scripts/toolchain_manifest.py` `LAYOUT`
  maps it. Every job of `.github/workflows/ci.yml` sets `python-version: '3.10'`, the version in which the attribute
  was added. `test/test_gitlab_api_properties.py` is the precedent.
- **BP-B1: RESOLVED.** D5 step 3 and D8 step 5 now create the temporary file with `tempfile.mkstemp(dir=...)`.
  docs.python.org (3.9) says: "(the default) the file is opened in binary mode". Measured: `os.write(fd, b"tok\n")` on
  a `mkstemp` descriptor stores `b'tok\n'`, with no CR. So AC-5.7's "the token and LF" holds on Windows. The same
  change also settles BP-C1. BP-C2 to BP-C6 appear at their sites: D5 step 3 (`os.fsync`), D6 step 2 and AC-4.4
  (the ref-name set), § Testing Strategy (the git-initialised `tmp_path`), and § Residuals (repeated member,
  non-UTF-8 byte).

## New findings

### BP-C7 — D5 step 3 moves the `mkstemp` file while its descriptor is still open, and Windows refuses that
Severity: C
Location: design.md § D5 "`set` writes as follows" step 3, which D8 step 5 reuses
Defect: The step says the file is "written ..., flushed with `os.fsync`, then moved over the target with
`os.replace`", and nowhere says the descriptor is closed. docs.python.org `mkstemp` returns "an OS-level handle to an
open file (as would be returned by os.open())". Measured: `os.replace` with that descriptor still open raises
`PermissionError: [WinError 32] The process cannot access the file because it is being used by another process`.
After `os.close` it succeeds. Linux CI renames an open file without complaint, so only a Windows run catches this.
`hooklib.write_json_atomic`, the precedent the step names, closes its handle before `os.replace`.
Remedy: in D5 step 3, replace "flushed with `os.fsync`, then moved over the target" with "flushed with `os.fsync`
and closed, then moved over the target".

### BP-C8 — An `OSError` from the write or the replace is not a settings error, so `main` prints a traceback
Severity: C
Location: design.md § D5 step 3 and the CLI bullet "A `SettingsError` is caught in `main`"; requirements.md AC-3.7
Defect: Only a `SettingsError` is caught. D5 step 3 says a failed write or replace removes the temporary file, but
not what it then raises. On Windows a replace fails whenever another handle holds the target open. Measured: with a
reader open on the target, `os.replace` raises `PermissionError: [WinError 5] Access is denied`. A hook reading
`config/framework.json` at the same moment is one such reader. The `OSError` then reaches the interpreter, which
prints a traceback and exits 1, against AC-3.7's "A refusal SHALL print no traceback".
Remedy: in D5 step 3, after "removes the temporary file, as `hooklib.write_json_atomic` does", add "and raises a
settings error that names the target and the OS error".

## Checked, no finding

- `tempfile.mkstemp(dir=...)`, Python 3.9:
  - "Changed in version 3.6: The dir parameter now accepts a path-like object";
  - "readable and writable only by the creating user ID";
  - the `O_EXCL` statement the design quotes is verbatim.
  Measured on Windows: `st_mode` is `0o100666`, which is consistent with "owner-only where the OS honours a mode"
  (D8 step 5, AC-5.10).
- `os.fsync`: "Availability: Unix, Windows". On Windows it calls "the MS _commit() function". The flush note applies
  only to a buffered file object. The design writes to the raw descriptor, which needs none.
- `os.replace`: the design quotes "If successful, the renaming will be an atomic operation (this is a POSIX
  requirement)" verbatim.
- `git check-ref-format` (git-scm.com):
  - rule 3: `..`;
  - rule 4: control characters, space, `~`, `^`, `:`;
  - rule 5: `?`, `*`, `[`;
  - rule 8: `@{`;
  - rule 10: `\`.
  This is exactly the set in D6 step 2 and AC-4.4, and the rule numbers are cited correctly. The rules the set leaves
  out (1, 2, 6, 7, 9) cannot make `refs/remotes/<remote>/<trunk>` name another revision. At worst the name answers
  `missing`, which D6 step 5 already turns into an error.
- `isolated_git_env` on the accessor's `cat-file` and `check-ignore` calls. git-scm.com `git rev-parse
  --local-env-vars`: "List the GIT_* environment variables that are local to the repository". Measured: git 2.53
  lists 15 names, and every one of them is in `GIT_LOCAL_ENV`. The tuple adds `GIT_INTERNAL_SUPER_PREFIX` and
  `GIT_NAMESPACE`, so it strips a superset of what git lists.
- The fixtures `git init -b main` and `git init --bare -b main`: git-scm.com `git init` documents `-b <branch-name>`
  and `--initial-branch` ("Use <branch-name> for the initial branch in the newly created repository").
- D1's revised load, where an exception "propagates to its caller" and the cache holds "loaded modules only". It needs
  nothing beyond the `importlib.util` recipe checked in iteration 1. D9's `except Exception` catches `SyntaxError`
  and `FileNotFoundError`, because both are `Exception` subclasses.

CLEAN
