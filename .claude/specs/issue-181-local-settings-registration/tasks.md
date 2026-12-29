# Tasks — issue #181: register and check the hook gates from the local settings file

Tier: M. Inputs: `requirements.md`, `design.md` (approved, `review/review-latest.md`). A TEST task writes the rows of
design § Testing Strategy by their test names, asserting what § Correctness Properties assigns each; expected strings
(the marker, the commands, the labels, the remedies) are the tests' own literals. E2E:
`test_a_no_commit_install_runs_its_gates_from_the_local_file`, written in T1, run by CI's `verify (tests)` job (T4).

Red for the right reason: a new `hooks` attribute (`NO_COMMIT_MARKER`, `NO_COMMIT_REGISTRATION`,
`local_registration_check`, `registration_verdict`) is read after an `assert hasattr(hooks, ...)` naming it, and a new
keyword (`registration_block`'s `no_commit`, `local_registration`'s `full`) after an assertion on
`inspect.signature(...).parameters`; a subprocess row is red on its exit code or its output. No red run fails on
collection. Helpers the unchanged rows share (`_local_settings_before`) use the literal `"--no-commit"`, never
`hooks.NO_COMMIT_MARKER`, so the unchanged rows stay green in the red run.

## Wave 1 — the no-commit form, the local judgement, the self-test lines (§ D1 to § D4)

Capture, red then green: `python scripts/run_tests.py src/hooks/tests/test_dispatcher.py`. The red run is valid when
every failing row is one of T1's new rows failing on an assertion, and the changed row and the unchanged rows pass.
Green adds `src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_round3.py` (the other readers of
`registration_block()`) and `src/hooks/tests/test_tdd_gate.py` (it starts `hooks.py pre-tool-use` through `main`).

- [x] T1 TEST: in `test_dispatcher.py`, the new and changed rows of design § Testing Strategy —
  - `test_the_no_commit_registration_records_the_full_form` (unit): the `_as_no_commit` helper beside `_as_per_host`,
    asserted as `test_the_per_host_block_differs_only_by_command_and_marker` asserts the per-host block; fixed answers
    `python3` and `python` through `_answering`, from an absent file and from `_local_settings_before` plus a per-host
    record, the `written == expected` oracle of `_check_writes_then_removes`; a second run makes no
    `write_json_atomic` call (`_WriteSpy`); `REJECTED_LOCAL_SETTINGS` and a refused write leave the file byte for
    byte; `main` with `registration --local --no-commit` under `_raising`; plain `local_registration` over the full
    form; `NO_COMMIT_MARKER`, `NO_COMMIT_REGISTRATION` in `SUBCOMMANDS`, and the usage line in the module docstring.
    The preserving half per § Correctness Properties UB-2: `_local_settings_before` gains a project hook whose `args`
    end with `"--no-commit"` and hold no launcher, beside the `MARKER` one; every item survives both forms; with the
    shared block pasted into `.claude/settings.json` and `_local_settings_before` as the local file, `--check` for
    `python` exits 0.
  - `test_the_check_judges_the_full_local_registration` (unit): `_main(CHECK_ARGV)` on every Local row of the § D3
    table, for both answers, with `.claude/settings.json` absent, holding only `scripts/project_guard.py`, and holding
    only `python .claude/hooks/format_hooks.py`; `hooks.lib.local_settings_file` patched to a path outside
    `<project>/.claude/`; `.claude/settings.json` of `{not json` and of `[]`; one holding only an older dispatcher-path
    entry, in both spellings of § Correctness Properties UB-1; a pasted copy beside the full form is "Local drift"
    naming that hook's removal by hand; "Local, no interpreter" under `_raising` holds `NOT_FOUND`; "Local, no
    library" with `hooks.lib` set to `None` holds `LIB_ERROR_TEXT`.
  - `test_the_check_reports_a_registration_in_both_files` (unit): the printed block pasted into
    `.claude/settings.json` beside a file `--no-commit` wrote: exit 1, both paths and the remedy of removing the
    framework entries; exit 0 after plain `local_registration`; for `python`, exit 0 with only an unmarked copy of the
    shared block in the local file.
  - `test_the_selftest_lines_follow_the_file_that_registers` (unit): `_registration_line` and `_hooks_start_line`
    with a fixed interpreter for each case that row of § Testing Strategy names, marks per the § D4 table.
  - `test_a_no_commit_install_runs_its_gates_from_the_local_file` (subprocess): design § End-to-end check, steps 1
    to 4, on `restricted_paths` with `_install`, `_run_hooks_py`, `_spawn_entry`, `BYPASS_PAYLOAD`, `_selftest` and
    `_file_list`, the scratch repository set up as `test_hook_interpreter._git` sets one up.
  - Changed: `test_the_selftest_judges_the_per_host_record` — both scratch projects first get a
    `.claude/settings.json` holding the block the installed copy's `registration` prints; its assertions are
    unchanged.

  The unchanged rows of § Testing Strategy are not edited. — Files: `src/hooks/tests/test_dispatcher.py` — Depends:
  none — Validates: AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-3.1, AC-3.2, AC-4.1, AC-4.2, UB-1, UB-2 — Proves (red, then
  green after T2), then the unchanged rows, green in both runs:

  ```
  python scripts/run_tests.py src/hooks/tests/test_dispatcher.py -k "no_commit or judges_the or in_both_files or follow_the_file"
  python scripts/run_tests.py src/hooks/tests/test_dispatcher.py -k "registration_check or without_the_library or writes_removes"
  ```
