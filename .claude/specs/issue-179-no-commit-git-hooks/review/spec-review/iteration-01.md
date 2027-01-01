# Spec review — issue #179, design iteration 01, lane spec-review (3e8301c)

### A1 — The Windows interpreter lookup runs a program from the target's work tree
Severity: A
Location: requirements.md § AC-2.5; design.md § C2 step 4, § Security Considerations "The chained hook gains no trust"
Defect: `shutil.which` on Windows searches the current directory first (docs.python.org 3.9: "the current directory is always prepended to the path"; 3.12+: unless `NoDefaultCurrentDirectoryInExePath` is set) and tries every `PATHEXT` extension, and a hook runs from the work tree's top (githooks DESCRIPTION), so a tracked `sh.cmd` or `python.exe` at the target's top runs at every commit and push; Git for Windows `path_lookup(interpr, 1)` (`compat/mingw.c`) searches only the `PATH` directories, `.exe` only, so "as `path_lookup` looks it up" is false.
Material-because: security — a file of any checked-out branch becomes code the framework hook executes, which git never does.
Proposed-edit: AC-2.5: "The interpreter is found as Git for Windows `path_lookup(name, 1)` finds it: the first `<directory>\<name>.exe` (`<directory>\<name>` where the name ends in `.exe`) in the directories of `PATH`, in order, never in the working directory, and is given ...". C2 step 4: "this program finds it the same way, through `which`, a module-level seam bound to that PATH-only lookup, not to `shutil.which`". Security: "a name looked up in the `PATH` directories only, `.exe` only, as `path_lookup` looks it up". AC-2.5 rows gain: given a `PATH` of one directory, a `sh.exe` there is found; a `sh.cmd` there and a `sh.exe` in the working directory are not.

