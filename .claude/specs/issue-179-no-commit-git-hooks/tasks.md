# Tasks — issue #179: run git hooks from outside the tree and chain to the target's own

Tier: M. Scope: `requirements.md` (AC-1.1 to AC-7.5, UB-1 to UB-8), frozen. Design: `design.md`, approved at
iteration 04. A TEST task names the rows of design § Correctness Properties it writes; each row's oracle is the
design's text. Red is an assertion, never an import error: a child is judged by its exit status and output, and a row
that uses a name the code does not define yet first asserts it (`hasattr`, or `inspect.signature` for a new keyword).

## Wave 1 — The setup step, the session-start repair and the gates

- [x] T-1 TEST: `test/git_hook_stubs.py` per design § Testing Strategy: the recorder writes a `CWD|` line, which
  `parse_calls` keeps as `RecordedCall.cwd`; `set_statuses` takes a `python <script file name>` key, the file name of
  the call's first argument, whose status the recorder takes before its program's, and `refuse_unknown_programs`
  admits it when its first word is in `TOOL_PROGRAMS`; the module docstring and `RECORDER_TEMPLATE`'s comment name
  both. No assertion of its own: its consumers today (`test/test_git_hooks.py`, `test/test_framework_root_agreement.py`,
  `test/e2e_installer/e2e_git_hooks.py`) stay green with it. — Files: test/git_hook_stubs.py — Validates: AC-4.1,
  AC-4.2, AC-6.1 (through T-8 and T-10) — Pair: none (helper of T-8, T-10)
- [x] T-2 TEST: `src/payload/test/test_setup_hooks.py`: the rows for AC-1.1 to AC-1.9 (AC-1.2's property bounded,
  over `foreign_cases`, with its empty-global example and `test_a_failed_record_write_leaves_the_value`), AC-5.1 with
  its linked-worktree form, AC-5.2, AC-5.3, AC-5.5, AC-5.6, AC-6.2, UB-2's committed row given a `--hook-source` that
  does not exist, and UB-3's `test_the_installer_call_skips_a_no_commit_install`; `AnsweringGit` for the read-back
  rows. `test_a_no_commit_install_is_left_untouched` and `LINE_NO_COMMIT` go; the `resolves` rows pass the
  `.githooks` directory as `hooks`; the UB-5 and UB-8 rows, the standard-library row and the copied-constants row hold
  unchanged. Red: today's parser refuses `--hook-source` (exit 2) and `session_start` returns 3 on a no-commit install;
  the in-process rows first assert `WorktreeValueError`, `read_chain`, `write_chain`, `chained_directory`,
  `mirror_names`, and the keywords `hook_source` of `enable` and `hooks` of `resolves`. — Files:
  src/payload/test/test_setup_hooks.py — Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-1.6, AC-1.7, AC-1.8,
  AC-1.9, AC-5.1, AC-5.2, AC-5.3, AC-5.5, AC-5.6, AC-6.2, UB-2, UB-3, UB-5, UB-8 — Pair: T-5
- [x] T-3 TEST: `src/hooks/tests/test_gate_git_hooks.py`: `test_the_gate_passes_on_a_no_commit_repair` and
  `test_the_gate_names_the_interpreter_for_a_no_commit_install` replace
  `test_the_gate_leaves_a_no_commit_install_untouched`: under a no-commit record, with `<common>/framework-hooks/`
  holding `pre-commit` and `pre-push` and a global value set, the gate's output is the child's repaired line, followed
  by the interpreter line where `which` gives None. The `INTERPRETER_LINE` pin reads "the git hooks start with". The
  `test_the_gate_does_not_judge_*` rows and `test_the_selftest_passes_with_the_gate_installed` hold unchanged. Red:
  today's child exits 3 on a no-commit install, so the gate prints nothing, and the pin differs. — Files:
  src/hooks/tests/test_gate_git_hooks.py — Validates: AC-5.4, UB-8 — Pair: T-5, T-6