- [x] T2 IMPL: `hooks.py` as the design states it —
  - § D1: `NO_COMMIT_MARKER`, `NO_COMMIT_REGISTRATION` appended to `SUBCOMMANDS`; `_is_launcher_hook`,
    `_is_per_host_hook` restated on it, `_is_no_commit_hook`, `_is_marked_hook`; `registration_block(...,
    no_commit=False)`; `main` strips a trailing `NO_COMMIT_MARKER` after its `selftest`, `version`, `registration`
    and `interpreter` branches, and only `PER_HOST_MARKER` leads to `_steps_aside`.
  - § D2: `local_registration(project_dir, interpreter, full=False)` with `_without_marked_hooks` and
    `_remove_marked_hooks` (replacing `_without_per_host_hooks`, `_remove_per_host_hooks`) and `_add_entries(settings,
    block)` (replacing `_add_per_host_entries`), its report naming the file, the form and the interpreter;
    `_registration_command` passes `full=NO_COMMIT_MARKER in options` to `_local_command`; the module docstring's
    usage line and its sentence in "THE HOOK INTERPRETER OF A HOST".
  - § D3: `_is_dispatcher_entry`, `_shared_file_registers`, `registration_verdict` (the whole of `--check`, printed
    by `_check_command`), `_doubled_half`, `local_registration_check`, `_launcher_views(settings, hook_test)`
    (replacing `_per_host_entries`) and `_per_host_drift(..., writes)`, each report as the § D3 table states it;
    `registration_check` unchanged.
  - § D4: `_registration_line` and `_hooks_start_line` call `_shared_file_registers` for `installed_project_dir()`,
    marks per the § D4 table; the `selftest` docstring names the local judgement.
  - Design § Error handling: no new exception class; `_shared_file_registers` raises nothing.

  — Files: `src/hooks/hooks.py` — Depends: T1 (red captured) — Validates: as T1 — Proves: the wave's green capture.

## Wave 2 — the documentation (§ D5)

Capture, green (the guards over Part 12.1 and the map's cap):

```
python scripts/run_tests.py test/test_setup_prompts_hook_interpreter.py test/test_framework_follow_texts.py test/test_instruction_corpus_budget.py
```

- [x] T3 DOC: the `hooks.py selftest` item of `docs/forLLMConsumption.md` gains § D5's sentence; the two zero-failure
  sentences of `prompts/setup-claude.txt` Part 12.1 become § D5's text word for word; nothing else in either file
  changes — Files: `docs/forLLMConsumption.md`, `prompts/setup-claude.txt` — Depends: T2 — Serves: AC-1.1, AC-2.1
  (the map), AC-4.2 (Part 12.1 runs the self-test before Part 12.2's paste, DL-012) — Proves: the wave's capture.

## Close (the conductor)

- [x] T4 VERIFY: `python scripts/run_checks.py --group lint --group types --group security`, every failure fixed in
  one pass; push once; the CI run on the pushed head green in every job, its `verify (tests)` job reporting every T1
  row passed and none skipped, `test_a_no_commit_install_runs_its_gates_from_the_local_file` among them (design
  § End-to-end check) — Files: none — Depends: T1–T3 — Validates: AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-3.1, AC-4.1,
  AC-4.2 (the E2E row, in CI)

## Coverage

| Criterion | Task(s) | Rows of T1 |
|---|---|---|
| AC-1.1 | T1, T2, T3, T4 | `..._records_the_full_form`; E2E step 3 |
| AC-1.2 | T1, T2, T4 | E2E step 3 |
| AC-2.1 | T1, T2, T3, T4 | `..._judges_the_full_local_registration`; E2E step 3 |
| AC-2.2 | T1, T2, T4 | `..._follow_the_file_that_registers`; E2E step 3 |
| AC-3.1 | T1, T2, T4 | `..._judges_the_full_local_registration`; E2E step 3 |
| AC-3.2 | T1, T2 | `..._in_both_files`; `..._follow_the_file_that_registers` |
| AC-4.1 | T1, T2, T4 | `..._judges_the_full_local_registration`; E2E steps 2 and 4 |
| AC-4.2 | T1, T2, T3, T4 | `..._follow_the_file_that_registers`; E2E step 2 |
| UB-1 | T1, T2 | the unchanged rows; changed `..._judges_the_per_host_record`; the `{not json`, `[]` and older dispatcher-path cases of `..._judges_the_full_local_registration` and `..._follow_the_file_that_registers` |
| UB-2 | T1, T2 | unchanged `..._writes_removes_and_preserves`; the preserving half of `..._records_the_full_form` |
