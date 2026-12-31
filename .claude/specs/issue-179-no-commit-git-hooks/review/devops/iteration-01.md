# Design review — devops lane — iteration 01 (issue #179, commit 3e8301c)

No CDK or AWS resource is touched; nothing to synth or diff.
The e2e wiring has no finding: the `installer-e2e` job and `pytest.ini` collect `e2e_no_commit_git_hooks.py` on both OSes, the system and global config are isolated in child mappings, every child is bounded by the precedent's `run_child`, and no step needs a person.

### B1 — The no-commit push runs CI's `tests` group on the host: `pytest -n auto`, and the hook suite holding no slot
Severity: B
Location: requirements.md § Glossary "Full checks", AC-4.1, AC-4.4; design.md § C3 "pre-push" steps 4 to 6, § Deviations flagged 5, § Operability "Cost"
Defect: `run_checks.py` with no argument runs the `tests` group. Its `pytest` row (`no_commit_inventory`, `pytest_argv`) is `run_tests.py --workers auto`, which `build_command` turns into `-n auto` because Rule 8's Part 4 row installs `pytest-xdist` into `venv/`. Its `hook-suite` row is `python -m pytest <root>/.claude/hooks/tests`, which runs outside any suite slot (run_checks.py never takes one). So every no-commit push, from every worktree, starts a suite with one worker per vCPU and a second suite that holds no slot, and Deviation 5's "`run_tests.py`'s host-wide suite slot bounds it" is false for both.
Material-because: unmaintainable-by-rule `ci-owns-the-test-suite.md`: "Never `pytest -n auto` locally", and "no suite or synth started outside `run_tests.py` / `suite_semaphore.py run`". This change triggers the measured host-exhaustion incident behind that rule on every push. The findings-ledger row "run_checks tests workers" already records the `--workers auto` row as open.
Proposed-edit: Glossary: "**Full checks** — `<framework root>/scripts/run_checks.py --group lint --group types --group security`, then `<framework root>/scripts/run_tests.py` with no argument (bounded local workers, one host-wide suite slot). Both are run by the framework root's venv `python`, both always run, and they pass when both exit 0." AC-4.4: "... or the framework root holds no `scripts/run_checks.py` or no `scripts/run_tests.py`, THEN ...". C3 step 4: "`checks`, and `runner = root / "scripts" / "run_tests.py"`; one that is not a file raises `MissingChecksError` naming it." Step 5: "prints `LINE_FULL_CHECKS`, then runs `(python, checks, "--group", "lint", "--group", "types", "--group", "security")` and `(python, runner)`." Step 6: "A non-zero status from either raises `ChecksBlockedError`." Deviation 5 ends: "the suite runs with `run_tests.py`'s bounded workers in one host-wide slot, never with `--workers auto`." Testing Strategy, e2e: "`target/scripts/run_tests.py` is a stand-in too; `calls.log` holds the `run_checks.py` call with the three groups and one `run_tests.py` call."

### B2 — The rollback leaves already set-up clones on the framework hooks, and restores a replaced global or system value at local scope
Severity: B
Location: design.md § Operability "Rollback"
Defect: After a revert, `setup_hooks.py` behaves as it does today on a no-commit install: `enable` returns `skipped`, the command line prints `LINE_NO_COMMIT` ("left untouched"), and `--session-start` exits 3. So "keeps its copies ... until the setup step runs again" never ends: the absolute local value still names `<common>/framework-hooks`, and its copies still run the full checks on every push. Separately, `git config --local core.hooksPath <value>` for a record whose scope is `global` or `system` writes a local value that never existed, because the effective value was not local. That local value then outranks any later change at the original scope.
Material-because: wrong-behaviour — an operator who follows the stated rollback keeps the reverted behaviour in every clone already set up.
Proposed-edit: replace the bullet with: "**Rollback.** Revert the PR. The reverted setup step leaves a no-commit install untouched, so the operator cleans each clone that is already set up, from the work tree's top (`gate_tdd` refuses an agent's `core.hooksPath` write, UB-7). First, delete `<git common dir>/framework-hooks/`: while both copies exist, a session-start repair of the unreverted release writes the value back (AC-5.2). Then, where the chain record's scope is `local`, run `git config --local core.hooksPath <its value>`; otherwise run `git config --local --unset core.hooksPath`. Last, delete `<git common dir>/framework-hooks-chain.json`."

### C1 — The no-commit missing-python remedy is the committed install's
Severity: C
Location: design.md § C3 "pre-push" step 3
Defect: `MESSAGE_VENV_REMEDY` (`python -m venv venv && pip install -e '.[dev]'`) installs from a `pyproject.toml` that a no-commit install never writes. Rule 8's Part 4 row installs the tools by name instead, and `run_tests.py` `missing_pytest_message(no_commit=True)` already makes the same distinction.
Proposed-edit: step 3: "... raised with `MESSAGE_NO_PYTHON` and, in the no-commit branch, the remedy `Create the venv: python -m venv venv, then <venv python> -m pip install ruff mypy "bandit[toml]" detect-secrets pytest pytest-xdist (prompts/setup-claude.txt Rule 8, Part 4)`."

### C2 — "As git" for a non-executable chained hook drops git's hint
Severity: C
Location: requirements.md AC-2.4; design.md § C2 step 3
Defect: git prints a hint when it ignores a hook (git-config `advice.ignoredHook`: "Shown when a hook is ignored because the hook is not set as executable"). The framework hook prints nothing, so a target hook that has lost its execute bit stops running without any notice.
Proposed-edit: C2 step 3: "git ignores such a hook with a hint (`advice.ignoredHook`); this program chains nothing and prints nothing." Printing the hint is a Residual.

### C3 — Concurrent pushes from linked worktrees share one `reports/` (Residual)
Severity: C
Location: design.md § Residuals
Defect: From a linked worktree the framework root is the main checkout. Concurrent no-commit pushes therefore copy their baselines to, and scan against, the same `<root>/reports/secrets.baseline` (`run_checks.py` `BASELINE_COPY`), and they overwrite each other's `junit.xml` and `bandit.txt`. The code is #180's and frozen by UB-6.
Proposed-edit: add to Residuals: "Concurrent no-commit pushes from linked worktrees share `<framework root>/reports/`, the secret scan's baseline copy included: a findings-ledger row."

### C4 — A no-commit push can outlast an agent's foreground call (Residual)
Severity: C
Location: design.md § Operability "Cost"
Defect: The push now lasts as long as the full checks. On top of that, it waits for a suite slot with no timeout (`suite_semaphore.py` WAITING), while an agent's foreground Bash call ends at 600 s.
Proposed-edit: add to Residuals: "A no-commit push runs as long as the full checks and may wait for a suite slot; that an agent pushes as a background task, collected with `wait_for.py` (`parallel-by-default.md`), is a findings-ledger row."

NOT-CLEAN (0 A, 2 B)
