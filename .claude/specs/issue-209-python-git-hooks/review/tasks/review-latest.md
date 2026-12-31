# Tasks review — iteration 01, aggregated (issue 209)

Lanes: spec-review (0 A, 1 B, 2 C), test-architect (TEST-READY, 3 C; 33 COVERED, 0 GAP). Combined A+B: 1.
Verdict: NOT-READY. Every finding is accepted, and the fix is the lane's Proposed-edit unless a line says otherwise.

## B (must be fixed)

| ID | Lane | Finding | Fix |
|---|---|---|---|
| T-B1 | spec-review B1 | Task 2.3 makes the shipped hook suite (`src/hooks/tests/` → `.claude/hooks/tests/`, `config/toolchain.json`) read `src/payload/scripts/setup_hooks.py` and `templates/githooks/`, which an installed project does not have; `prompts/update.txt` step 8 runs that suite in every project | Task 2.3 takes `setup_hooks.py` from the first existing of the product path and the installed `scripts/` copy, as `test_delivery_gates.py` `ACCESSOR_SOURCES` does. The check of the templates' first line against `GIT_HOOK_INTERPRETER` moves to task 3.1 (`test/test_git_hooks_texts.py`, not shipped). design.md § Acceptance Criteria Mapping, row AC-3.4..AC-3.6, adds `test_git_hooks_texts.py` (a mapping restatement; no criterion changes) |

## C (applied in the same pass)

- T-C1 (test-architect C1): tasks 1.2 and 2.3 load the module their wave creates by path, after asserting that the
  file exists (`src/payload/test/test_install_mode.py` `load_by_path`). The wave's red run is then an assertion, not a
  collection error.
- T-C2 (test-architect C2, spec-review C1): the task text restates the preconditions that make a check able to fail:
  - task 1.2 and task 2.3 set the ceiling at `tmp_path.parent` (UB-11);
  - task 2.3's subdirectory row has the enclosing work tree's value unset;
  - task 2.6 confirms that the listing holds no `local` entry after the unset (AC-4.3);
  - task 3.5 gives the foreign hooks path as absolute, with forward slashes, outside both clones (AC-5.1).
- T-C3 (spec-review C2): task 2.6's bash fixture builds the name `templates/setup-hooks.sh.template` from parts, as
  `framework_installer_fixtures.py` does, so `test_layout.py` stays green after promotion.
- T-C4 (test-architect C3): task 1.1 (a helper) and task 3.4 drop the IDs their text cannot test. Coverage is
  unchanged, because 2.1, 2.2 and 3.1 carry those IDs.

## Rejected or downgraded

None.
