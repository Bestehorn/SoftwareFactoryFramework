# Tasks review — standards lane — iteration 02

Subject: the delta `git diff 4d7d00d HEAD -- tasks.md` (HEAD 6521140) and the fix sites of B1, C1 and C2 of
`review/tasks/standards-iteration-01.md`. The scope is frozen, and text that iteration 01 passed is not re-opened.

## Iteration-01 findings

- **B1: RESOLVED.** T1 now ends with "`src/payload/test/test_framework_update_check.py` and
  `src/payload/test/test_framework_update_check_e2e.py` not edited, run in this wave's green (UB-1)". Its line now
  reads "Validates: AC-3.2, AC-3.4, AC-4.1, AC-4.2, UB-1, UB-2, UB-3, UB-4". The Coverage row now reads "| UB-1 | T1
  (its two `framework_update_check` test modules unedited in wave 1's green); T3; T10 |". Every unchanged-behaviour
  clause is now in a TEST task's `Validates:`, as `spec-phase-tasks.md` § Rules "Traceability" requires:
  - UB-1 to UB-4 are in T1.
  - UB-5 and UB-6 are in T7.
  The wave-1 green sentence still adds both modules ("Green adds T1's two `framework_update_check` modules"), so the
  capture that T1's UB-1 clause relies on is still named.
- **C1: RESOLVED.** T9 now reads "Validates: no criterion (§ D11); kept by `post-activity.md` item 3 and the
  requirements' Scope, 'the release procedure'; checked by the wave's green map readers and `test/test_layout.py`".
  Both citations exist:
  - `post-activity.md` item 3 reads "Update docs in `docs/` for any changes. Keep `docs/forLLMConsumption.md`
    current".
  - The Scope line of `requirements.md` names "the release procedure".
- **C2: RESOLVED.** T10 now reads "`git diff origin/main --stat` names only the files of T1 to T10 and this spec
  directory". That range covers `docs/findings-ledger.md`, the file T10 itself commits.

## New defects of the delta

None. I checked the one change that did not come from this lane: T4's new row, "the table's wrong-contract-value
message, tagged on a `main` commit … given to `publish_release` … → `RefusedNotesError` naming `Contract:`, no
`repos/create-release` call (AC-3.6, § Correctness Properties)".

- **It conforms to the stated sources.**
  - Every symbol it names is in `design.md`: `publish_release` in the § D4 function list, `RefusedNotesError` in the
    § D4 error tree, `repos/create-release` in § D7, and "the wrong contract value" in § Testing Strategy's AC-3.2 to
    AC-3.6 table.
  - Its oracle is § Correctness Properties AC-3.6, word for word: "Each broken rule is named in the refusal; no create
    call follows". That matches the tasks preamble: "A TEST task writes the rows design § Testing Strategy gives its
    file, with the oracles § Correctness Properties gives their criteria".
  - It adds no acceptance-criterion id and no requirement. AC-3.6 was already in T4's `Validates:`.
  - It stays in T4's one file, `test/test_framework_release.py`.
- **It names no line number, byte count or duration** (`proportionality.md` § Specs state behaviour, not
  measurements).
- **`tasks.md` is 13,500 bytes** (`wc -c`), under the M cap of 15,000 (`proportionality.md` § Tiers).
- **The rest of the delta is the three fixes above.** No hunk changes a `Files:` entry, a `Depends:` entry or a wave
  boundary.

Verdict: READY
A=0 B=0 C=0 D=0
