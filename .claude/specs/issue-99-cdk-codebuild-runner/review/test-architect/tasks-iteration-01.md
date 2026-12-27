# Test architect: tasks review 01

### B1 — T2.5's Done-when needs T2.6's `cdk.json`
Severity: B
Location: tasks.md § Wave 2, T2.5 Done-when
Defect: T2.5's Done-when runs `test/cdk/test_app.py`, which holds AC-8.2's `cdk.json` test (T2.1 Validates AC-8.2;
design "Acceptance Criteria Mapping"), and `cdk.json` is T2.6's file, written in the same IMPL batch, so T2.5's check
fails until a sibling task finishes.
Material-because: unmaintainable-by-rule `.claude/rules/parallel-by-default.md` ("tasks in a wave own disjoint files and
depend only on earlier waves"): T2.5's delegate either waits on T2.6 or writes `cdk.json`, a file it does not own.
Proposed-edit: T2.5 "Done-when: passes:" → "Done-when: in the wave's green run (T2.6 writes `cdk.json`), passes:".

### B2 — T3.1's stub lacks the two names its `main` tests replace
Severity: B
Location: tasks.md § Wave 3, T3.1 (stub `cdk/deploy.py`)
Defect: T3.1's tests replace `cdk.deploy.load_accounts` and `cdk.deploy.find_token_file`, but the stub holds only
`app_command`, `run` and `main`; `monkeypatch.setattr` raises `AttributeError` on a missing attribute
(`_pytest/monkeypatch.py` `setattr`, `raising=True`), so those tests are red on an error, not an assertion.
Material-because: AC-6.6 and AC-5.2 — their `main` examples are never shown failing on their oracle in the red
capture, against T3.1's own "red on assertions".
Proposed-edit: T3.1 "`main` doing nothing." → "`main` doing nothing; it imports `load_accounts` and
`find_token_file`."

### B3 — T2.3's `find_token_file` stub passes two of its own examples
Severity: B
Location: tasks.md § Wave 2, T2.3 (stub `cdk/token_store.py`)
Defect: The stub returns `checkout / TOKEN_FILE_NAME`, which is D6's own fallback, so "the own file is preferred" and
"with neither the own path is returned" (Correctness Properties AC-5.1) pass in the red run, and only the
linked-worktree example is red.
Material-because: AC-5.1 — two of its `find_token_file` oracles are never shown able to fail; the preamble's stub holds
names, not D6 behaviour.
Proposed-edit: T2.3 "`find_token_file` returning `checkout / TOKEN_FILE_NAME`" → "`find_token_file` returning
`Path()`".

### B4 — T4.2's Done-when never reads `docs/aws-runner.md`
Severity: B
Location: tasks.md § Wave 4, T4.2 Done-when
Defect: `test/test_layout.py` checks only `tracked()` files (`git ls-files -z`, the index), and T4.2 creates
`docs/aws-runner.md` without staging it, so `test_every_framework_path_named_in_a_live_file_exists` and
`test_relative_markdown_links_resolve` skip it in T4.2's Done-when and in the wave's green run, which precedes the
commit.
Material-because: AC-8.4 — its one automated oracle (Correctness Properties "AC-8.4, AC-8.5") first reads the file in
CI, so a wrong path costs a second CI run (`ci-owns-the-test-suite.md` "One CI run per fix batch").
Proposed-edit: T4.2 "Done-when: passes:" → "Done-when: after `git add docs/aws-runner.md`, passes:" (as T1.1 stages
`cdk/`).

## C and D (no gate)

- C1 — T2.2 (the fixture's templates by stack id), T2.1's AC-8.2 test (`cdk.json`) and T2.3's AC-8.6 test (the
  template) read what the red run lacks; only T2.1's stacks and T3.2's ini carry an "each first asserting ... exists"
  clause, so an index or a `read_text` raises `KeyError` or `FileNotFoundError`. Restate once, cut twice: preamble
  "red on assertions (never an import error)" → "red on assertions, each test first asserting that what it reads
  exists (never an import error)"; delete T2.1's ", each first asserting that the stacks it reads exist" and T3.2's
  ", each first asserting that `test/e2e/pytest.ini` exists".
- C2 — AC-1.3's and AC-5.1's properties write files; a `@given` test taking the function-scoped `tmp_path` fails
  Hypothesis' `HealthCheck.function_scoped_fixture` (`_hypothesis_pytestplugin.py`), an error in both runs. T1.1 "AC-1.3
  as a property" → "AC-1.3 as a property (files via `tmp_path_factory`)"; T2.3 "the property" → "the property (files
  via `tmp_path_factory`)".
- C3 — Room for B1 to B4 and C2 (tasks.md sits just under its 15,000 B cap): cut T2.7's "(the session's settings deny
  the Read tool under `credentials/`)" (rationale, `proportionality.md` "cut, do not add") and T4.5's "edited as T2.7
  writes the template:". With C1 and D1 the file ends smaller than now.
