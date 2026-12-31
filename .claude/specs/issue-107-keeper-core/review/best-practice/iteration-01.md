# Best-practice review — issue #107 design, iteration 01

Spec at 7cf23f8: requirements.md, design.md, research/codebase.md. None of the configured MCP documentation servers
covers the Python standard library, so this lane used the official documentation on the web, fetched 2026-12-31.

Every vendor fact the design cites was checked against its source and matches it: PEP 420's lookup order, daemon
threads stopping abruptly at shutdown, threads that cannot be stopped, lock acquisition interruptible by signals on
POSIX only, handlers that run only in the main thread, the signals Windows accepts, `start_new_session`/`setsid`,
`os.killpg`, the `run()` timeout kill, the SIGTERM alias and CTRL_BREAK_EVENT on Windows. Two other choices were also
checked and hold. The lock descriptor is non-inheritable (PEP 446), so a leg cannot keep the host lock alive. Forwarding
SIGTERM from a handler while the main thread waits on the child cannot deadlock, because `send_signal` polls with a
non-blocking acquire of `_waitpid_lock`.

### C1 — `request_stop` runs as a signal handler, but the design never says it must not touch the wake event
Severity: C
Location: design.md § D7 (the waits) and § D14 step 7
Defect: `request_stop` is the SIGINT/SIGTERM/SIGBREAK handler, and the design does not say what it touches. The
obvious way to make the stop immediate is to set the wake event, and that call is unsafe here. `threading.Event.set()`
takes the event's internal non-reentrant `Lock` (CPython 3.9 `Lib/threading.py` `Event.__init__`:
`self._cond = Condition(Lock())`). The main thread holds that same lock inside `Event.wait` whenever it is outside
the blocking acquire. A handler that lands in that window blocks forever on a lock its own thread holds. The keeper
then never finishes AC-2.8 and keeps the host lock. The signal docs say: "Synchronization primitives such as
threading.Lock should not be used within signal handlers. Doing so can lead to unexpected deadlocks." The same
hazard is on record in CPython #126434 and #121649. The design's sliced waits already make a plain flag enough.
Proposed-edit: in D7, after the sentence ending "(...docs.python.org/3.9/library/signal.html).", add: "`request_stop`,
the signal handler, only sets the keeper's stop flag. It takes no lock and sets no `threading.Event`, because 'Synchronization
primitives such as threading.Lock should not be used within signal handlers' (signal docs). The loop reads the flag
after each slice."

### C2 — The delegating parent must ignore SIGINT only after the child has started
Severity: C
Location: design.md § D6
Defect: "While it waits it ignores SIGINT" does not say whether SIGINT is ignored before or after `Popen`. On POSIX,
"the dispositions of ignored signals are left unchanged" across execve (signal(7)). `restore_signals` resets only
"SIGPIPE, SIGXFZ and SIGXFSZ" (subprocess docs). Python also translates SIGINT into KeyboardInterrupt only "if the
parent process has not changed it" (signal docs). So if the ignore is set first, the delegated keeper starts with
SIGINT ignored. Ctrl+C then cannot interrupt its config, registry, discovery and lock steps until D14 step 7 installs
its own handlers.
Proposed-edit: in D6 replace "While it waits it ignores SIGINT and, where defined, SIGBREAK" with "Once `Popen` has
returned, and while it waits, it ignores SIGINT and, where defined, SIGBREAK".

### D1 — The rationale for the package name is true only of a regular package
Severity: D
Location: design.md § D1
Defect: Under PEP 420, a regular package (`fleet/__init__.py`) wins over `fleet.py` in the same directory, but a
namespace-package directory `fleet/` loses to it (Specification, steps 1–3). The names collide either way, so the
choice of `fleet_keeper` stands. Only the wording is imprecise.
Proposed-edit: replace "a package `fleet/` beside `fleet.py` would win `import fleet`" with "a regular package `fleet/`
beside `fleet.py` would win `import fleet`, and a namespace one would lose to it".

## Sources

- https://docs.python.org/3/library/signal.html (synchronization primitives in handlers; main-thread execution;
  Windows signal set; SIGINT default "if the parent process has not changed it")
- https://docs.python.org/3.9/library/threading.html (daemon threads; Lock.acquire 3.2 note; threads cannot be stopped)
- https://raw.githubusercontent.com/python/cpython/3.9/Lib/threading.py (`Event.__init__`, `set`, `wait`)
- https://docs.python.org/3.9/library/subprocess.html (`restore_signals`, `start_new_session`, `run` timeout,
  `send_signal` on Windows)
- https://man7.org/linux/man-pages/man7/signal.7.html (dispositions across fork and execve)
- https://peps.python.org/pep-0420/ (Specification: lookup order)
- https://github.com/python/cpython/issues/126434, https://github.com/python/cpython/issues/121649 (lock taken in a
  signal handler deadlocks)

Result: CLEAN (0 A, 0 B; 2 C, 1 D)
Verdict: READY
