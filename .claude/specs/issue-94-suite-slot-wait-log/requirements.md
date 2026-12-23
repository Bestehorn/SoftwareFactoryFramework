# Requirements — issue #94: log suite-slot waits and export the slot lock primitive

Tier: M (DL-001). Kind: FEATURE. Scope: `src/payload/scripts/suite_semaphore.py` and its first test module,
`src/payload/test/test_suite_semaphore.py`.

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — the operator
>
> `/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
> `.claude/agents/issue-work-orchestrator.md`. The run selected issue #94
> (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/94) after #96 closed. The issue body is the ask.
>
> ## 2026-12-23 — the orchestrator
>
> Selected #94 from a fresh snapshot. It has no open blocked-by edge, it unblocks K1 (#107), and it needs nothing
> from the operator, unlike #99 (the CodeBuild runner role) and #100 (a token scope). I claimed it, classified it
> tier M as its body states, and derived the spec from the issue body and the current `suite_semaphore.py`.

## Overview

A process that waits for a suite slot leaves no trace today, and the capacity rule (K10, #122) needs every wait.
After this change `SuiteSlot.acquire` appends one record per wait to a log beside the slots in the per-user lock
directory (DL-002). The module's non-blocking file lock, today the private `_try_lock`/`_unlock`, becomes a public
pair that the slots, `holders` and the log use, and that K1 (#107) and #90 can import. Callers of `SuiteSlot`,
`suite_slot` and the CLI see no other change.

## Glossary

- **Lock directory** — `SuiteSlot.lock_dir`: the `lock_dir` argument, else `default_lock_dir()`; the CLI's
  `--lock-dir`.
- **Pass** — one call of `SuiteSlot.try_acquire`. A **refused pass** returns `False`.
- **Wait** — a call of `SuiteSlot.acquire` whose first pass is refused. The call can be direct or come through the
  context manager, `suite_slot` or the CLI `run`. A wait ends when a pass takes a slot, when `SuiteSlotTimeout` is
  raised, or when another exception leaves `acquire`.
- **Wait log** — `waits.jsonl` in the lock directory. Its **previous generation** is `waits.jsonl.1`. The
  **log lock** is the file `waits.lock` beside them.
- **Record** — one line of the wait log.
- **The lock pair** — the public `try_lock` and `unlock`.

## Requirements

### Requirement 1 — a wait leaves one record (issue AC-1)

As the capacity rule, I want one record per wait, so that I can judge the waits of a recent window.

- **AC-1.1** WHEN a wait ends with a slot taken, THE module SHALL append one record whose `outcome` is `acquired`
  before `acquire` returns.
- **AC-1.2** WHEN a wait ends with `SuiteSlotTimeout`, THE module SHALL append one record whose `outcome` is
  `timeout`, and `acquire` SHALL raise that exception with the message it has today.
- **AC-1.3** IF any other exception leaves `acquire` during a wait, THEN THE module SHALL append one record whose
  `outcome` is `interrupted`, and the exception SHALL propagate unchanged.
- **AC-1.4** Every record SHALL hold exactly these fields: `at` (the UTC time the wait ended, `%Y-%m-%dT%H:%M:%SZ`),
  `label` (`SuiteSlot.label`), `waited_seconds` (a float, the `time.monotonic` difference from the end of the first
  refused pass to the end of the wait), `outcome`, and `pid` (`os.getpid()`). The module SHALL name each field and
  each outcome by a module constant.
- **AC-1.5** A record SHALL be the JSON encoding of its object, so a label that holds a line break or non-ASCII text
  still yields exactly one line, followed by one LF, in UTF-8. It SHALL be written with one `os.write` on a descriptor
  opened for appending in binary mode, so the LF is written as LF on every platform.
- **AC-1.6** THE module SHALL serialize appends by taking the log lock with `try_lock`, in at most
  `WAIT_LOG_LOCK_ATTEMPTS` attempts spaced `WAIT_LOG_LOCK_POLL_SECONDS` apart. It SHALL NOT lock the wait log or its
  previous generation (DL-002). IF the log lock is not obtained, THEN THE module SHALL append the record without it
  and without rotating.
- **AC-1.7** WHEN the log lock is held and the wait log is at or over `WAIT_LOG_MAX_BYTES`, THE module SHALL first
  replace the wait log into the previous generation with `os.replace` and then append. Only one previous generation
  is kept.
- **AC-1.8** IF an `OSError` other than a missing wait log occurs while rotating, THEN THE module SHALL still append.
  IF one occurs while appending, THEN THE module SHALL drop the record. In both cases THE module SHALL report the error
  through `logging` at warning level, naming the file, and SHALL NOT raise it or print it. The result of `acquire`
  (the slot index it returns or the exception it raises) SHALL be the same as it would be without the log.
- **AC-1.9** THE module docstring SHALL document the wait log in a `WAIT LOG` section. The section SHALL name the
  three files, the fields and the outcomes, and SHALL state that a reader reads the previous generation and then the
  wait log, and skips any line that does not parse as a record.

### Requirement 2 — no wait, no record (issue AC-2)

As the capacity rule, I want an uncontended slot to leave nothing, so that the log holds waits only.

- **AC-2.1** WHEN the first pass of `acquire` takes a slot, THE module SHALL write no record, and SHALL create
  neither the wait log nor the log lock.
- **AC-2.2** IF an exception leaves `acquire` before any pass was refused, THEN THE module SHALL write no record.

### Requirement 3 — one public lock pair (issue AC-3)

As the author of the keeper's host lock (K1) and the update check (#90), I want to import the module's non-blocking
lock, so that the host has one cross-platform lock.

- **AC-3.1** THE module SHALL export `try_lock(*, fd: int) -> bool` and `unlock(*, fd: int) -> None`, both
  keyword-only, and SHALL no longer define `_try_lock` or `_unlock`.
- **AC-3.2** WHEN `sys.platform` is `win32` at the call, `try_lock` SHALL seek `fd` to its start and call
  `msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)`. It SHALL return `True` on success and `False` on `OSError`. `unlock` SHALL
  seek to the start and call `msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)`, and SHALL swallow `OSError`.
- **AC-3.3** WHEN `sys.platform` is any other value, `try_lock` SHALL call `fcntl.flock(fd, fcntl.LOCK_EX |
  fcntl.LOCK_NB)` and `unlock` SHALL call `fcntl.flock(fd, fcntl.LOCK_UN)`, with the same results as AC-3.2.
- **AC-3.4** `SuiteSlot.try_acquire`, `SuiteSlot.release`, `holders` and the wait log SHALL lock and unlock through
  the pair. No other function of the module SHALL call `msvcrt.locking` or `fcntl.flock`.

### Requirement 4 — the lock never blocks (issue AC-4)

As a caller of the pair, I want a held lock to refuse at once, so that no caller can hang on another process.

- **AC-4.1** WHILE one process holds the pair's lock on a file, `try_lock` on that file in another process SHALL
  return `False` without blocking. After the holder calls `unlock`, it SHALL return `True`.

### Requirement 5 — today's behaviour is pinned, and the change is proven end to end (issue AC-5, E2E)

As a reviewer, I want today's behaviour pinned before the change, and the wait record proven through the CLI in CI.

- **AC-5.1** `src/payload/test/test_suite_semaphore.py` SHALL pin the `run`, `status` and `selftest` behaviour and
  the unchanged-behaviour clauses below. It SHALL be committed, passing against the unchanged module, before that
  module changes.
- **AC-5.2** WHEN `suite_semaphore.py selftest` runs after the change, THE command SHALL report every check as PASS
  and exit 0.
- **AC-5.3** WHEN two `suite_semaphore.py run` processes contend for one slot (`--cap 1`, `--lock-dir` a temporary
  directory), THE wait log SHALL hold exactly one record: the second process's, with outcome `acquired`.
- **AC-5.4** THE test module SHALL run with no skip in CI's `verify` job and in the local suite on every platform it
  runs on. A branch that differs by platform SHALL be asserted on both platforms by injecting a fake `msvcrt` or
  `fcntl`.

## Unchanged behaviour

- **UB-1** `SuiteSlot`, `suite_slot`, `SuiteSlotTimeout` and `holders` SHALL CONTINUE TO take the parameters they
  take today, and to return and raise what they do today.
- **UB-2** The CLI SHALL CONTINUE TO offer exactly `run`, `status` and `selftest`, with today's options and output.
  `run` SHALL CONTINUE TO return the command's exit code, to return `EXIT_BUSY` (75) on `SuiteSlotTimeout` without
  running the command, and to return 2 when no command follows `--`.
- **UB-3** The cap (`default_cap`, `configured_cap`, `MAX_CAP`, the cap file), `POLL_SECONDS`,
  `ANNOUNCE_EVERY_SECONDS` and the announce and timeout texts SHALL CONTINUE TO be what they are today.
- **UB-4** A held slot SHALL CONTINUE TO keep its `slot-<n>.lock` locked and its `slot-<n>.info` holding `pid`,
  `label`, `cwd` and `started_at`, and the `.info` file SHALL CONTINUE TO be removed at release. A holder that dies
  SHALL CONTINUE TO free its slot.
- **UB-5** `src/payload/scripts/run_tests.py` SHALL CONTINUE TO import `suite_slot` and take a slot as it does
  today, without any edit.

## Residuals

- Out of scope per `prompt.md`: any reader of the log (K10 #122), any user of the pair (K1 #107, #90), a new
  subcommand, and installing the test module into projects.
- Further residuals are listed in `design.md` § Residuals.
