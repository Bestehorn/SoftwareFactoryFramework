# Test architect - design iteration 03 (delta 260f8e3..e0e25e6), issue #104

No A or B in the delta. R14 (iteration-02 B1) is closed by a test that can fail, and iteration-02 C1 to C5 landed at
their sites.

### C1 — the NUL case leaves check 7's `ValueError` catch unexercised on the local interpreter
Severity: C
Location: design.md § Testing Strategy (hooklib units, `fleet_ownership`; Dispatcher level, AC-5.1)
Defect: On the project venv (CPython 3.14.2, Windows), `pathlib.Path('C:/Users/x\x00y').resolve()` returns the path and
does not raise. There, the `other project` row and the dispatcher NUL case pass whether or not check 7 catches
`ValueError`. The catch is exercised only on an interpreter whose `resolve` raises, as D2 already says.
Proposed-edit: In the `fleet_ownership` bullet, after "an absolute `project` holding a NUL character", insert "and,
with `pathlib.Path.resolve` replaced by a function raising `ValueError`, the reason is `other project`".

### D1 — three reflowed passages run past the file's wrap
Severity: D
Location: design.md § Testing Strategy (the arena paragraph; the last sentence of the Dispatcher level bullet; the
Contract text bullet)
Defect: The C4 and C3 insertions leave "Each positive case is asserted beside ..." and "CI's `verify (tests)` job ..."
on lines past the 120-column wrap that the rest of the file keeps. The Contract text bullet now breaks after
"`FLEET_MODE`,".
Proposed-edit: Reflow the three passages to the 120-column wrap. Change no words.

### Coverage
| Criterion | Planned test | Kind | Status |
|---|---|---|---|
| AC-1.1 | issue loop, owned exit 0 vs record-less twin exit 2 | example | COVERED |
| AC-1.2 | session verdict, prose 2 / template 0; twin prose 0 | example | COVERED |
| AC-1.3 | spec stop, no `tasks.md` and no `workflow_state.md`, twins 2 | example | COVERED |
| AC-1.4 | no idle wait, waiting text 0, twin 2 | example | COVERED |
| AC-1.5 | `hooks.dispatch` exit 0, twin | dispatcher | COVERED |
| AC-1.6 | stop failure, `judge` read through `RESUME_REQUEST_SESSION_ID` | example | COVERED |
| AC-2.1 | each cause per gate; `Path.home` raising in all four gate suites; `PermissionError` | example | COVERED |
| AC-2.2 | `mode_is_fleet` product, true and near-misses | exhaustive | COVERED |
| AC-2.3 | P-UB2 both passes, `judge` | exhaustive | COVERED |
| AC-3.1 | injection, `RuntimeError`/`KeyError`, env pin finds all three functions | example, source | COVERED |
| AC-3.2 | layout literals, newline id | example | COVERED |
| AC-3.3 | `session_run_id` | example | COVERED |
| AC-3.4 | marker, whole values, no `SESSION_ID:` | marker, source | COVERED |
| AC-3.5 | `resume_requests_dir` marker, both sites | marker, source | COVERED |
| AC-4.1 | §5 text, constants | text | COVERED |
| AC-4.2 | §5 forms, `PARKED_ON_RE` as `12` / as written, "any other value releases nothing" | text | COVERED (R14 closed) |
| AC-4.3 | §5 text | text | COVERED |
| AC-5.1 | dispatch + D2; absolute NUL `project` (C1) | dispatcher, unit | COVERED |
| AC-5.2 | dispatch + D2; beat ± (bound + 1), ± bound; heartbeat-only `PermissionError` | dispatcher, unit | COVERED |
| AC-5.3 | dispatch + D2 | dispatcher, unit | COVERED |
| AC-5.4 | dispatch, `parked_on_is_valid` table | dispatcher, example | COVERED |
| AC-5.5 | dispatch | dispatcher | COVERED |
| AC-5.6 | dispatch | dispatcher | COVERED |
| UB-1 | existing suites | existing | COVERED |
| UB-2 | P-UB2 | exhaustive | COVERED |
| UB-3 | precedence pairs, existing | example | COVERED |
| UB-4 | QUEUED fleet | example | COVERED |
| UB-5 | existing, marker | example | COVERED |
| UB-6 | `_phase_is_parked` delegation (same strip and upper as today), follow e2e | existing | COVERED |
| UB-7 | three predicates incl. `CLAIMING_MODE_RE` | example | COVERED |
| UB-8 | AC-5.5, AC-5.6 | dispatcher | COVERED |
| UB-9 | recorder: a call for the fleet arena, none for three single failures; host root as seeded | dispatcher | COVERED |
| UB-10 | pin scope, `test_fail_closed_missing_library_blocks` | source, existing | COVERED |
| UB-11 | literal paths | example | COVERED |

34 COVERED, 0 GAP.

TEST-READY (0 A, 0 B)
