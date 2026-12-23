# Tasks review — spec-review lane, iteration 02

Artefact: `tasks.md` at 3d691f5, delta from 507d549, against `requirements.md` and the approved `design.md` (D1–D7).

## Iteration-01 findings

- iter-01/B1 RESOLVED — T4 and T6 are in Wave 3: T4 depends on T5 (Wave 2), T6 on T4, T5 and T7, so
  `hooks.SHARED_INTERPRETER` exists before `kiro_hooks` reads it. Wave 2's capture drops
  `test/test_kiro_hook_commands.py` and Wave 3's red names it.
- iter-01/C1 RESOLVED — T10 "Depends: T5".
- iter-01/C2 RESOLVED — T7's anchors equal D7's: Part 6.2's sentence holding `hooks.py selftest`, the `selftest`
  command line of Part 12.1's bash block, and `## Task` step 9's `selftest`. Each occurs once in its part.
- iter-01/C3 RESOLVED — T2 leaves the docstring to T6, which holds `src/hooks/hooklib.py` and depends on T7.
- iter-01/C4 RESOLVED — Wave 1's green names `test_gate_overblock.py`. Wave 3's green names
  `test_agent_rule_references.py` and `test_release_install_instructions.py`.
- iter-01/C5 RESOLVED — T10 names MIGRATION §4 step 3, §7 step 1 and §9 item 1, REVISION_NOTICE item 9, and the
  hook-registration paragraph of `docs/design/agents/spec-workflow.md`. T11 carries the note on #96.
- iter-01/C6 RESOLVED — T10 validates requirements § Residuals and `post-activity.md` item 3.
- iter-01/C7 RESOLVED — T11 names the E2E check and the `tests` leg of `verify` (`.github/workflows/ci.yml`, matrix
  `group`).
- iter-01/D1 RESOLVED — T5 names the `registration --local` branch of `main()` and the self-test's spawns.
- iter-01/D2 RESOLVED — T8 names item 6, item 8 and `## Task` step 9. T2's wording and the preamble are restated.

## Delta check

No new A or B. Every piece of D1–D7 has one IMPL owner whose Files hold it:
- D1's code and `write_json_atomic`: T2.
- D1's docstring: T6. It is the same file as T2 but a later wave, so the two never run concurrently.
- D2–D5: T5.
- D6: T6.
- D7: T8 (`setup-claude.txt`, `update.txt`) and T9 (`setup-kiro.txt`).

Wave and capture checks:
- The files of Wave 3's six tasks are disjoint.
- Every IMPL depends only on an earlier wave or on a TEST of its own wave.
- Every capture path either exists or is created by a TEST task of its wave.
- `hooks.py` is the only module under `src/hooks/` outside `tests/` that calls `shutil.which`, so T3's AST scan can
  reach green through T5 alone.

### C1 — T8 leaves the prompt copies of two statements that T10 corrects in MIGRATION.md
Severity: C
Location: tasks.md § Wave 3, T8
Defect: T10 corrects MIGRATION §7 step 1 (the self-test "resolves `python` on PATH as the harness does") and §9 item
  1 (`--check` exits 0 when the block "equals what `registration` prints"). The same statements stay in T8's files,
  outside D7's insertions:
  - `setup-claude.txt` Part 12.1's closing paragraph: "it resolves `python` on PATH as the harness does".
  - The comment in its bash block: "spawns `python hooks.py <event>` as the harness does".
  - `update.txt` item 6: "exit 0 equal, 1 with a short diff".

  On a python3-only host D5 makes the self-test spawn `python3`, and `--check` exits 1 over an equal shared block.
Proposed-edit: append to T8 "; in Part 12.1 the bash-block comment and the closing paragraph name the hook
  interpreter instead of `python`, and item 6's `registration --check` sentence says that a missing or stale per-host
  record turns its exit 0 into 1".

### D1 — T5 does not list the `selftest()` docstring
Severity: D
Location: tasks.md § Wave 2, T5
Defect: the `selftest()` docstring in `src/hooks/hooks.py` says the self-test spawns "the `python` on PATH". D5 makes
  that false on a python3-only host, and T5 names only the module docstring.
Proposed-edit: T5 "… the module docstring, the `selftest()` docstring (the hook interpreter, not "the `python` on
  PATH") and the unknown-event message …".

Verdict: READY
CLEAN
