# Spec review — issue #179, design iteration 02 (DELTA 48b6db1..b50df4b), lane spec-review

## Iteration-01 findings

- A1 resolved: requirements.md § AC-2.5 (the `path_lookup(name, 1)` lookup over the absolute `PATH` entries, never the
  working directory); design.md § C2 step 4 (`path_lookup`, the `lookup` seam, `shutil.which` not used), § Security
  "The chained hook gains no trust", § Correctness Properties AC-2.5 `test_path_lookup_searches_absolute_path_entries_only`.
- B1 resolved: AC-1.8, AC-5.5; C4 step 3.2 and C5 step 3.2 refuse a `worktree` value before any write (DL-014). With
  that scope refused, a local value the write replaces is always `before` itself (`setup_hooks.effective` is the last
  value `listing` gives, in system, global, local, worktree order), so the chain record holds it.
- B2 resolved: AC-2.7; C2 step 5 (`retry_argv=["/bin/sh", str(hook), *arguments]` on `errno.ENOEXEC`, as git
  `run-command.c` `prepare_cmd` pushes `SHELL_PATH`); § Correctness Properties AC-2.7.
- C1 to C5, D1, D2 applied (Residuals, Deviations 2, 5, 6, AC-3.2, AC-3.3, UB-1, C4 docstring, `INTERPRETER_LINE`, the
  e2e row).

Caps at b50df4b: requirements.md 18,087 B, design.md 54,764 B, both within the tier-M caps.

Checked against the code, no defect: `setup_hooks.READ_HOOKS_PATH` already passes `--type=path`; `_add_execute_bits`
sets the bits on every file of the directory, so the mirror copies get them; `common_dir` resolves to an absolute path;
`framework_settings.write_atomically` and `_replace` exist as C4 describes; the template's `RUNNER_RELATIVE`,
`MESSAGE_NO_PYTHON` and `framework_root` (the parent of the common directory without a record) are as C3 uses them;
`run_tests.py` with no argument uses `--workers local` and takes a suite slot (`needs_slot([])` is True); Rule 8's
Part 4 row names the remedy's `pip install` list; `git_hook_stubs.copy_tools` copies both tools by default.

## Findings

### C1 — The worktree refusal's command-line line says "outranks" twice
Severity: C
Location: design.md § C4 step 3.2, § C5 step 3.2, § C4 the command-line table
Defect: Step 3.2 raises `NotEffectiveError` with a message that ends ", which outranks any local value", and
`NotEffectiveError.stderr_line` appends ", which outranks the local <value written>" to every message
(`setup_hooks.py` `NotEffectiveError.stderr_line`, C4's generalisation), so the command line writes both clauses and not
the table's line.
Proposed-edit: C4 step 3.2: "it raises `SetupHooksError` with `core.hooksPath is <value> from the worktree scope, which
outranks any local value`". C5 step 3.2 keeps "as C4 step 3.2 does".

### C2 — AC-1.2 and AC-5.2 still require the writes that AC-1.8 and AC-5.5 refuse
Severity: C
Location: requirements.md § AC-1.2, AC-5.2
Defect: A `worktree` value that does not resolve meets the triggers of AC-1.2 ("SHALL write the chain record") and
AC-5.2 ("SHALL write the chain record ... exit 0"). AC-1.8 and AC-5.5 require exit 1 and no write. The design takes the
refusal (C4 and C5 step 3.2).
Proposed-edit: AC-1.2: "WHEN the effective value before the write does not resolve to the framework hook directory and
its scope is not `worktree`, ...". AC-5.2: "... and the effective value, of a scope other than `worktree`, does not
resolve to the framework hook directory, ...".

### C3 — The #178 residual names the run that now works
Severity: C
Location: design.md § Residuals, "Other issues"
Defect: Since DL-013 the hook starts `<framework root>/scripts/run_tests.py` itself (C3 step 5), and from a linked
worktree that runs the worktree's suite. What still resolves against a linked worktree with no root record is
`run_checks.py`'s framework files (`framework_roots` default `UNCONFIGURED_ROOT`): `framework-verify` passes on its
no-lock note (`framework_verify_argv`), the framework halves find no files (`framework_files`), and the reports and the
baseline copy go under that worktree's `reports/`.
Proposed-edit: "the per-issue worktree's install, and from a linked worktree with no root record `run_checks.py`'s
framework files and reports, which resolve against that worktree: #178".

### C4 — In a target with no pytest tests, every push is refused
Severity: C
Location: design.md § Residuals, the findings-ledger rows
Defect: `run_tests.py` `main` returns pytest's status (`subprocess.call(cmd)`), and pytest exits 5 when it collects no
test. So in a target with no pytest tests, every no-commit push ends in `ChecksBlockedError`. The findings ledger
records the cause as #180's row "no-commit checks" ("a testless target fails tests/pytest (exit 5)"), and this change is
what makes it block every push.
Proposed-edit: the findings-ledger list gains "a target with no pytest tests has every push refused, because pytest
exits 5 (the ledger row 'no-commit checks', #180)".

### D1 — DL-015 is not named
Severity: D
Location: requirements.md and design.md headers, "Binding decisions"
Defect: Both headers name DL-001 to DL-014, but DL-015 records choices the revision applies: `; also chains <names>`,
both checks always run, the committed `HookNameError`, and `read_chain` in the setup step.
Proposed-edit: "DL-001 to DL-015".

### D2 — `run_tests.py` has no inventory
Severity: D
Location: requirements.md § Glossary, "Full checks"
Defect: The glossary says "their inventory (#180) judges the target". `run_tests.py` has no inventory: in its no-commit
mode it adds `--ignore` per hidden path and leaves coverage to the target (`run_tests.py` THE NO-COMMIT MODE).
Proposed-edit: "In the no-commit mode both take the target's own configuration (#180)."

READY — CLEAN (0 A, 0 B)
