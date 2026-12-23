READY (0 A, 0 B) — contract verdict: CLEAN

# Best-practice verify — issue #94, PR 150 head 748e386, iteration 01

Lane: the implemented standard-library and OS calls in `src/payload/scripts/suite_semaphore.py`, checked against
the documentation that design.md D1 to D5 relies on. No MCP documentation server covers the Python standard library
or the Windows CRT, so the official web documentation was used (read 2026-12-23), plus runs on this host's
interpreters (venv 3.14.2, uv 3.13.12; no 3.9 is installed, and CI's `verify` job runs 3.10 per
`.github/workflows/ci.yml` `setup-python`).

### C1 — the `_Wait` dataclass makes the module fail to import when it is executed without a `sys.modules` entry
Severity: C
Location: suite_semaphore.py § `_Wait`, `SuiteSlot.acquire`, `SuiteSlot._poll_until_taken`, `SuiteSlot._record_wait`;
  design.md § D3
Defect: D3 specifies a local `waited_from: float | None` and `_record_wait(self, *, outcome, waited_from)`. The code
  instead moves the loop into `_poll_until_taken` and carries the start time in a `@dataclass _Wait`. No decision-log
  entry or design text records this (grep of the spec directory: no `_Wait`, no `_poll_until_taken`). The behaviour
  matches D3: the start time is set before the deadline check, records happen only once it is set, and the
  `acquired` record is outside the `try`. The dataclass adds an import-time dependency. Under
  `from __future__ import annotations`, the annotation is the string `"float | None"`. `dataclasses._is_type` runs
  `sys.modules.get(cls.__module__).__dict__` on that string, and this source line is the same in 3.9
  (raw.githubusercontent.com/python/cpython/3.9/Lib/dataclasses.py, `_is_type`, which `_get_field` calls for the
  InitVar check). I loaded the module with `spec_from_file_location` and `exec_module`, without registering it, and
  measured the result. On 3.14.2 it raises `AttributeError: 'NoneType' object has no attribute '__dict__'` at
  `@dataclass`, and 3.13.12 gives the same error. The pre-change module (main checkout
  `src/payload/scripts/suite_semaphore.py`) loads the same way without error.
Material-because: not material. Every current loader registers the module first. `run_tests.py` and the
  `selftest` child use a plain `import`. The test's `_load` sets `sys.modules[spec.name]` before `exec_module`, as
  the importlib recipe "Importing a source file directly" does (docs.python.org/3/library/importlib.html). A grep of
  the worktree finds no other loader of the file. The cost falls only on a future path-loader that does not
  register the module.
Proposed-edit: replace `@dataclass class _Wait` with a plain class whose `__init__(self) -> None` sets
  `self.started: float | None = None`, and delete `from dataclasses import dataclass`. In design.md D3, restate the
  structure as built: "`acquire` calls `_poll_until_taken(wait=...)`, which sets `wait.started` (a `_Wait` holder)
  ...; `_record_wait(self, *, wait, outcome)` returns at once while `wait.started` is None".

### C2 — closing the log-lock descriptor is the one OSError on the record path that is not turned into a warning
Severity: C
Location: suite_semaphore.py § `_append_wait_record` (the outer `finally`); design.md § D4 step 6, § D5 (last bullet)
Defect: D4 says every failure on that path becomes a warning and nothing is raised. The docstring says "never
  raised", and D5 says it "never fails the acquisition". `unlock` swallows `OSError`, but `os.close(fd=lock_fd)` in
  the outer `finally` is not guarded. close(2) lists "EIO An I/O error occurred" and "EINTR"
  (man7.org/linux/man-pages/man2/close.2.html). If the close fails, the `OSError` leaves `acquire`. On the
  `acquired` path that happens after the slot is taken, so `__enter__` raises while the process holds the slot. In
  the timeout and interrupted handlers, the `OSError` replaces the exception being re-raised.
