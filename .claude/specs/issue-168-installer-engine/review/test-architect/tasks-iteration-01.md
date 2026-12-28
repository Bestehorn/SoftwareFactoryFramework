# test-architect — tasks review, iteration 01 (5b8a97f)

## Findings

### B1 — The `framework_installer` package has no `__init__.py`, so `mypy src` maps its files twice
Severity: B
Location: tasks.md § Wave 1, task 1.5
Defect: No task creates `src/payload/scripts/framework_installer/__init__.py`. Every package under
`src/payload/scripts/` holds one (`github_api/`, `gitlab_api/` and their `commands/`, `families/`, all empty). mypy
names a file from "the location of the highest `__init__.py[i]`" (mypy docs, "Mapping file paths to modules"), so
`mypy src` names `framework_installer/errors.py` `errors`. `git.py`'s absolute import reaches the same file as
`framework_installer.errors` through the `src/payload/scripts` base, and mypy then stops with "Source file found twice
under different module names" (python/mypy#10172).
Material-because: regression: the `types` entry of `CHECKS` (`mypy src`) goes red, which breaks CLAUDE.md's "`mypy
src` is clean with no override" and D4's "mypy-clean".
Proposed-edit: in 1.5, before "`errors.py`:", insert "`__init__.py`, empty, as `github_api/__init__.py` is;" and add
`src/payload/scripts/framework_installer/__init__.py` to its `Files:` (three files).

## C
- C1 — Preamble / 1.1 `load_installer()`. Tests of a module their own wave builds (1.1, 2.1–2.3, 3.1–3.3, 4.1, 4.2,
  5.1, 5.2, and 6.2 for `layout.json`) go red because the module or file is missing. `red_for_right_reason.py`
  accepts that only as a `FAILED …::` line. It refuses it at collection ("collection/import error dominates") and as
  a fixture setup ERROR with no assertion. A `@given` test also cannot take `monkeypatch`: the `function_scoped_fixture`
  health check refuses it (docstring of `test/test_github_api_call_properties.py`). Edit, preamble: "Each test calls
  `load_installer()` in its own body, inside `pytest.MonkeyPatch.context()`. It never loads at module level, in a
  fixture, or through a `monkeypatch` argument of a `@given` test."
- C2 — 4.4 builds `check_release` (AC-6.4), but 4.2 tests only `check_offline`, and neither lists AC-6.4. The first
  test that reaches it is 5.1's `test_verify_online_names_release_mismatch`. Edit: 4.2 gains `test_release_report`
  ("an entry whose source path or digest is not the given `ReleaseFile`'s is named `release differs`"), and AC-6.4
  joins the `Validates:` of 4.2 and 4.4.
- C3 — 1.3 does not test AC-8.2's success-with-listed-paths clause. Edit, `test_framework_verify_outcomes`: add "a
  stub that prints a `left to merge` line and exits 0 gives a PASS".
- C4 — 1.5 builds `CacheGit`'s `cat-file --batch`, but `--git-dir=<cache>` is in 2.8, so in wave 1 the object read
  names no repository. § Security "The cache" requires `--git-dir` to be explicit (`safe.bareRepository`). Edit: move
  "`--git-dir=<cache>`" from 2.8 into 1.5's object read.
- C5 — 2.4 `test_non_ancestor_tag_refused` and 5.1 `test_install_refuses_non_release` need "the side-branch tag",
  but 1.1's `make_framework` does not describe one, so 2.4's author would have to edit a fixtures file that 2.4 does
  not own. Edit, 1.1: "`make_framework(tmp_path, releases)` … and one release tagged on a side commit that is not on
  `main`".
- C6 — 5.3 (three verbs, the CLI and the entry script, for 18 criteria) and 6.3 (two verbs) carry more than "one
  behaviour" (spec-phase-tasks.md § Size). Their files fit the three-file limit. This is a risk, not a gate.

## D
- D1 — 1.8: "`test/e2e/pytest.ini`, a `[pytest]` section holding `python_files = e2e_*.py`", as `test/forge/pytest.ini`.

## Conductor notes
- **Requirement 11 in F.1 only: OK.** AC-11.1, AC-11.2, AC-11.3 and AC-11.5 describe what the script under
  `test/e2e/` does, so F.1 is both the deliverable and its test, and no IMPL task can come before it. The design maps
  those four criteria only to functions of `e2e_installer.py`, and each function's oracle (§ Correctness Properties
  AC-11.x) can fail. F.1 has no red capture. Its proof is its green run in the `e2e` job, which the installed
  `e2e_argv` reaches (`scripts/run_tests.py test/e2e -o addopts=`, `scripts/run_checks.py`) and
  `test/e2e/pytest.ini` collects. AC-11.4 is covered by 1.4.
- **Red for the right reason.** No TEST task needs a module of a later wave, so each wave can go green on its own
  IMPL tasks. These tasks fail in the test body against a module or file that already exists: 1.2 (prompt texts),
  1.3 (`CHECKS` through `_load()`), 1.4 (`job_named` asserts on the missing `e2e` job and the extended `needs`), 2.4
  (`git.py` from 1.5) and 6.1 (wave 5's argparse rejects `plan`/`apply` with exit 2, against the expected 22 or 0).
  The new-module tasks listed in C1 are red on a missing module. No task stubs those modules, so the red is an
  assertion only if the conductor adds stubs. Without stubs, C1 keeps the red acceptable to the judge. 3.1's
  `.gitignore` probes and 1.2's UB-3 and Part 7 rows pass before and after IMPL. They are guards.

## Coverage (criterion → TEST tasks whose `Validates:` name it)

| criterion | tasks | status |
|---|---|---|
| AC-1.1 | 2.3, 3.2, 5.1, 6.2 | OK |
| AC-1.2 | 2.3, 3.2, 5.1 | OK |
| AC-1.3 | 5.1 | OK |
| AC-1.4 | 5.1 | OK |
| AC-1.5 | 5.1 | OK |
| AC-1.6 | 5.1 | OK |
| AC-1.7 | 5.1 | OK |
| AC-2.1 | 3.1 | OK |
| AC-2.2 | 2.1, 2.2, 3.1 | OK |
| AC-2.3 | 2.1, 3.2, 5.1, F.1 | OK |
| AC-2.4 | 3.1 | OK |
| AC-3.1 | 1.1, 3.2 | OK |
| AC-3.2 | 2.4 | OK |
| AC-3.3 | 2.4 | OK |
| AC-3.4 | 1.1, 5.2 | OK |
| AC-3.5 | 2.2, 3.1, F.1 | OK |
| AC-4.1 | 6.1 | OK |
| AC-4.2 | 2.4 | OK |
| AC-4.3 | 6.1 | OK |
| AC-4.4 | 6.1 | OK |
| AC-4.5 | 4.1 | OK |
| AC-4.6 | 4.1 | OK |
| AC-4.7 | 6.1 | OK |
| AC-4.8 | 6.1 | OK |
| AC-5.1 | 6.1 | OK |
| AC-5.2 | 6.1 | OK |
| AC-5.3 | 3.3, 6.1 | OK |
| AC-5.4 | 6.1 | OK |
| AC-5.5 | 3.3, 6.1 | OK |
| AC-6.1 | 4.2 | OK |
| AC-6.2 | 5.1 | OK |
| AC-6.3 | 4.2 | OK |
| AC-6.4 | 5.1 | OK |
| AC-6.5 | 5.1 | OK |
| AC-7.1 | 5.1 | OK |
| AC-7.2 | 5.1 | OK |
| AC-7.3 | 5.1 | OK |
| AC-8.1 | 1.2, 1.3 | OK |
| AC-8.2 | 1.3 | OK |
| AC-9.1 | 1.2 | OK |
| AC-9.2 | 1.2 | OK |
| AC-9.3 | 1.2 | OK |
| AC-9.4 | 1.2 | OK |
| AC-10.1 | 6.1 | OK |
| AC-10.2 | 5.1 | OK |
| AC-10.3 | 6.1 | OK |
| AC-11.1 | F.1 | OK |
| AC-11.2 | F.1 | OK |
| AC-11.3 | F.1 | OK |
| AC-11.4 | 1.4 | OK |
| AC-11.5 | F.1 | OK |
| UB-1 | 1.1 | OK |
| UB-2 | 5.1 | OK |
| UB-3 | 1.2, 6.1 | OK |
| UB-4 | 5.1 | OK |

55 OK, 0 GAP. Waves own disjoint files. Every IMPL task has a TEST task earlier in its wave. Final names
`test/e2e/e2e_installer.py` and the `e2e` job.

NOT-CLEAN (0 A, 1 B) — NOT-TASKS-READY
