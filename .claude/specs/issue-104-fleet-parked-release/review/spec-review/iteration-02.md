# Spec review — issue #104 — design iteration 02 (spec-review lane, report-only, delta 4b7dc21..3a1c830)

Iteration-01 findings: B1 (AC-2.1 qualifier), B2 (AC-4.2 oracle and "Contract text"), C1 (UB-3 order), C2 (D2 parse
reasons), C3 (AC-1.6 arguments), C4 (P-UB2 second pass), C5 (D7 `.hook-decisions`), D1 and D2 are resolved at their
fix sites. No change contradicts text that passed in iteration 01, and no AC or UB id was added.

### C1 — The off-home technique for the unresolvable root reaches only two of the four gate suites
Severity: C
Location: design.md § Testing Strategy, "Gates, called directly"
Defect: The session-verdict and spec-stop bullets now test "each not-owned cause" (AC-2.1), and the unresolvable host
root is one of them. The technique that keeps that cause off the real home (replace `pathlib.Path.home`, pass no host
root) is stated "In the issue-loop and no-idle-wait suites" only. Without it, `Context.host_root` falls back to
`host_root_or_none()` (D1), and `fleet_ownership` check 4 reads `<real home>/.sff/fleet/legs/<SID>.json`, because the
arena's three field tests hold (D3). That contradicts the section's first sentence ("touches no real home").
Proposed-edit: replace "In the issue-loop and no-idle-wait suites, the unresolvable-root cause" with "In each of the
four gate suites, the unresolvable-root cause".

### C2 — The NUL-character row can pass without reaching `resolve`
Severity: C
Location: design.md § Testing Strategy, the `fleet_ownership` bullet and the dispatcher bullet (AC-5.1); § D2, the
paragraph after the check table
Defect: Check 7 tests `is_absolute` before `resolve` (D2 table, row 7). A relative `project` holding a NUL therefore
fails check 7 before `resolve` runs, so the row as worded passes even with no catch around `resolve`, the case D2 says
it covers. The `ValueError` also depends on the interpreter. Measured on the local venv (3.14.2):
`Path('C:/tmp/x\x00y').is_absolute()` is `True` and `.resolve()` returns `'C:\\tmp\\x\x00y'` with no exception. The
reason is `other project` in both cases.
Proposed-edit: in both bullets, replace "a `project` holding a NUL character" with "an absolute `project` holding a NUL
character". In D2, replace "and a `ValueError` there (a NUL character in `project`) answers `other project`" with "and
a `ValueError` there (a NUL character in `project`, on an interpreter whose `resolve` refuses one) answers `other
project`".

### D1 — The `session_run_id` sentence lists fewer sites than the function serves
Severity: D
Location: design.md § D7, `session_run_id` bullet
Defect: "a run directory, a counter path, a registry entry or the repair text" leaves out sites that the D7 table
routes through the same function: the self-test's resume-request file name, the seeded `RUN_ID` line, and
`_registered_runs_holding`'s reported run id. (This was iteration-01 D1's own proposed wording.)
Proposed-edit: replace "It is the one place a session id is sliced to derive a run directory, a counter path, a
registry entry or the repair text;" with "It is the one place a session id is sliced for the sites of AC-3.4;".

Verdict: READY — CLEAN (0 A, 0 B)
