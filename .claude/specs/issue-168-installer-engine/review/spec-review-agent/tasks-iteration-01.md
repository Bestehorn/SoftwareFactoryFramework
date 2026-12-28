# spec-review-agent — tasks review, iteration 01 (revision 5b8a97f)

### B1 — No task creates the package's `__init__.py`
Severity: B
Location: tasks.md § Wave 1, task 1.5 (`Files:`)
Defect: The engine is the package `src/payload/scripts/framework_installer/`, whose modules import each other as
`framework_installer.<module>` (design D4), but no task writes its `__init__.py`. Every existing sub-package of
`src/payload/scripts/` has one, and all of them are empty: `github_api/`, `github_api/commands/`,
`github_api/families/`, `gitlab_api/`, `gitlab_api/commands/` and `gitlab_api/families/`.
Material-because: regression. The CI `verify` job's `types` leg runs `mypy src --ignore-missing-imports`
(`scripts/run_checks.py` `CHECKS`), and `pyproject.toml` `[tool.mypy]` sets no `explicit_package_bases` and no
`mypy_path`. mypy takes a file's top-level package from "the highest `__init__.py`" above it (mypy docs, "Mapping file
paths to modules"). With none, it names each engine file by its bare stem (`errors`, `git`, ...), and an import of
`framework_installer.errors` then finds the same file under a second name ("Source file found twice under different
module names", the shape of stackoverflow.com/questions/78202688). That breaks D4's "mypy-clean" and CLAUDE.md's
"`mypy src` is clean with no override".
Proposed-edit: in 1.5, after "names on stdin." add "`__init__.py`: empty, the package marker that
`github_api/__init__.py` is." and add `src/payload/scripts/framework_installer/__init__.py` to its `Files:` (three
files).

### B2 — The `e2e` CI job and its test are in Wave 1, not in `## Final`
Severity: B
Location: tasks.md § Wave 1, tasks 1.4 and 1.8; § Final, F.1
Defect: `spec-phase-tasks.md` defines the final wave as "the script and the CI job that runs it". Here the `e2e` job,
the report's guard and `test/e2e/pytest.ini` land in Wave 1, and F.1 only refers back to "task 1.8".
Material-because: unmaintainable-by-rule `.claude/specs/_workflow/phases/spec-phase-tasks.md` ("The final wave"). It
also leaves every commit from Wave 1 to F.1 with a red `e2e` job:
- once `test/e2e/` exists, the installed `e2e_argv` returns `scripts/run_tests.py test/e2e -o addopts=`;
- `test/e2e/pytest.ini` collects only `e2e_*.py`, and none exists yet;
- `run_tests.py` `main` returns pytest's own status, and "no tests collected" is non-zero;
- 1.8 makes `report` fail on any `e2e` result other than `success`.
Proposed-edit:
- Move 1.4 and 1.8 under `## Final`, as `F.1 TEST` (1.4's text) and `F.3 IMPL: (for F.1)` (1.8's text).
- Renumber the current F.1 as `F.2 E2E`, and change its "(task 1.8)" to "(task F.3)".
- Rename the Wave 1 heading to "Git runner, update texts, project check".

The three Final tasks own disjoint files.

### C1 — Conductor note 2: the "errors.py only" sentence is false for `lock.py` and `planning.py`
Severity: C
Location: design.md § Components, the sentence after the table
Defect: `read_lock` refuses through `checked_path` (§ Lock and checksum file), task 3.4 parses the checksum file with
`parse_checksums` (D11), and `make_plan(lock, ...)` reads a `Lock`. The tasks already order these correctly: `paths`
and `checksums` in Wave 2, `lock` in Wave 3, `planning` in Wave 4. Only the sentence is wrong, and as written it
invites a second path check inside `lock.py`.
Proposed-edit: replace "They depend on `errors.py` only, so their tests need no git." with "None of them starts a
process or takes a git runner, so their tests need no git; `lock.py` uses `paths.checked_path` and
`checksums.parse_checksums`, and `planning.py` reads a `lock.Lock`." No task changes.

### C2 — The shared fixture builds no side-branch tag
Severity: C
Location: tasks.md § Wave 1, task 1.1 (`make_framework`)
Defect: Correctness Properties AC-1.6 and AC-4.2 test "the side-branch tag", in 5.1's `test_install_refuses_non_release`
and 2.4's `test_non_ancestor_tag_refused`. 1.1's `make_framework` does not create one, and no later task owns the
fixture file, so each of those modules would build its own.
Proposed-edit: in 1.1, after "and an `executable` row", add "and a release tag on a side commit that `main` does not
contain".

### C3 — Wave 1 does not rerun the text modules D14 protects
Severity: C
Location: tasks.md § Wave 1, task 1.2
Defect: 1.6 edits `prompts/update.txt` and both orchestrators under the constraints D14 sets for four existing text
modules, but no task adds them to the wave's runs. 1.1 does this for UB-1's modules, and 5.1 for UB-4's.
Proposed-edit: append to 1.2: "The wave's runs include `test/test_release_install_instructions.py`,
`test/test_framework_update_command_texts.py`, `test/test_framework_update_check_texts.py` and
`test/test_framework_settings_texts.py`, unchanged."

### C4 — 5.3 covers more than one behaviour
Severity: C
Location: tasks.md § Wave 5, task 5.3 (and 6.3)
Defect: 5.3 builds `install`, `verify`, `status`, the parser and the entry script in one call, and 6.3 builds `plan`
and `apply` together. All of them live in `commands.py`, so the only way to split them is another wave. Accepted as
written; no edit.

## Conductor notes

1. Holds. F.1 is the only task that writes `test/e2e/e2e_installer.py`. The design's mapping sends AC-11.1, AC-11.2,
   AC-11.3 and AC-11.5 to that file's tests alone, and the phase template's own final task is an `E2E` task. A
   separate TEST task would own the same file. After B2's edit this applies to F.2.
2. Holds. The task order already follows the real imports; the design sentence is restated in C1.

All the other checks pass:
- waves: no file is shared within a wave, and every cross-wave dependency points to an earlier wave;
- test-first: every IMPL names a preceding TEST in its wave;
- traceability: every AC-n.m and UB-n is in at least one TEST or E2E `Validates:`, and every task names `Files:` and
  `Validates:`;
- fidelity: every module, test function, text edit and job of the design's mapping has a task;
- `.github/workflows/ci.yml` is not a toolchain file: `config/toolchain.json` `not_installed` says it is "the
  project's own".

NOT-CLEAN (0 A, 2 B)
