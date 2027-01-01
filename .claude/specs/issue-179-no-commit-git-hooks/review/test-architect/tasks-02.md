# Test architect: issue #179, tasks iteration 02 (delta 46e3b2a..212d9b6)

Verdict: NOT-TEST-READY (0 A, 1 B). COVERED 45, GAP 1.

## Findings

### B1 — AC-2.6's cases cannot load the way T-8 says
Severity: B
Location: tasks.md § Wave 2, T-8 (AC-2.6's install-mode cases, the text the delta added)
Defect: T-8 says to load `src/payload/test/test_setup_hooks.py` "by path as `git_hook_stubs.py` is". In
  `test/test_git_hooks.py`, `stubs` runs `module_from_spec` and `exec_module` with no `sys.modules` entry.
  `test_setup_hooks.py` has `from __future__ import annotations` and module-level `@dataclass` classes (`ConfigState`,
  `FakeAnswer`, `LayoutCase`), and `dataclasses` looks up the module of a string annotation in `sys.modules`, so the
  load raises. I loaded the committed module (212d9b6) that way under this venv's Python 3.14.2. With no entry it
  raised `AttributeError: 'NoneType' object has no attribute '__dict__'`. Registered first, it loaded and gave 9
  `MALFORMED_RECORDS` rows. The docstring of `test/git_hook_stubs.py` gives this mechanism as the reason that module
  avoids postponed annotations.
Material-because: AC-2.6. Loaded inside the test, `test_a_malformed_record_fails_the_hook_naming_it` fails with an
  import error, not an assertion, which breaks the tasks header's rule "Red is an assertion, never an import error". It
  then cannot go green after T-11. Loaded at collection for its parameter ids, it stops `test/test_git_hooks.py` from
  collecting at all, UB-1's rows included.
Proposed-edit: in T-8, replace "loaded by path as `git_hook_stubs.py` is" with "loaded by path under a `sys.modules` key
  of this module's own, distinct from the name a collection gives it, and registered before it runs, as
  `e2e_git_hooks.py` loads its helpers".

### C1 — T-2 does not keep the constant T-8 now reads
Severity: C
Location: tasks.md § Wave 1, T-2
Defect: T-8 now takes AC-2.6's cases from `MALFORMED_RECORDS`. The list of rows T-2 keeps unchanged does not name
  that constant, and T-2 is rewriting the same module right now.
Proposed-edit: in T-2, after "and the copied-constants row hold unchanged", insert ", as does `MALFORMED_RECORDS`,
  which T-8 reads".

## Items from tasks iteration 01

- **B1 (UB-1): resolved.** T-8 carries the proposed text: the existing hook rows run with no record and, parametrised,
  under a `committed` record, oracles unchanged. The record is `<common>/framework-install-mode.json`
  (`RECORD_FILENAME` in `test_setup_hooks.py`), so it lies outside the work tree. The existing oracles over the tree's
  files and its status therefore hold under the record. The applied text drops the note "these rows pass on today's
  code". That does no harm: these are unchanged-behaviour rows.
- **C1: resolved.** One-OS oracles go under `ON_WINDOWS`, with no skip mark. `test/test_git_hooks.py` does not define
  `ON_WINDOWS` yet. T-8 owns that file, and `test_setup_hooks.py` `ON_WINDOWS` is the precedent.
- **C2: resolved for the hook files row** (`step` and `absent` kept). The text does not keep the Part 2.3 row's `step`.
  C items are not re-reviewed, so this is not a finding.
- **C3: resolved.** `_classify_simple` sets `-c core.hooksPath=…` only before `commit` or `push`. `run` then returns
  `hooklib.block`, which is `Decision(2, …)`. Today the reason names `.githooks/`, so the red claim holds.
- **C4: resolved.** Wave 1's runs in Notes now include `test/e2e_installer/e2e_git_hooks.py` (for T-1 and T-5).

## Delta checks that hold

- **T-14.** The `report` job of `.github/workflows/ci.yml` has `needs: [verify, forge, forge-gitlab, installer-e2e,
  e2e]` and `if: always()`. It sets status 1 unless `forge`, `forge-gitlab`, `installer-e2e` and `e2e` are each
  `success`. It judges `verify` through `run_checks.py --summary-from reports`. So "the `report` job green" means every
  job is green.
- **T-8, the chained stub's empty top.** Only the direct start from `<common>` logs an empty top, and its oracle judges
  which stub logs, not the top. Every other row judges the top it expects, so an empty top still fails those rows.
- **T-13's "Where checks run" table.** No test reads that table of `templates/README.md`. The only test that names the
  heading is `test/test_post_activity_prompts.py`, and it reads `prompts/setup-kiro.txt`. The table edit does not
  change T-13's list of tests that stay green.
- **Order and files.** The delta adds no task and no file to any wave. The waves still own disjoint files, and every
  TEST task still comes before its IMPL. T-8's new reading of `test_setup_hooks.py` points to wave 1, an earlier wave.

## Coverage

| ID | Test task(s) | Status |
|---|---|---|
| AC-1.1 | T-2 | COVERED |
| AC-1.2 | T-2 | COVERED |
| AC-1.3 | T-2, T-10 | COVERED |
| AC-1.4 | T-2 | COVERED |
| AC-1.5 | T-2 | COVERED |
| AC-1.6 | T-2, T-10 | COVERED |
| AC-1.7 | T-2 | COVERED |
| AC-1.8 | T-2 | COVERED |
| AC-1.9 | T-2, T-10 | COVERED |
| AC-2.1 | T-8, T-10 | COVERED |
| AC-2.2 | T-8, T-10 | COVERED |
| AC-2.3 | T-8, T-10 | COVERED |
| AC-2.4 | T-8 (`ON_WINDOWS` branch) | COVERED |
| AC-2.5 | T-8 | COVERED |
| AC-2.6 | T-8: its cases cannot load as written | GAP (B1) |
| AC-2.7 | T-8 (`ON_WINDOWS` branch) | COVERED |
| AC-2.8 | T-8, T-10 | COVERED |
| AC-3.1 | T-8, T-10 | COVERED |
| AC-3.2 | T-8, T-10 | COVERED |
| AC-3.3 | T-8 | COVERED |
| AC-4.1 | T-8, T-10 | COVERED |
| AC-4.2 | T-8 | COVERED |
| AC-4.3 | T-8, T-10 | COVERED |
| AC-4.4 | T-8 | COVERED |
| AC-4.5 | T-8 | COVERED |
| AC-5.1 | T-2 | COVERED |
| AC-5.2 | T-2, T-10 | COVERED |
| AC-5.3 | T-2 | COVERED |
| AC-5.4 | T-3 | COVERED |
| AC-5.5 | T-2 | COVERED |
| AC-5.6 | T-2 | COVERED |
| AC-6.1 | T-8, T-10 | COVERED |
| AC-6.2 | T-2 | COVERED |
| AC-7.1 | T-9 | COVERED |
| AC-7.2 | T-9 | COVERED |
| AC-7.3 | T-9 | COVERED |
| AC-7.4 | T-9 | COVERED |
| AC-7.5 | T-4 | COVERED |
| UB-1 | T-8: existing hook rows with no record and under `committed`; AC-2.8's committed row | COVERED |
| UB-2 | T-2 | COVERED |
| UB-3 | T-2; `test_framework_installer_commands.py` in wave 1 | COVERED |
| UB-4 | T-8; `test_framework_root_agreement.py` | COVERED |
| UB-5 | T-2 | COVERED |
| UB-6 | T-9; `test_git_hooks_texts.py`, `test_run_checks.py` | COVERED |
| UB-7 | T-4 | COVERED |
| UB-8 | T-2, T-3 | COVERED |

NOT-TEST-READY (0 A, 1 B)
