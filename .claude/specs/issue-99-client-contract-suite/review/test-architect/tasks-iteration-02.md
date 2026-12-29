# Test-architect review, tasks iteration 02 (delta mode: `tasks.md` fe5e799..1023a3a)

## Iteration-01 findings

| Id | Status | Where |
|---|---|---|
| C1 | RESOLVED | T2.1 ties `resume` to `--resume S` / `--session-id S` and `include_hook_events` to its flag |
| C2 | RESOLVED | T4.1: the one process start in `session_builder.py` is inside `start`, its argv a call of `arguments` |
| C3 | RESOLVED | T3.1 drives `main`'s exit with recorders and `os.geteuid` set `raising=False` |
| C4 | RESOLVED | T2.2 applies the guard inside the property's body, never a function-scoped fixture |
| C5 | RESOLVED | T1.2 and T2.2 name the guard's source; the choice leaves B1 below |
| C6 | RESOLVED | T4.7's Done-when names T4.1's module rules and F.1 |
| C7 | RESOLVED | Wave 1's run set holds `test/test_layout.py` |
| D1 | RESOLVED | Coverage row "AC-8.6 | T3.1; live F.1 (probe step)" |

## The delta questions

- Double collection: no. pytest collects one `Module` per file it is given; a by-path load makes no collector, and
  the importing module holds a module object, not its test functions. Measured on the precedent:
  `test/test_framework_install_ci_job.py` loads `test/test_forge_suite_layout.py` (13 `test_` functions) by path in
  its body, and `scripts/run_tests.py test/test_framework_install_ci_job.py` reports `1 passed`.
- Wrong-reason red: only through B1. T1.1's file exists before wave 1's red run, and its top level loads no subject
  (preamble "Red without stubs"), so a by-path load of it raises nothing.
