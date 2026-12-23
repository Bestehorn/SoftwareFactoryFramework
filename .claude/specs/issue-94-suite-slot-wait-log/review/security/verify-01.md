READY (0 A, 0 B, 1 C)

# Security verify — issue #94, PR 150, head 748e386

Reviewed: `git diff origin/main...HEAD -- src/`, which touches `src/payload/scripts/suite_semaphore.py` and
`src/payload/test/test_suite_semaphore.py` only. Measured against design § D3, § D4, § Security Considerations,
§ Residuals and my iteration-01 C1 and C2. No credential, IAM grant, network path or third-party import was added.
The new imports are `logging`, `collections.abc.Mapping` and `dataclasses.dataclass`, all standard library.

### C1 — on a failure path the end-to-end row leaves the holder's command running for up to a minute
Severity: C
Location: `test_suite_semaphore.py` § module docstring (the AC-5.3 sentence), `_spawned`,
`test_two_run_processes_contending_for_one_slot_leave_one_wait_record`
Defect: `_spawned` kills only its direct child (`child.kill()` on the `Popen`), which is the CLI `run` process.
`cmd_run` starts the `HOLD_UNTIL_RELEASED` program as a separate process (`subprocess.call`). If an assertion fails
before `release.touch()`, for example the announce wait, that grandchild survives the kill. It exits by itself at
its own deadline, `float(sys.argv[3])` = `CHILD_TIMEOUT_SECONDS`. It holds no slot, because `os.open` descriptors
are non-inheritable (PEP 446), so it blocks nothing. On the pass path, `release.touch()` runs and no process
remains. The docstring's "killed and reaped in a `finally`" is true for the two `run` processes only.
Proposed-edit: in the docstring, after "and are killed and reaped in a ``finally``.", add "The holder's command,
their grandchild, is not killed. It exits by itself within ``CHILD_TIMEOUT_SECONDS``." The alternative is to call
`release.touch()` in a `finally` around the holder block, which ends the grandchild at once; the conductor picks one.

## Checked, no finding

- V1 Record forging and the lone surrogate (D4 step 1, AC-1.5). `_append_wait_record` builds
  `json.dumps(obj=record)` with the default `ensure_ascii=True`, then `.encode(encoding="utf-8")`. I ran it in the
  venv on the labels `"\udcff"`, `'a"}\n{"label":"x"'` and `"\u2028\u0085\r\n"`. Each one gave one ASCII line with
  one LF, and each round-tripped: `b'{"label": "\\udcff"}\n' 1 True`. `LABEL_CASES` includes `"\udcff"`, LF and
  CR LF, and `test_a_record_is_one_lf_terminated_json_line` asserts that the log has no CR byte and one line per
  append. The other fields come from the code: `at` from `strftime`, `waited_seconds` as a monotonic difference,
  `outcome` from a constant and `pid` from `os.getpid()`. None of them is caller input.
- V2 Owner-only files (D4, my iteration-01 C1). Both new `os.open` calls pass `mode=WAIT_LOG_FILE_MODE`, which is
  `0o600`: one for `waits.lock` (`O_RDWR | O_CREAT`) and one for `waits.jsonl`
  (`O_WRONLY | O_APPEND | O_CREAT | BINARY_FLAG`). `waits.jsonl.1` is only ever created by `os.replace`, so it
  keeps the log's mode. `test_appends_lock_waits_lock_and_never_the_log` asserts through the `os` proxy that both
  were opened with `0o600`, and that proxy runs on every platform. `slot-<n>.lock` and `.info` are unchanged, as
  D4 states.
- V3 No label in the warning text. There are exactly two new `logger.warning` calls. Each formats `log_path`
  (`lock_dir / WAIT_LOG_FILENAME`) and the `OSError` from `os.open`, `os.write`, `os.stat` or `os.replace`, and
  that error's filename is a log path. Neither call formats the record or `self.label`. Nothing new goes to stdout,
  which the failure rows assert with `capsys`.
