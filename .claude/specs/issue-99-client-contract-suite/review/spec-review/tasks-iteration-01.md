# Spec review — tasks iteration 01 (`tasks.md` at fe5e799)

Lane: spec-review. Checks (1) to (6) pass except where a finding names one.

### A1 — The refuted path is circular: F.1 needs F.4's rewrite, and F.4 waits for F.1's green run
Severity: A
Location: tasks.md § Final — the preamble, F.1, F.4
Defect: Every `RELIED_ON` entry is `proven` today, and `expectation_problem` turns a `refuted` verdict into a failing
`assert not problems` (design "Verdict lines"; Operability, "a refuted verdict against `RELIED_ON`"). So a run that
observes a refutation is red. F.1's Done-when needs a green run, but the preamble puts F.4, which holds the
decision-log entry and the `RELIED_ON` rewrite, after "F.1's green run", and F.4 asks for "one more green F.1".
Material-because: AC-9.1 and AC-9.2 cannot be reached on the one path they exist for. F.1's "all fixed before one more
push" also leaves the only allowed fix for a refuted cause unnamed, so an implementer can edit the verdict computation
until it reads `proven`, which contradicts AC-4.2 (wrong-behaviour).
Proposed-edit:
- Preamble: replace "F.3 to F.5 follow F.1's green run" with "F.4's decision-log entry and `RELIED_ON` rewrite are made
  inside F.1, before its next push; F.3, F.5 and F.4's issue revisions and `call` operations follow F.1's green run".
- F.1: after "all fixed before one more push", insert "; a failure caused by a `refuted` verdict against `RELIED_ON` is
  fixed by F.4's decision-log entry and `RELIED_ON` rewrite, never by changing the verdict computation (AC-4.2), so
  the green run still logs `refuted`".
- F.4: replace "the `RELIED_ON` rewrite in its scenario module and one more green F.1" with "the `RELIED_ON` rewrite in
  its scenario module, made inside F.1 before its green run".

### C1 — T4.7's Done-when names tests that pass without it
Severity: C
Location: tasks.md § Wave 4, T4.7
Defect: No T4.1 test depends on what `capture_hook.py` does. AC-1.1's name rule and the AST rules of AC-3.2 and AC-4.1
all pass while the file is absent, so "Done-when: T4.1's tests green" already holds before T4.7 runs. The design ties
`capture_hook.py` only to the live `test_a_resumed_session_keeps_its_run` (Acceptance Criteria Mapping).
Material-because: none. The risk is that the task reads as proven locally, and the verifier's wave-4 mutant of this
file survives every local test.
Proposed-edit: "Done-when: T4.1's rules pass over it in the wave's green run; its records are judged live by T4.2's and
T4.3's verdicts in F.1."

### C2 — The capture-record keys and `SFF_CONTRACT_MARKER` have no home that exists when T4.2 and T4.3 are written
Severity: C
Location: tasks.md § Wave 2, T2.6; § Wave 4, T4.2, T4.3, T4.7
Defect: Design "Components" requires each capture-record key to be a constant that is defined once and imported by
every module that uses it. Those modules are `capture_hook.py` (T4.7, written in wave 4's IMPL step, which loads only
`payload_shapes.py`) and `contract_resume.py` and `contract_stop_gate.py` (written in wave 4's TEST step, before
T4.7). No task says where the keys live. A scenario author therefore either defines them a second time, or imports
`capture_hook`, and then T4.1's red run fails with `ModuleNotFoundError` when it loads that scenario.
Material-because: none. It is a restatement that rules out both outcomes.
Proposed-edit: T2.6, after "`payload_shapes.py`", insert ", including the capture-record keys of design 'The capture
hook and the shapes' and the variable name `SFF_CONTRACT_MARKER`, which `capture_hook.py` and the scenarios import".

### C3 — T4.1 does not list `payload_shapes.py` among the helpers it loads before the scenarios
Severity: C
Location: tasks.md § Wave 4, T4.1
Defect: Every scenario imports `payload_shapes` by name, because it compares every event and capture record (design
"The capture hook and the shapes"). T2.1's load list in this file names four helpers and leaves it out. Only
`test_payload_shapes.py` loads it, so whether a scenario's import resolves depends on which xdist worker ran which
file first.
Material-because: none. It is a restatement of design "Collection" ("load each helper by path").
Proposed-edit: T4.1, replace "each scenario module loaded by path after the helpers" with "each scenario module loaded
by path after `stream_reader.py`, `session_builder.py`, `settings_writer.py`, `verdict_log.py` and
`payload_shapes.py`".

### C4 — T4.3 to T4.5 do not name `RELIED_ON`
Severity: C
Location: tasks.md § Wave 4, T4.3, T4.4, T4.5
Defect: T4.2 names `PLANS`, `RELIED_ON` and its test function. T4.3 to T4.5 cite only their design scenario sections,
which never mention `RELIED_ON` (it is defined in "Verdict lines"). No T4.1 rule requires a scenario to call
`expectation_problem`, so a scenario that lacks `RELIED_ON` passes T4.1 and stays green when its assumption is
refuted.
Material-because: none. It is a restatement that matches T4.2.
Proposed-edit: in each of T4.3, T4.4 and T4.5, after the design section, insert "and 'Verdict lines': `PLANS`,
`RELIED_ON` and the test function Components names".

### D1 — T4.4's "its constants" leaves out one constant whose module the design does not name
Severity: D
Location: tasks.md § Wave 4, T4.4
Defect: The design-values table gives `OUTPUT_BURNDOWN_FACTOR` no module ("design note §4 'Accounting'"). Only
`contract_cold_resume.py` uses it.
Proposed-edit: replace "with its constants" with "with `CHUNK_SECONDS`, `CHUNKS`, `MAX_TURNS_HELD` and
`OUTPUT_BURNDOWN_FACTOR`".

Verdict: NOT-CLEAN (1 A, 0 B)
