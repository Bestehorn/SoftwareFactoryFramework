# Standards review — iteration 02 (delta) — issue #179 (`requirements.md`, `design.md` at b50df4b)

## Iteration-01 items

- B1 resolved: design.md § C4 step 3.4 ("A directory or copy that fails raises `SetupHooksError` naming the path and
  `_reason(error=error)`"), the `write_chain` paragraph (an `OSError` of the write or the move raises
  `SetupHooksError` naming the record), § C5 step 3's closing sentence; row `test_a_failed_record_write_leaves_the_value`.
- C1 resolved: § C4 step 3, `_enable_no_commit(root=root, common=common, git=git, source=hook_source)`.
- C2 resolved: the `write_chain` paragraph (`tempfile.mkstemp`, removal on failure, `os.replace` retried as
  `framework_settings._replace` retries it; both functions exist in `src/payload/scripts/framework_settings.py`).
- C3 resolved: § C4's docstring paragraph; § C5's `gate_git_hooks.py` paragraph.
- C4 resolved: the AC-2.6 entry holds `GITHOOKS_NAMES` to the keys of the template's `HOOKS` and `HOOK_NAMES` to
  `HOOK_PRE_COMMIT` and `HOOK_PRE_PUSH`, which `templates/githooks/pre-commit` defines.
- C5 resolved: § Residuals is nine lines.
- D1 resolved: no printed line keeps `<release export>`.
- D2 resolved: § C6 quotes `spec-tdd-gate: `, the value of `gate_tdd.HOOK`.
- D3 resolved: `INTERPRETER_LINE` reads "the git hooks"; its only holders are `src/hooks/gate_git_hooks.py` and the pin
  in `src/hooks/tests/test_gate_git_hooks.py` (no file under `prompts/`, `templates/`, `clients/`, `docs/` or `test/`
  holds "tracked hooks start").

Caps: `design.md` and `requirements.md` at b50df4b are under the tier-M caps (`git cat-file -s`).

## Findings

### B1 — The worktree refusal reuses `NotEffectiveError`, whose command-line line appends a second "outranks" clause
Severity: B
Location: design.md § C4 step 3.2 and the "command line, no-commit, standard error" row; § C5 step 3.2
Defect: Step 3.2 raises `NotEffectiveError` with `core.hooksPath is <value> from the worktree scope, which outranks any
local value`, but the command line writes `error.stderr_line()` (`setup_hooks._setup`), and § C4 makes
`NotEffectiveError.stderr_line` end with `, which outranks the local <value written>`, so the line becomes "…, which
outranks any local value, which outranks the local <dir>" for a refusal that wrote nothing, while `--session-start`
prints `error.message` alone; the class docstring ("After the write, the effective value still does not resolve") no
longer describes what it carries.
Material-because: wrong-behaviour — the AC-1.8 line that the § C4 table specifies cannot be printed by the design as
written; also unmaintainable-by-rule `coding-standards.md` (rule 9: a class named and documented for the read-back
after the write carries a refusal before any write).
Proposed-edit: In § C4's error sentence, after "and `NoFrameworkHooksError` (C5)" add ", and `WorktreeValueError` (the
effective value before any write has the `worktree` scope, AC-1.8, AC-5.5; its line is its message)". In § C4 step 3.2
replace "it raises `NotEffectiveError` with" with "it raises `WorktreeValueError` with". In § C5 step 3.2 replace "raises
`NotEffectiveError` as C4 step 3.2 does" with "raises `WorktreeValueError` as C4 step 3.2 does".

### C1 — `samefile` is called with a positional argument
Severity: C
Location: design.md § C2 step 3
Defect: `hook.samefile(self.program)` is positional (`coding-standards.md` rule 4); the codebase writes
`samefile(other_path=...)` (`src/payload/test/test_install_mode.py`).
Proposed-edit: "`hook.samefile(other_path=self.program)`".

### C2 — The copied chained-directory rule names no test that holds the two copies equal
Severity: C
Location: design.md § C4 (`chained_directory` "rows hold both to the same answers"); § Correctness Properties, AC-2.1
Defect: Deviation 3 flags the copied rule, but no entry of § Correctness Properties names the rows, while the
codebase's copied `framework_root` rule is held by named agreement tests (`test/test_framework_root_agreement.py`
`test_the_launcher_and_both_resolvers_agree_on_any_record`).
Proposed-edit: At the end of the AC-2.1 entry add "`test_both_chained_directory_rules_agree`: for each of these rows,
the template's `chained_directory` and `setup_hooks.chained_directory` give the same directory."

### C3 — The no-commit venv remedy copies Rule 8's tool list, and no row holds the copy equal
Severity: C
Location: design.md § C3 pre-push step 3; § Correctness Properties, AC-4.4
Defect: `MESSAGE_NO_COMMIT_VENV_REMEDY` repeats the `pip install` words of Rule 8's Part 4 row (`prompts/setup-claude.txt`:
`python -m pip install ruff mypy "bandit[toml]" detect-secrets pytest pytest-xdist`), and the AC-4.4 entry checks only
that the line names Rule 8's install, so no row fails when the two lists differ.
Proposed-edit: In the AC-4.4 entry replace "the first names Rule 8's install" with "the first's `pip install` words
equal those of Rule 8's Part 4 row".

NOT-CLEAN (0 A, 1 B)
