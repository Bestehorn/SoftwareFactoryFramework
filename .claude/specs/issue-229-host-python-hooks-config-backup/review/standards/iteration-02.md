# Standards review — design, iteration 02 (delta)

## Iteration-01 findings

- **B1 — FIXED.** C2: "On Windows it is this module's copy of the hook program's `path_lookup`
  (`templates/githooks/pre-commit`): like it, it never searches the working directory". C4: "The module docstring's
  list of copies (now also `hooklib`'s `HOOK_COMMANDS` and `STORE_ALIAS_MARK`, and the hook program's `path_lookup` as
  `find_command`)". § Testing Strategy "C2's copies": `test_both_path_lookups_agree`, over the layout of
  `test_path_lookup_searches_absolute_path_entries_only` (present in `test/test_git_hooks.py`). The template's
  `path_lookup(*, name, search_path)` and `find_command(windows=True)` agree for the `.exe`-less members of
  `HOOK_COMMANDS` (`hooklib.HOOK_INTERPRETERS = ("python", "python3")`).
- **C1 — FIXED.** C3 step 6: "A failed restore raises `SetupHooksError` naming the reason; `_write_config` catches it
  and raises `GitWriteError` with `restored` false", and "`restored` and `copy`, keyword arguments before
  `details=None` ... as `NotEffectiveError` carries `written`" (matches `NotEffectiveError.__init__`).
- **C2 — FIXED.** C2's file line: "one comment line names the copy and `test_the_hook_commands_agree`, and
  `hook_interpreter`'s docstring drops its sentence on the git-hook gate"; § Files lists
  `src/hooks/tests/test_hook_interpreter.py` with its reason.
- **C3 — FIXED.** C6's `templates/README.md` bullet; `templates/README.md` in C6's file line and § Files.
- **C4 — FIXED.** "`PC/launcher.c` built with `VENV_REDIRECT` before that ("an adjacent or one-level-higher
  pyvenv.cfg")" — the CI version figure is gone.
- **D1 — FIXED.** `PROBE_FLAGS` `("-I", "-c")` in C2; `MESSAGE_NO_COMMAND`, `MESSAGE_RESTORED`,
  `MESSAGE_RESTORE_FAILED`, `MESSAGE_NOT_COPIED`, `MESSAGE_LIST_FAILED`, `MESSAGE_RECORD_READ` in § Error handling.

## The revision checked against the rules

Return-value errors: none introduced — every new failure raises (`SetupHooksError` at C3 steps 1, 2 and the failed
restore, `GitWriteError` at steps 3 and 6, `NoHookCommandError`); `read_record`'s None for an absent key is the
module's established `Optional` form (`recorded_mode`, `read_chain`), and a bare `SetupHooksError` raise is the
module's own pattern (`_write_atomically`, `_add_execute_bits`). `details=None`: kept last on `GitWriteError`.
Reuse: the restore composes the existing `_fill`, `_replace`, `REPLACE_ATTEMPTS` and `_replace`'s pause. § Files:
every file the revision names is listed, or stated unchanged (`framework_installer/commands.py`, the `installer-e2e`
job, `test/e2e_installer/pytest.ini`); the gate descriptions C6 restates live in `prompts/setup-claude.txt`, which is
listed; `src/hooks/tests/test_dispatcher.py`'s `_assert_interpreter_lines` is the agent-hook selftest, not a reader of
the removed gate names. No line number and no invalidating figure was added.

### C1 — the restore reads and sets the mode with `os.stat` and `os.chmod`, where the module uses `Path`
Severity: C
Location: design.md § C3 (`_write_config` step 1; `_restore` step 2)
Defect: Step 1 reads the mode "(`os.stat`)" and `_restore` step 2 "`os.chmod` the lock", while coding-standards.md
rule 8 asks for `pathlib.Path` and the module's one mode change, `_add_execute_bits`, is
`path.chmod(mode=stat.S_IMODE(path.stat().st_mode) | EXECUTE_BITS)`; the module also calls `os.replace` with a
`str`, so conformance is ambiguous, not violated.
Proposed-edit: In step 1 replace "its mode (`os.stat`)" with "its mode (`Path.stat`)"; in `_restore` step 2 replace
"`os.chmod` the lock to `stat.S_IMODE` of `mode`" with "`Path.chmod` the lock to `stat.S_IMODE` of `mode`, as
`_add_execute_bits` sets a mode". `os.open` stays: `pathlib` has no open with `O_EXCL` and a mode.

### C2 — the template's `path_lookup` does not name its new copy, unlike `chained_directory`
Severity: C
Location: design.md § C1 (the docstring bullet)
Defect: The established two-sided declaration is that the source names its copy and the test
(`templates/githooks/pre-commit` `chained_directory`: "``setup_hooks.chained_directory`` is its copy, held to its
answers by ``test_both_chained_directory_rules_agree``"), and the revision applies it to `hooklib` (C2's comment
line) but leaves `path_lookup`'s docstring silent, since C1 keeps the program "unchanged".
Proposed-edit: In C1, after "names `setup_hooks.RECORD_KEY`." insert "`path_lookup`'s docstring names
`setup_hooks.find_command` as its copy, held to its answers by `test_both_path_lookups_agree`, as
`chained_directory`'s names its copy."; and replace "Everything from the third line on is today's Python program,
unchanged" with "Everything from the third line on is today's Python program, unchanged but for these two
docstrings".

Verdict: READY
