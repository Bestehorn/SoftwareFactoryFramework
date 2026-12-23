READY (0 A, 0 B) - 25 COVERED, 0 GAP

Delta review of 26e9111 against 7f9263f: the fix sites of iteration 1, and the changed text for new A/B defects.

## Iteration-1 findings

| ID | Status | Evidence |
|---|---|---|
| B1 | CLOSED | design § Testing Strategy, Seams: "every scripted pass, refusing or raising, first creates the lock directory". The AC-2.2 row adds "no warning record from `suite_semaphore` is logged". An unconditional-`interrupted` mutant now writes into an existing directory, or raises `TypeError` from `time.monotonic() - None` in place of the `OSError`. Either way the row fails. |
| B2 | CLOSED | The AC-2.1 and AC-2.2 rows end with a positive control. tasks § Wave 3: "The AC-2.1 and AC-2.2 rows fail on their positive control". The T3 module writes no `waits.jsonl`, so both rows are red as declared. |
| B3 | CLOSED | AC-1.8, first bullet: "with `waits.lock` a directory, a waited `acquire` returns slot 0 and `waits.jsonl` holds the record". In the venv (3.14.2, Windows), `os.open(path=<dir>, flags=O_RDWR \| O_CREAT, mode=0o600)` raised `PermissionError` errno 13. POSIX gives EISDIR for a write open of a directory (open(2)). Both are the `OSError` that D4 step 2 counts as not obtained. |
| B4 | CLOSED | The AC-1.1/AC-1.4 row now uses a fake `datetime` with distinct UTC and no-zone instants. `_write_info` calls `datetime.now(timezone.utc)` (module source), which the same fake answers, so the real `try_acquire` at the end of a scripted wait still works. |
| B5 | CLOSED | The label cases include `'\udcff'`. In the venv, `json.dumps(obj={'label': '\udcff'}).encode(encoding='utf-8')` gave `b'{"label": "\\udcff"}'` and `json.loads` returned the label. `_write_info` encodes with the default `json.dumps`, so the `.info` write accepts the case too. |
| C1 | CLOSED | `test_concurrent_appenders_lose_no_record` is removed from Correctness Properties, the mapping and T4. |
| C2 | CLOSED | The AC-1.5 row patches `BINARY_FLAG` to a spare bit that the proxy swaps before delegating. |
| C3 | CLOSED | The AC-3.2 row moves the descriptor past its start again before `unlock`. |
| C4 | CLOSED | The AC-1.3 row is parametrized with an `OSError` from the second scripted pass. `acquire` calls `try_acquire` in the `while` condition inside the new `try`, after `waited_from` is set, so the `OSError` reaches `except BaseException`. |
| C5 | CLOSED | The T2 row no longer defers to T4. T4 `test_appends_lock_waits_lock_and_never_the_log` asserts `unlock` on the `waits.lock` descriptor, and the AC-3.4 mapping names both tests. |
| C6 | CLOSED | T1 `test_help_lists_exactly_status_run_and_selftest`. On the unchanged module, `main(argv=['--help'])` exited 0, and its usage held `{status,run,selftest}` (the subparsers are added in that order in `main`), so the pin is green in wave 1. |
| C7 | CLOSED | design § Testing Strategy, Subprocesses: every child ends itself within `CHILD_TIMEOUT_SECONDS`, the waiter runs with `run --timeout`, and a `finally` kills and reaps each `Popen` child. |
| D1 | CLOSED | The AC-1.9 row matches `waits.jsonl` only where `.1` does not follow it. |

## Changed text checked, no A/B

- The keyword spellings in D3, D4 and Testing Strategy all run in the venv: `strftime(format=)`, `os.open(path=, flags=, mode=)`, `os.close(fd=)`, `os.stat(path=)`, `os.replace(src=, dst=)`, `json.dumps(obj=)`, `encode(encoding=)` and `spec_from_file_location(name=, location=)`.
- D3 places `waited_from` right after `now = time.monotonic()`. That matches `acquire`'s loop, where the deadline check follows `now`, so the AC-1.2 `run --timeout 0` row has a `timeout` record to find.
- tasks § Wave 3 red declaration: I checked each T4 row against the T3 module. Each one reads a name the change adds, or finds a missing `waits.jsonl`, a missing warning, a missing `WAIT LOG` section or a missing record. None is green.

