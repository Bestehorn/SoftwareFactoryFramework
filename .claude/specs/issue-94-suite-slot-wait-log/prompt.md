# Prompt — issue #94: log suite-slot waits and export the slot lock primitive

Derived from issue #94 (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/94); no interview.

Type: FEATURE
Tier: M. The ask touches one shipped script, but it creates two interfaces that later issues use: the public
non-blocking lock pair, which the keeper's host lock and `admit.lock` (K1 #107) and the update check (#90) import,
and the wait-record format, which the capacity rule (K10 #122) reads. It also adds the module's first test file.

## Goal

The capacity rule reads every wait for a suite slot (fleet-keeper design §4 Signals: a Yellow state at a slot-wait
p95 over 10 minutes, a Green state only when no wait exceeded 2 minutes). Today a wait leaves no trace. The keeper's
host lock should also reuse the cross-platform lock that `suite_semaphore.py` already has, instead of a second copy.
So: append one host-local record per slot wait, and export the private `_try_lock`/`_unlock` pair as a public
primitive that `SuiteSlot` uses. Callers of `SuiteSlot`, `suite_slot` and the CLI see no change.

## Scope (the ask)

- Pin today's `run`, `status` and `selftest` behaviour in a new `src/payload/test/test_suite_semaphore.py`
  before changing anything.
- A public non-blocking lock and unlock pair: `msvcrt.locking` on Windows, `fcntl.flock` elsewhere. `SuiteSlot`
  and `holders` use it.
- While one process holds the lock on a file, another process's attempt fails at once, without blocking.
- One host-local record per slot wait: the label, the wait time and the outcome. No record when the slot was taken
  without waiting.
- End-to-end: two real `suite_semaphore.py run` processes contend for one slot, and the test reads the wait record.
  This runs in CI's verify job.
- `suite_semaphore.py selftest` passes after the change.

## Out of scope

- Any reader of the wait log (K10 #122) or any user of the lock pair (K1 #107, #90). Those are later issues.
- A new CLI subcommand, and changes to the slot cap, the poll interval or the announcement text.
- Installing the new test file into projects. The product suite runs it, as it runs
  `src/payload/test/test_run_checks.py`.

## Integration points (by symbol)

- `src/payload/scripts/suite_semaphore.py`: `_try_lock`, `_unlock`, `SuiteSlot` (`try_acquire`, `acquire`,
  `release`), `holders`, `cmd_run`, `cmd_status`, `selftest`, `main`.
- `src/payload/scripts/run_tests.py`: imports `suite_slot`, and must keep working unchanged.
- `src/payload/test/test_suite_semaphore.py`: new.

## Source

- `docs/reports/fleet-keeper-design-2026-12-04.md` §5 item 1, §4 Signals and the decision table.
- `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F1.
