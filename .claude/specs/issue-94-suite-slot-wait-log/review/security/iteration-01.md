READY

# Security review — issue #94, iteration 01

Reviewed: `requirements.md`, `design.md` (D1 to D6, § Security Considerations, § Residuals), `tasks.md`, against
`src/payload/scripts/suite_semaphore.py` and its importer `src/payload/scripts/run_tests.py`. No credential, IAM grant
or network path is touched, as § Security Considerations states. No A or B finding.

### C1 — the new files are created readable by other local users, so persisted labels outlive the slot for them
Severity: C
Location: design.md § D4 (its closing sentence), § Security Considerations, § Residuals (the `cmd_run` label bullet)
Defect: D4 opens `waits.lock` and `waits.jsonl` with `os.open` and no mode. `inspect.signature(os.open)` prints
`(path, flags, mode=511, *, dir_fd=None)`, which is 0o777, so on POSIX both files get 0o777 less the umask (0o755 under
the common 022), and the log keeps every waited command line after release. Where the home directory and `~/.claude`
are traversable, another local user can read those labels. That user can also hold `waits.lock` from a read-only
descriptor ("A shared or exclusive lock can be placed on a file regardless of the mode in which the file was opened",
man7 flock(2)). Every append then uses the whole retry bound and the log never rotates. D4's "like `slot-<n>.lock`
and the `.info` files" also treats two different modes as one: `.info` is written by `Path.write_text`, base 0o666.
Why C: the label is a field the ask requires. The same user's command lines are already on disk in the session
transcripts under `~/.claude/projects/`, and the `.info` file exposes the label while a slot is held. A user who can
open `waits.lock` can already lock every `slot-<n>.lock` (same `os.open` default) and stall all suites, which is
worse and was possible before this change. The bounded retry limits the new path to under a second per wait.
Proposed-edit: in D4 replace "Files are created with the process's default mode, like `slot-<n>.lock` and the
`.info` files." with "`waits.lock` and `waits.jsonl` are opened with `mode=0o600`, so on POSIX only the owner reads
the persisted labels or opens the log lock. `os.replace` carries the mode to `waits.jsonl.1`. On Windows the CRT
reads 0o600 as read-write. The slot files keep today's mode." In § Security Considerations replace "with the default
permissions the slot files have" with "owner-only (D4)". If the conductor rules the mode argument out of scope,
instead restate D4 as "with `os.open`'s default mode (0o777 less the umask), as `slot-<n>.lock` has", and end the
`cmd_run` residual with "Where the home directory is traversable, other local users can read it."

### C2 — the shared-temp residual names the symlink but not what the directory's owner controls
Severity: C
Location: design.md § Residuals (the `default_lock_dir` fallback bullet)
Defect: in the fallback, a local user who creates `<temp>/.claude/suite-semaphore` first owns it, and
`mkdir(parents=True, exist_ok=True)` accepts that directory. That owner can do three things:
- point `waits.jsonl` at any file the waiter can write, so the waiter appends one record to it. Today's `.info`
  `write_text` truncates such a target, so the new primitive is the weaker one.
- plant a FIFO under that name. The append's write-only `os.open` then blocks: "An open() for writing-only shall block
  the calling thread until a thread opens the file for reading" (POSIX open()). Today's `.info` write blocks the same
  way.
- write well-formed records that a later reader cannot tell from real waits.
Proposed-edit: replace the bullet with "When no home directory resolves, `default_lock_dir` falls back to the shared
temp directory, and whoever creates that directory first owns it. That owner can symlink the log onto a file the
waiter can write, make the log's open block, or forge records, as it can already do with the slot and `.info` files.
A reader of a fallback log reads untrusted input."

## Checked, no finding
- Record forging (D4 step 1): verified. I ran `json.dumps` on a label holding `"}`, LF, CR, U+2028, U+2029, U+0085,
  VT, FF, U+001C and a lone surrogate. The result is one all-ASCII line (`splitlines()` gives 1) that round-trips.
  The lone-surrogate case (a non-UTF-8 POSIX argv) raises nothing, so a label cannot crash the append either.
- Hang (AC-1.6, D1): both platform branches are non-blocking (`LK_NBLCK`, `LOCK_NB`) and the retry count is bounded.
  A blocking open needs write access to the lock directory (C2).
- Crash (AC-1.8): the write path never reads the log (only `os.stat`), so a hostile log cannot raise a parse error.
  I/O failures are `OSError`, which AC-1.8 contains without changing `acquire`'s result.
- Rotation race (D4 step 3): stat and replace run under the log lock. A lockless append that lands between them goes
  into `waits.jsonl.1`, which the reader rule reads. `os.replace` renames a symlink, not its target.
- Secrets in log lines (AC-1.8): the warning names the file and the error, never the record. The announce line that
  prints the label already exists today.
- Lock-pair export (D1): only dedicated lock files are locked, so the Windows mandatory lock never blocks a reader
  of the log.

CLEAN