- V4 Nothing can hang (AC-1.6). `_take_log_lock` makes at most `WAIT_LOG_LOCK_ATTEMPTS` (20) calls to `try_lock`,
  with 19 sleeps of `WAIT_LOG_LOCK_POLL_SECONDS` (0.05 s) between them. `try_lock` uses `msvcrt.LK_NBLCK` or
  `fcntl.LOCK_EX | fcntl.LOCK_NB`. `test_a_busy_log_lock_is_retried_then_skipped` asserts the 20 attempts and the
  19 sleeps, and `test_a_held_lock_refuses_another_process_at_once` asserts that a refusal in a real second process
  comes back in under 0.5 s. The log itself is never locked, so on Windows a reader cannot be blocked. The one
  blocking open, a planted FIFO, still needs write access to the lock directory, which § Residuals records (my
  iteration-01 C2).
- V5 No exception from the log path escapes `acquire`. Every I/O step sits under `except OSError` (append) or
  `except FileNotFoundError` / `except OSError` (rotation). `unlock` swallows `OSError`. The `logging.lastResort`
  handler sends emit errors to `handleError` and does not raise them. `json.dumps` runs outside those handlers, but
  it can raise only for a non-JSON label (`TypeError: Object of type bytes is not JSON serializable`, measured).
  `label` is typed `str`, and every caller passes a `str`: `cmd_run` (`label or " ".join(command)`), `run_tests.py`
  (an f-string) and `selftest` (literals). A `KeyboardInterrupt` in a log-lock sleep is the caller's own
  interrupt. On the acquired path it leaves the slot held until the process ends, and the kernel then frees it
  (selftest "the dead holder's slot is free again"), which is the trade D3 states.
  `test_a_failed_append_is_a_warning_and_the_slot_is_still_taken` covers three cases: the log is a directory, the
  log is a directory on a timeout, and the log lock is a directory. In each one, `acquire` returns or raises
  `SuiteSlotTimeout` unchanged.
- V6 No file outside the lock directory. The only new paths are `lock_dir / WAIT_LOG_FILENAME`,
  `lock_dir / WAIT_LOG_PREVIOUS_FILENAME` and `lock_dir / WAIT_LOG_LOCK_FILENAME`. `_record_wait` passes
  `self.lock_dir`, which `try_acquire` already created. The symlink case in the shared-temp fallback is the residual
  § Residuals already records.
- V7 Test isolation from `~/.claude/suite-semaphore`. The autouse `refuse_the_per_user_lock_dir` replaces the
  module's `default_lock_dir` with a function that raises, and that name is what `SuiteSlot.__init__` and `main`
  look up at call time. Each child process stays off the per-user directory:
  - `_cli` and the end-to-end `cli` list always pass `--lock-dir` under `tmp_path`.
  - `HELD_LOCK_PROBE` locks only `tmp_path / pair.lock`.
  - `IMPORT_PROBE` imports `run_tests`, whose import binds `suite_slot` and opens no lock.
  - `selftest` builds its own `tempfile.TemporaryDirectory()` lock directory and passes `--lock-dir` to its
    children.
- V8 No process left behind. `_child` is `subprocess.run(timeout=CHILD_TIMEOUT_SECONDS)`. Its grandchildren
  (`TOUCH_PROGRAM`, `PASS_PROGRAM`, `EXIT_PROGRAM_TEMPLATE`) exit at once. `_spawned` kills and reaps its direct
  child, and `HELD_LOCK_PROBE` waits a bounded time. The one exception is C1. Wave 3 green evidence:
  `32 passed in 9.18s`, and selftest `6 passed, 0 failed`.
- V9 Lock-pair export (AC-3.4). `test_the_slots_and_holders_lock_through_the_pair` asserts through the AST that
  `msvcrt.locking` and `fcntl.flock` are called only inside `try_lock` and `unlock`. The new code locks only
  `waits.lock`, a file used only as a lock.

CI on 748e386 (run 51285847687) was `in_progress` when I read it through the wrapper. V2 and V4 rest on
platform-independent proxy rows, not on that run.
