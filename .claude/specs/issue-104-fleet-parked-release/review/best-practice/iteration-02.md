# Best-practice review — issue #104 design, iteration 02 (delta 4b7dc21..3a1c830)

Sources fetched 2026-12-30: docs.python.org/3.9/library/pathlib.html (`Path.is_file`, `Path.resolve`, `Path.home`, the
3.8 change note), raw.githubusercontent.com/python/cpython/3.9/Lib/pathlib.py (`Path.is_file`, `_ignore_error`),
docs.python.org/3.9/library/re.html (`$`, `Pattern.fullmatch`). Measured in the project venv, CPython 3.14.2 on
Windows. No MCP documentation server covers the Python standard library.

BP-B1 is resolved. D2 now says that `fleet_ownership` never raises, and that an `OSError`, `ValueError` or `RuntimeError`
in any check fails that check. The Testing Strategy adds a `project` holding a NUL character to the unit table's
`other project` row and to the dispatcher's AC-5.1 cases. I checked each operation the checks perform:
- Check 3 and the session-keyed path functions now use the same predicate, `SESSION_ID_RE.fullmatch`. So
  `FleetSessionIdError` cannot be raised once check 3 holds.
- Checks 4 and 8 call `is_file`. In 3.9 it returns false on `ValueError`, and it re-raises any `OSError` that
  `_ignore_error` does not list (ENOENT, ENOTDIR, EBADF, ELOOP and three winerrors). The re-raised error is the
  `PermissionError` the design catches.
- Checks 5 and 8 parse JSON. hooklib's `read_text` decodes with `errors="replace"` and returns `""` on `OSError`.
  `json.loads` raises `JSONDecodeError` (a `ValueError`), or `RecursionError` on deep nesting (measured).
  `RecursionError` is a `RuntimeError` subclass (measured with `issubclass`).
- Check 7: a NUL gives `ValueError`. The 3.9 documentation lists `RuntimeError` for a symlink loop.
- Check 8's `_heartbeat_time` returns `None` for a non-string and catches the `ValueError` from `strptime`. Its aware
  `.timestamp()` makes no OS call.

No other exception class can escape, so `run_is_released`, `gate_stop_failure.run` and `supervisor.scan` get an answer
for every record.

The `fullmatch` change is right. In the re documentation, `$` matches "the end of the string or just before the newline
at the end of the string". Measured: `SESSION_ID_RE.match("abc\n")` is truthy and `SESSION_ID_RE.fullmatch("abc\n")` is
`None`. `Pattern.fullmatch` is "New in version 3.4". `Payload.session_id` strips the id before `.match`, so every id
the gates pass already satisfies `fullmatch`. `judge`'s `str(...)` id is not stripped, so a trailing newline is refused
at check 3 (`no session`), which keeps the run unreleased. The new unit row "an id ending in a newline" encodes this.

The other changed calls use the real parameter names. `states.field(path=..., name=...)` matches
`StateCache.field(self, path, name)`. D4's named calls match today's parameters: `status_is_idle(status)`,
`is_substantive_escalation(value)`, `phase_is_terminal(value)`, `phase_is_handoff(value)` and
`mode_is_single_issue(mode)`.

### BP-D1 — check 7's NUL parenthetical only holds on some Python versions
Severity: D
Location: design.md § D2, the paragraph after the ownership table
Defect: On CPython 3.14.2 (the project venv, measured), `Path(...).resolve()` on a path holding a NUL returns without
raising. There, `other project` comes from the failed comparison, not from a caught `ValueError`. The parenthetical
reads as if a NUL always raises. The NUL test row checks the reason, so it passes either way.
Proposed-edit: "and a `ValueError` there (a NUL character in `project`, where `resolve` raises it) answers `other
project`".

READY — CLEAN (0 A, 0 B)
