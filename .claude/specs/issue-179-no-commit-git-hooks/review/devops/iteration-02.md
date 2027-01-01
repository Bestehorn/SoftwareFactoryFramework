# Design review — devops lane — iteration 02 (issue #179, commit b50df4b, delta from 48b6db1)

No CDK or AWS resource is touched; nothing to synth or diff.

Iteration 01, resolved:

- B1: requirements.md Glossary "Full checks", AC-4.2 to AC-4.4; design.md C3 "pre-push" steps 4 to 6 and its line
  table, Deviation 5, the e2e world and push row, and the AC-4.1 to AC-4.5 rows. `run_tests.py` `needs_slot([])` is
  True, so the no-argument run holds a host-wide slot, and `--workers` defaults to `local` (`local_workers`). The
  committed outage path already runs the same `(python, runner)` (`PrePushHook.run_suite`). The replaced no-commit
  `tests/pytest` row was `run_tests.py --workers auto --coverage --junit` (`run_checks.pytest_argv`). `--coverage` is a
  no-op in the no-commit mode (`build_command`), and `run_checks.py` passes a check only on 0 (`Result`), so the pass
  rule stays the same.
- B2: design.md § Operability "Rollback" holds the iteration-01 edit verbatim.
- C1: C3 step 3 `MESSAGE_NO_COMMIT_VENV_REMEDY` matches Rule 8's Part 4 row. C3 and C4: the Residuals' first bullet.
  C2 was not applied (`review-latest.md`), and this pass does not raise it again.

Delta, no finding:

- The e2e stays hermetic. The recorder (`git_hook_stubs.RECORDER_TEMPLATE`) records its argv and exits, so neither
  stand-in runs, and no test row starts a real `run_tests.py` inside CI's own slot. `/scripts/run_tests.py` is
  excluded, so step 8 stays empty. `installer-e2e` is unchanged on both OSes and in the verdict's `needs`.
- The PATH-only `sh.exe` lookup finds `C:\Program Files\Git\bin\sh.exe` on `windows-latest`. Git\bin is on PATH
  (actions/runner issue 497), and actions/runner `src/dev.cmd` resolves `sh.exe` there.
- A no-commit root carries `suite_semaphore.py`, because Rule 8 Part 2.2 item 3 copies the check scripts. When the
  module does not import, `run_tests.py` warns on standard error.
- Every new failure line has a stream (C3, C4 and C5 tables), and the gate passes the repair's line on.

### C1 — The rollback rewrites a local value that is not the framework's
Severity: C
Location: design.md § Operability "Rollback"
Defect: The second step goes by the chain record alone, but at rollback time the local value can be the target's own.
One case is the state `test_a_failed_record_write_leaves_the_value` produces (copies placed, record write failed,
local value kept). The other is a husky `prepare` that rewrote the value after the last repair while the record holds
an earlier value (§ Residuals). In both cases the restore or the "otherwise" unset removes the target's current value,
and its hooks stop running.
Proposed-edit: replace "Then, where the chain record's scope is `local`, run `git config --local core.hooksPath <its
value>`; otherwise run `git config --local --unset core.hooksPath`." with "Then, where `git config --local --get
core.hooksPath` still prints `<git common dir>/framework-hooks`: when the chain record's scope is `local`, run
`git config --local core.hooksPath <its value>`; otherwise run `git config --local --unset core.hooksPath`. Any other
local value is the target's own and stays."

### C2 — After the rollback, an install still on this release names the setup command at every session start
Severity: C
Location: design.md § Operability "Rollback"
Defect: Once `framework-hooks/` is deleted, this release's repair exits 1 with `GIT HOOKS NOT ENABLED: <dir>/pre-commit
is not a file. Run: <setup command> --hook-source <staging>/templates/githooks` (C5 step 3.1, AC-5.3). It does so at
every session start until the install runs a release without the change, which for a no-commit install is #183's
update. That command is allowed by `gate_tdd` (C6, UB-7), and running it puts the copies and the value back, which
undoes the rollback. The bullet does not say so.
Proposed-edit: append to the Rollback bullet: "Until the install runs a release without this change, its session
start prints the `GIT HOOKS NOT ENABLED` line naming `--hook-source`. The line is expected, and running its command
undoes the rollback."

### C3 — In a target with no pytest-collectable test, every no-commit push is refused (Residual)
Severity: C
Location: design.md § Residuals; requirements.md Glossary "Full checks"
Defect: `run_tests.py` with no argument returns pytest's status unchanged (`main`), and in the no-commit mode it
ignores every hidden path. pytest exits 5 when "No tests were collected" (docs.pytest.org, Exit codes), and the full
checks pass only when both statuses are 0, so in a target with no Python test every push is `BLOCKED`. The
findings-ledger row "no-commit checks" (#180 § Residuals, open) records the on-demand form. This change turns it into
a push refusal, and the Residuals do not name it.
Proposed-edit: in the Residuals' findings-ledger sentence, after "may wait for a suite slot", insert "; in a target
with no pytest-collectable test every no-commit push is refused, because `run_tests.py` returns pytest's exit 5 (the
row "no-commit checks", #180)".

CLEAN