Material-because: not material. Nothing is ever written through the `waits.lock` descriptor. That rules out
  close(2)'s deferred ENOSPC/EDQUOT reporting, and the trigger left is an I/O error on closing a descriptor that was
  only locked.
Proposed-edit: in the outer `finally`, replace `os.close(fd=lock_fd)` with
  `try: os.close(fd=lock_fd)` / `except OSError: pass  # the record path never raises (WAIT LOG)`.

## Checked, no divergence

- Lock pair: `try_lock` and `unlock` seek to 0 and then call `msvcrt.locking(fd, LK_NBLCK | LK_UNLCK, 1)`. Elsewhere
  they call `fcntl.flock(fd, LOCK_EX | LOCK_NB)` and `LOCK_UN`, returning `False` or swallowing on `OSError`. This
  matches docs.python.org/3/library/msvcrt.html ("from the current file position for nbytes bytes"; with
  `LK_NBLCK`, "OSError is raised") and fcntl.html (`flock` raises `OSError`). Unlocking before the close follows the
  LockFile guidance to "explicitly unlock" (learn.microsoft.com fileapi `LockFile`).
- Keyword use, checked with `inspect.signature` on 3.14.2: `os.open(path, flags, mode=511, *, dir_fd=None)`,
  `os.stat(path, *, ...)`, `os.replace(src, dst, *, ...)`, `os.close(fd)`, `json.dumps(obj, *, ...)` and
  `getLogger(name=None)` accept the keywords the code passes. `os.write(fd, data, /)` and
  `os.lseek(fd, position, whence, /)` are positional-only, and the code calls them positionally. Each signature has
  the same parameter list in the 3.9 documentation.
- `os.open` with `O_WRONLY | O_APPEND | O_CREAT | BINARY_FLAG` and `mode=0o600`: `O_BINARY` exists on Windows
  only, hence `getattr(os, "O_BINARY", 0)`. The mode applies at creation and the umask is masked out (os.open). On
  Windows, 0o600 is `_S_IREAD | _S_IWRITE` (learn.microsoft.com `_open`). There is one `os.write` per record, with
  no retry, as D4 step 4 states.
- Rotation: `FileNotFoundError` is caught before `OSError`. It is the `OSError` subclass for ENOENT
  (docs.python.org/3/library/exceptions.html), so a missing log is skipped silently, and any other error is a
  warning followed by the append. `os.replace` replaces an existing `.1` (os.html#os.replace).
- `json.dumps` default escaping, measured on 3.14.2: LF, CR, quote, backslash, `é`, the lone surrogate `\udcff`,
  DEL and U+2028 all come out escaped (`{"l": "a\nb\r\"\\\u00e9\udcff\u007f\u2028"}`). The output is pure ASCII, so
  `.encode(encoding="utf-8")` cannot fail and a label cannot add a line.
- Logging: the logger name is fixed and the module configures no handler. The calls are
  `logger.warning(msg, *args)` with `%s` arguments merged at emit time (logging.html `Logger.debug`). With no
  configuration, `lastResort` writes the bare message to stderr at WARNING (logging.html `lastResort`).
- `except SuiteSlotTimeout` comes before `except BaseException`, and each ends in a bare `raise`, which re-raises
  the active exception with its traceback (docs.python.org/3/reference/simple_stmts.html#raise). An exception
  raised inside a handler is not caught by the sibling clause, so no second record is written.
- Python 3.9: dataclasses examines an annotation only for ClassVar and InitVar
  (docs.python.org/3.9/library/dataclasses.html, "nothing in dataclass() examines the type"). It does this with a
  regex on the string, so the PEP 604 text is never evaluated. A registered import works (3.13.12 printed
  `_Wait(started=None)`). The only 3.9 condition is C1's registration.
- Tests: `evidence/green/wave-3.txt` shows `32 passed` and `selftest: 6 passed, 0 failed`.
