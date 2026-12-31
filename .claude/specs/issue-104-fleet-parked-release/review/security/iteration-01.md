# Security review — design iteration 01 — issue #104

### B1 — The ownership check can raise on an unreadable host root, and three callers treat a raise as something other than a failed check
Severity: B
Location: design.md § D2 (the paragraph after the `fleet_ownership` table); design.md § Security Considerations, "Fail direction"
Defect: D2 contains only the `OSError` or `RuntimeError` of check 7's `resolve`. Check 4 ("the session's record is a file") raises on Python 3.9, the supported floor (`tech-stack.md`), because 3.9's `Path.is_file` re-raises every `OSError` whose errno is not `ENOENT`, `ENOTDIR`, `EBADF` or `ELOOP` (cpython 3.9 `Lib/pathlib.py`, `is_file` and `_ignore_error`). A `PermissionError` from a host directory that denies search therefore escapes `fleet_ownership`. Each caller then handles the raise differently:
- `hooks.dispatch` turns a raising Stop gate into `ABORTED`, a block that no gate's counter bounds.
- `hooks.dispatch` skips a raising `stop-failure` gate ("skipped after an internal error"), so `gate_stop_failure` writes no resume request for the unreleased leg.
- `supervisor.scan` calls `judge` with no handler, and neither does `supervisor.main`, so one such request ends the scan of every request of the project.
The codebase already guards this call where it matters: `hooklib._mtime` wraps `is_file` in `except OSError`.
Material-because: security — the design's stated fail direction ("a fault holds the turn, bounded by each gate's block counter") is false for exactly the unreadable-host-root case. The Stop refusal is unbounded, and on the StopFailure and supervisor paths the fault acts as a release: no resume is queued or judged.
Proposed-edit: In D2, replace "an `OSError` or `RuntimeError` there fails the check." with "an `OSError` or `RuntimeError` there fails the check. No check raises: an `OSError` from the record's or the heartbeat's `is_file` fails that check with its reason (Python 3.9's `Path.is_file` re-raises a `PermissionError`), so `fleet_ownership` answers for every host root." In § Security Considerations, replace the "Fail direction" bullet with "Fail direction. `fleet_ownership` never raises; a failure to read, parse, resolve or compare fails its check, so PARKED stays unreleased: the Stop gates hold the turn, bounded by each gate's block counter, `gate_stop_failure` queues the resume request, and `supervisor.judge` judges the request as it judges an unreleased run."

### C1 — The threat statement compares PARKED with a release that is forge-checked for the runs it governs
Severity: C
Location: design.md § Security Considerations, "Trust boundary"
Defect: "as any run can today by appending `Phase: DONE`" is inaccurate for a fleet leg, which is a single-issue MODE by prefix (UB-7). For a single-issue run with a real `CURRENT_ISSUE` under steward or watcher delivery, `DONE` goes through `check-handoff` (`gate_issue_loop.run`, the terminal branch, `COMPLETION_VALUES` and `_delivered_by_queue`). The conclusion still holds, because unchecked one-line self-releases exist today: `Status: IDLE` (`status_is_idle`), a substantive `AWAITING_USER` (`is_substantive_escalation`, also honoured by `gate_spec_stop.run`), and `Phase: ABANDONED`, a terminal value that is not in `COMPLETION_VALUES`.
Proposed-edit: replace "as any run can today by appending `Phase: DONE`" with "as any run can today by appending `Status: IDLE` or a substantive `AWAITING_USER:` line, neither of which any gate verifies".

### C2 — "resolved and compared, never opened" is inaccurate for the record's `project`
Severity: C
Location: design.md § Security Considerations, "Input handling"; § D2, check 7
Defect: `Path(project).resolve()` is a filesystem lookup of a value read from the record. On Windows, `os.path.realpath` opens the path to read its final name (`ntpath.realpath` calls `_getfinalpathname`), so a UNC `project` makes the hook process open a connection to the host it names. Only a process of the same OS user can write the record, and that process can open the share itself, so this grants no new capability. The sentence, however, claims the value is never opened.
Proposed-edit: replace "The record's `project` is resolved and compared, never opened or run." with "The record's `project` is resolved (a filesystem lookup of that path) and compared, never read or run."

### C3 — `SESSION_ID_RE.match` accepts a trailing newline at the new session-keyed path functions
Severity: C
Location: design.md § D1 (`fleet_record_path`, `fleet_stop_path`); § D2, check 3; § D6 (`supervisor.judge`)
Defect: `SESSION_ID_RE` ends in `$`, which "matches the end of the string or just before the newline at the end of the string" (docs.python.org `re`, `$`). D6 passes `str(request.get("session_id") or "")` from a resume-request file without the strip that `Payload.session_id` applies. A value such as `"<id>\n"` therefore passes check 3 and the path functions and names `legs/<id>\n.json`. No separator or leading dot gets through, so this enables no traversal.
Proposed-edit: in D1, replace "an empty id, or one `SESSION_ID_RE` refuses, raises" with "an empty id, or one `SESSION_ID_RE.fullmatch` refuses, raises", and in the D2 table, check 3, replace "`session` matches `SESSION_ID_RE`" with "`session` matches `SESSION_ID_RE` in full (`fullmatch`)".

Verdict: NOT-CLEAN (0 A, 1 B) — NOT-READY
