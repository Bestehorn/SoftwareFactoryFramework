READY (0 A, 0 B) — contract verdict: CLEAN

# Best-practice review — issue #94, iteration 01

Lane: the external-technology choices in `design.md` D1 to D4, checked against the documentation of each
technology. Every vendor fact the design quotes (msvcrt `LK_NBLCK`, flock(2) open-file-description release,
write(2) `O_APPEND` atomicity, `os.open` `O_BINARY`, `os.replace` POSIX atomicity, `json` `ensure_ascii`,
`logging.lastResort`) matches the current text of its source, and each is scoped to the platform it holds on.
No MCP documentation server covers the Python standard library or the Windows CRT, so the official web
documentation was used (sources below, read 2026-12-23).

### C1 — a short write can cost the record appended after it, not only the torn one
Severity: C
Location: design.md § D4 step 4 (the "A short write is not retried" bullet) and § D5 (the reader bullet)
Defect: The design says the reader rule skips a torn line. On POSIX, a short write leaves a fragment with no LF.
  The next append then joins that fragment, so the reader skips that record as well. `os.write` "Return[s] the
  number of bytes actually written" (docs.python.org/3/library/os.html#os.write). write(2) says a write can
  transfer fewer bytes than requested "because there was insufficient space on the disk device"
  (man7.org/linux/man-pages/man2/write.2.html). On Windows there is no fragment: when space is short, "_write
  fails and doesn't flush any of the buffer's contents to the disk"
  (learn.microsoft.com/en-us/cpp/c-runtime-library/reference/write).
Material-because: not material. The case needs a full disk, and the design already accepts losing records.
  The text understates what is lost by one record.
Proposed-edit: in D4 step 4, replace "A short write is not retried. The reader rule skips a torn line." with
  "A short write is not retried. On POSIX a short write (write(2): insufficient space) leaves a fragment with no
  LF, which the next append joins, so the reader skips that next record too. The Windows CRT writes nothing
  when space is short (`_write`)." In D5, after "such as a write that failed part-way", add ", and the record
  appended right after it".

### C2 — the residual on unlocked appends names Windows only; NFS has the same hazard
Severity: C
Location: design.md § Residuals (the "An append made without the log lock" bullet) and § D4 step 4 (the write(2)
  citation)
Defect: The residual names only Windows as the platform where an unlocked append can overwrite or interleave.
  The POSIX atomicity that D4 cites does not hold on NFS: "O_APPEND may lead to corrupted files on NFS
  filesystems if more than one process appends data to a file at once. This is because NFS does not support
  appending to a file, so the client kernel has to simulate it, which can't be done without a race condition"
  (man7.org/linux/man-pages/man2/open.2.html). The lock directory is under the home directory
  (`default_lock_dir`), and a Linux home directory can be NFS-mounted. The serialized path is not affected: since
  Linux 2.6.12, NFS clients emulate `flock()` as fcntl byte-range locks, and an exclusive lock needs a file opened
  for writing, which `waits.lock` (`O_RDWR`) is (man7.org/linux/man-pages/man2/flock.2.html).
Material-because: not material. The hazard exists only after the lock attempts run out, the reader rule skips
  the bad line, and the residual already accepts the same outcome on Windows.
Proposed-edit: in § Residuals, replace "can on Windows overwrite or interleave with another writer's line" with
  "can, on Windows or on an NFS-mounted lock directory (open(2) `O_APPEND`), overwrite or interleave with another
  writer's line". In D4 step 4, after the write(2) quote, add "(a local filesystem; open(2) excludes NFS)".

## Sources (read 2026-12-23)

- docs.python.org/3/library/msvcrt.html: `locking`, `LK_NBLCK`, `LK_UNLCK`, and `LK_LOCK` ("tries again
  after 1 second ... after 10 attempts"), the AC-4.1 bound.
- learn.microsoft.com/en-us/cpp/c-runtime-library/reference/locking: "Locking bytes in a file prevents access to
  those bytes by other processes"; "It's possible to lock bytes past end of file".
- learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-lockfile: a second handle "cannot access the
  specified region ... until it unlocks the region". This supports DL-002 and the dedicated-lock-file rule in D1.
- learn.microsoft.com/en-us/cpp/c-runtime-library/reference/open-wopen and `sopen-wsopen`: `_O_APPEND` "Moves
  the file pointer to the end of the file before every write operation" (no atomicity is stated, consistent with
  DL-002); `_SH_DENYNO` "Permits read and write access" (delete is not shared, consistent with the measured
  winerror 32).
- learn.microsoft.com/en-us/cpp/c-runtime-library/reference/write: text mode replaces LF with CR-LF.
- man7.org flock(2), write(2), open(2) as quoted above.
- docs.python.org/3/library/fcntl.html: `flock` raises `OSError` on failure.
- docs.python.org/3/library/os.html: `os.open` (`O_BINARY`, descriptor non-inheritable), `os.write`,
  `os.replace` ("If successful, the renaming will be an atomic operation (this is a POSIX requirement)").
- docs.python.org/3/library/json.html: `ensure_ascii`; the design's quote is the current text.
- docs.python.org/3/library/logging.html: `lastResort`, "If no handler is attached to this logger (or any of its
  ancestors ...) the message will be sent to the handler set on lastResort". `src/payload/scripts/run_tests.py`
  has no logging configuration (grep: no `logging`, `basicConfig` or `getLogger`).
- docs.python.org/3/library/time.html: `monotonic`, "only the difference between the results of two calls is
  valid".
- docs.python.org/3/library/exceptions.html: `KeyboardInterrupt` and `BaseException`. A catch that records
  within a bounded time and re-raises with a bare `raise` keeps the exception and its traceback.