- [x] T-4 TEST: `src/hooks/tests/test_bypass_spellings.py`: `test_the_hooks_path_refusal_names_no_hooks_directory`
  (for `git config core.hooksPath x` and for `git -c core.hooksPath=x commit -m x`, `run` first exits 2, and its
  reason holds no `.githooks`);
  `ALLOWED` gains `python scripts/setup_hooks.py --hook-source ../staging/templates/githooks`; every refused spelling
  stays refused. Red: today's reason names `.githooks/`. — Files: src/hooks/tests/test_bypass_spellings.py —
  Validates: AC-7.5, UB-7 — Pair: T-7
- [x] T-5 IMPL: `setup_hooks.py` per design C4 and C5: the new constants; `NoHookSourceError`,
  `NoFrameworkHooksError` and `WorktreeValueError`; `resolves(hooks=)`, `write_local(value=)` and
  `NotEffectiveError.stderr_line` generalised; `read_chain`, `chained_directory`, `mirror_names` and `write_chain`;
  `enable(hook_source=)` with `_enable_no_commit` in C4's order, and `EnableResult.directory` and `mirrored`;
  `session_start` with `_repair_no_commit` in C5's order; `--hook-source`, `MESSAGE_NO_SOURCE` and the lines of both
  tables, `LINE_NO_COMMIT` removed; the docstring's first line, USAGE, FILES and EXIT CODES, and `_parser`'s
  description. Standard library only. — Files: src/payload/scripts/setup_hooks.py — Validates: AC-1.1, AC-1.2,
  AC-1.3, AC-1.4, AC-1.5, AC-1.6, AC-1.7, AC-1.8, AC-1.9, AC-5.1, AC-5.2, AC-5.3, AC-5.4, AC-5.5, AC-5.6, AC-6.2, UB-2,
  UB-3, UB-5, UB-8 — Pair: T-2, T-3
- [x] T-6 IMPL: `gate_git_hooks.py` per design C5: the docstring's first sentence names the framework hook directory
  of a no-commit install and says that the child's exit 3 means only "not the top level"; `INTERPRETER_LINE` reads
  "the git hooks start with". No code path changes. — Files: src/hooks/gate_git_hooks.py — Validates: AC-5.4, UB-8 —
  Pair: T-3
- [x] T-7 IMPL: `gate_tdd.py` per design C6: the `core.hooksPath` refusal text of `run`, and "not the installed ones"
  in the module docstring; the classification does not change. — Files: src/hooks/gate_tdd.py — Validates: AC-7.5,
  UB-7 — Pair: T-4

## Wave 2 — The hook program, the setup prompt and the end-to-end module

