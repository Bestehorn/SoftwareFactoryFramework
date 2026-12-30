# Test-architect review, tasks iteration 01 (`tasks.md` at fe5e799)

No A or B finding.

What was checked, with the evidence:

- Coverage. Every AC and UB id is in the `Validates:` line of a TEST task (or F.2). The header binds each test to its
  Correctness Properties entry, and the Coverage table matches the `Validates:` lines.
- Red on assertions. No ini file and no `conftest.py` exists in `test/`. Without `test/client_contract/pytest.ini`, pytest
  takes the root `pyproject.toml`, collects no `contract_*.py` and exits 5, so AC-1.1 and AC-1.2 are red in wave 4.
  `red_for_right_reason.py` `judge` refuses a capture only when `COLLECTION_RE` matches, so T4.1 rules that already pass
  do not spoil the red capture. In waves 1 to 3, every subject is missing, and the loader's existence check fails on an
  assertion.
- Live criteria. Every verdict reaches the final `assert not problems` through `expectation_problem`, and every
  precondition raises. `run_tests.py` `build_command` adds no `-c`, so the job reads the suite ini. F.2's AC-9.2 oracle
  needs `CONTRACT-VERDICT` hits, so a job that ran no scenario cannot complete the final wave.
- Waves. The files in each wave are disjoint, every TEST task comes before its IMPL tasks, and F.1 names the command
  and the `client-contract` job.

## C and D

### C1 — T2.1: the oracle does not tie `resume` and `include_hook_events` to their flags
Location: `tasks.md` § T2.1 (and T4.1's use of the AC-3.1 oracle)
Defect: the oracle checks only "exactly one of `--session-id` or `--resume`". An `arguments` that emits `--session-id S`
for every plan passes T2.1 and T4.1. So does one that never appends `--include-hook-events`.
Impact: only F.1 kills these mutants (`require` fails, or the Stop-gate precondition does), and each costs a live CI round.
Proposed-edit: T2.1 "covering both values of `resume` (true gives `--resume S`, false gives `--session-id S`, S the given
id) and of `include_hook_events` (`--include-hook-events` present only when it is true)". This restates design "Sessions".

### C2 — Nothing proves that `start` launches the list `arguments` returns
Location: `tasks.md` § T4.1 (the AC-3.2 AST rules), § T2.3
Defect: a `start` that builds its own argv inside `session_builder.py` passes every check, for example one that adds
`--permission-mode acceptEdits`. T2.1 tests only `arguments`. AC-3.2's AST rules allow process starts in that module.
F.1's sessions still succeed.
Impact: AC-3.1 holds for the list `arguments` returns, but nothing shows it holds for the sessions the job starts.
Proposed-edit: T4.1, after "its AST rules": "including that the one process start in `session_builder.py` is inside
`start` and takes a call of `arguments` as its argv". This restates design "Sessions": `start` "starts the process from
`arguments(...)`".

### C3 — T3.1 never drives `main`
Location: `tasks.md` § T3.1, § T3.2
Defect: no test runs `main`. A `main` that always returns 0 passes T3.1, and F.1 runs only the passing path.
Impact: for AC-8.6's "fail it ... unless", only the two judging functions are tested, not the exit code.
Proposed-edit: T3.1, append "and `main` exits 1 when `identity_problem` or `session_problem` (replaced) gives a
problem and 0 when neither does. In that test, the `aws` runs and `session_builder.start` are replaced by recorders, and
`os.geteuid` is set with `raising=False`".

### C4 — T2.2's Hypothesis property under the guard fixture
Location: `tasks.md` § T2.2
Defect: suppose the property runs "under the UB-3 guard" by requesting T1.1's function-scoped guard fixture. Then it fails
`HealthCheck.function_scoped_fixture` (venv `_hypothesis_pytestplugin.py`, which exempts only autouse fixtures). That
error matches `red_for_right_reason.py`'s `hypothesis\.errors` term. The red capture is therefore accepted for the wrong
reason, and the green run stays red until the TEST file changes.
Proposed-edit: T2.2 "AC-6.3's Hypothesis property, with the guard applied inside its body as a context manager, or as an
autouse fixture".

