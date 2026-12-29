# Tasks review — standards lane — iteration 02 (delta 9ddd429..d7ed5cd)

## Iteration 01 findings

- B1 resolved: T11 now reads "No red capture and no test-only push (DL-016)", CI sees the batch once at T24, and its
  red is the wave-2 rows that refuse its options today. Each row it names is a design § Testing Strategy row:
  `CASES` `c_only` `create-issue` `--title-file`, `test_gitlab_wrapper_compat.py` `issue create --title-file
  --description-file`, and the search rows for `--phrase` and `query`.
- B2 resolved: wave 2's "Green adds" puts `test/test_forge_suite_layout.py` and `test/test_forge_gitlab_layout.py` in
  the green capture, and its `# tasks:` line declares T5 to T17, T11 included. `gate_tdd.py` `_judge_push` accepts "a
  wave capture whose '# tasks:' line names" the task. `test_the_forge_path_collects_every_forge_test` and
  `test_the_gitlab_forge_path_collects_every_gitlab_forge_test` build their expected set from the modules' own
  module-level `test_` functions (`forge_test_functions`, `gitlab_forge_test_functions`). T11's new case is therefore
  collected and checked with no edit to either layout file, so no file is left without an owner.
- B3 resolved: T19 owns `docs/forLLMConsumption.md` and names the `issue search`, `text_file.py` and `wrapper-text.md`
  lines, with the map kept under its cap.
- B4 resolved: T24 writes one row per bullet of design § Residuals through `python scripts/memory_compile.py ledger
  add` and commits them before the push. The six bullets it names (argv-only values, F10, F8, no PowerShell 5.1 job,
  the filing hook, Kiro) match the six bullets of design § Residuals. `memory_compile.py search` finds no existing row
  that one of them would duplicate. `docs/findings-ledger.md` is named as the file the tool writes.
- C1 applied: Claude agents are now T20, Claude commands T21, Kiro agents T22 and Kiro prompts T23, with three, three,
  three and two files.
- D1 applied: every DOC task now says `Validates:`.

## Delta checks (no new A or B)

- Each wave's files are disjoint. Wave 3 has T18 (two tests), T19 (five), T20 to T23 (as listed above), and no path
  appears twice. The close task owns only `docs/findings-ledger.md`.
- Every file is owned once. `docs/forLLMConsumption.md` is owned only by T19 and `docs/findings-ledger.md` only by
  T24.
- No toolchain or `.kiro/` file is edited. `config/toolchain.json` lists only `docs/codebuild-ci-backup-mechanism.md`
  under `docs/`, so `docs/forLLMConsumption.md`, `docs/ci-capacity-ladder.md` and `docs/findings-ledger.md` are not
  toolchain files. `.claude/docs/wrapper-text.md` and `.kiro/docs/wrapper-text.md` are only cited as install paths;
  no task's `Files:` names them.
- Size: the file at d7ed5cd is under the 15,000-byte cap.
- The renumbering is consistent: the E2E header, T11, T24's `Depends: T1 to T23` and the Coverage rows all name T24,
  and AC-5.2 reads T18 to T23. No stale reference to the old T22 close task remains.
- No figures: the changed text has no line numbers, byte counts or durations. "Issue #84's wave 3" is an id used as
  precedent, not a measurement.
- T1, T5, T7, T9 and T18 were cut down to point at their § Testing Strategy rows. The cut details (the `c_only` rows,
  `test_a_bad_claimer_value_is_a_usage_error`, `WRAPPERS`, `GITLAB_COMMENT`, the present and absent rows, a relative
  path for AC-2.6) are all still in those design rows, so nothing the plan needs was lost.
- T10's added symbols exist in `src/payload/test/test_github_api_search_contract.py`: `READINGS` `every-option`,
  `DEFAULT_READING`, `_search_parser`, `test_kind_takes_exactly_issue_pr_and_commit` and `REFUSALS`.

### C1 — T19 owns five files, over the one-to-three-file size guideline; not material
Severity: C
Location: tasks.md § Wave 3, T19
Defect: `spec-phase-tasks.md` § Size reads "A task is one implementer call: one to three files, one behaviour". T19
owns five files: `clients/common/docs/wrapper-text.md`, both setup prompts, `docs/ci-capacity-ladder.md` and
`docs/forLLMConsumption.md`.
Proposed-edit: none, leave T19 as it is. The five files are prose that describe one behaviour: the shared quoting
text, the lines that install and cite it, and the map line that names it (AC-5.1, AC-5.3). The extra file came from
iteration 01's B3 edit. A precedent exists: `issue-96-python3-only-hosts` T10 DOC owned five `docs/` and `src/hooks/`
prose files with a ledger row, and it was carried out. Splitting T19 now would renumber the plan again in its last
allowed iteration and gain no extra test or ownership guarantee.

CLEAN
