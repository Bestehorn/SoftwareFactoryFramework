# Best-practice review — issue #104 design, iteration 01

Sources fetched 2026-12-30: code.claude.com/docs/en/hooks (Stop input, exit 2, `CLAUDE_PROJECT_DIR`, worktree note),
code.claude.com/docs/en/cli-reference (`--fork-session`, `--session-id`), docs.python.org/3.9/library/pathlib.html,
raw.githubusercontent.com/python/cpython/3.9/Lib/pathlib.py, docs.python.org/3.9/library/time.html,
docs.python.org/3/library/json.html. No MCP documentation server covers Claude Code or the Python standard library.

### BP-B1 — D2 check 7 lets a `ValueError` from `Path.resolve` escape the ownership check
Severity: B
Location: design.md § D2 (check 7 and the paragraph after the ownership table); § Security Considerations, "Fail
direction"
Defect: The design fails check 7 only on `OSError` or `RuntimeError`, the exceptions the 3.9 pathlib page lists for
`Path.resolve`. But a record whose `project` is an absolute path holding a NUL character (JSON `\u0000` decodes to one)
makes `resolve()` raise `ValueError`. This was measured on CPython 3.10, 3.11 and 3.12 (`_getfinalpathname: embedded
null character in path`, `stat: embedded null character in path`); CI's `verify` job runs 3.10; and the 3.9 branch's
`Path.resolve` catches `OSError` only. So `fleet_ownership` raises instead of answering `other project`.
Material-because: AC-2.3. For a run that is not an owned parked fleet leg, `run_is_released` raises instead of
answering false. As a result `gate_stop_failure.run` writes no resume request: the dispatcher skips a non-Stop gate
that raises, and the release test runs before the request is written. Also, `supervisor.scan` calls `judge` with no
guard, so it stops at that request and judges none of the others (wrong-behaviour).
Proposed-edit: in D2 replace "an `OSError` or `RuntimeError` there fails the check" with "an `OSError`, `ValueError` or
`RuntimeError` there fails the check (`ValueError`: a NUL character in `project`)". In Testing Strategy, append to the
`fleet_ownership` bullet: "; the `other project` row includes a `project` holding a NUL character".

### BP-C1 — `Path.home` KeyError branch untested
Severity: C
Location: design.md § Testing Strategy, hooklib units, second bullet
Defect: D1 turns both of the failures that docs.python.org/3.9 documents for `Path.home` into `HostRootUnavailableError`:
`RuntimeError`, plus `KeyError` on POSIX (the 3.9 source's `pwd.getpwuid` fallback). The test replaces `Path.home` only
with a function that raises `RuntimeError`.
Proposed-edit: "with `Path.home` replaced by a function raising `RuntimeError`, and again by one raising `KeyError`, it
raises `HostRootUnavailableError` and `Context.host_root` is `None`".

### BP-C2 — Residual: no size bound on the two JSON reads
Severity: C
Location: design.md § D2, first paragraph
Defect: The Python json documentation says that for untrusted sources "Limiting the size of data to be parsed is
recommended". D2 reads the record and the heartbeat whole. The trust boundary in § Security Considerations is the same
OS user, so this change has no concrete consequence from it.
Proposed-edit: none in this change; a residual for K1 #107 if the keeper's files ever cross a user boundary.

NOT-READY — NOT-CLEAN (0 A, 1 B)
