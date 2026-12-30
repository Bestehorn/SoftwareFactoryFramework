# Spec review — tasks iteration 02 (delta fe5e799..1023a3a of `tasks.md`)

Lane: spec-review. Delta mode: the changed regions and the fix sites.

## Iteration-01 findings

- A1 RESOLVED (Final preamble, F.1, F.4). A refuted verdict now reaches a green F.1 through the `RELIED_ON` rewrite
  alone, because `expectation_problem` compares against the rewritten entry and the verdict is still computed from the
  observation (design "Verdict lines"). F.1 bars any change to the verdict computation. F.3, F.5, and F.4's issue
  revisions and `call` operations follow the green run. One fix site is still incomplete: C1 below.
- C1 RESOLVED (T4.7 Done-when). C2 RESOLVED (T2.6). C3 RESOLVED (T4.1 load list). C4 RESOLVED (T4.3 to T4.5 name
  `RELIED_ON`). D1 RESOLVED (T4.4 lists its constants).
- File ownership: every file has exactly one owner per wave, and the files of a wave are disjoint. The layout test is
  extended once per wave (T1.1, T2.1, T3.1, T4.1). Each `contract_*.py` is written by its T4.x and edited only by F.4.

### B1 — T1.2 needs a guard from T1.1, a task in the same wave, and no artefact names it
Severity: B
Location: tasks.md § Wave 1, T1.1, T1.2; § Wave 2, T2.2
Defect: The delta makes T1.2 use "the UB-3 guard … loaded by path from T1.1's file". T1.1 and T1.2 are TEST tasks of
the same wave, and the Runs bullet dispatches them together. T1.1, T1.2, the preamble and the design (Testing
Strategy, Correctness Properties UB-3) never name the guard's context manager or its fixture. So the T1.2 author has
to guess a name that T1.1 is writing at the same moment. A wrong guess fails wave 1's red run with an `AttributeError`.
If the fixture is bound at module level, the failure is a collection error. The Runs bullet forbids both.
Material-because: unmaintainable-by-rule `.claude/rules/parallel-by-default.md` ("tasks in a wave own disjoint files
and depend only on earlier waves"). The failure also breaks the Runs bullet's "red on assertions (never an import or
collection error)".
Proposed-edit:
- T1.1: replace "the UB-3 guard, a context manager with a fixture over it" with "the UB-3 guard, the context manager
  `offline_guard()` with the fixture `offline` over it".
- T1.2 and T2.2: replace "loaded by path from T1.1's file" with "T1.1's `offline_guard` and `offline`, loaded by path
  from that file". The interface then comes from the plan, and the two concurrent authors share it.

### C1 — F.1's named fix leaves the run red when `settings-again` is refuted because `capture-2.jsonl` is absent
Severity: C
Location: tasks.md § Final, F.1, F.4
Defect: Design "Scenario: `contract_resume.py`" calls an absent or empty `capture-2.jsonl` `refuted` for
`settings-again`, and it judges that signal before the `session-id` precondition, which requires a `SessionStart`
record in each capture file (AC-4.1's AST ordering rule). In that case the precondition raises
`ContractSessionError` even after the `RELIED_ON` rewrite, so the fix F.1 names does not reach green. The next fix
that comes to hand, dropping the precondition, logs `session-id` as `proven` from run 1's records alone.
Material-because: none. F.1's "all fixed before one more push" still covers the case. The risks are an extra CI run
and a vacuous AC-5.2 verdict.
Proposed-edit: F.1, replace "is fixed by F.4's decision-log entry and `RELIED_ON` rewrite, never by changing the
verdict computation (AC-4.2)" with "is fixed by F.4's decision-log entry and AC-9.1 rewrite (`RELIED_ON`, and the
assertions the amended plan relies on), never by changing the verdict computation or judging a signal without its
precondition (AC-4.2; design 'Verdict lines')".

### C2 — T2.3 does not state the argv form that T4.1 now requires of its file
Severity: C
Location: tasks.md § Wave 2, T2.3; § Wave 4, T4.1
Defect: The delta adds a T4.1 rule: the one process start in `session_builder.py` is inside `start` and takes a call
of `arguments` as its argv. T2.3, the only task that owns that file, is two waves earlier and never mentions the
rule. Design "Sessions" says only "starts the process from `arguments(...)`". So `argv = arguments(...)` followed by
`Popen(argv, …)` passes T2.1 and T2.2 and then fails T4.1 in a wave where no IMPL task owns `session_builder.py`.
Material-because: none. The design's wording covers both forms, so this is a risk of a wave-4 green run with no
owner for the fix.
Proposed-edit: T2.3, after "which `contract_resume.py` and `contract_cold_resume.py` share", insert "; `start` holds
the module's one process start, which takes the call `arguments(...)` itself as its argv (T4.1's AC-3.2 rule)".

### D1 — T2.3 names "Sessions", but `kind_of`, one of its file's symbols, is defined in another section
Severity: D
Location: tasks.md § Wave 2, T2.3
Defect: The cut removed T2.3's symbol list, and the preamble now sends the reader to Components. Components gives
`kind_of` to `stream_reader.py`, but `kind_of` is defined only in "The capture hook and the shapes", which T2.3 does
not name. T2.2's example tests of `kind_of` are part of T2.3's Done-when.
Proposed-edit: T2.3, replace "design \"Sessions\":" with "design \"Sessions\" and the `kind_of` bullet of \"The
capture hook and the shapes\":".

Verdict: NOT-CLEAN (0 A, 1 B)
