NOT-READY (0 A, 2 B)

# Standards review: VERIFY, iteration 01 (PR 150, head 748e386)

### B1 — The rewritten `configured_cap` return passes `cpu_count` to `default_cap` positionally
Severity: B
Location: `src/payload/scripts/suite_semaphore.py` § `configured_cap`, the `isdecimal` return that commit 7df0734 rewrites
Defect: The rewritten line ends in `default_cap(cpu_count)`, but `default_cap(cpu_count: int | None = None)` accepts the argument by keyword. Design § D2 lists no exception for this call, and the new test calls the same function as `semaphore.default_cap(cpu_count=cores)` (`test_the_cap_file_overrides_the_default_within_bounds`).
Material-because: unmaintainable-by-rule `coding-standards.md` rule 4 ("Named parameters at all call sites"), in a shipped line that this change edits.
Proposed-edit: `return int(text) if text.isdecimal() and 1 <= int(text) <= MAX_CAP else default_cap(cpu_count=cpu_count)` (108 columns, under the 120 limit).

### B2 — The new test module passes positional arguments to callees that accept keywords
Severity: B
Location: `src/payload/test/test_suite_semaphore.py` § `_resolve`, `_lock_call_owners`, `_complete_lines`, `_decode_records`, `test_help_lists_exactly_status_run_and_selftest`, `test_the_public_surface_keeps_its_signatures`, `test_a_record_is_one_lf_terminated_json_line`
Defect: Nine call sites pass arguments by position to parameters that accept keywords, and none of these callees is on the design § D2 positional-only list: `dotted.split(".")`, `ast.iter_child_nodes(node)`, `_text(path=path).split("\n")`, `data.split(LF)` (in `_decode_records` and in `test_a_record_is_one_lf_terminated_json_line`), `pytest.raises(SystemExit)` (twice), `pytest.raises(semaphore.SuiteSlotTimeout)`, and `enumerate(LABEL_CASES, start=1)`. In the project venv (Python 3.14.2, pytest 9.2.0), `'a.b'.split(sep='.')`, `b'a\nb'.split(sep=b'\n')`, `ast.iter_child_nodes(node=...)` and `enumerate(iterable='ab', start=1)` all run. Five other rows of this module already call `pytest.raises(expected_exception=...)`. Two calls correctly stay positional: `datetime.strptime` (it raises `strptime() takes no keyword arguments`) and `strftime` (D2, the mypy stubs for `python_version = "3.10"`).
Material-because: unmaintainable-by-rule `coding-standards.md` rule 4. Design § D2 also states "Every new or edited call passes its arguments by name where the callee accepts keywords".
Proposed-edit: `dotted.split(sep=".")`; `ast.iter_child_nodes(node=node)`; `_text(path=path).split(sep="\n")`; `data.split(sep=LF)` at both sites; `pytest.raises(expected_exception=SystemExit)` at both sites; `pytest.raises(expected_exception=semaphore.SuiteSlotTimeout)`; `enumerate(iterable=LABEL_CASES, start=1)`.

### C1 — Design § D3 no longer describes the implemented `acquire`
Severity: C
Location: `design.md` § D3
Defect: D3 specifies a local `waited_from: float | None`, keeps the loop inside `acquire`, and gives `_record_wait(self, *, outcome: str, waited_from: float)`. The code works differently. It moves the loop into `SuiteSlot._poll_until_taken(*, wait)` and carries the start time in the `_Wait` dataclass (`started`). Its `_record_wait(self, *, wait, outcome)` returns at once when `wait.started` is None. The behaviour D3 states is unchanged; only the names and the split into a helper are stale.
Material-because: `post-activity.md` item 4 ("Flag deviations between docs and implementation"). The fix restates text and adds no scope.
Proposed-edit: In D3, replace "`waited_from: float | None` is set to the loop's `now` on the first iteration" with "`acquire` creates a `_Wait` (a dataclass, `started: float | None = None`) and calls `_poll_until_taken(wait=...)`, which holds today's deadline, loop, announce and sleep calls and sets `wait.started` to the loop's `now` on the first iteration". Replace each later "`waited_from` is not None", "`waited_from` is set" and "`waited_from` stays unset" with the matching `wait.started` form. Replace the `_record_wait` bullet's signature with `_record_wait(self, *, wait: _Wait, outcome: str) -> None`, which returns when `wait.started` is None and otherwise uses `time.monotonic() - wait.started`.
