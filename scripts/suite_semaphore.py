#!/usr/bin/env python
"""Host-wide cap on concurrent local test suites: the ONE place that decides how many suites may run at once.

WHY THIS EXISTS
    Measured 2026-10-01 on an 8-vCPU Windows host at 100 percent CPU: eight pytest masters, two CDK synths, a
    vitest run and two mutation harnesses were live at the same moment, each from a different session or
    worktree, each individually bounded (`run_tests.py` caps the WORKERS of one process) and jointly
    unbounded. The rule "never run suites in two worktrees at the same time" (ci-owns-the-test-suite.md) had
    no mechanism: a dozen sessions cannot see each other's shells. This module is the mechanism — a fixed
    number of SLOTS in one directory per user account, each taken with an OS file lock that the kernel
    releases the moment the holder exits. A crashed or killed suite therefore never leaves a stale slot, and
    nothing needs a PID check.

WHAT TAKES A SLOT
    scripts/run_tests.py, for any run wider than named test FILES (a directory, the whole suite, a bare `-k`);
    the pre-push hook's CI-outage suite goes through run_tests.py and so pays the same way;
    any other heavy local run, through the CLI below (CDK synth, `npm test`, vitest, a mutation harness).
    A run of named test files does NOT take a slot: paired tests are seconds long and are what TDD runs most.

USAGE
    from suite_semaphore import suite_slot
    with suite_slot(label="run_tests test/"):
        ...run the suite...

    python scripts/suite_semaphore.py run --label "cdk synth" -- npx cdk synth
    python scripts/suite_semaphore.py status          # who holds which slot
    python scripts/suite_semaphore.py selftest        # prove the exclusion works on this host

    from suite_semaphore import try_lock, unlock      # the non-blocking cross-platform lock any host lock reuses
    The pair locks the first byte of an open file: msvcrt.locking on Windows, fcntl.flock elsewhere. On Windows
    that lock is mandatory for other handles, so lock only a dedicated lock file, never a file another process reads.

THE CAP
    max(1, cpu_count // 4) slots by default — 2 on an 8-vCPU host — matching run_tests.py's per-process
    worker bound, so the two together allow about one pytest worker per two vCPUs machine-wide. Override with
    one integer in <lock dir>/cap (a FILE, not an environment variable: no-environment-vars.md). The lock
    directory is ~/.claude/suite-semaphore/ — per USER, not per project, because the cap protects the
    machine, and every project, worktree, Claude or Kiro session of this user shares it.

WAITING
    A waiter prints ONE line to stderr naming the holders, then polls every 2 s and re-announces every
    minute, with no timeout by default: a caller with independent work runs it as a background task and
    collects the result with one bounded foreground wait (`.claude/hooks/wait_for.py`) — a stopped background
    task never re-invokes the session (parallel-by-default.md). With a timeout, a slot that never frees raises
    SuiteSlotTimeout; the CLI maps it to exit 75 (EX_TEMPFAIL) so a caller can tell "busy" from "the suite failed".

WAIT LOG
    Every wait for a slot leaves one record, for the host's capacity rule. <lock dir>/waits.jsonl holds one record
    per wait, in the order the records were appended; `at` orders them by when each wait ended. waits.jsonl.1 is
    the previous generation and the only one kept: an append that finds waits.jsonl at or over WAIT_LOG_MAX_BYTES
    first moves it there. waits.lock serializes the writers only; a reader takes no lock, because the log itself is
    never locked.
    Each line is one JSON object in UTF-8, ending in LF, with exactly these fields:
        at              when the wait ended, UTC, %Y-%m-%dT%H:%M:%SZ
        label           the slot's label
        waited_seconds  from the first refused pass to the end of the wait
        outcome         acquired (the slot was taken), timeout (SuiteSlotTimeout), interrupted (another exception)
        pid             the waiting process
    Only a wait writes a record: a slot taken on the first pass writes nothing. A wait still in progress has no
    record yet, and a waiter killed without an exception writes none. A reader of recent waits reads waits.jsonl.1,
    then waits.jsonl, and must skip any line that does not parse as a JSON object with these fields: a write that
    failed part-way (and the record appended right after it), or two appends made without the lock on Windows.
    A failure to write is a warning on stderr; it never fails or changes the acquisition.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess  # nosec B404  # the wrapped command's own argv, never a shell
import sys
import tempfile
import time
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path

LOCK_DIR_NAME = "suite-semaphore"
CAP_FILENAME = "cap"
MAX_CAP = 16
POLL_SECONDS = 2.0
ANNOUNCE_EVERY_SECONDS = 60.0
EXIT_BUSY = 75  # EX_TEMPFAIL: the slot never freed within the timeout; nothing was run
_IS_WINDOWS = sys.platform == "win32"

WAIT_LOG_FILENAME = "waits.jsonl"
WAIT_LOG_PREVIOUS_FILENAME = "waits.jsonl.1"
WAIT_LOG_LOCK_FILENAME = "waits.lock"
WAIT_LOG_MAX_BYTES = 1024 * 1024  # one MiB: at or over it, the log is rotated before an append
WAIT_LOG_LOCK_ATTEMPTS = 20  # with the poll below, a log-lock bound of about one second
WAIT_LOG_LOCK_POLL_SECONDS = 0.05
WAIT_LOG_FILE_MODE = 0o600  # owner-only on POSIX: the log keeps labels after the slot is released
FIELD_AT = "at"
FIELD_LABEL = "label"
FIELD_WAITED_SECONDS = "waited_seconds"
FIELD_OUTCOME = "outcome"
FIELD_PID = "pid"
OUTCOME_ACQUIRED = "acquired"
OUTCOME_TIMEOUT = "timeout"
OUTCOME_INTERRUPTED = "interrupted"
UTC_STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
BINARY_FLAG = getattr(os, "O_BINARY", 0)  # Windows: without it the CRT writes the record's LF as CRLF

logger = logging.getLogger(name="suite_semaphore")


class SuiteSlotTimeout(RuntimeError):
    """No slot freed within the timeout. Nothing was run."""


def default_lock_dir() -> Path:
    try:
        home = Path.home()
    except (RuntimeError, OSError):  # no resolvable home (a service account): still one dir per user
        home = Path(tempfile.gettempdir())
    return home / ".claude" / LOCK_DIR_NAME


def default_cap(cpu_count: int | None = None) -> int:
    cores = cpu_count if cpu_count is not None else (os.cpu_count() or 1)
    return max(1, cores // 4)


def configured_cap(lock_dir: Path, cpu_count: int | None = None) -> int:
    """The cap file's integer when it holds one in [1, MAX_CAP], else the default."""
    try:
        text = (lock_dir / CAP_FILENAME).read_text(encoding="utf-8").strip()
    except OSError:
        return default_cap(cpu_count=cpu_count)
    # isdecimal, not isdigit: "²" is a digit that int() rejects, and a cap file holding one crashed this function.
    return int(text) if text.isdecimal() and 1 <= int(text) <= MAX_CAP else default_cap(cpu_count=cpu_count)


