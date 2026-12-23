NOT-READY (0 A, 5 B) - 25 COVERED, 0 GAP

### B1 - Scripted passes never create the lock directory, so the AC-2.2 absence oracle cannot fail
Severity: B
Location: design.md § Testing Strategy (Seams, scripted `try_acquire`); § Correctness Properties AC-2.2
Defect: only the real `try_acquire` runs `lock_dir.mkdir` and D4 creates no directory, so with a not-yet-created lock directory under `tmp_path` a mutant that records `interrupted` unconditionally loses its record to `FileNotFoundError` and "no file is written" still passes.
Material-because: AC-2.2 is not tested.
Proposed-edit: Seams bullet -> "a scripted `try_acquire` on the instance: every scripted pass, refusing or raising, first creates the lock directory as `try_acquire` does; it refuses n passes and then defers to the real method"; AC-2.2 row, append "and no warning record from `suite_semaphore` is logged".

### B2 - The AC-2.1 and AC-2.2 rows are green in the wave-3 red run that tasks declares red
Severity: B
Location: tasks.md § Wave 3 (capture sentence); design.md § Correctness Properties AC-2.1, AC-2.2
Defect: both rows assert absence with the test's own literals, read no added name, and pass against the T3 module, contradicting "In the red run the T4 rows fail on a `hasattr` assertion, on a missing `waits.jsonl` ...".
Material-because: AC-2.1 and AC-2.2 are never observed failing, and the wave-3 red capture cannot match its declaration.
Proposed-edit: append to the AC-2.1 and AC-2.2 rows "then, as a positive control, a scripted wait in the same lock directory leaves `waits.jsonl` holding one record" (red before T5 on a missing `waits.jsonl`, as declared).

### B3 - The unopenable-log-lock branch has no row
Severity: B
Location: design.md § Correctness Properties AC-1.6, AC-1.8 (D4 step 2)
Defect: D4 step 2 counts an `OSError` opening `waits.lock` as "lock not obtained", but the only not-obtained row patches `try_lock` to refuse; a mutant that lets that `OSError` leave `acquire` with the slot held, or drops the record, passes every row.
Material-because: AC-1.6 (append without the lock) and AC-1.8 (result of `acquire` unchanged) are untested on that path.
Proposed-edit: AC-1.8 first bullet, append "and, with `waits.lock` a directory, a waited `acquire` returns slot 0 and `waits.jsonl` holds the record".

### B4 - `at` is checked for its format, not for being UTC
Severity: B
Location: design.md § Correctness Properties AC-1.1, AC-1.4
Defect: "`at` parses with the format" accepts a `datetime.now()` (local time) mutant on every host.
Material-because: AC-1.4 "`at` (the UTC time the wait ended ...)" is untested; on a non-UTC host every record's time is off by the zone offset.
Proposed-edit: replace "and `at` parses with the format" with "and, with the module's `datetime` replaced by a fake whose `now(timezone.utc)` returns a fixed instant and whose `now()` returns another, `at` is the fixed instant in `%Y-%m-%dT%H:%M:%SZ`".

### B5 - The label cases omit the one label a non-escaping encoder cannot write
Severity: B
Location: design.md § Testing Strategy (No property-based test: the label cases); § Correctness Properties AC-1.5
Defect: every listed case encodes with or without `ensure_ascii`; a lone surrogate does not: `json.dumps('\udcff', ensure_ascii=False).encode('utf-8')` raised `UnicodeEncodeError ... surrogates not allowed` in the venv (the default gave `b'"\\udcff"'`). POSIX decodes a non-UTF-8 argv byte to such a surrogate (`surrogateescape`, docs.python.org `sys.argv`), so `run --label` and `cmd_run`'s default label reach it.
Material-because: AC-1.5 and AC-1.8: an `ensure_ascii=False` mutant passes every row and makes `acquire` raise a non-`OSError` after taking the slot.
Proposed-edit: in the label case list, after "empty", add "a lone surrogate (`'\udcff'`)".

## C and D