- [ ] T-8 TEST: `test/test_git_hooks.py`: the rows for AC-2.1 (with the row that starts the `commit-msg` mirror copy
  from `<common>`, and `test_both_chained_directory_rules_agree`, which loads `setup_hooks.py` by path), AC-2.2 to
  AC-2.8 (`test_the_copied_record_constants_equal_their_sources` reads `install_mode.py`, `setup_hooks.py` and the
  template with `ast`), AC-3.1 to AC-3.3, AC-4.1 to AC-4.5 (AC-4.2's statuses set through the
  `python <script file name>` key; AC-4.4's `pip install` words equal those of Rule 8's Part 4 row), AC-6.1, AC-2.8's
  committed row (UB-1), and UB-4's two no-commit pre-push rows. Hook rows: real `git commit` and `git push`, the
  templates copied into `<common>/framework-hooks` and named by `-c core.hooksPath=`, a no-commit record, chained
  stubs, `World.run_fed` for a direct start. Pure rows: the template loaded with
  `importlib.machinery.SourceFileLoader` under a module name of its own. The existing hook rows run with no record
  and, parametrised, under a `committed` record, with their oracles unchanged (UB-1);
  `test/test_framework_root_agreement.py` holds unchanged (UB-4); the module docstring names the no-commit rows. A
  row whose oracle holds on one OS only (AC-2.7, AC-2.4's file without the execute bit) states its other-OS branch
  under `ON_WINDOWS`, with no skip mark. The chained stub logs an empty top where `git rev-parse --show-toplevel`
  fails (the direct start from `<common>`). AC-2.6's install-mode cases are `MALFORMED_RECORDS` of
  `src/payload/test/test_setup_hooks.py`, loaded by path under a `sys.modules` key of its own, registered before the
  module runs, as `e2e_git_hooks.py` loads its helpers (the module's dataclasses need the entry); T-2 keeps
  `MALFORMED_RECORDS` unchanged. Red: today's program reads no
  install-mode record and takes the committed branch, so a commit records a `pre-commit` call and no stub logs; the
  pure rows first assert `chained_argv`, `path_lookup`, `first_line`, `lookup` and `chained_directory`. CI runs this
  module on Linux; its Windows rows run in the local paired run on Windows. — Files:
  test/test_git_hooks.py — Validates: AC-2.1, AC-2.2, AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-2.7, AC-2.8, AC-3.1, AC-3.2,
  AC-3.3, AC-4.1, AC-4.2, AC-4.3, AC-4.4, AC-4.5, AC-6.1, UB-1, UB-4 — Pair: T-11
- [ ] T-9 TEST: `test/test_install_mode_texts.py`: in `DIVERGING_STEPS` the hook files row and the Part 2.3 row take
  `SHIPPED_COMMAND` and name `--hook-source` (the hook files row keeps its `step` and `absent`), and the Part 11
  row splits into "items 3, 5a" (`SHIPPED_COMMAND`) and "items 5b, 14" (`SKIPPED`, naming #172), with the phrases
  the AC-7.1 to AC-7.3 row names; `SKIP_ISSUES` drops 179; a row that no cell of Rule 8 holds `#179`, and
  `test_no_text_says_the_gate_skips_a_no_commit_install`; the module docstring follows. Every other `DIVERGING_STEPS`
  row holds unchanged (UB-6), as do `test/test_git_hooks_texts.py` and `src/payload/test/test_run_checks.py`. Red:
  today's Rule 8 rows read "skipped: #179", and Part 12.1 says that a no-commit install is skipped. — Files:
  test/test_install_mode_texts.py — Validates: AC-7.1, AC-7.2, AC-7.3, AC-7.4, UB-6 — Pair: T-12
- [ ] T-10 TEST: `test/e2e_installer/e2e_no_commit_git_hooks.py` (new): the world, the sequence and the six rows of
  design § Testing Strategy "End to end", modelled on `e2e_git_hooks.py`: `test_framework_update_check_e2e.py` and
  `git_hook_stubs.py` loaded by path, the world built once and lazily, every step recorded and judged in the rows,
  every judged command a literal with no `-c` option and no `--no-verify`. `test/e2e_installer/pytest.ini` collects
  it; the `installer-e2e` job of `.github/workflows/ci.yml` runs it on `ubuntu-latest` and `windows-latest`
  (`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`), the workflow unchanged; the local red
  and green runs name the module in place of the directory. Red: after wave 1 the setup step places today's program,
  which takes the committed branch and finds no venv `pre-commit`, so step 3's commit exits 1. — Files:
  test/e2e_installer/e2e_no_commit_git_hooks.py — Validates: AC-1.3, AC-1.6, AC-1.9, AC-2.1, AC-2.2, AC-2.3, AC-2.8,
  AC-3.1, AC-3.2, AC-4.1, AC-4.3, AC-5.2, AC-6.1 — Pair: T-11
- [ ] T-11 IMPL: the hook program of design C1 to C3 in both templates, byte-identical, `#!/usr/bin/env python`, LF,
  Python 3.9 and standard library only: `GitHook.run`'s order; `main` handing on `program` and `sys.argv[1:]`;
  `PrePushHook.read_input` keeping `pushed`; `GITHOOKS_NAMES` and `HOOKS` with `ChainHook`; the copied record
  constants and both record readers with `ModeRecordError` and `ChainRecordError`; `chain` with `chained_directory`,
  the executable and own-file guards, `first_line`, `path_lookup`, `lookup`, `chained_argv(windows=)` and
  `InterpreterNotFoundError`; `run_child`'s `executable`, `data` and `retry_argv`; the three `no_commit` methods,
  `MissingChecksError`, `ChecksBlockedError`, `MESSAGE_NO_COMMIT_VENV_REMEDY` and the lines of C3's table; the
  docstring's first sentence and its "THE NO-COMMIT MODE" paragraph. — Files: templates/githooks/pre-commit,
  templates/githooks/pre-push — Validates: AC-2.1, AC-2.2, AC-2.3, AC-2.4, AC-2.5, AC-2.6, AC-2.7, AC-2.8, AC-3.1,
  AC-3.2, AC-3.3, AC-4.1, AC-4.2, AC-4.3, AC-4.4, AC-4.5, AC-6.1, UB-1, UB-4 — Pair: T-8, T-10
- [ ] T-12 IMPL: `prompts/setup-claude.txt` per design C7: Rule 8's rows for Part 2.2 items 1, 2, 4, for Part 2.3, for
  Part 11 items 3 and 5a's pre-push sentence, and for items 5b and 14; Part 12.1's `gate_git_hooks.py` bullet loses
  "; a no-commit install is skipped". No other text changes. — Files: prompts/setup-claude.txt — Validates: AC-7.1,
  AC-7.2, AC-7.3, AC-7.4, UB-6 — Pair: T-9

## Wave 3 — Docs and the findings ledger

- [ ] T-13 DOC: `templates/README.md`: the `scripts/setup_hooks.py` row and the "Git hooks pattern" paragraph name
  the no-commit mode (`--hook-source`, `<git common dir>/framework-hooks/`, the chain record, the chain to the
  target's own hooks, the push's full checks as a local run), and the "Where checks run" table says a no-commit
  commit runs only the target's hooks and a no-commit push runs the full checks every time.
  `docs/forLLMConsumption.md`: the `install_mode.py` bullet names the no-commit hooks of #179 and
  `e2e_no_commit_git_hooks.py`, and points at this spec's `design.md`; it keeps `MAP_BULLET_PHRASES`, and the map
  stays under its cap. `docs/findings-ledger.md`: one row for each finding
  of design § Residuals' first bullet, written with `python scripts/memory_compile.py ledger add --subject <subject>
  --finding <finding> --evidence "#179 design.md § Residuals" --why "outside the frozen scope"` (the
  `no-commit hooksPath -c scope` and `spec-tdd-gate hooksPath env` rows exist and are not added again):
  - `no-commit hooks chain`: a system or global core.hooksPath changed after setup stays chained until setup runs
    again
  - `no-commit hooks husky`: until the next session start git runs husky's hooks alone after its rewrite, and no
    target hook of a new name
  - `no-commit hooks exe`: a chained <name>.exe (hook.c find_hook, STRIP_EXTENSION) is not chained
  - `no-commit push reports`: concurrent pushes share the framework root's reports/ and its baseline copy
  - `no-commit push cost`: a push lasts as long as the full checks and may wait for a suite slot
  - `no-commit push testless`: in a target with no collectable test every push is refused (run_tests.py returns
    pytest's exit 5)
  - `no-commit received push`: a received push's hooks chain a relative value from the git directory (GIT_DIR), but
    their mirror names are judged from the top

  — Files: templates/README.md, docs/forLLMConsumption.md, docs/findings-ledger.md — Validates: none of its own
  (`test/test_install_mode_texts.py`'s README and map rows and `test/test_instruction_corpus_budget.py` stay green) —
  Pair: none

## Final

- [ ] T-14 E2E: the PR head's CI run, read through `scripts/github_wrapper.py`. The `installer-e2e` job runs T-10's
  module on `ubuntu-latest` and `windows-latest`: the end-to-end verdict. The `verify` job's `tests` leg
  (`python scripts/run_checks.py --group tests`) is the whole-suite verdict. The merge condition is the `report` job
  of `ci.yml` green, which requires every job, `forge`, `forge-gitlab` and `e2e` included. — Files:
  test/e2e_installer/e2e_no_commit_git_hooks.py (run, not edited) — Validates: the ids of T-10, and every id through
  the `tests` leg — Pair: T-10

## Notes

- Each wave's red and green runs name its TEST files and the unchanged modules its IMPL reaches: wave 1 also
  `test/test_git_hooks.py`, `test/test_framework_root_agreement.py`, `test/e2e_installer/e2e_git_hooks.py` (for T-1
  and T-5) and `src/payload/test/test_framework_installer_commands.py` (UB-3); wave 2 also
  `test/test_framework_root_agreement.py`, `test/test_git_hooks_texts.py` and `test/e2e_installer/e2e_git_hooks.py`
  (UB-1).
- No task edits a toolchain file of `config/toolchain.json` (`.githooks/`, the installed `scripts/`, `.claude/hooks/`,
  `.github/workflows/`); this repository's copies change at promotion (design § Operability).
