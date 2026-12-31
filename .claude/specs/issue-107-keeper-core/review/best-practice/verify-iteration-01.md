# Best-practice verify — issue #107 implementation, iteration 01

Diff `origin/main...44324e3`, `src/payload/scripts/fleet.py` and `src/payload/scripts/fleet_keeper/**` (with
`test/e2e/e2e_keeper.py` for the Windows stop path). None of the installed MCP servers covers the Python standard
library, so this lane used the official Python 3.9 documentation and the CPython tracker, fetched 2026-12-31.

The checked choices all match the documentation:

- `request_stop` only sets a flag and takes no lock (design-review C1 applied).
- `install_stop_handlers` and `release.handed_over` run only on the main thread.
- The stop set is SIGINT, SIGTERM and, where defined, SIGBREAK. All three are in the Windows list `signal()` accepts.
- The delegating parent changes its handlers only after `Popen` returns (design-review C2 applied). A `None` from
  `getsignal` comes back as `SIG_DFL`.
- SIGTERM forwarding goes through `send_signal`, which "Do[es] nothing if the process completed".
- Waits and joins are sliced, because lock acquisition is interruptible "on POSIX" only. `_join_tick` calls
  `is_alive()` after `join()`, as the docs require to detect a timeout.
- The tick thread is a daemon that is abandoned and never killed, which is the only option the docs leave.
- `Event.wait`'s return value is used as documented.
- `start_new_session=True` takes the place of the thread-unsafe `preexec_fn`. `os.killpg` runs after `poll()`.
- The e2e stops the keeper with `CTRL_BREAK_EVENT` on a `CREATE_NEW_PROCESS_GROUP` child, as `send_signal` documents.
- The host lock uses `msvcrt.locking(LK_NBLCK)` on byte 0 after `lseek`, `fcntl.flock(LOCK_EX|LOCK_NB)`, an explicit
  unlock before close, and a descriptor that is not inheritable (PEP 446).
- Deadlines use `time.monotonic` differences within one process. The heartbeat and snapshot use UTC stamps.
- The keeper id is `uuid4().hex`.
- No API newer than 3.9 is used: `Path.unlink(missing_ok=)` is 3.8 and `typing.Protocol` is 3.8.

### C1 — On Windows, an open reader blocks the keeper's `os.replace`, and the replace blocks the reader
Severity: C
Location: loop.py § `Keeper._write_heartbeat`, `Keeper.write_snapshot`; commands/status.py § `read_heartbeat`;
design.md § D9
Defect: `hooklib.write_json_atomic` puts `heartbeat.json` and `status.json` in place with `os.replace`. On Windows that
call is `MoveFileExW(MOVEFILE_REPLACE_EXISTING)`, where "existing opens of the destination path are not allowed ... Most
Windows programs, including Python, do not share delete access on open files". The tracker also records the reverse:
"'[Errno 13] Permission denied' when reading the os.replace file" (bpo-46003). This has two effects:
- A `fleet.py status` that holds either file open at the moment of a write makes the write answer False. D9 then counts
  a failing tick for the heartbeat, or an error of the next tick for the status snapshot.
- A `status` whose `read_bytes` lands during the replace reports a live keeper as `stale`.

Each window is one small read against one write per tick. K1 has no other reader: `hooklib.fleet_ownership` reaches
`_heartbeat_ownership` only once a leg record exists, and K1 writes none.
Material-because: none at A or B. One failing tick is reset by the next healthy one, and safe mode needs
`enter_after` failing ticks in a row.
Proposed-edit: none in this change. Add a Residuals line: "On Windows, a reader holding `heartbeat.json` or
`status.json` open makes the keeper's `os.replace` fail, and a read can be refused during the replace (bpo-46003). The
heartbeat write then fails the tick, and `status` reports a live keeper as `stale`. A bounded retry in the writer and
the reader is for A1 #111 or the findings ledger."

## Sources

- https://docs.python.org/3.9/library/signal.html: Windows signal set, main thread only, handlers in the main thread,
  `getsignal` None, SIGBREAK and CTRL_BREAK_EVENT, SIGINT "if the parent process has not changed it".
- https://docs.python.org/3.9/library/threading.html: `join` and `is_alive`, daemon threads, `Event.wait`, the
  `Lock.acquire` 3.2 note.
- https://docs.python.org/3.9/library/subprocess.html: `send_signal` and its Windows note, `start_new_session`, the
  `run` timeout, `CREATE_NEW_PROCESS_GROUP`, the `preexec_fn` warning.
- https://docs.python.org/3.9/library/msvcrt.html: `locking`, `LK_NBLCK`, `LK_UNLCK`.
- https://bugs.python.org/issue46003 (os.replace on Windows with open handles).
- https://peps.python.org/pep-0446/ (non-inheritable descriptors).

Result: CLEAN (0 A, 0 B; 1 C, 0 D)

Findings: 0A, 0B, 1C, 0D
Verdict: READY
