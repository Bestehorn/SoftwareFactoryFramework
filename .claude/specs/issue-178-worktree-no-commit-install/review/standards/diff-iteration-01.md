# Standards review — implemented diff, iteration 01, origin/main 397ac99...3347aab excluding .claude/specs (issue #178)

## Findings

### B1 — Three new test call sites pass arguments by position to parameters that take keywords
Severity: B
Location: src/payload/test/test_install_mode_worktree.py § `UNDO_LEFT_RE`, `settings_cases`, `normalized`
Defect: `re.escape(REFUSAL_PREFIX)` (parameter `pattern`), `MEMBER_NAMES.filter(is_not_env)`
(`SearchStrategy.filter(self, condition)`, printed by `inspect.signature` in the venv) and
`os.path.normcase(str(path))` (parameter `s`; `os.path.normcase(s=...)` runs on the Windows venv) each pass a
keyword-capable argument by position. The module's only commented positional calls, `_winapi.CreateJunction` and
`PermissionError`, are positional-only callees. These three are not.
Material-because: unmaintainable-by-rule .claude/rules/coding-standards.md, item 4 "Named parameters at all call
sites" (the file is headed NO EXCEPTIONS). The sibling suites use the named forms: `run_checks.py`
`re.escape(pattern=path)` and `test_framework_installer_lock.py` `.filter(condition=_not_blank)`.
Proposed-edit: `re.escape(pattern=REFUSAL_PREFIX)`; `MEMBER_NAMES.filter(condition=is_not_env)`;
`os.path.normcase(s=str(path))`.

### B2 — The hard-link oracle calls `os.path.samefile` on two `Path` objects
Severity: B
Location: src/payload/test/test_install_mode_worktree.py § `test_the_step_makes_no_link`
Defect: the `shared` comprehension calls `os.path.samefile(f1=worktree / relative, f2=world.main / relative)`, even
though `Path.samefile(other_path=...)` exists (signature `(self, other_path)`). This change's own end-to-end check
already uses the pathlib form (`e2e_worktree_install.py` `FixtureGit.assert_own_repository`, `assert_own_bare`).
Material-because: unmaintainable-by-rule .claude/rules/coding-standards.md, item 8 "`pathlib.Path` for filesystem".
Proposed-edit: replace the call with `(worktree / relative).samefile(other_path=world.main / relative)`. In the
test's docstring, replace "(no hard link: `os.path.samefile`)" with "(no hard link: `Path.samefile`)".

### C1 — The end-to-end `link_state` calls `os.lstat` where `Path.lstat` exists
Severity: C
Location: test/e2e_installer/e2e_worktree_install.py § `link_state`
Defect: `found = os.lstat(path=path)` takes a `Path`. The unit module's `holds` uses the pathlib form,
`path.lstat()`. Conformance to item 8 is ambiguous here because design § Testing Strategy names "`os.lstat`" as
P-6.1's oracle, and `Path.lstat` is that same call.
Proposed-edit: `found = path.lstat()`. The docstrings that say "`os.lstat`" stay, since they name the oracle.

### D1 — A literal bound beside its declared constant
Severity: D
Location: src/payload/test/test_install_mode_worktree.py § `settings_cases`
Defect: the `others` dictionary passes `max_size=4`. `MEMBERS_MAX_SIZE = 4` is the module's bound for an object's
members.
Proposed-edit: `max_size=MEMBERS_MAX_SIZE`.

## Checked

The following conform:

- `install_mode.py` follows items 1 to 8.
  - JSON members go through `FIELD_ENV` and `TEMP_VARIABLES`.
  - All imports are absolute, and no new import is added.
  - Output goes through `_emit` and errors through the `logger.error` of `main`, with no print.
  - Every call site is named, apart from positional-only builtins.
  - `WorktreeInstallError(InstallModeError)` groups `WorktreeRefusalError` and `WorktreePlaceError`, which inherit
    `details=None`.
  - `_unignored` raises the base class, as the existing `_resolved` and the instructions reader do.
  - The design D1 readers' `command` keyword keeps any Companion class inside the step. `_collected` converts every
    error before it leaves.
  - All paths use `pathlib`, and the diff uses `os` only for `os.name`.
  - The longest line is 120 columns (measured).
- Standard library only, Python 3.9 compatible: there is no new dependency, and frozen dataclasses model
  `CarriedFile`, `WorktreeRequest` and `WorktreePlan`.
- `_passes`, `_source` and `_placed` collect reasons and raise once. This is the pattern the module already uses
  (`_planned`, `_delete_problem`, `ignore_problems`).
- Nothing in the diff duplicates code in `src/payload/scripts/`. The one-line `_is_hidden` predicate also lives in
  `run_checks.py`, which loads `install_mode`, so it cannot be reused there without a cycle.
- No toolchain file is touched. None of the eleven paths is in `config/toolchain.json` `files`, and none lies in
  `.github/` or in `.claude/` outside the spec.
- Files sit in their asset directories (`file-organization.md`):
  - Python is only in `src/payload/` and `test/`.
  - `test_install_mode_worktree.py` covers `install_mode.py`, as `test_install_mode_companion.py` does.
  - The end-to-end module matches `test/e2e_installer/pytest.ini` `e2e_*.py`, which CI's `installer-e2e` job runs.
- `docs/forLLMConsumption.md` is 33,834 B, under the 40,000 B cap.
- The seven new `docs/findings-ledger.md` rows are at most 240 B each, they point at the spec's Residuals, and they
  were committed on the branch (a2e09cc).
- The copied test helpers follow the convention `test_install_mode_companion.py` documents ("copied from").
- No Kiro file names the step.

Verdict: NOT-CLEAN (0 A, 2 B)