## C and D

- C1 - AC-1.8, second bullet: since B3's fix, the first bullet holds a `waits.lock` case. "Exactly one warning record from `suite_semaphore` names `waits.jsonl`" has no scenario of its own, so it reads as applying to that case too. Under AC-1.6 and D4 step 2, though, an unobtainable log lock logs no warning. Edit: begin the bullet "in each `waits.jsonl`-directory case,".
- D1 - tasks T2 and design § Acceptance Criteria Mapping AC-3.4: `test_the_slots_holders_and_log_lock_through_the_pair` no longer covers the log lock (C5). Rename it `test_the_slots_and_holders_lock_through_the_pair` in both places.

## Coverage

Rows marked * changed since iteration 1. All other rows stand as passed in iteration 1.

| Criterion | Test (task) | Mutant killed | Status |
|---|---|---|---|
| AC-1.1 | `a_wait_that_takes_...` (T4) | no record; wrong outcome | COVERED |
| AC-1.2 | `a_timeout_...`, `a_cli_timeout_...` (T4) | no record; `waited_from` set after the deadline check | COVERED |
| AC-1.3* | `an_escaping_exception_...` (T4), 2 params | swallowed; no record; `except KeyboardInterrupt` only | COVERED |
| AC-1.4* | as AC-1.1, fake `datetime` | key added or missing; local-time `at` | COVERED |
| AC-1.5* | `a_record_is_one_lf_...` (T4) | raw label; `ensure_ascii=False`; two writes; no `O_APPEND`/`BINARY_FLAG` | COVERED |
| AC-1.6* | `appends_lock_...`, `a_busy_log_lock_...` (T4) | lock on `waits.jsonl`; unbounded retry; no `unlock` | COVERED |
| AC-1.7 | `a_log_at_the_cap_...` (T4) | `>` for `>=`; rotate after append | COVERED |
| AC-1.8* | `a_failed_append_...`, `a_failed_rotation_...` (T4) | raise or print, not warn; `waits.lock` `OSError` escapes or drops the record | COVERED (C1) |
| AC-1.9* | `the_docstring_...` (T4) | section absent; one file name absent | COVERED |
| AC-2.1* | `a_first_pass_slot_...` (T4) | record on every acquire; red only on its control | COVERED |
| AC-2.2* | `an_exception_before_...` (T4) | unconditional `interrupted`; warning on that path | COVERED |
| AC-3.1 | `the_lock_pair_is_public_...` (T2) | positional `fd`; private pair kept | COVERED |
| AC-3.2* | `try_lock_on_windows_...` (T2) | `LK_LOCK`; no seek before lock or unlock | COVERED |
| AC-3.3 | `try_lock_elsewhere_...` (T2) | no `LOCK_NB`; unswallowed `OSError` | COVERED |
| AC-3.4* | `the_slots_holders_...` (T2), `appends_lock_...` (T4) | `flock`/`locking` outside the pair | COVERED (D1) |
| AC-4.1 | `a_held_lock_refuses_...` (T2) | blocking lock; no-op `unlock` | COVERED |
| AC-5.1 | wave-1 pins, `evidence/green/wave-1.txt` (T1) | pins after the edit | COVERED |
| AC-5.2 | `selftest_passes` (T1) | a FAIL line | COVERED |
| AC-5.3 | `two_run_processes_...` (T4; CI `verify`, T6) | no record; holder recorded | COVERED |
| AC-5.4* | injected-branch rows (T2); PR `ci` junit (T6) | a skip | COVERED |
| UB-1 | `the_public_surface_...`, `a_slot_writes_...` (T1) | signature changed | COVERED |
| UB-2* | the CLI pins plus `help_lists_exactly_...` (T1) | exit code dropped; command run when busy; subcommand added | COVERED |
| UB-3 | `the_cap_file_...`, `the_waiter_announces_...` (T1) | constant or template changed | COVERED |
| UB-4 | `a_slot_writes_its_info_...`, `selftest_passes` (T1) | `.info` kept; slot stuck after death | COVERED |
| UB-5 | `run_tests_imports_suite_slot` (T1); T6 diff | import fails; `run_tests.py` edited | COVERED |
