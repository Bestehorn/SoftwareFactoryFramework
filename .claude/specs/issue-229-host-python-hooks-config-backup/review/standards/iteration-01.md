# Standards review — design, iteration 01

### B1 — `find_command` re-implements the hook program's `path_lookup` without being declared a copy or held to its answers
Severity: B
Location: design.md § Architecture C2 (`find_command`, `lookup_command`), C4 (module docstring bullet); § Testing Strategy "AC-1.2" and "C2's copies"
Defect: On Windows `find_command` is the rule of `templates/githooks/pre-commit` `path_lookup` (absolute `PATH` entries only, the first `<entry>/<name>.exe` that is a file, the working directory never searched), with the same seam shape (`lookup_command` as `lookup`) and a rewritten twin of `test_path_lookup_searches_absolute_path_entries_only`, yet the design neither names it a copy nor holds the two to the same answers, and C4's docstring restatement (USAGE, FILES, EXIT CODES) leaves out the module's list of the copies it carries, which must now also name `HOOK_COMMANDS` and `STORE_ALIAS_MARK`.
Material-because: unmaintainable-by-rule design-principles.md (reuse before a new abstraction; the established pattern) — `setup_hooks.py`'s module docstring names every copy it carries and the hook-program rule it copies "which a test holds to the same answers" (`chained_directory`, held by `test/test_git_hooks.py` `test_both_chained_directory_rules_agree`); an undeclared second lookup drifts from the first unseen.
Proposed-edit: In C2 replace "It never searches the working directory, as the hook program's `path_lookup` never does (Microsoft Learn `NeedCurrentDirectoryForExePathW`)." with "On Windows it is this module's copy of the hook program's `path_lookup` (`templates/githooks/pre-commit`): like it, it never searches the working directory (Microsoft Learn `NeedCurrentDirectoryForExePathW`). Elsewhere it also requires the execute bit." In C4 replace "The module docstring's USAGE, FILES and EXIT CODES are restated to match" with "The module docstring's list of copies (now also `hooklib`'s `HOOK_COMMANDS` and `STORE_ALIAS_MARK`, and the hook program's `path_lookup` as `find_command`), USAGE, FILES and EXIT CODES are restated to match". In § Testing Strategy "C2's copies" append: "`test_both_path_lookups_agree`: over the layout of `test_path_lookup_searches_absolute_path_entries_only`, `setup_hooks.find_command(windows=True)` and the template's `path_lookup` give the same answer for each member of `HOOK_COMMANDS`."

### C1 — how `_restore` reports a failure, and `GitWriteError`'s signature, are not stated
Severity: C
Location: design.md § C3 (`_restore`; step 6; the `GitWriteError` paragraph)
Defect: `_restore` "returns success" and otherwise "fail[s] with the reason", which reads as a returned flag or reason text — the sentinel that coding-standards.md rule 5 forbids — and `GitWriteError` gains `restored` and `copy` without saying that its constructor keeps `details=None`, as `NotEffectiveError` does beside `written`.
Proposed-edit: After "it returns success." insert "A failed restore raises `SetupHooksError` naming the reason; `_write_config` catches it and raises `GitWriteError` with `restored` false." Replace "The error carries `restored` and `copy`" with "The error carries `restored` and `copy`, keyword arguments before `details=None`, as `NotEffectiveError` carries `written`".

### C2 — `hook_interpreter`'s stated purpose outlives its only caller
Severity: C
Location: design.md § C2 (the `hooklib.py` comment line); § C5; § Files
Defect: C5 removes the gate's `lib.hook_interpreter(which=which, names=(GIT_HOOK_INTERPRETER,))`, the only non-test caller of `names`, but `hooklib.hook_interpreter`'s docstring ("The git-hook gate passes its one interpreter (issue #209, design C4)") and `src/hooks/tests/test_hook_interpreter.py`'s module docstring and `names` section comment still say the gate asks for it; that test file is not in § Files. hooklib's module docstring also asks that the section naming a copy name "the test that holds this copy".
Proposed-edit: In C2 replace "one comment line in `src/hooks/hooklib.py` names the copy" with "in `src/hooks/hooklib.py` one comment line names the copy and `test_the_hook_commands_agree`, and `hook_interpreter`'s docstring drops its git-hook-gate sentence". Add to § Files: "`src/hooks/tests/test_hook_interpreter.py` (its docstring and `names` section comment no longer say the gate asks for one interpreter)".

### C3 — `templates/README.md` describes the setup step and the hook program and is not in C6
Severity: C
Location: design.md § C6; § Files
Defect: `templates/README.md`'s `scripts/setup_hooks.py` row and its "Git hooks pattern" paragraph list the setup step's duties and describe `templates/githooks/` as the Python hook program; after C1 to C4 they omit the command selection, the record and the guarded write (post-activity.md rule 4, deviations between docs and implementation).
Proposed-edit: Add to C6: "`templates/README.md`'s `scripts/setup_hooks.py` row and Git hooks pattern paragraph gain one clause each: the step records the Python command the git hooks start with in the local `framework.gitHookCommand` and copies `.git/config` aside before each write; both hook files begin with a two-line `#!/bin/sh` header that starts that command." Add `templates/README.md` to § Files.

### C4 — a configuration figure in the spec
Severity: C
Location: design.md § Testing Strategy "The PATH with one working candidate"
Defect: "which CI's 3.10 uses" ties the design to today's `python-version` in `.github/workflows/ci.yml`, a figure a later commit invalidates (proportionality.md "Specs state behaviour, not measurements"); the sentence already covers both launchers without it.
Proposed-edit: Replace `before that, which CI's 3.10 uses ("an adjacent` with `before that ("an adjacent`.

### D1 — new failure texts and probe flags as constants
Severity: D
Location: design.md § Error handling; § C2 `run_probe`
Defect: The new failure texts (no working candidate, restored, restore failed, cannot be copied aside, listing failed, record read failed) and the probe's `-I` and `-c` are not named as constants, while the lines beside them are (`LINE_COMMAND`, `SESSION_COMMAND_SET`, `SESSION_NO_COMMAND`; the gate's `CHILD_FLAGS`). The module mixes both forms today, so this is preference.
Proposed-edit: Name them `MESSAGE_NO_COMMAND`, `MESSAGE_RESTORED`, `MESSAGE_RESTORE_FAILED`, `MESSAGE_NOT_COPIED`, `MESSAGE_LIST_FAILED`, `MESSAGE_RECORD_READ` and `PROBE_FLAGS`.

Verdict: NOT-READY (0 A, 1 B)