- Red on an assertion, per wave: wave 1, `conftest.py` and `installed_clone.py` absent (the loader's existence
  assertion); wave 2, the four helpers and `payload_shapes.py` absent; wave 3, `runner_probe.py` and
  `client-contract.yml` absent; wave 4, `test/client_contract/pytest.ini` absent (AC-1.1's existence assertion, and
  AC-1.2's suite path collects no `contract_*.py`). T1.4 and `test/test_layout.py` stay green in each red run.
- The Hypothesis exemption C4 relied on holds in the venv: `_hypothesis_pytestplugin.py` warns about function-scoped
  fixtures "excluding autouse fixtures".

## Findings

### B1 — T1.2 depends on a guard symbol that its same-wave sibling T1.1 defines and nothing names
Severity: B
Location: `tasks.md` § Wave 1, T1.1 and T1.2 (and § Wave 2, T2.2 for consistency)
Defect: T1.2 is dispatched together with T1.1 and takes "the UB-3 guard, loaded by path from T1.1's file", but neither
`tasks.md` nor design (Components, Testing Strategy, Correctness Properties UB-3) names the guard's context manager or
its fixture, so T1.2's author writes against a name that T1.1's author has not yet chosen.
Material-because: unmaintainable-by-rule `parallel-by-default.md` ("tasks in a wave own disjoint files and depend only
on earlier waves"). On a name mismatch, a binding made at import prints `ERROR collecting test/test_installed_clone.py`
(`run_tests.py` passes `--continue-on-collection-errors`), and `red_for_right_reason.py` `judge` refuses the whole
wave-1 capture through `COLLECTION_RE`. A fixture requested by a name that does not exist gives a setup error,
`fixture '…' not found`; `judge` accepts the capture on the other tests' `AssertionError`, and the green run stays red.
Both outcomes break the preamble's "red on assertions (never an import or collection error)".
Proposed-edit:
- T1.1: replace "the UB-3 guard, a context manager with a fixture over it" with "the UB-3 guard, a context manager
  `offline_guard()` with a fixture `offline` over it".
- T1.2: replace "all under the UB-3 guard, loaded by path from T1.1's file" with "each test's subject inside
  `offline_guard()`, which the test loads by path from T1.1's file inside its body".
- T2.2: replace "applying the guard as a context manager inside its body" with "inside `offline_guard()` in its body",
  and replace "all under the UB-3 guard, loaded by path from T1.1's file" with "the other tests under `offline_guard()`
  too, loaded by path from T1.1's file inside each body".

## C and D

### C1 — T2.2's property pays two one-time by-path loads in its first example
Location: `tasks.md` § Wave 2, T2.2
Defect: the property loads `payload_shapes.py` (preamble) and now T1.1's file inside its body. The repository's
properties that do this carry `@settings(deadline=None)`, because "a deadline would time that one-time cost against
the later examples and report it as unreliable timing" (`test/test_github_api_ci_properties.py`
`test_split_log_numbers_the_lf_lines_from_one`). Without that setting, a slow first example makes the green run fail
on Hypothesis timing, not on the property.
Proposed-edit: in T2.2, after "AC-6.3's Hypothesis property", insert ", under `@settings(deadline=None)` as
`test/test_github_api_ci_properties.py` gives its by-path properties,".

## Coverage (requirements ids → `Validates:` of TEST tasks)

| Id | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | T4.1 | COVERED |
| AC-1.2 | T4.1 | COVERED |
| AC-1.3 | T1.1 | COVERED |
| AC-2.1 | T1.1, T4.1 | COVERED |
| AC-2.2 | T1.2; live T4.2 to T4.5 | COVERED |
| AC-2.3 | T1.2; live T4.2 to T4.5 | COVERED |
| AC-2.4 | T1.2 | COVERED |
| AC-3.1 | T2.1, T4.1 | COVERED |
| AC-3.2 | T4.1 | COVERED |
| AC-3.3 | T2.1 | COVERED |
| AC-3.4 | T2.1 | COVERED |
| AC-4.1 | T2.1, T4.1; live T4.2 to T4.5 | COVERED |
| AC-4.2 | T2.1, T4.1; live T4.2 to T4.5 | COVERED |
| AC-5.1 | live T4.3 | COVERED |
| AC-5.2 | live T4.2 | COVERED |
| AC-5.3 | live T4.2 | COVERED |
| AC-5.4 | T4.1; live T4.2 | COVERED |
| AC-6.1 | live T4.2 | COVERED |
| AC-6.2 | T2.2; live T4.2 to T4.5 | COVERED |
| AC-6.3 | T2.2; live T4.2 to T4.5 | COVERED |
| AC-6.4 | T2.2 | COVERED |
| AC-7.1 | live T4.2 | COVERED |
| AC-7.2 | live T4.2 | COVERED |
| AC-7.3 | live T4.4 | COVERED |
| AC-7.4 | T2.1; live T4.5 | COVERED |
| AC-8.1 | T3.1 | COVERED |
| AC-8.2 | T3.1 | COVERED |
| AC-8.3 | T3.1 | COVERED |
| AC-8.4 | T3.1 | COVERED |
| AC-8.5 | T3.1 | COVERED |
| AC-8.6 | T3.1; live F.1 (probe step) | COVERED |
| AC-8.7 | T3.1 | COVERED |
| AC-8.8 | T3.1 | COVERED |
| AC-9.1 | F.2 | COVERED |
| AC-9.2 | F.2 | COVERED |
| AC-9.3 | F.2 | COVERED |
| AC-9.4 | F.2 | COVERED |
| AC-10.1 | T1.3 | COVERED |
| UB-1 | T1.1 | COVERED |
| UB-2 | T1.4 | COVERED |
| UB-3 | T1.1, T1.2, T2.1, T2.2, T3.1, T4.1 (B1 bears on T1.2's) | COVERED |
| UB-4 | T1.4 | COVERED |
| UB-5 | T1.4 | COVERED |
| UB-6 | T1.4 | COVERED |

No GAP. In every wave the files are disjoint and the TEST tasks come before their IMPL tasks. F.1 names
`python scripts/run_tests.py --workers 1 test/client_contract` and the `client-contract` job.

Verdict: NOT-TEST-READY (0 A, 1 B)
