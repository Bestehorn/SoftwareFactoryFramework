# Test architect — tasks review, iteration 01 (issue #92)

## Findings

No A or B.

### TT1-1 — The red-run lines of waves 1 and 2 say every row fails, but pin rows pass
Severity: C
Location: tasks.md § Wave 1, capture line; § Wave 2, capture line
Defect: "every T1 row fails" and "these rows fail: every T3 row" contradict the convention "Rows that pin unchanged behaviour pass in the red run". `test_the_check_starts_at_most_three_git_processes_and_no_fetch` (UB-1) and `test_a_newer_contract_alone_is_still_stale` (UB-2) pin today's `framework_stale(project_dir, local_version, host)`. `test_no_hook_moves_the_checkout` (UB-5) pins today's gates, which run no `merge`.
Proposed-edit: Wave 1: "every T1 row fails on its `hasattr` assertion or its oracle, except the UB-1 and UB-2 rows and the fresh-checkout case, which pin today's behaviour and pass". Wave 2: "every T3 row but `test_no_hook_moves_the_checkout`, which pins UB-5 and passes;".

### TT1-2 — Two hooklib behaviours that T2 writes are first asserted in wave 2, where no task owns `hooklib.py`
Severity: C
Location: tasks.md § T2, § T3, § T6 "Files"
Defect: T2 writes the UNCHECKED branch of `framework_follow_verdict` (D3) and the HOLD and UNCHECKED sentences of `framework_follow_lines` (D6). Their oracles are T3's `test_a_failed_verdict_call_is_unchecked` ("the verdict is UNCHECKED") and `test_session_start_prints_the_lag_and_the_verdict`. A defect there first shows in the wave-2 green run, and neither T5 nor T6 owns `src/hooks/hooklib.py`.
Proposed-edit: T6 "Files": "`src/hooks/gate_issue_loop.py`, `src/hooks/CONTRACT_VERSION`, and `src/hooks/hooklib.py` for a fix that a T3 or T4 row needs in `framework_follow_verdict` or `framework_follow_lines`."

Note: T1 picks up design TA4-1 through "every case of § Correctness Properties AC-3.2 to AC-3.5", so the design edit reaches it with no task edit.

## Checked, no finding

- **Order.** T1 precedes T2; T3 and T4 precede T5 and T6; T7 precedes T8 and T9.
- **Disjoint files.** Wave 1: T1 owns the new test module; T2 owns `hooklib.py` and both gates. Wave 2: T3 owns `test_framework_follow.py` and `test_stop_gates.py`; T4 the E2E module; T5 `gate_reinject.py`; T6 `gate_issue_loop.py` and `CONTRACT_VERSION`. Wave 3: T7 the texts test; T8 the rule, both orchestrators and `MIGRATION.md`; T9 the three prompts.
- **Red on an assertion.**
  - New names are read after `assert hasattr(lib, ...)`, so nothing fails at collection.
  - After wave 1 the gates keep their text (T2: "otherwise unchanged"): `gate_issue_loop._freshness_message` prints `merge --ff-only {ref}` and keys the ack on the contract, and `gate_reinject.run` prints `git merge --ff-only {ref}`. So T3's rows, and T4's exact `refs/remotes/origin/main` line and `framework-ack-v2026.12.21.10`, fail on output.
  - T7 fails on today's texts: no file under `prompts/`, `clients/` or `src/hooks` holds `live and not parked`, `reports its own lag` or `closes when its PR has landed`, and the Kiro Remote Sync 1b holds "Kiro has no Stop-time handshake" and no loop gate.
- **`test_stop_gates.py`.**
  - T3 names the changed expectation with both strings.
  - `Freshness.build` gives FOLLOW and the key `NEW_FRAMEWORK` under the new rules: only the current session is registered, the only touched path, `.claude/hooks/CONTRACT_VERSION`, is clean, and there is no marker. So `FRAMEWORK REVISION {NEW_FRAMEWORK}` and `framework-ack-{NEW_FRAMEWORK}` still hold.
  - `test_freshness_cache_spares_git_while_the_refs_are_unchanged` patches `lib._git` with today's signature, which D1 keeps.
- **Bump.** The hook tests read `HOOKS_DIR / "CONTRACT_VERSION"` at run time (`test_stop_gates`, `test_gate_overblock`, `test_unpinned_fixes.DEPLOYED_VERSION`), and none pins its value, so T6's bump breaks none.
- **Commands.** Every capture is `python scripts/run_tests.py <paths>`. The widest are `src/hooks/tests` and `test`, never the three testpaths together.
- **E2E.** T4 can fail first, as above. T10 names `test_framework_follow_e2e.py`, the `ci` run's `verify` job and its `tests` leg, with no row skipped.

## Coverage

| Criterion | TEST tasks | State |
|---|---|---|
| AC-1.1 to AC-1.5 | T1 | COVERED |
| AC-2.1 | T1; T4 | COVERED |
| AC-2.2, AC-2.3 | T3; T4 | COVERED |
| AC-2.4, AC-2.5 | T7 | COVERED |
| AC-3.1 | T1 | COVERED |
| AC-3.2 | T1; T4 | COVERED |
| AC-3.3 | T1; T4 | COVERED (its no-`resume_state.md` case per design TA4-1) |
| AC-3.4, AC-3.5 | T1; T4 | COVERED |
| AC-3.6 | T3; T4 | COVERED |
| AC-3.7 | T7 | COVERED |
| AC-4.1, AC-4.2 | T1; T4 | COVERED |
| AC-4.3 | T1, T3 | COVERED |
| AC-4.4 | T1; T4 | COVERED |
| AC-5.1 | T1; T4 | COVERED |
| AC-5.2 | T3; T4 | COVERED |
| AC-5.3 | T7 | COVERED |
| AC-6.1 | T4; T10 | COVERED |
| Glossary "Checkout" | T3 | COVERED |
| UB-1, UB-2, UB-3 | T1 | COVERED |
| UB-4 | T3 | COVERED |
| UB-5 | T3; T4 | COVERED |

READY — CLEAN (0 A, 0 B, 2 C); 31 COVERED, 0 GAP.