### C5 — T1.2 and T2.2 do not say where their guard comes from
Location: `tasks.md` § T1.1, § T1.2, § T2.2
Defect: T1.1 defines the guard in `test/test_client_contract_layout.py`. No `test/conftest.py` exists, so that fixture is
not visible in `test/test_installed_clone.py` or `test/test_payload_shapes.py`, and T1.2 is written at the same time as
T1.1.
Proposed-edit: T1.1 "the UB-3 guard, a context manager with a fixture over it". T1.2 and T2.2 "under the UB-3 guard,
loaded by path from `test/test_client_contract_layout.py`", or "under their own copy of it". Choose one.

### C6 — T4.7's Done-when holds without T4.7
Location: `tasks.md` § T4.7
Defect: no wave-4 default test runs `capture_hook.py`, and T4.1's rules pass whether or not the file exists.
Proposed-edit: "Done-when: T4.1's module rules pass over it in the wave's green run, and T4.2 and T4.3 judge its
behaviour in F.1".

### C7 — Wave 1's run set omits the layout guard for its rule edit
Location: `tasks.md` § Wave 1, run set
Defect: T1.7 edits `.claude/rules/project-specific.md`. `test/test_layout.py` `live_text_files` scans that file (it is
tracked, not historical, and not in `config/toolchain.json`) for `templates/`, `src/hooks/` and `clients/` paths and for
relative links. Nothing runs that test before F.1's `verify` job.
Proposed-edit: add `test/test_layout.py` to wave 1's run set.

### D1 — The AC-8.6 coverage row omits F.1's probe step
Edit: "AC-8.6 | T3.1; live F.1 (probe step)", as F.1's `Validates:` already says.

## Mutant survey

Every other IMPL task's core mutant dies in its paired TEST task:

| Task | Mutants | Killed by |
|---|---|---|
| T1.5 | fixture scope, refusal order | T1.1 AST |
| T1.6 | untracked file, `ruff.toml`, lost key, whole printed object | T1.2 |
| T1.7 | either of the two places | T1.3 |
| T2.4 | env pairs, region | T2.1 |
| T2.5 | log level, fields, pair | T2.1 |
| T2.6 | types, flattening, `compare` sets, fixture content | T2.2 |
| T3.3 | the AC-8 oracles | T3.1 |
| T4.6 | ini keys | T4.1 |

## Coverage

| Id | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | T4.1 | COVERED |
| AC-1.2 | T4.1 | COVERED |
| AC-1.3 | T1.1 | COVERED |
| AC-2.1 | T1.1, T4.1 | COVERED |
| AC-2.2 | T1.2; live T4.2-T4.5 | COVERED |
| AC-2.3 | T1.2; live T4.2-T4.5 | COVERED |
| AC-2.4 | T1.2 | COVERED |
| AC-3.1 | T2.1, T4.1 (C1, C2) | COVERED |
| AC-3.2 | T4.1 (C2) | COVERED |
| AC-3.3 | T2.1 | COVERED |
| AC-3.4 | T2.1 | COVERED |
| AC-4.1 | T2.1, T4.1; live | COVERED |
| AC-4.2 | T2.1, T4.1; live | COVERED |
| AC-5.1 | live T4.3 | COVERED |
| AC-5.2 | live T4.2 | COVERED |
| AC-5.3 | live T4.2 | COVERED |
| AC-5.4 | T4.1; live T4.2 | COVERED |
| AC-6.1 | live T4.2 | COVERED |
| AC-6.2 | T2.2; live | COVERED |
| AC-6.3 | T2.2 (C4); live | COVERED |
| AC-6.4 | T2.2 | COVERED |
| AC-7.1 | live T4.2 | COVERED |
| AC-7.2 | live T4.2 | COVERED |
| AC-7.3 | live T4.4 | COVERED |
| AC-7.4 | T2.1; live T4.5 | COVERED |
| AC-8.1 to AC-8.5 | T3.1 | COVERED |
| AC-8.6 | T3.1 (C3); live F.1 | COVERED |
| AC-8.7, AC-8.8 | T3.1 | COVERED |
| AC-9.1 to AC-9.4 | F.2 | COVERED |
| AC-10.1 | T1.3 | COVERED |
| UB-1 | T1.1 | COVERED |
| UB-2, UB-4, UB-5, UB-6 | T1.4 | COVERED |
| UB-3 | T1.1, T1.2, T2.1, T2.2, T3.1, T4.1 | COVERED |

No GAP.

Verdict: TEST-READY
