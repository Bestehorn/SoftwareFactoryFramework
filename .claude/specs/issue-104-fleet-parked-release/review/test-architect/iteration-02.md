# Test architect - design iteration 02 (delta), issue #104

### B1 — AC-4.2's "any other value releases nothing" clause has no assertion
Severity: B
Location: design.md § Testing Strategy (Contract text); § Correctness Properties AC-4.2
Defect: The rewritten AC-4.2 oracle (R2) asserts only the six forms and `PARKED_ON_RE`. A §5 that leaves out the sentence D8 requires ("any other value releases nothing") passes every planned test.
Material-because: The second clause of AC-4.2 ("SHALL say that any other value releases nothing") is not tested.
Proposed-edit: In the AC-4.2 row, append "; the row says any other value releases nothing". In the Contract text bullet, replace "the six PARKED_ON forms" with "the six PARKED_ON forms and that any other value releases nothing".

### C (never gating)
- C1 AC-2.1: under C7, spec-stop and session-verdict now test "each not-owned cause". But the bullet that keeps the unresolvable-root cause off the real home names only the issue-loop and no-idle-wait suites, and `Context(host_root=None)` falls back to `Path.home()`. Fix: write "In every gate suite, the unresolvable-root cause ...".
- C2 R3, check 8: the unit row raises `PermissionError` from `Path.is_file` across the whole host root, so check 4 always answers first. The design's "`no heartbeat` at check 8" is never exercised. Fix: append "and with it raising only for the heartbeat path, the reason is `no heartbeat`".
- C3 UB-9: add a positive control. The fleet arena run through the same dispatcher must record one call, so the empty-recorder assertion cannot pass because the replacement never took effect.
- C4 The fleet arena names no contract acknowledgement. `gate_issue_loop.run` runs the handshake (`contract_acknowledged`) after the claim test, so without `Arena.ack` the record-less twin exits 2 on the handshake text, not on the brake's `UNFINISHED` refusal that AC-2.1 checks. Fix: add "and its contract acknowledgement" to the arena's field set.
- C5 Environment pin: assert that the walk finds each of `default_host_root`, `host_root_or_none` and `Context.host_root`, so a rename cannot leave it walking nothing.

### Coverage
| Criterion | Planned test | Kind | Status |
|---|---|---|---|
| AC-1.1 | issue loop, owned exit 0 vs record-less twin exit 2 | example | OK (was B1) |
| AC-1.2 | session verdict, prose 2 / template 0; twin prose 0 | example | OK (was B1) |
| AC-1.3 | spec stop, no `tasks.md` and no `workflow_state.md`, twins 2 | example | OK |
| AC-1.4 | no idle wait, waiting text 0, twin 2 | example | OK |
| AC-1.5 | `hooks.dispatch` exit 0, twin | dispatcher | OK |
| AC-1.6 | stop failure, `judge`, P-UB2 second pass | example, exhaustive | OK |
| AC-2.1 | each cause per gate; `Path.home` raising; `PermissionError` | example | OK (was B2) |
| AC-2.2 | `mode_is_fleet` product, true and near-misses | exhaustive | OK (was B3) |
| AC-2.3 | P-UB2 both passes, `judge` | exhaustive | OK |
| AC-3.1 | injection, `RuntimeError`/`KeyError`, env pin | example, source | OK (was B7) |
| AC-3.2 | layout literals, newline id | example | OK |
| AC-3.3 | `session_run_id` | example | OK |
| AC-3.4 | marker, whole values, no `SESSION_ID:` | marker, source | OK (was B5) |
| AC-3.5 | `resume_requests_dir` marker, both sites | marker, source | OK (was B6) |
| AC-4.1 | §5 text, constants | text | OK |
| AC-4.2 | §5 text, `PARKED_ON_RE` as `12` / as written | text | GAP B1 |
| AC-4.3 | §5 text | text | OK |
| AC-5.1 | dispatch + D2, NUL `project` | dispatcher, unit | OK |
| AC-5.2 | dispatch + D2, beat ± (bound + 1), ± bound | dispatcher, unit | OK (was B4) |
| AC-5.3 | dispatch + D2 | dispatcher, unit | OK |
| AC-5.4 | dispatch, `parked_on_is_valid` table | dispatcher, example | OK |
| AC-5.5 | dispatch | dispatcher | OK |
| AC-5.6 | dispatch | dispatcher | OK |
| UB-1 | existing suites | existing | OK |
| UB-2 | P-UB2 | exhaustive | OK |
| UB-3 | precedence pairs, existing | example | OK |
| UB-4 | QUEUED fleet | example | OK |
| UB-5 | existing, marker | example | OK |
| UB-6 | `_phase_is_parked` delegation, follow e2e | existing | OK |
| UB-7 | three predicates incl. `CLAIMING_MODE_RE` | example | OK |
| UB-8 | AC-5.5, AC-5.6 | dispatcher | OK |
| UB-9 | dispatcher recorder, three single failures; host root as seeded | dispatcher | OK (was B8) |
| UB-10 | pin scope, `test_fail_closed_missing_library_blocks` | source, existing | OK |
| UB-11 | literal paths | example | OK |

33 OK, 1 GAP.

NOT-TEST-READY (0 A, 1 B)
