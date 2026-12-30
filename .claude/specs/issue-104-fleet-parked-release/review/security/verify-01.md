# Security review — VERIFY 01 (diff dc8e255..50d4fcb, src clients test) — issue #104

No A or B finding. The implementation matches design § Security Considerations. Checked against the worktree's
`hooklib` with a disposable adversarial probe (Python 3.14.2; deleted afterwards):

- Ownership proof, `fleet_ownership`. Each of these fails closed with its own reason, and none raises:
  - `project` values: relative, `..\`-relative, root-relative, drive-relative, NUL-bearing, another directory.
  - `session_id` differing by case or by a trailing newline; a case-aliased record file on NTFS.
  - Malformed JSON: 200,000-deep nesting, a 6,000-digit integer, a non-object, an empty field, a non-string
    `beat_at` or `keeper_id`, a non-UTF-8 heartbeat.
  - Another keeper, or a beat past the bound in either direction.
  - A record or heartbeat that is a directory; a host root that is a file or absent.
  - An extended-length `\\?\` `project` answers `other project`, the safe direction.
- `owned=True` is returned only after check 10. Every intermediate failure returns not-owned, and the dispatcher
  tests assert no `ABORTED` under `PermissionError` or a NUL `project` (`test_session_verdict.py`). The failures
  covered: `OSError` from `is_file` or `read_text`; `ValueError` or `RecursionError` from `json.loads`; `OSError`,
  `ValueError` or `RuntimeError` from `resolve`; `ValueError` from `strptime`; `FleetSessionIdError`.
- Session id to path. `SESSION_ID_RE` requires an alphanumeric first character and `_fleet_session_key` uses
  `fullmatch`, so `..`, `.x`, `a/b`, a NUL or a trailing newline answers `no session` before any path is built.
  `session_run_id` is the former `[:8]` unchanged, so no run directory, counter or registry path moves.
- Fields. `parse_state` yields nothing for `**PARKED_ON:** ci 1`, a fenced `PARKED_ON:` or `**Phase:** PARKED`.
  `PARKED_ON_RE` is matched whole (`ci 1 # x` and non-ASCII digits are refused). `release_kind` ranks PARKED last, and
  `run_is_released` without the fleet arguments answers False for an otherwise owned PARKED leg.
- Binding. Every Stop gate pairs the payload session with the state of the run resolved OWNED for that session.
  `supervisor.judge` pairs the request's own `session_id` and `state_file`, both written by `gate_stop_failure`.
  Altering them is no more than deleting the request today.
- Injection. Only `Context(host_root=)` and `hooks.dispatch(host_root=)` take a root, and no command-line, Kiro or
  settings path passes one. The new code reads no environment variable beyond the OS home lookup.

### C1 — An empty or relative home variable makes the host root relative to the hook's working directory
Severity: C
Location: src/hooks/hooklib.py § `default_host_root`
Defect: `default_host_root` returns `Path.home() / ".sff"` without requiring the home to be absolute.
- On the installed 3.14, `ntpath.expanduser("~")` returns `USERPROFILE` verbatim (`Lib/ntpath.py`, `expanduser`).
  `Path.home` refuses only the unexpanded `"~"` (`Lib/pathlib/__init__.py`, `Path.home`). An empty `USERPROFILE`
  (POSIX: `HOME`) therefore gives `WindowsPath('.sff')`: the probe replaced `Path.home` with one returning
  `Path("")`.
- The ownership files are then read relative to the hook process's working directory.
- This grants no release that a same-user process lacks. The relative files would still need a record naming the
  live payload session id, under a heartbeat less than ten minutes old. A cloned repository cannot ship that, and a
  process able to write it can equally write `~/.sff`.
Proposed-edit: residual, because it is a guard the acceptance criteria do not call for. In `default_host_root`,
raise `HostRootUnavailableError` when `not home.is_absolute()`, so `host_root_or_none()` answers None and check 1
fails. Route it to the findings ledger (`src/hooks/hooklib.py` `default_host_root`, relative home).

CLEAN (0 A, 0 B)

Verdict: READY
