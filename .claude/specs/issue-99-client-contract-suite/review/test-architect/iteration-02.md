# Test-architect review, design iteration 02 (delta 12a8516..60401ab)

## Iteration-01 findings

- A1 RESOLVED: UB-3's guard bans only sockets, `credentials/` opens and a `claude` start; AC-2.4 runs under it.
- B1 RESOLVED: Correctness AC-2.1 is an AST rule (C5 below tightens it).
- B2 RESOLVED: the AC-2.2 set comes from `git ls-files` and the `layout.json` row (`src/hooks/` to `.claude/hooks/`,
  `exclude: ruff.toml`); `src/hooks/hooks.py` and `src/hooks/tests/conftest.py` exist.
- B3 RESOLVED: Sessions `SessionRun.result` raises; the AC-3.4 oracle covers no result and two results.
- B4 RESOLVED: AC-4.1 AST rule, and preconditions raise `ContractSessionError` (C2 below tightens it).
- B5 RESOLVED: the AC-4.2 AST rule keeps `RELIED_ON` out of every verdict. The example half has a separate defect (B1).
- B6 RESOLVED in the design: `settings-again` is judged first, and an empty capture is `refuted` (C3 below: no test).
- B7 RESOLVED: `identity_problem` and `session_problem` have negative cases (C4 below).
- B8 RESOLVED: AC-8.7 oracle refuses `continue-on-error`.
- B9 RESOLVED: the oracle fails on today's `project-specific.md`, whose table row names `.github/workflows/` as
  Toolchain and whose rule 1 still holds the clause.
- C1 to C10 RESOLVED: each is applied at its site.

### B1 — `expectation_problem` is tested only where the verdict matches the expectation
Severity: B
Location: design.md § Correctness Properties AC-4.2; § Testing Strategy
Defect: the only stated example ("`relied_on` refuted for a pair and a verdict refuted for it … returns none") is met
by `return None`. No default test gives a differing pair. Live, a client that holds every assumption gives only
agreeing pairs, so the mismatch branch first runs on a real refutation.
Material-because: `expectation_problem` is the only path by which a refuted verdict reaches `assert not problems`. So
the "SHALL assert" of AC-5.1 to AC-5.4, AC-6.1 and AC-7.1 to AC-7.4, and AC-8.7's "fail when any scenario fails", go
untested in the direction that matters.
Proposed-edit: AC-4.2 oracle: "with `relied_on` = {p1: `proven`, p2: `refuted`}, a `proven` verdict for p1 and a
`refuted` one for p2 give none; a `refuted` verdict for p1 and a `proven` one for p2 each give one problem naming its
pair."

### B2 — The AC-1.3 guarded load runs none of the modules the conftest loads
Severity: B
Location: design.md § Correctness Properties AC-1.3; § Collection
Defect: the default collection (`pyproject.toml` `testpaths` includes `test`) imports the suite `conftest.py` before
any test runs. That import registers `fleet_installed_clone`, which loads `forge_ephemeral` and `framework_installer`.
The guarded by-path reload then reuses those same-file entries (Collection: "reuses a `sys.modules` entry only while
its `__file__` resolves to the same file"). A process start, a connect or a `credentials/` read at the import of
`installed_clone.py`, `ephemeral.py` or `framework_installer` therefore runs unguarded during collection, and the
AC-1.3 test stays green.
Material-because: AC-1.3 ("importable by the default collection with no network call, credential read or process
start") is tested only for the conftest's own top-level statements.
Proposed-edit: AC-1.3 oracle: "the conftest loads by path after `fleet_installed_clone`, `forge_ephemeral` and every
`framework_installer` entry are removed from `sys.modules` (monkeypatch, restored after), with
`socket.socket.connect`, …".

## C and D

- C1 Testing Strategy says the default tests "are red before their components exist". But the AST rules of AC-4.1 and
  AC-4.2, "no `contract_*.py` calls `provision`" and "each `contract_*.py` has a non-empty `PLANS`" all pass on zero
  modules, and also on a glob that matches nothing. Edit: "each AST rule over `contract_*.py` first asserts that the
  scanned set is the four scenario modules of Components."
- C2 AC-4.1: the rule inspects test functions only, so an `assert` in a module-level helper of a `contract_*.py`, or in
  a helper module, escapes it. Edit: "no `assert` statement occurs in any module under `test/client_contract/` except
  the last statement of each `contract_*.py` test function."
- C3 AC-5.4: "logged before the `session-id` precondition" runs only on a client that drops the second `--settings`, so
  no test fails if the order is reversed. Edit, AC-4.1's AST rule: "in `contract_resume.py`, the `log_verdict` of
  `settings-again` precedes the `session-id` precondition's raise."
- C4 AC-8.6: `session_problem`'s no-result case cannot be reached through `SessionRun.result`, which raises. Sessions
  also leaves open whether `final_result` or `SessionRun.result` raises. Edit: "`final_result` returns `None` when no
  `result` event exists; `SessionRun.result` raises; the probe passes `final_result(events=run.events)` to
  `session_problem`."
- C5 AC-2.1: "its one `with` block" does not name the item. Edit: "its one `with` block, whose item is
  `fleet_installed_clone.installed_clone(...)`."
- D1 AC-8.7's test appears only in the Mapping table. Add AC-8.7 to the Components row of
  `test_client_contract_layout.py` and to the Testing Strategy workflow bullet.

## Coverage

| Criterion | Test | Verdict |
|---|---|---|
| AC-1.1, AC-1.2 | `test_client_contract_layout.py` | COVERED |
| AC-1.3 | same, guarded conftest load | WEAK (B2) |
| AC-2.1 | same, AST | COVERED |
| AC-2.2, AC-2.3, AC-2.4 | `test_installed_clone.py` | COVERED |
| AC-3.1 to AC-3.4 | `test_client_contract_layout.py` | COVERED |
| AC-4.1 | same, caplog and AST | COVERED |
| AC-4.2 | same, example and AST | WEAK (B1) |
| AC-5.1 | `contract_stop_gate.py` | COVERED |
| AC-5.2 to AC-5.4, AC-6.1, AC-7.1, AC-7.2 | `contract_resume.py` | COVERED |
| AC-6.2 to AC-6.4 | `test_payload_shapes.py`; live | COVERED |
| AC-7.3 | `contract_cold_resume.py` | COVERED |
| AC-7.4 | recipe test; `contract_broken_credentials.py` | COVERED |
| AC-8.1 to AC-8.5, AC-8.8 | `test_client_contract_layout.py` | COVERED |
| AC-8.6 | probe functions, step order; live exit | COVERED |
| AC-8.7 | last step, no `continue-on-error` | COVERED |
| AC-9.1 to AC-9.4 | record checks | COVERED |
| AC-10.1 | record check (Grep) | COVERED |
| UB-1 | AST scan of `src/` (no match today) | COVERED |
| UB-2, UB-4, UB-6 | named existing tests; diff check | COVERED |
| UB-3 | AC-1.2 test; guard | COVERED |
| UB-5 | diff check | COVERED |

The live criteria from AC-5.1 to AC-7.4 are COVERED as scenarios, but each one's refuted path depends on B1.

Verdict: NOT-TEST-READY (0 A, 2 B)
