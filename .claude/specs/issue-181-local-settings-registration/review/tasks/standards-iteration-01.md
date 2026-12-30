# Standards review — tasks iteration 01 — issue #181

### S1 — Wave 1's green capture leaves out the degraded-install spawns that run through `main`
Severity: C
Location: tasks.md § Wave 1, capture paragraph ("Green adds …")
Defect: T2 edits `main` (the trailing `NO_COMMIT_MARKER` strip sits ahead of its `lib is None` → `degraded` branch),
and `src/hooks/tests/test_tdd_gate.py` (`broken_hooks_copy`, `spawn_dispatcher`) spawns `hooks.py pre-tool-use`
through that path with `hooklib.py` truncated or missing. The green capture names only `test_delivery_gates.py` and
`test_round3.py`. The precedent tasks of issue #96 (`.claude/specs/issue-96-python3-only-hosts/tasks.md` § Wave 2,
whose T5 also edited `main`) add `test_tdd_gate.py` to the same capture as "the degraded install".
Material-because: risk, not a rule violation. `ci-owns-the-test-suite.md` leaves the affected set to the author, and
CI's `verify (tests)` job runs the module either way.
Proposed-edit: "Green adds `src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_round3.py` (the other readers
of `registration_block()`) and `src/hooks/tests/test_tdd_gate.py` (the degraded install, which `main` dispatches)."

CLEAN
