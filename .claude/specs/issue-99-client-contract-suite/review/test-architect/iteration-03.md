# Test-architect review, design iteration 03 (delta 60401ab..6b61a24)

## Iteration-02 findings

- B1 RESOLVED: the AC-4.2 oracle now gives `relied_on` = {p1: `proven`, p2: `refuted`}. Two agreeing verdicts give no
  problem, and each of the two mismatches gives one problem naming its pair. So `return None` fails the test. So does a
  body that flags every `refuted` verdict, and so does one that ignores the pair.
- B2 RESOLVED: in the AC-1.3 oracle, `fleet_installed_clone`, `forge_ephemeral` and every `framework_installer` entry
  come off `sys.modules` before the guarded load, so their import-time statements run under the guard. Checked
  `test/forge/ephemeral.py` and `framework_installer/layout.py`: both have only imports and constants at module level,
  so the guarded load can go green on a correct implementation. `test/forge/conftest.py` registers ephemeral under the
  same key, `EPHEMERAL_MODULE = "forge_ephemeral"`. `test/test_forge_support.py` `OPEN_TARGETS` is
  `builtins.open`, `io.open` and `os.open`, as cited.
- C1 RESOLVED: Testing Strategy says each AST rule over `contract_*.py` first asserts the four scenario modules.
- C2 RESOLVED: the AC-4.1 assert rule covers every module under `test/client_contract/`.
- C3 RESOLVED in intent: AC-4.1's AST rule orders `settings-again` before the `session-id` precondition, and AC-5.4
  cites it. C1 below makes the rule locatable.
- C4 RESOLVED: `session_problem(*, run)` gives a problem when `run.result` raises or `is_error` is true. AC-8.6 tests
  both.
- C5 RESOLVED: AC-2.1 names the `with` item. C2 below covers a side effect.
- D1 RESOLVED: the Testing Strategy workflow bullet names AC-8.7, and the Components rows defer to Testing Strategy.

## New in the delta

No A or B. The delta changed only wording elsewhere: `SessionRun` and `InstalledClone` as named fields, the
cancelled-run residual, the webhook diagnosis, the WebFetch sentence and the pytest-install deviation. None of these
changes touches an oracle. The `Bash`-only wait count in the cold resume restates the AC-7.3 oracle consistently ("after
the last `Bash` wait").

## C and D

- C1 AC-4.1, the `settings-again` ordering clause: "the `session-id` precondition's raise" names no node the AST can
  find. Suppose the scenario raises its preconditions through a shared helper, as `require` does for completion. Then
  `contract_resume.py` holds no such `raise`, and the clause is either unwritable or vacuous. Edit: "in
  `contract_resume.py` the `log_verdict` whose `Verdict` names the signal `settings-again` comes, in source order,
  before the `raise ContractSessionError` statement in that module that names the missing `SessionStart` record."
- C2 AC-2.1: "whose item is `fleet_installed_clone.installed_clone(...)`" fixes the conftest's binding name. The
  pattern the design cites binds the loaded module to an upper-case constant (`test/forge/conftest.py`
  `EPHEMERAL = _load_ephemeral()`), so a conftest that follows it fails this AST rule even though it is correct. Edit:
  "whose item calls `installed_clone` on the module `_load_installed_clone` returned". Or state in Collection that the
  conftest binds that module to the name `fleet_installed_clone`.
- C3 AC-8.6: the `session_problem` oracle has no case that gives none. A body that always returns a problem passes the
  default test, and only the live probe step turns red. Edit: append "and none for a run whose last `result` has
  `is_error` false".
- D1 Testing Strategy: "written first and are red before their components exist" does not hold for the UB guards.
  UB-1, UB-2, UB-4 and UB-6 pass before and after by design. Edit: "The tests of new components are written first and
  are red before those components exist; the UB guards pass before and after."

## Coverage

| Criterion | Test | Verdict |
|---|---|---|
| AC-1.1, AC-1.2 | `test_client_contract_layout.py` | COVERED |
| AC-1.3 | same, guarded conftest load after the `sys.modules` removal | COVERED |
| AC-2.1 | same, AST (C2) | COVERED |
| AC-2.2, AC-2.4 | `test_installed_clone.py`, process-start record under the UB-3 guard | COVERED |
| AC-2.3 | `test_installed_clone.py`, stub `provision` | COVERED |
| AC-3.1 to AC-3.3 | `test_client_contract_layout.py` | COVERED |
| AC-3.4 | same, `require` on synthetic runs | COVERED |
| AC-4.1 | same, caplog and AST (C1) | COVERED |
| AC-4.2 | same, two agreeing and two mismatched verdicts; AST | COVERED |
| AC-5.1 | `contract_stop_gate.py` | COVERED |
| AC-5.2 to AC-5.4, AC-6.1, AC-7.1, AC-7.2 | `contract_resume.py`; AC-5.4 order by AC-4.1's AST | COVERED |
| AC-6.2 to AC-6.4 | `test_payload_shapes.py` (examples, one Hypothesis property); live | COVERED |
| AC-7.3 | `contract_cold_resume.py` | COVERED |
| AC-7.4 | recipe test; `contract_broken_credentials.py` | COVERED |
| AC-8.1 to AC-8.5, AC-8.8 | `test_client_contract_layout.py`, `WorkflowReader` | COVERED |
| AC-8.6 | probe functions and step order (C3); live probe exit | COVERED |
| AC-8.7 | last step, no `continue-on-error` | COVERED |
| AC-9.1 to AC-9.4 | record checks (wrapper reads, design note) | COVERED |
| AC-10.1 | record check (Grep) | COVERED |
| UB-1 | AST scan of `src/hooks/`, `src/payload/` | COVERED |
| UB-2, UB-4, UB-6 | the named existing tests; diff check | COVERED |
| UB-3 | AC-1.2 test; the guard around every new default test's subject | COVERED |
| UB-5 | diff check | COVERED |

No WEAK, no GAP. The refuted path of every live criterion now has a test, through AC-4.2's mismatch cases.

Verdict: TEST-READY