- C1 - AC-1.6 third bullet, mapping, T4: `test_concurrent_appenders_lose_no_record` kills no mutant in CI (D4: a POSIX `O_APPEND` write is atomic, so it passes with no log lock) and on Windows asserts a no-loss property AC-1.6's unlocked fallback does not guarantee. Delete it; the descriptor, retry and AC-4.1 rows prove AC-1.6.
- C2 - AC-1.5/AC-5.4: `BINARY_FLAG` is 0 off Windows, so "opened with `BINARY_FLAG`" is vacuous in CI. Patch it to a spare bit the `os` proxy records and swaps for the real `O_BINARY` value before delegating.
- C3 - AC-3.2: the fake `locking` leaves the position at 0 after `try_lock`, so an `unlock` without its seek still reports 0. Move the descriptor past its start again before `unlock`.
- C4 - AC-1.3: only `KeyboardInterrupt` is raised, so an `except KeyboardInterrupt` mutant passes. Parametrize with an `OSError` from the second scripted pass.
- C5 - tasks Wave 3: the AC-3.4 row is a T2 row that T4 extends, so it fails in the red run that says "every T1 and T2 row passes". Move its appends part into `test_appends_lock_waits_lock_and_never_the_log`, asserting `unlock` on the `waits.lock` descriptor.
- C6 - UB-2 "exactly `run`, `status` and `selftest`" has no oracle. Pin in T1 that `main(argv=["--help"])` exits 0 with `{status,run,selftest}` in its usage.
- C7 - Testing Strategy (Subprocesses): the E2E holder and waiter and the AC-4.1 child are `Popen` children outside `_child`'s bound. State that each child's wait loop has a deadline and a `finally` kills a live child.
- D1 - AC-1.9: `waits.jsonl` is a substring of `waits.jsonl.1`, so the name check passes with one name absent. Match it not followed by `.1`.

## Coverage

| Criterion | Test (task) | Mutant killed | Status |
|---|---|---|---|
| AC-1.1 | `a_wait_that_takes_...` (T4) | no record; wrong outcome | COVERED |
| AC-1.2 | `a_timeout_...`, `a_cli_timeout_...` (T4) | no record; `waited_from` set after the deadline check | COVERED |
| AC-1.3 | `an_escaping_exception_...` (T4) | exception swallowed; no record | COVERED (C4) |
| AC-1.4 | as AC-1.1 | key added or missing; interval from the last refusal | COVERED (B4) |
| AC-1.5 | `a_record_is_one_lf_...` (T4) | raw label; two writes; no `O_APPEND` | COVERED (B5, C2) |
| AC-1.6 | `appends_lock_...`, `a_busy_log_lock_...` (T4) | lock on `waits.jsonl`; unbounded retry | COVERED (B3) |
| AC-1.7 | `a_log_at_the_cap_...` (T4) | `>` for `>=`; rotate after append | COVERED |
| AC-1.8 | `a_failed_append_...`, `a_failed_rotation_...` (T4) | raise or print, not warn | COVERED (B3) |
| AC-1.9 | `the_docstring_...` (T4) | section absent | COVERED (D1) |
| AC-2.1 | `a_first_pass_slot_...` (T4) | record on every acquire | COVERED (B2) |
| AC-2.2 | `an_exception_before_...` (T4) | unconditional `interrupted` (after B1) | COVERED (B1, B2) |
| AC-3.1 | `the_lock_pair_is_public_...` (T2) | positional `fd`; private pair kept | COVERED |
| AC-3.2 | `try_lock_on_windows_...` (T2) | `LK_LOCK`; no seek; import-time `_IS_WINDOWS` | COVERED (C3) |
| AC-3.3 | `try_lock_elsewhere_...` (T2) | no `LOCK_NB`; unswallowed `OSError` | COVERED |
| AC-3.4 | `the_slots_holders_...` (T2, T4) | `flock`/`locking` outside the pair | COVERED (C5) |
| AC-4.1 | `a_held_lock_refuses_...` (T2) | blocking lock; no-op `unlock` | COVERED |
| AC-5.1 | wave-1 pins, `evidence/green/wave-1.txt` (T1) | pins after the edit | COVERED |
| AC-5.2 | `selftest_passes` (T1) | a FAIL line | COVERED |
| AC-5.3 | `two_run_processes_...` (T4; CI `verify`, T6) | no record; holder recorded | COVERED |
| AC-5.4 | injected-branch rows (T2); CI junit (T6) | a skip | COVERED (C2) |
| UB-1 | `the_public_surface_...`, `a_slot_writes_...` (T1) | signature changed | COVERED |
| UB-2 | the four CLI pins (T1) | exit code dropped; command run when busy | COVERED (C6) |
| UB-3 | `the_cap_file_...`, `the_waiter_announces_...` (T1) | constant or template changed | COVERED |
| UB-4 | `a_slot_writes_its_info_...`, `selftest_passes` (T1) | `.info` kept; slot stuck after death | COVERED |
| UB-5 | `run_tests_imports_suite_slot` (T1); T6 diff | import fails; `run_tests.py` edited | COVERED |
