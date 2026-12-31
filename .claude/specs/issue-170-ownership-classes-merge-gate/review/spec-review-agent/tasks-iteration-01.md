# Tasks review iteration 01 — spec-review-agent (issue #170, tier L, light panel)

Reviewed: `tasks.md` at `beccc68` against the approved `requirements.md` and `design.md`. The tasks file is under its
30,000-byte cap and carries no line numbers, byte counts or durations. Every design component, test and operator text
maps to a task. Waves own disjoint files, depend only on earlier waves, put TEST before IMPL and name `Green:`. F.1 is
last and names the `installer-e2e` job. Every `Files:` path exists or is declared new.

### B1 — Task 2.8 writes `config/gitlab.json` into a tracked `templates/` file, which an existing pin refuses, and no wave runs that pin
Severity: B
Location: tasks.md § Wave 2, task 2.8 and the wave's run command (design D3 "The shipped sources", the `gitignore.template` bullet)
Defect: 2.8 fills `templates/framework-entries/gitignore.template` with "PART 3's entry lines". The block of
`prompts/setup-claude.txt` PART 3 holds the line `config/gitlab.json`.
`test/test_framework_settings_texts.py::test_no_live_text_names_an_old_settings_file` scans every tracked or new file
under `clients/`, `prompts/` and `templates/` (`_live_files`). It allows `config/(delivery|gitlab).json` only in the
migration text of `prompts/update.txt` and in the setup prompts' PART 3 blocks (`_excepted_spans`), so the new template
turns it red. Neither wave 2's run nor any later wave's run names that module, so the wave passes locally and CI fails.
The only fix on the test side is a new exception, and an exception relaxes an assertion, which UB-10 and
`tests-must-not-fail.md` forbid.
Material-because: regression — an existing assertion (issue #91 AC-8.3) fails on the file this task writes.
Proposed-edit: in 2.8 replace "`templates/framework-entries/gitignore.template` (PART 3's entry lines)" with
"`templates/framework-entries/gitignore.template` (PART 3's entry lines except `config/gitlab.json`, which
`test/test_framework_settings_texts.py::test_no_live_text_names_an_old_settings_file` allows only inside the setup
prompts' PART 3 block; a project's own `config/gitlab.json` line stays a project entry, AC-4.1)". Append
`test/test_framework_settings_texts.py` to Wave 2's first `run_tests.py` command. Restate the `gitignore.template`
bullet of design D3 "The shipped sources" the same way.

### C1 — Task 2.9 edits two prompt sections the design does not name
Severity: C
Location: tasks.md § Wave 2, task 2.9
Defect: design § Components names only Part 12.1 of `prompts/setup-claude.txt` (the list of shipped gates), and D13
changes no prompt matcher. 2.9 also rewrites the PreToolUse `matcher` examples of Parts 6.2 and 12.2. No criterion or
test pins those examples, and they already differ from `registration`'s output (they lack the archive tool). Part 6.2
directs the operator to paste the derived matcher, so the edit falls outside the frozen design.
Proposed-edit: delete ", and the PreToolUse `matcher` examples of Parts 6.2 and 12.2 show the registration matcher this
change ships (the union of the gates' tools, D13)" from 2.9.

### C2 — Wave 5's run omits the one other suite that reads `## Task` step 5 of `prompts/update.txt`
Severity: C
Location: tasks.md § Wave 5 run command; the header sentence "the suites that read the text are in its wave's run"
Defect: 5.4 edits steps 4 and 5. `test/test_framework_settings_texts.py` cuts step 5 (`_task_steps`, `MIGRATION_STEPS`)
and scans the whole file, but it is not in wave 5's command. Read literally, the header rule also covers every suite
that reads any part of `update.txt` or of the map (5.6), and wave 2's command shows the author meant the suites that
read the edited sections.
Proposed-edit: in the header replace "the suites that read the text" with "the suites that read the edited sections",
and append `test/test_framework_settings_texts.py` to Wave 5's command.

### C3 — Residual: the promotion's manifest tool refuses the three new template sources
Severity: C (residual, outside the ask)
Location: tasks.md § Wave 2, tasks 2.7 and 2.8 (design D3)
Defect: `scripts/toolchain_manifest.py` lists every release source under `templates/` (`INSTALLABLE_TREES`). It raises
`ManifestUnmappedSourceError` for a source that no `LAYOUT` row maps and no `not_installed` entry of
`config/toolchain.json` names. `templates/framework-entries/*.template` matches neither, so promoting the release that
carries this change stops at the manifest regeneration until an entry is added. Nothing in this change's CI runs that
derivation against HEAD.
Proposed-edit: add to requirements § Residuals: "Promoting the release that carries `templates/framework-entries/`
into this repository adds the `not_installed` entry `templates/framework-entries/*` to `config/toolchain.json`, as
`templates/config/*` has one."

### D1 — The wave-4 ledger search reads as a test command
Severity: D
Location: tasks.md header ("each test command through `scripts/run_tests.py`") and § Wave 4 run block
Defect: the second line of wave 4, `python scripts/memory_compile.py search update paths gate`, is AC-9.1's check, not
a test command. The header's sentence does not say so.
Proposed-edit: after the wave-4 command block add "The second line is AC-9.1's check (4.2), captured red and green."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY
A+B = 1