- C4 (Residual) — T4.1 inspects AC-8.1's markers in `pyproject.toml`, a changed file that is not a doc; the
  self-reference has CI's oracle (T2.2: `.[dev]` without `[cdk]` leaves `aws_cdk` unimportable), the markers none on
  CI's Python 3.10. Passed at design review 02; a mechanical marker check would be a new mechanism.
- D1 — T4.1 says "after T4.2 to T4.5" but its Depends omits them: "Depends: T4.2 to T4.5." and delete "after T4.2 to
  T4.5:". T4.5's Done-when expects the template in the status, which wave 2's commit already holds: "lists only
  `credentials/README.md` under `credentials/`".

## Coverage

| Criterion | Test task → IMPL task | Status |
|---|---|---|
| AC-1.1 | T1.1 → T1.3 | COVERED |
| AC-1.2 | T1.1 → T1.3 | COVERED |
| AC-1.3 | T1.1 (property) → T1.3 | COVERED (C2) |
| AC-1.4 | T1.1 → T1.3 | COVERED |
| AC-2.1 | T2.1 → T2.5 | COVERED |
| AC-2.2 | T2.1 → T2.5 | COVERED |
| AC-2.3 | T2.1 → T2.5 | COVERED |
| AC-2.4 | T2.1 → T2.5 | COVERED |
| AC-3.1 | T2.2 → T2.5 | COVERED |
| AC-4.1 | T2.2 → T2.5 | COVERED |
| AC-4.2 | T2.2 → T2.5 | COVERED |
| AC-4.3 | T2.2 → T2.5 | COVERED |
| AC-4.4 | T2.2 → T2.5 | COVERED |
| AC-4.5 | T2.2 → T2.5 | COVERED |
| AC-4.6 | T2.2 → T2.5 | COVERED |
| AC-4.7 | T2.2 → T2.5 | COVERED |
| AC-4.8 | T2.2 → T2.5 | COVERED |
| AC-5.1 | T2.3 (property) → T2.7 | COVERED (B3, C2) |
| AC-5.2 | T2.3 → T2.7; T3.1 → T3.3 | COVERED (B2) |
| AC-5.3 | T2.3 → T2.7 | COVERED |
| AC-5.4 | T2.3 → T2.7; T3.1 → T3.3 | COVERED |
| AC-6.1 | T3.1 → T3.3 | COVERED |
| AC-6.2 | T3.1 → T3.3 | COVERED |
| AC-6.3 | T3.1 → T3.3 | COVERED |
| AC-6.4 | T3.1 → T3.3 | COVERED |
| AC-6.5 | T3.1 → T3.3 | COVERED |
| AC-6.6 | T3.1 → T3.3 | COVERED (B2) |
| AC-6.7 | T3.1 → T3.3 | COVERED |
| AC-7.1 | T2.4 → T2.8 | COVERED |
| AC-7.2 | T2.4 → T2.8 | COVERED |
| AC-7.3 | T2.4 → T2.8 | COVERED |
| AC-7.4 | T3.2 → T3.4; F.1 | COVERED |
| AC-8.1 | T2.2 (CI import) → T2.6; T4.1 | COVERED (markers: C4) |
| AC-8.2 | T2.1 → T2.6 | COVERED (B1) |
| AC-8.3 | T1.1 → T1.4; T4.1 | COVERED |
| AC-8.4 | T4.1; `test_layout` after T4.2 | COVERED (B4) |
| AC-8.5 | T4.1 after T4.4 | COVERED (inspection, doc) |
| AC-8.6 | T2.3 → T2.7; T4.1 after T4.5 | COVERED |
| UB-1 | T1.2 (guard) | COVERED |
| UB-2 | T1.2 (guard); T4.1 | COVERED |
| UB-3 | T3.1 → T3.3 | COVERED |
| UB-4 | T2.2 → T2.5 | COVERED |
| UB-5 | T1.2, T1.4 (guard) | COVERED |
| UB-6 | T4.1 (unchanged files) | COVERED |

COVERED 44, GAP 0.

Verdict: NOT-READY (A+B: 4; 0 A, 4 B)
