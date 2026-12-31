# Tasks review, iteration 01: issue 209 (spec-review lens)

Checks that pass:

- **Shape.** The file follows `spec-phase-tasks.md`, with three waves and `## Final` F.1. It is under the M cap of
  15,000 bytes.
- **Test-first.** Every wave lists its TEST tasks before its IMPL tasks.
- **Disjoint files.** The `Files:` of each wave are disjoint.
- **Task size.** Every task names one to three files.
- **Traceability.** Every task names `Files:` and `Validates:`. Every AC and UB appears in at least one TEST task's
  `Validates:`.
- **Design coverage.** Every row of the design's "Existing tests that change" list, and every one of the components
  C1 to C6, has its task.
- **Toolchain.** No toolchain file is named. `.gitattributes`, `test/test_layout.py` and the `src/hooks/tests/` sources
  are not in `config/toolchain.json`.

The author's assumptions:

1. Leaving `docs/forLLMConsumption.md` out of every task is correct; design C6 defers it to the promotion run.
2. Having 1.2 test `--session-start` is correct. `session_start` lives in `setup_hooks.py` (testing.md rule 3), and the
   mapping row only adds to that coverage.
3. The test tasks without an IMPL partner are correct:
   - 1.1 is a helper that wave 2 needs.
   - 2.5 pins UB-9; Q5 leaves `gate_tdd` unchanged.
   - 2.2 pairs with 2.7.
4. Correct. `test_layout.py` `live_text_files` reads `.gitattributes`. Its `templates/*.sh.template` glob stops
   resolving once 3.6 deletes the template, and 3.10 removes the line in the same wave.
5. Correct. No wave-2 test reads the real `layout.json`, because 2.6 builds its releases from `fixture_layout()`. 3.5
   needs the row swap, and 3.5 and 3.6 share wave 3.
6. Correct. Tasks 3.7 and 3.8 cover every row of the C5 table, including Rule 8 and the Kiro snippet and lists.

### B1 — Task 2.3 puts checks that need `src/payload/` and `templates/` into the hooks suite, which ships to projects
Severity: B
Location: tasks.md § 2.3; § 3.1; § Notes
Defect: Task 2.3 does two things that fail outside this repository:
- It copies `src/payload/scripts/setup_hooks.py` into the temp project, and calls `session_start` from that module.
- It checks "Both templates' first line" for AC-3.4.
Both paths exist only here. Yet `src/payload/scripts/framework_installer/layout.json` ships `src/hooks/` (tests
included) as `.claude/hooks/` and as `.kiro/hooks-bin/`. `src/hooks/tests/test_gate_filing.py` already notes that
"this suite is installed where `src/payload/` does not exist". A no-commit install has no `.githooks/` at all
(`prompts/setup-claude.txt` Rule 8, "Part 2.2 items 1, 2, 4, 5 … skipped"), so the installed copies cannot stand in for
the templates.
Material-because: regression. `prompts/update.txt` step 8 ("Prove it") requires
`python -m pytest .claude/hooks/tests -q -o addopts= -p no:cacheprovider` to pass in every updated project. The
installed `test_gate_git_hooks.py` would fail there.
Proposed-edit:
- 2.3: replace "holding a copy of `src/payload/scripts/setup_hooks.py` as `scripts/setup_hooks.py`" with "holding, as
  `scripts/setup_hooks.py`, a copy of the first file that exists of `HOOKS_DIR.parent / "payload" / "scripts" /
  "setup_hooks.py"` and `HOOKS_DIR.parents[1] / "scripts" / "setup_hooks.py"`, as `test_delivery_gates.py`
  `ACCESSOR_SOURCES` picks its source; `session_start` is loaded by path from the same file".
- 2.3: replace "Both templates' first line equals `#!/usr/bin/env ` plus `GIT_HOOK_INTERPRETER`, the name the gate
  looks up (AC-3.4)." with "The gate looks up `GIT_HOOK_INTERPRETER` (AC-3.4)."
- 3.1: add "Both templates' first line equals `#!/usr/bin/env ` plus `GIT_HOOK_INTERPRETER`, read from
  `src/hooks/gate_git_hooks.py` (AC-3.4)." and add AC-3.4 to its `Validates:`.
- Notes: "2.3 holds them equal" becomes "3.1 holds them equal".
- The design's mapping row "AC-3.4 to AC-3.6" adds `test_git_hooks_texts.py`.

### C1 — Tasks 2.6 and 2.3 drop two preconditions without which their checks cannot fail
Severity: C
Location: tasks.md § 2.6 (AC-4.3); § 2.3 (UB-11)
Defect: Two clauses of the design's Correctness Properties are missing from the tasks:
- AC-4.3 confirms that "the listing holds no local entry" after the unset (R2-C8). 2.6 says only "its local value
  unset".
- In UB-11's subdirectory row, "the enclosing work tree's value is unset" (R2-C4). 2.3 does not say so.
Without them, the later `local .githooks` assertion of 2.6 and the bytes-unchanged assertion of 2.3 can pass for the
wrong reason.
Proposed-edit:
- 2.6: "…committed and its local value unset, the listing then holding no `local` entry; …".
- 2.3: "Outside git, and in a subdirectory of a work tree whose value is unset: …".

### C2 — A literal `templates/setup-hooks.sh.template` in the 2.6 fixture breaks `test/test_layout.py` at promotion
Severity: C
Location: tasks.md § 2.6 (the AC-4.3 fixture release)
Defect: `test_layout.py` `FRAMEWORK_PATH` matches every `templates/…` literal in a live file. After 3.4, such a literal
resolves only while `config/toolchain.json` maps `scripts/setup-hooks.sh`, and the promotion run drops that entry
(design § Operability). `framework_installer_fixtures.py` § "The release sources" therefore joins fixture names "from
this repository's real directory".
Proposed-edit: 2.6: "the bash fixture's source names are joined from parts, as `framework_installer_fixtures.py`
joins them".

Residuals: none.

A 0, B 1, C 2, D 0
NOT-CLEAN (0 A, 1 B)
