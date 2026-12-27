# test-architect — tasks review, iteration 02 (delta 97c3187..30e7d7b)

## Iteration-01 A/B
- B1 (no `framework_installer/__init__.py`) — fixed: 1.5 builds the empty `__init__.py` "as `github_api/__init__.py`
  is" and lists it in `Files:`, which now names three files.

## Findings

No A or B finding.

## C
- C1 — 4.2 `test_release_report`. The oracle checks only that a mismatched entry is named. A `check_release` that
  names every entry passes 4.2. 5.1's `test_verify_statuses_distinct` (AC-10.2, `verify` reaching 0) catches that
  one wave later. Edit, 4.2: "... is named `release differs`, and an entry that equals its `ReleaseFile` is not
  named".
- C2 — 1.5 / 2.8 `CacheGit`. After the move of `--git-dir=<cache>`, 1.1's `test_names_only_on_stdin` runs against a
  wave-1 `CacheGit` over a cache path it is given. 2.8 adds the creation of `<git common dir>/framework-cache.git`.
  If 2.8 changes how a `CacheGit` is constructed, `test_framework_installer_git.py` breaks at the wave-2 green run,
  and no wave-2 task owns that file. Edit, 2.8: "the cache's creation, added beside 1.5's `CacheGit` constructor,
  which stays unchanged".

## Delta checks
- Preamble rule. The engine and `layout.json` are loaded in the test body inside `pytest.MonkeyPatch.context()`
  (a classmethod context manager in the venv's `_pytest/monkeypatch.py`). This makes every new-module red an
  assertion-level `FAILED`. 5.2's `monkeypatch.setenv` is on an example test, not a `@given` test, so the rule
  allows it.
- 1.1's side-branch tag gives 2.4's `test_non_ancestor_tag_refused` and 5.1's `test_install_refuses_non_release`
  their input inside 1.1's file. 1.3's new example matches AC-8.2's second clause. In 1.2, the four modules that are
  rerun unchanged exist under `test/`.
- The design sentence (lock uses paths and checksums, planning reads `lock.Lock`) follows wave order 2 → 3 → 4, so no
  wave depends on a module of its own wave.
- Final. F.1 TEST comes before F.3 IMPL. F.1, F.2 and F.3 own disjoint files. F.2 names `test/e2e/e2e_installer.py`
  and the `e2e` job, which runs `python scripts/run_checks.py --group e2e`. F.1's helpers and
  `test_the_report_judges_the_forge_job` exist in `test/test_forge_suite_layout.py`. `config/toolchain.json`
  records `.github/workflows/ci.yml` as "the project's own", so F.3 is not a toolchain edit. Wave 1 no longer touches
  `ci.yml`.

## Coverage (criterion → TEST tasks whose `Validates:` name it)

| criterion | tasks | status |
|---|---|---|
| AC-1.1 | 2.3, 3.2, 5.1, 6.2 | COVERED |
| AC-1.2 | 2.3, 3.2, 5.1 | COVERED |
| AC-1.3 | 5.1 | COVERED |
| AC-1.4 | 5.1 | COVERED |
| AC-1.5 | 5.1 | COVERED |
| AC-1.6 | 5.1 | COVERED |
| AC-1.7 | 5.1 | COVERED |
| AC-2.1 | 3.1 | COVERED |
| AC-2.2 | 2.1, 2.2, 3.1 | COVERED |
| AC-2.3 | 2.1, 3.2, 5.1, F.2 | COVERED |
| AC-2.4 | 3.1 | COVERED |
| AC-3.1 | 1.1, 3.2 | COVERED |
| AC-3.2 | 2.4 | COVERED |
| AC-3.3 | 2.4 | COVERED |
| AC-3.4 | 1.1, 5.2 | COVERED |
| AC-3.5 | 2.2, 3.1, F.2 | COVERED |
| AC-4.1 | 6.1 | COVERED |
| AC-4.2 | 2.4 | COVERED |
| AC-4.3 | 6.1 | COVERED |
| AC-4.4 | 6.1 | COVERED |
| AC-4.5 | 4.1 | COVERED |
| AC-4.6 | 4.1 | COVERED |
| AC-4.7 | 6.1 | COVERED |
| AC-4.8 | 6.1 | COVERED |
| AC-5.1 | 6.1 | COVERED |
| AC-5.2 | 6.1 | COVERED |
| AC-5.3 | 3.3, 6.1 | COVERED |
| AC-5.4 | 6.1 | COVERED |
| AC-5.5 | 3.3, 6.1 | COVERED |
| AC-6.1 | 4.2 | COVERED |
| AC-6.2 | 5.1 | COVERED |
| AC-6.3 | 4.2 | COVERED |
| AC-6.4 | 4.2, 5.1 | COVERED |
| AC-6.5 | 5.1 | COVERED |
| AC-7.1 | 5.1 | COVERED |
| AC-7.2 | 5.1 | COVERED |
| AC-7.3 | 5.1 | COVERED |
| AC-8.1 | 1.2, 1.3 | COVERED |
| AC-8.2 | 1.3 | COVERED |
| AC-9.1 | 1.2 | COVERED |
| AC-9.2 | 1.2 | COVERED |
| AC-9.3 | 1.2 | COVERED |
| AC-9.4 | 1.2 | COVERED |
| AC-10.1 | 6.1 | COVERED |
| AC-10.2 | 5.1 | COVERED |
| AC-10.3 | 6.1 | COVERED |
| AC-11.1 | F.2 | COVERED |
| AC-11.2 | F.2 | COVERED |
| AC-11.3 | F.2 | COVERED |
| AC-11.4 | F.1 | COVERED |
| AC-11.5 | F.2 | COVERED |
| UB-1 | 1.1 | COVERED |
| UB-2 | 5.1 | COVERED |
| UB-3 | 1.2, 6.1 | COVERED |
| UB-4 | 5.1 | COVERED |

55 COVERED, 0 GAP. Each wave's tasks own disjoint files, and each IMPL task has a TEST task earlier in its wave.

CLEAN — TASKS-READY (55 COVERED, 0 GAP)