def try_lock(*, fd: int) -> bool:
    """One non-blocking attempt on the first byte of the open file; False when another process holds it.

    Public, so every host-wide lock reuses this one cross-platform primitive. On Windows the lock is mandatory for
    other handles, so lock only a dedicated lock file, never a file another process reads.
    """
    if sys.platform == "win32":
        import msvcrt  # noqa: PLC0415 — platform-conditional

        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError:
            return False
        return True
    import fcntl  # noqa: PLC0415 — platform-conditional

    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def unlock(*, fd: int) -> None:
    """Release the first byte that try_lock took; an OSError (nothing held) is swallowed."""
    if sys.platform == "win32":
        import msvcrt  # noqa: PLC0415

        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        return
    import fcntl  # noqa: PLC0415

    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass


class _Wait:
    """One call of SuiteSlot.acquire: `started` is the monotonic time the first pass was refused, None until then.

    A plain class, not a dataclass: @dataclass looks the module up in sys.modules to resolve a string annotation,
    so it would break a loader that executes this file without registering it there first.
    """

    __slots__ = ("started",)

    def __init__(self) -> None:
        self.started: float | None = None


class SuiteSlot:
    """One slot of the host-wide semaphore. Use as a context manager, or acquire()/release() by hand."""

    def __init__(
        self,
        *,
        label: str,
        lock_dir: Path | None = None,
        cap: int | None = None,
        timeout: float | None = None,
        announce=None,
    ) -> None:
        self.label = label
        self.lock_dir = lock_dir or default_lock_dir()
        self.cap = cap if cap is not None else configured_cap(self.lock_dir)
        self.timeout = timeout
        self.announce = announce if announce is not None else sys.stderr
        self.index: int | None = None
        self._fd: int | None = None

    def _lock_path(self, index: int) -> Path:
        return self.lock_dir / f"slot-{index}.lock"

    def _info_path(self, index: int) -> Path:
        return self.lock_dir / f"slot-{index}.info"

    def try_acquire(self) -> bool:
        """One pass over the slots; True when one was taken."""
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        for index in range(self.cap):
            fd = os.open(str(self._lock_path(index)), os.O_RDWR | os.O_CREAT)
            if try_lock(fd=fd):
                self.index, self._fd = index, fd
                self._write_info(index)
                return True
            os.close(fd)
        return False

    def acquire(self) -> int:
        wait = _Wait()
        try:
            self._poll_until_taken(wait=wait)
        except SuiteSlotTimeout:
            self._record_wait(wait=wait, outcome=OUTCOME_TIMEOUT)
            raise
        except BaseException:
            self._record_wait(wait=wait, outcome=OUTCOME_INTERRUPTED)
            raise
        if self.index is None:  # the loop returns only with a slot; stated so -O cannot remove the check
            raise RuntimeError("suite_semaphore: acquire() ended without a slot")
        index = self.index
        # Outside the try: an interrupt during this record's log-lock retries cannot add a second record.
        self._record_wait(wait=wait, outcome=OUTCOME_ACQUIRED)
        return index

    def _poll_until_taken(self, *, wait: "_Wait") -> None:
        """Pass over the slots until one is taken, announcing and sleeping between passes; notes when waiting began."""
        deadline = None if self.timeout is None else time.monotonic() + max(self.timeout, 0.0)
        announced_at: float | None = None
        while not self.try_acquire():
            now = time.monotonic()
            if wait.started is None:  # set before the deadline check, so a zero-timeout wait still records
                wait.started = now
            if deadline is not None and now >= deadline:
                raise SuiteSlotTimeout(
                    f"suite_semaphore: all {self.cap} slot(s) stayed busy for {self.timeout:g}s "
                    f"({self._holders_line()}); nothing was run"
                )
            if announced_at is None or now - announced_at >= ANNOUNCE_EVERY_SECONDS:
                self.announce.write(
                    f"suite_semaphore: all {self.cap} slot(s) busy ({self._holders_line()}); waiting for one "
                    f"[{self.label}]\n"
                )
                self.announce.flush()
                announced_at = now
            time.sleep(POLL_SECONDS)

    def _record_wait(self, *, wait: "_Wait", outcome: str) -> None:
        """Append the wait's record — only when a pass was refused: a slot taken at once is not a wait."""
        if wait.started is None:
            return
        _append_wait_record(
            lock_dir=self.lock_dir,
            record={
                FIELD_AT: datetime.now(tz=timezone.utc).strftime(UTC_STAMP_FORMAT),
                FIELD_LABEL: self.label,
                FIELD_WAITED_SECONDS: time.monotonic() - wait.started,
                FIELD_OUTCOME: outcome,
                FIELD_PID: os.getpid(),
            },
        )

    def release(self) -> None:
        if self._fd is None:
            return
        index, fd = self.index, self._fd
        self.index, self._fd = None, None
        try:
            if index is not None:
                self._info_path(index).unlink()
        except OSError:
            pass
        unlock(fd=fd)
        os.close(fd)

    def __enter__(self) -> "SuiteSlot":
        self.acquire()
        return self

    def __exit__(self, *exc: object) -> None:
        self.release()

    def _write_info(self, index: int) -> None:
        info = {
            "pid": os.getpid(),
            "label": self.label,
            "cwd": os.getcwd(),
            "started_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        try:
            self._info_path(index).write_text(json.dumps(info) + "\n", encoding="utf-8")
        except OSError:
            pass  # the lock is what matters; the info file is for `status`

    def _holders_line(self) -> str:
        parts = []
        for index, info in holders(self.lock_dir, self.cap):
            if info is None:
                parts.append(f"slot {index}: free")
            else:
                label, pid, since = info.get("label", "?"), info.get("pid", "?"), info.get("started_at", "?")
                parts.append(f"slot {index}: {label} pid {pid} since {since}")
        return "; ".join(parts) or "no slots"


def holders(lock_dir: Path, cap: int) -> list[tuple[int, dict | None]]:
    """(index, holder info or None when free) for every slot. Probing takes and releases a free slot's lock."""
    result: list[tuple[int, dict | None]] = []
    for index in range(cap):
        lock_path = lock_dir / f"slot-{index}.lock"
        if not lock_path.exists():
            result.append((index, None))
            continue
        fd = os.open(str(lock_path), os.O_RDWR | os.O_CREAT)
        try:
            if try_lock(fd=fd):
                unlock(fd=fd)
                result.append((index, None))
                continue
        finally:
            os.close(fd)
        info: dict = {}
        try:
            info = json.loads((lock_dir / f"slot-{index}.info").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            info = {"label": "(unknown holder)", "pid": "?"}
        result.append((index, info if isinstance(info, dict) else {"label": "(unknown holder)"}))
    return result


def _take_log_lock(*, fd: int) -> bool:
    """Up to WAIT_LOG_LOCK_ATTEMPTS non-blocking attempts on waits.lock, WAIT_LOG_LOCK_POLL_SECONDS apart."""
    for attempt in range(WAIT_LOG_LOCK_ATTEMPTS):
        if attempt:
            time.sleep(WAIT_LOG_LOCK_POLL_SECONDS)
        if try_lock(fd=fd):
            return True
    return False


def _append_wait_record(*, lock_dir: Path, record: Mapping[str, object]) -> None:
    """Append one record to the wait log (WAIT LOG in the module docstring); a failure is a warning, never raised.

    Appends are serialized on waits.lock, never on the log, which a reader opens with no lock: on Windows the lock
    is mandatory. Without the log lock after the bounded attempts, the record is appended anyway and not rotated.
    """
    line = (json.dumps(obj=record) + "\n").encode(encoding="utf-8")  # ensure_ascii: one line whatever the label
    log_path = lock_dir / WAIT_LOG_FILENAME
    lock_fd: int | None = None
    locked = False
    try:
        try:
            lock_fd = os.open(
                path=lock_dir / WAIT_LOG_LOCK_FILENAME, flags=os.O_RDWR | os.O_CREAT, mode=WAIT_LOG_FILE_MODE
            )
        except OSError:
            lock_fd = None  # an unopenable log lock counts as one not obtained
        locked = lock_fd is not None and _take_log_lock(fd=lock_fd)
        if locked:
            _rotate_wait_log(lock_dir=lock_dir)
        try:
            fd = os.open(
                path=log_path, flags=os.O_WRONLY | os.O_APPEND | os.O_CREAT | BINARY_FLAG, mode=WAIT_LOG_FILE_MODE
            )
            try:
                os.write(fd, line)  # one write per record; a short write is not retried (WAIT LOG: readers skip it)
            finally:
                os.close(fd=fd)
        except OSError as exc:
            logger.warning("suite_semaphore: could not append a wait record to %s: %s", log_path, exc)
    finally:
        if lock_fd is not None:
            if locked:
                unlock(fd=lock_fd)
            try:
                os.close(fd=lock_fd)
            except OSError as exc:  # the record is already written or reported; a close error must not fail acquire
                logger.warning(
                    "suite_semaphore: could not close the wait-log lock %s: %s", lock_dir / WAIT_LOG_LOCK_FILENAME, exc
                )


def _rotate_wait_log(*, lock_dir: Path) -> None:
    """Under the log lock: move a log at or over WAIT_LOG_MAX_BYTES to waits.jsonl.1, replacing the old one."""
    log_path = lock_dir / WAIT_LOG_FILENAME
    try:
        if os.stat(path=log_path).st_size < WAIT_LOG_MAX_BYTES:
            return
        os.replace(src=log_path, dst=lock_dir / WAIT_LOG_PREVIOUS_FILENAME)
    except FileNotFoundError:
        return  # no log yet: nothing to rotate
    except OSError as exc:  # e.g. Windows, while another handle holds either file open: append to the current log
        logger.warning("suite_semaphore: could not rotate the wait log %s: %s", log_path, exc)


def suite_slot(
    label: str,
    *,
    lock_dir: Path | None = None,
    cap: int | None = None,
    timeout: float | None = None,
) -> SuiteSlot:
    """`with suite_slot("run_tests test/"): ...` — blocks until a slot is free, releases on exit."""
    return SuiteSlot(label=label, lock_dir=lock_dir, cap=cap, timeout=timeout)


# ---------------------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------------------


def _resolve_command(command: list[str]) -> list[str]:
    """Windows resolves `.exe` only: `npx`, `cdk`, `npm` are `.cmd` shims that need their full path."""
    if not command:
        return command
    resolved = shutil.which(command[0])
    return [resolved, *command[1:]] if resolved else command


def cmd_status(lock_dir: Path, cap: int) -> int:
    print(f"suite_semaphore: {cap} slot(s) in {lock_dir}")
    for index, info in holders(lock_dir, cap):
        if info is None:
            print(f"  slot {index}: free")
        else:
            print(
                f"  slot {index}: {info.get('label', '?')}  pid {info.get('pid', '?')}  "
                f"since {info.get('started_at', '?')}  cwd {info.get('cwd', '?')}"
            )
    return 0


def cmd_run(lock_dir: Path, cap: int, label: str, timeout: float | None, command: list[str]) -> int:
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        print("suite_semaphore run: no command given after `--`", file=sys.stderr)
        return 2
    try:
        with suite_slot(label or " ".join(command), lock_dir=lock_dir, cap=cap, timeout=timeout):
            return subprocess.call(_resolve_command(command))  # nosec B603  # the caller's own command
    except SuiteSlotTimeout as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_BUSY


def selftest() -> int:
    """Prove, on THIS host, that a held slot excludes a second process, that release admits it, and that a
    holder that DIES without releasing frees its slot — the property that makes stale-lock handling unnecessary."""
    results: list[tuple[str, bool, str]] = []
    here = Path(__file__).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        lock_dir = Path(tmp) / "locks"
        cli = [sys.executable, str(here), "--lock-dir", str(lock_dir), "--cap", "1"]
        probe = [*cli, "run", "--timeout", "1", "--", sys.executable, "-c", "pass"]

        held = SuiteSlot(label="selftest holder", lock_dir=lock_dir, cap=1)
        held.acquire()
        results.append(("the first acquirer takes slot 0", held.index == 0, f"index {held.index}"))
        busy = subprocess.run(probe, capture_output=True, text=True, timeout=60, check=False)  # nosec B603  # own argv
        results.append(
            (
                f"a second process is refused while the slot is held (exit {EXIT_BUSY}, nothing run)",
                busy.returncode == EXIT_BUSY and "busy" in busy.stderr,
                f"exit {busy.returncode}: {busy.stderr.strip()[:160]}",
            )
        )
        status = subprocess.run(  # nosec B603  # this script's own argv, no shell
            [*cli, "status"], capture_output=True, text=True, timeout=60, check=False
        )
        results.append(("status names the holder", "selftest holder" in status.stdout, status.stdout.strip()[:160]))
        held.release()
        admitted = subprocess.run(probe, capture_output=True, text=True, timeout=60, check=False)  # nosec B603
        results.append(
            (
                "after release the same process is admitted (exit 0)",
                admitted.returncode == 0,
                f"exit {admitted.returncode}",
            )
        )
        # A holder that exits without release(): the kernel drops the lock with the handle.
        dying = (
            "import sys, os; sys.path.insert(0, sys.argv[1]); import suite_semaphore as s; from pathlib import Path; "
            "slot = s.SuiteSlot(label='dies', lock_dir=Path(sys.argv[2]), cap=1); slot.acquire(); os._exit(3)"
        )
        died = subprocess.run(  # nosec B603  # this interpreter, a literal program, no shell
            [sys.executable, "-c", dying, str(here.parent), str(lock_dir)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        results.append(
            ("a holder can die mid-run (exit 3)", died.returncode == 3, f"exit {died.returncode} {died.stderr[:120]}")
        )
        after = SuiteSlot(label="selftest after death", lock_dir=lock_dir, cap=1, timeout=5)
        try:
            after.acquire()
            freed, detail = True, f"slot {after.index}"
        except SuiteSlotTimeout as exc:
            freed, detail = False, str(exc)
        finally:
            after.release()
        results.append(("the dead holder's slot is free again without any cleanup", freed, detail))
    failed = 0
    for label, ok, detail in results:
        failed += 0 if ok else 1
        print(f"  {'PASS' if ok else 'FAIL'}  {label}" + ("" if ok else f"\n        {detail}"))
    print(f"suite_semaphore selftest: {len(results) - failed} passed, {failed} failed")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Host-wide cap on concurrent local test suites.")
    parser.add_argument("--lock-dir", default=None, help="override the per-user lock directory (tests)")
    parser.add_argument("--cap", type=int, default=None, help="override the slot count (tests)")
    sub = parser.add_subparsers(dest="subcommand", required=True)
    sub.add_parser("status", help="show every slot and its holder")
    run = sub.add_parser("run", help="take a slot, run the command after `--`, release")
    run.add_argument("--label", default="", help="what `status` shows for this run")
    run.add_argument("--timeout", type=float, default=None, help=f"seconds to wait before exit {EXIT_BUSY}")
    run.add_argument("command", nargs=argparse.REMAINDER)
    sub.add_parser("selftest", help="prove exclusion, release and death-release on this host")
    args = parser.parse_args(argv)

    lock_dir = Path(args.lock_dir) if args.lock_dir else default_lock_dir()
    cap = args.cap if args.cap else configured_cap(lock_dir)
    if args.subcommand == "status":
        return cmd_status(lock_dir, cap)
    if args.subcommand == "run":
        return cmd_run(lock_dir, cap, args.label, args.timeout, list(args.command))
    return selftest()


if __name__ == "__main__":
    sys.exit(main())
