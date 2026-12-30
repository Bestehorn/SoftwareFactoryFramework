# Spec review, lane spec-review, iteration 03 (DELTA, issue #180, tier M)

Reviewed: the diff ce02d58..8ffcafa of `requirements.md` and `design.md`, DL-013, the brief. Both files are under their
tier-M caps and unchanged since 8ffcafa. The revision adds no line number and no measurement.

## Iteration-02 findings

- **B1 RESOLVED.** The Part 4 row writes `"bandit[toml]"`, the SKIP reason ends `-m pip install "<package>"`, and
  `test_a_missing_tool_names_its_pip_command` is parametrized over the five modules of `run_checks.py`
  `CONSOLE_SCRIPTS` (ruff, mypy, bandit, detect_secrets.pre_commit_hook, pytest) and asserts the quoted `"bandit[toml]"`.
- **C1 RESOLVED.** D4 quotes mypy's command-line reference, which reads "In particular, `--exclude` does not affect
  mypy's discovery of files via import following" (mypy.readthedocs.io, `--exclude`). Residuals carry "by mypy, a
  hidden module the target imports (DL-013)".
- **C2 RESOLVED, by the other branch.** D2 now leaves an operator-hidden tracked file out of the secret scan, and D5's
  row now names the list as "tracked files not named .secrets.baseline, no hidden path or file below one". That is the
  Glossary's "Target's source" for the secret scan. D2, D5 and the Glossary now agree.

## The brief's questions

- **Restated AC-2.3 against D4's mypy sentence: consistent.** AC-2.3 now limits what a check is run on. mypy runs on
  `src` with one `--exclude=^<h>/?$` for each path of H((`src`,)), and the module it reaches by import following is
  covered by the residual "Judged otherwise: by mypy". So the spec keeps "run on" and "judge" apart: AC-2.3 uses the
  first, the residual the second. The AC-2.3 tests (the exclude test, the D2 property, the E2E's ruff output) check what
  a check is run on, so each one can fail.
- **D2's secret-scan change against the Glossary and AC-2.3: consistent.** Framework files (Python files that are
  hidden paths or below one) are a subset of what the list now leaves out, so the secret scan is run on no framework
  file (AC-2.3). The non-Python hidden tracked files it also leaves out are outside the Glossary's target's source, so
  AC-2.1 is not narrowed. Residuals record the effect: "no secret scan reads a hidden tracked file". Only an operator's
  own anchored entry can name a tracked path. Rule 8 writes a directory entry only for "a directory setup creates whole"
  (`prompts/setup-claude.txt`, the entry rule), and its copies are "untracked only".
- **Other delta sites: no A/B defect.**
  - D3's non-empty `.bandit` `exclude`: bandit `manager.py` `discover_files` appends every `-x` element, and
    `_is_file_included` drops a path when `any(x in path ...)`, which holds for `""`.
  - D5's exit-3 mapping per command: checked against `run_check`'s `code = code or command_code` and
    `CallRecorder.scripted_exits`.
  - The E2E's `KeywordDetector` secret and its version bound.
  - `run_tests.py`'s logger: `logging.lastResort` is a stderr handler at WARNING level with no formatter.

## New findings

### C1 — The detect-secrets list's "file below a hidden path" case has no test
Severity: C
Location: design.md § Test plan, `test_target_halves_exclude_every_hidden_path_under_their_paths`; § D5, `detect-secrets` row
Defect: the test only asserts that "a hidden path among the stubbed tracked files is not in the detect-secrets list".
`git ls-files` lists files, never directories. So the tracked files a hidden directory entry leaves out are the files
below it. An implementation that keeps every file whose own path is not in the hidden paths, without checking its parent
directories, passes this test and scans those files, against D5's "no hidden path or file below one".
Proposed-edit: "a hidden file, and a file below a hidden directory, among the stubbed tracked files are not in the
detect-secrets list".

### D1 — Requirement 3's user story still promises what D4 now says mypy does not keep
Severity: D
Location: requirements.md § Requirement 3, user story
Defect: "and the target's profile never fails one" contradicts D4's new sentence, under which mypy reports a hidden
module the target imports under the target's configuration (DL-013).
Proposed-edit: "so that a local edit to one is caught and the target's profile never fails one outside the cases
Residuals name".

### D2 — D4's import-following sentence holds only under mypy's default `follow_imports`
Severity: D
Location: design.md § D4, mypy bullet, last sentence
Defect: "mypy still follows a target module's import into a hidden module and reports its errors there" is stated with
no condition. Under a target's `follow_imports = silent` mypy reports nothing, and under `skip` it does not follow the
import (mypy config-file reference, `follow_imports`, default `normal`).
Proposed-edit: begin the sentence "Where the target leaves `follow_imports` at mypy's default `normal`, mypy still
follows ...".

### D3 — D2 calls a tracked hidden non-Python file a framework file
Severity: D
Location: design.md § D2, the paragraph after the reader's bullets
Defect: "that file is judged as a framework file" also covers a non-Python tracked file. The Glossary's framework file
is a Python file, and no check judges a non-Python hidden tracked file.
Proposed-edit: "where it names a tracked file, a Python one is judged as a framework file, and the secret scan, whose
list is the target's source, leaves out either".

Verdict: READY — CLEAN (0 A, 0 B)
