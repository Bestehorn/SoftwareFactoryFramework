# spec-review-agent — tasks review, iteration 01

### SRT1-1 — No task writes the `record-source` child-process row of the AC-7.2 mapping
Severity: B
Location: tasks.md § Wave 1, T2, last bullet; design.md § Acceptance Criteria Mapping, row AC-7.2, AC-7.3
Defect: The mapping row names three tests: `test_record_source_stores_the_url_without_user_information`,
`test_a_failed_get_url_records_nothing` and `test_the_record_source_command_reads_the_named_clone`. T2 lists only the
first two, and the tasks preamble says a TEST task writes the mapping rows "that it names", so no task writes the
third. Design § Correctness Properties AC-7.2, AC-7.3 makes it the only case that runs
`record-source --framework <clone>` through `main`, as a child process, from a project whose own `origin` differs
from the clone's. It is the case that closed review/test-architect/iteration-03.md TA3-1. The other rows call
`record_source` directly, and the only `main` case for this form is `record-source` without `--framework`, which
exits 2.
Material-because: AC-7.2 ("run `git -C <framework> remote get-url origin`"). A `main` that hands `record_source`
`framework=Path.cwd()` passes every T2 row, and it records the project's own `origin` as `update.source_url`
(wrong-behaviour).
Proposed-edit: T2's last bullet: "`test_record_source_stores_the_url_without_user_information`,
`test_a_failed_get_url_records_nothing` and `test_the_record_source_command_reads_the_named_clone` (AC-7.2, AC-7.3)."

### SRT1-2 — Two tasks own `test_framework_update_check.py`, and the text does not say why
Severity: C
Location: tasks.md § Wave 1, T2 Files; § Wave 2, T4 Files
Defect: T2 creates `src/payload/test/test_framework_update_check.py` and T4 adds
`test_the_hook_and_the_check_name_one_result_file` to it, so the design's Files row has two owners. The split is
sound. The row reads `hooklib.UPDATE_RESULT_FILENAME`, which T6 adds only in wave 2, and design § Correctness
Properties places it in this module. T4 is also the only wave-2 task that touches the file. But the text does not say
any of this, and an ownership check reads the split as a conflict.
Proposed-edit: T4 Files: "`src/hooks/tests/test_framework_update_line.py`, `src/payload/test/test_framework_update_check.py`
(one row added to T2's module; it reads the `hooklib` names T6 adds)".

### SRT1-3 — The toolchain-path check does not cover every path the conventions forbid
Severity: C
Location: tasks.md § Final checks, second item; § conventions, "Product paths only"
Defect: The convention forbids `.claude/` outside this spec directory, and `.kiro/`. `project-specific.md` counts all
of `.claude/` as toolchain. The `git diff` pathspec names seven `.claude/` subtrees only, so it misses
`.claude/FRAMEWORK_COMMIT`, `.claude/settings.json` and `.kiro`.
Proposed-edit: replace the seven `.claude/...` entries of the pathspec with
`.claude ':(exclude).claude/specs/issue-90-daily-update-check' .kiro`.

### SRT1-4 — Final checks does not check that `tmp/` is empty and the tree is clean
Severity: C
Location: tasks.md § Final checks
Defect: `post-activity.md` item 5 says to clean `tmp/` of every file the task created. `keep-git-clean.md` says the
working tree is clean at the boundary. No final item checks either.
Proposed-edit: add "- [ ] `tmp/` is empty and `git status --porcelain` prints nothing."

### SRT1-5 — `EXPECTED_ALLOWED` names the accessor's constant where the module holds literals
Severity: D
Location: tasks.md § Wave 1, T1, first sub-bullet
Defect: "`update.mode` with `UPDATE_MODES`' three values" names the accessor's constant. The preamble says expected
strings are the test module's own literals, and `EXPECTED_ALLOWED` in `test_framework_settings.py` holds literal
tuples.
Proposed-edit: "`EXPECTED_ALLOWED` gains `update.mode`: `("auto", "ask", "off")`".

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