### B1 — A failed write leaves a chain record of a value nothing replaced
Severity: B
Location: requirements.md § AC-1.2, AC-1.4, AC-5.2, AC-5.3; design.md § C4 steps 3.3-3.4, § C5 step 3.3
Defect: The record is written from the effective value before the local write; where that value has the `worktree` scope (AC-1.4's own row) the write replaces the local value, the read-back fails, and the shared record holds the worktree value, so the main checkout chains another worktree's directory and the overwritten local value is recorded nowhere (Operability's rollback restores the wrong value).
Material-because: ask AC-2 — the main checkout's hook then runs a hook git would not run there without the framework; data-loss of the operator's local `core.hooksPath`.
Proposed-edit: AC-1.4: "IF the effective value before the write has the scope `worktree`, or the value read back does not resolve to the framework hook directory, THEN the setup step SHALL exit 1, naming that value and its scope; in the first case it SHALL write neither the chain record nor the local value." AC-5.3 likewise for the repair. C4 step 3.3 and C5 step 3.3 begin: "When `before.scope` is `worktree`, raise `NotEffectiveError` naming it, before `write_chain`." The AC-1.4 row also asserts the config bytes and the record unchanged.

### B2 — A chained hook without a `#!` line fails where git runs it
Severity: B
Location: design.md § C2 step 4 "Not Windows"; requirements.md § AC-2.1
Defect: git's `start_command` (`run-command.c`) retries an `execve` that fails with `ENOEXEC` as `SHELL_PATH <hook> <args>`, so git runs an executable hook with no `#!` line through `sh`; C2 starts `[hook, *arguments]` only, `subprocess.run` raises `OSError`, `ChildStartError` exits 1, and every commit or push is refused.
Material-because: ask AC-2 — the framework hook does not run the hook git would have run and exits non-zero where that hook exits 0.
Proposed-edit: C2 step 4: "Not Windows: `[hook, *arguments]`; when that start raises `OSError` with `errno.ENOEXEC`, `["/bin/sh", str(hook), *arguments]`, as git's `start_command` retries with `SHELL_PATH`." AC-2.1 rows gain: where `os.name != "nt"`, an executable stub with no `#!` line is chained through `sh`.

### C1 — From a linked worktree the full checks skip the target's suite
Severity: C
Location: requirements.md § AC-6.1; design.md § Residuals
Defect: With no root record `run_checks.py` resolves its framework files against the working directory (`framework_roots`, `UNCONFIGURED_ROOT`); a linked worktree holds no hidden install, so `runnable` SKIPs `tests/pytest` (`scripts/run_tests.py not found`) and the run exits 0. The AC-6.1 rows use a stand-in and cannot see it.
Proposed-edit: AC-6.1: "They SHALL chain, and start the full checks of the clone's framework root, as they do in the main checkout, ...". Residuals: "From a linked worktree with no root record the full checks SKIP the suite: #178."

### C2 — The local full checks run the suite at one worker per vCPU
Severity: C
Location: design.md § Deviations flagged 5, § Residuals
Defect: Both inventories bind `tests/pytest` to `pytest_argv` (`--workers auto`), so every no-commit push runs `pytest -n auto` locally, which `ci-owns-the-test-suite.md` reserves for CI; the suite slot bounds the number of suites, not their workers.
Proposed-edit: Deviation 5 appends "each at `--workers auto` (`run_checks.py` `pytest_argv`)"; Residuals: "the full checks' `tests/pytest` entry runs `--workers auto` on a local run: a findings-ledger row against `run_checks.py`."

### C3 — Requirement 3 does not say whether the full checks are "the hook program"
Severity: C
Location: requirements.md § AC-3.2, AC-3.3
Defect: The push's child `run_checks.py` writes `reports/` under the framework root, the work tree's top without a root record (Rule 8 excludes `/reports/`), and copies the target's `.secrets.baseline` (DL-006); read whole, "SHALL write no file in the work tree" and "no framework hook SHALL read `.secrets.baseline`" are false.
Proposed-edit: AC-3.2: "the hook program itself SHALL write no file in the work tree. What a chained hook writes is the target's own; the full checks write under the framework root's `reports/`." AC-3.3: "the hook program itself SHALL read no `.secrets.baseline`, and no framework hook SHALL fail because the work tree holds none."

### C4 — A malformed install-mode record now stops a committed install's hooks
Severity: C
Location: requirements.md § AC-2.6, UB-1, Glossary "No-commit install"
Defect: By the glossary a malformed record is not no-commit, so UB-1 promises #209's behaviour (no install-mode read), while AC-2.6 and C1 exit 1 on it.
Proposed-edit: UB-1: "WHILE the install-mode record is absent or holds `committed`, ..."; Deviations: "a malformed install-mode record now makes every hook exit 1, as `setup_hooks.py` and `run_checks.py` already refuse it."

### C5 — Deviation 2 misses a caller
Severity: C
Location: design.md § Deviations flagged 2
Defect: `prompts/update.txt` step 3 runs `python <staging>/src/payload/scripts/setup_hooks.py` without `--hook-source`; on a no-commit install it now exits 1, not 0.
Proposed-edit: "The callers are Rule 8, which C7 rewrites, the gate, whose handling of 0 and 1 already fits, and `prompts/update.txt` step 3, whose no-commit run is #183's."

### D1 — Texts left stale
Severity: D
Location: design.md § C4 module docstring, § C5
Defect: USAGE's "on a no-commit install it writes nothing and says so" and FILES' "leaves core.hooksPath untouched at every scope" stay; `INTERPRETER_LINE` says "the tracked hooks" where none are tracked.
Proposed-edit: C4: "and the USAGE and FILES sentences saying a no-commit install is left untouched are restated"; `INTERPRETER_LINE`: "the git hooks start with".

### D2 — "Listing" names two commands
Severity: D
Location: design.md § Testing Strategy, row `test_setup_sets_the_absolute_value_and_writes_nothing_in_the_tree`
Defect: Correctness Properties define a listing as `--show-scope --get-all`; the e2e calls step 2's `git config --get` one.
Proposed-edit: "Every value step 2 reads is `<common>/framework-hooks`."

NOT-READY — NOT-CLEAN (1 A, 2 B)
