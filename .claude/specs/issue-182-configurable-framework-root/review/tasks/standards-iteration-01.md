# Tasks review — standards lane — iteration 01 (tasks.md at 3820fd8)

### S1 — T24 owns eight files where the phase bounds a task at three
Severity: C
Location: tasks.md § Wave 3, T24 (and § Wave 2, T18)
Defect: `spec-phase-tasks.md` § Size reads "A task is one implementer call: one to three files, one behaviour".
T24 owns eight files. Four of them are files whose IMPL task already owns them: `framework_settings.py` (T6),
`hooks.py` (T7), `framework_update_check.py` (T19) and `memory_compile.py` (T23). A fifth,
`test/e2e_installer/pytest.ini`, describes the module T17 adds. T18 keeps its five files: its four gates read the
`Context.framework_root` that T18 adds to `hooklib.py`, so splitting it would put a dependency inside wave 2
(§ Waves). Issue #187's tasks review made the same call for its paired tasks (C1, left as immaterial in its
`review/tasks/review-latest.md`).
Material-because: this is conformance to the phase's size bound, not a failure class. The project's tasks-review
precedent grades a size excess C. The edit below moves text and removes some, so tasks.md stays under its cap.
Proposed-edit:
1. T24: replace "every bullet of § Documentation to update" with "§ Documentation to update's map, §8 and
   setup-prompt bullets". Delete "; the `pytest.ini` comment; the docstrings, D7's restated `memory_compile.py` line
   included, and `LAUNCHER`'s comment". Replace its Files with "`docs/forLLMConsumption.md`, `src/hooks/MIGRATION.md`,
   `prompts/setup-claude.txt`".
2. T6: replace "`main` calls it once after argument parsing." with "`main` calls it once after argument parsing;
   its docstring (§ Documentation to update)."
3. T7: after "D5's `_degraded_stop`" insert "; `LAUNCHER`'s comment".
4. T19: after "`Project(root=…)`" insert "; `framework_update_check.py`'s docstring".
5. T23: replace "(`default=ROOT`, `_rel`)" with "(`default=ROOT`, `_rel`, the restated docstring line)".
6. T17: after "inside the test body." insert " It rewords the `pytest.ini` comment." Add
   "`test/e2e_installer/pytest.ini`" to its Files.
7. Wave 3's capture paragraph: replace everything after "Capture, green once after T24: the readers the header
   names" with ".". The readers that paragraph lists already run in earlier captures:
   `test_dispatcher.py` and `test_framework_settings.py` in wave 1; `test_framework_update_check.py`,
   `test_memory_compile_root.py` and the `installer-e2e` command in wave 2.

CLEAN

Verdict: READY
A=0 B=0 C=1 D=0
