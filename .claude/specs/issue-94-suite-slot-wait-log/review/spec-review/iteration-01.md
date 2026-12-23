# Spec review — issue #94 — iteration 01 — lane: completeness and consistency

Verdict: READY

No A or B. Issue AC-1 to AC-5 and the E2E map to Requirements 1 to 5. Every AC-n and UB-n has a design section, a
test in § Acceptance Criteria Mapping, and a TEST task before its IMPL task (T1, then T2/T3, then T4/T5, then T6).
The code claims match `suite_semaphore.py` and `run_tests.py`.

### C1 — AC-1.8 and design D4 step 3 disagree about a missing wait log and about naming the file
Severity: C
Location: requirements.md § AC-1.8; design.md § D4 step 3; design.md § Correctness Properties AC-1.8
Defect: AC-1.8 requires a warning for any `OSError` "while rotating". D4 step 3 exempts the `FileNotFoundError`
  that `os.stat` raises on a missing log ("A missing log is not rotated"), which happens on the first wait in every
  fresh lock directory. Also, neither D4 step 3 nor its oracle carries AC-1.8's "naming the file" for a rotation
  warning.
Material-because: read literally, AC-1.8 writes a warning to stderr ahead of the timeout line on the first
  `run --timeout 0` in a fresh lock directory. UB-2 ("today's ... output") and the T1 pin
  `test_a_busy_slot_exits_75_and_runs_nothing` forbid that. The design reads it correctly, but the requirement
  does not say so.
Proposed-edit: AC-1.8, first sentence → "IF an `OSError` other than a missing wait log occurs while rotating, THEN
  THE module SHALL still append." D4 step 3, third bullet, first sentence → "Any other `OSError` is logged as a
  warning naming `waits.jsonl` and the error, and the append continues into the current log." Correctness
  Properties AC-1.8, third bullet → "when `replace` raises, there is one warning naming `waits.jsonl`, and the
  record is in `waits.jsonl`".

### C2 — D3 does not say where `waited_from` is set or where the `acquired` record is written
Severity: C
Location: design.md § D3
Defect: D3 sets `waited_from` "on the first iteration" but does not place it before or after the deadline check,
  and `except SuiteSlotTimeout` records unconditionally. It also puts the `acquired` record "After the loop and
  today's `self.index is None` check" without saying whether that is inside the `try`.
Material-because: if it is set after the deadline check, a timeout on the first iteration (`run --timeout 0`) calls
  `_record_wait(waited_from=None)` and raises `TypeError` instead of `SuiteSlotTimeout` (AC-1.2; UB-2 exit 75).
  If the record is written inside the `try`, an exception on the record path (a `KeyboardInterrupt` during the
  D4 step 2 log-lock sleeps) adds an `interrupted` record to the same wait (AC-1.1 "one record"). The tests catch
  the first case but not the second.
Proposed-edit: D3 first bullet, append "`waited_from` is assigned immediately after `now = time.monotonic()`,
  before the deadline check." D3 third sub-bullet → "After the `try` statement and today's `self.index is None`
  check, `acquire` records `OUTCOME_ACQUIRED` when `waited_from` is set, then returns the index."

### C3 — Wave 3's red-run sentence does not match what the red run shows
Severity: C
Location: tasks.md § Wave 3, capture paragraph
Defect: the sentence says the T4 rows fail and "every T1 and T2 row passes". Two things contradict it:
  - `test_a_first_pass_slot_writes_nothing` and `test_an_exception_before_any_refusal_writes_nothing` assert an
    absence that already holds against the T3 module, so they pass.
  - `test_the_slots_holders_and_log_lock_through_the_pair` is a T2 row that T4 extends with the appends part, so it
    fails.
Material-because: the red capture the conductor and the verifier audit contradicts the task's stated expectation.
  No gate refuses it, because `red_for_right_reason.py` `judge` reads the whole capture. But an implementer who
  follows the sentence adds artificial guards to make the two no-record rows red.
Proposed-edit: replace the sentence with "In the red run, the T4 rows that assert a record, a warning, the
  docstring or a new name fail on a `hasattr` assertion, on a missing `waits.jsonl`, or (subprocess rows) on a
  missing record. The two no-record rows already hold against the T3 module and pass.
  `test_the_slots_holders_and_log_lock_through_the_pair` fails on its appends part. Every other T1 and T2 row
  passes."

### C4 — The WAIT LOG contract claims an order that the design does not produce
Severity: C
Location: design.md § D5, first bullet
Defect: "in the order the waits ended" is not what the design produces. `_record_wait` takes `at` before the
  log-lock attempts of D4 step 2. A writer that waits for the log lock therefore appends after a wait that ended
  later. This text becomes the docstring contract that K10 reads (AC-1.9).
Material-because: the documented contract misstates the file, which is wrong-behaviour for any reader that relies
  on the order.
Proposed-edit: "`<lock dir>/waits.jsonl` holds one record per wait, in the order the records were appended; `at`
  orders them by when each wait ended."

### D1 — AC-1.5 credits the one-line property to the wrong mechanism
Severity: D
Location: requirements.md § AC-1.5
Defect: the clause "so a label that holds a line break or non-ASCII text still yields exactly one line" follows the
  `os.write` and binary-mode sentence. The one-line property comes from the JSON encoding (design D4 step 1);
  binary mode is what keeps the LF from being written as CRLF.
Proposed-edit: "A record SHALL be the JSON encoding of its object, so a label that holds a line break or non-ASCII
  text still yields exactly one line, followed by one LF, in UTF-8. It SHALL be written with one `os.write` on a
  descriptor opened for appending in binary mode, so the LF is written as LF on every platform."

CLEAN
