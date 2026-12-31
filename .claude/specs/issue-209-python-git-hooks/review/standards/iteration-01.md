# Standards review — iteration 01 (whole artefact) — issue #209

### S-B1 — The gate looks the hook interpreter up on PATH outside the one resolver
Severity: B
Location: design.md § C4, the interpreter-check paragraph (AC-3.5, AC-3.6)
Defect: The gate calls `which(lib._interpreter_lookup_name(...))` and `lib.is_store_alias` itself. That re-implements the per-name step of `hooklib.hook_interpreter` and breaks the invariant that `src/hooks/tests/test_dispatcher.py` `test_only_the_resolver_looks_an_interpreter_up` pins (issue #96 AC-3.1: "no hook module looks an interpreter name up on PATH outside `hooklib.hook_interpreter`"). The module-level `which = shutil.which` seam passes that test only because `_WhichCallFinder` recognises `shutil.which(...)` calls and names bound by `from shutil import which`, and does not recognise an assigned alias.
Material-because: regression. The test stays green while the invariant it pins is broken, and existing functionality (the PATH lookup and the Store-alias judgement) is duplicated.
Proposed-edit: Replace the paragraph from "The interpreter check runs `which(...)`" through "The module-level `which = shutil.which` is the seam the tests use." with: "The interpreter check asks the one resolver, `lib.hook_interpreter(which=which, names=(GIT_HOOK_INTERPRETER,))`. `hooklib.hook_interpreter` gains a keyword `names` whose default is `HOOK_INTERPRETERS`, so every existing caller is unchanged. The interpreter is usable when the call returns. On `lib.HookInterpreterNotFoundError`, the message describes `error.details[GIT_HOOK_INTERPRETER]` with `lib._describe_resolution` (`# noqa: SLF001`): `GIT HOOKS CANNOT RUN: …`. The module-level `which = shutil.which` is passed to the resolver and never called, and it stays the tests' seam." Add `src/hooks/tests/test_hook_interpreter.py` (the `names` keyword) to "Existing tests that change".

### S-B2 — `resolves` names `os.path.normcase`
Severity: B
Location: design.md § C2, `resolves(*, top, value)` (AC-1.3, AC-2.1)
Defect: The comparison runs "through `os.path.normcase`". `tech-stack.md` names "pathlib (not os.path)" and `coding-standards.md` rule 8 asks for "`pathlib.Path` for filesystem". `pathlib` already compares Windows paths without regard to case: docs.python.org pathlib, General properties, gives `PureWindowsPath('foo') == PureWindowsPath('FOO')` as True, and Python 3.14.2 here prints `True` for `PureWindowsPath('C:/x/.githooks') == PureWindowsPath('c:/X/.GITHOOKS')` and `False` for the POSIX case. No module under `src/` calls `os.path.normcase`.
Material-because: unmaintainable-by-rule tech-stack.md
Proposed-edit: Replace "Otherwise it compares `(top / value).resolve()` with `(top / ".githooks").resolve()` through `os.path.normcase`." with "Otherwise it is `(top / value).resolve() == (top / ".githooks").resolve()`, a `Path` comparison that ignores case on Windows (docs.python.org pathlib, General properties)."

### S-C1 — Python under `templates/`: rules 2 and 3 of `file-organization.md` disagree, and the design cites only rule 3
Severity: C
Location: design.md § Deviations flagged, item 1
Defect: `file-organization.md` rule 2 places "git hooks … shipped verbatim" in `templates/`, and rule 3 says `templates/` holds "no Python". The design says the hooks "go against rule 3" and relies on `test/test_layout.py` `test_python_lives_only_in_src_test_and_scripts` matching only a `.py` suffix. Rule 3's text is not limited to a suffix.
Proposed-edit: Restate item 1 as: "Python git hooks under `templates/githooks/`. `file-organization.md` rule 2 places git hooks in `templates/`, and rule 3 keeps Python out of it. AC-3.1 follows rule 2, and the decision log records that reading." Add the Residual "The wording of `file-organization.md` rule 3 for extensionless hook programs: a findings-ledger row." (The rule file is outside this change.)

### S-C2 — The git-runner Strategy has no named type
Severity: C
Location: design.md § C2, "A git runner (Strategy)"
Defect: "Any object with `run(*, step, arguments)` … serves" names no abstraction. `coding-standards.md` rule 9 asks for abstractions, and the payload names its structural seams as `typing.Protocol` classes (`merge_steward.HostAPI`, `github_api/commands/_search_contract.TextReader`). `enable`'s `git` parameter also needs a type for `mypy src` with no override (`test/test_mypy_baseline.py`).
Proposed-edit: "A git runner (Strategy): the `GitRunner(Protocol)`, whose `run(*, step: str, arguments: Sequence[str])` returns a `GitAnswer(Protocol)` with `returncode`, `output` (bytes) and `errors` (text). `LocalGit` and `framework_installer.git.ProjectGit` satisfy it structurally."

### S-C3 — `LocalGit` keeps the GIT_DIR-style variables that the payload's other git children drop
Severity: C
Location: design.md § C2, the default runner `LocalGit`
Defect: "It gets the process environment." The payload's other git children drop `framework_settings.GIT_LOCAL_ENV`: `install_mode._is_tracked` through `framework_settings.isolated_git_env()`, `IsolatedGit` through `listing_env()`, and `merge_steward` ("without any inherited `GIT_DIR`-style variable, so a parent git process cannot redirect it"). An inherited `GIT_DIR` would send the one local write to another repository, and an inherited `GIT_CONFIG_PARAMETERS` adds a command-scope value that outranks the local one.
Proposed-edit: "Its environment is the process environment without the names of `framework_settings.GIT_LOCAL_ENV` (a copy of that tuple) and without the `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` pairs. `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` pass through."

### S-D1 — Call forms written with positional arguments
Severity: D
Location: design.md § C3 `InstallerError(message, details)`; § C2 `LocalGit(root)`; § C4 `lib._git([...], ctx.project_dir)`
Defect: `coding-standards.md` rule 4 asks for named parameters at call sites. The engine writes `InstallerError(message=error.message, details=error.details)` (`framework_installer/commands.py`, `project.py`).
Proposed-edit: Write `InstallerError(message=error.message, details=error.details)`, `LocalGit(root=root)` and `lib._git(args=["rev-parse", "--show-toplevel"], cwd=ctx.project_dir)`.

Counts: A 0, B 2, C 3, D 1.

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
