# Spec review — issue #179, design iteration 03 (DELTA 23b0a64..1217470), lane spec-review

## Iteration-02 items

My own:

- C1 resolved: design.md § C4 (errors paragraph: `WorktreeValueError` keeps the base `stderr_line`), C4 step 3.2,
  C5 step 3.2 (DL-016). `setup_hooks.py` `SetupHooksError.stderr_line` returns `self.message`, `_setup` logs
  `error.stderr_line()`, and `session_start` builds `SESSION_FAILED` from `error.message`. So the command line writes
  exactly the line that AC-1.8's row asserts, and the repair's reason is that line (AC-5.5 row).
- C2 resolved: AC-1.2 and AC-5.2 exclude the `worktree` scope.
- C3 resolved: design.md § Residuals "Other issues".
- C4 resolved: design.md § Residuals, findings-ledger rows (pytest exit 5).
- D1 resolved: both headers name DL-001 to DL-017.
- D2 resolved: requirements.md § Glossary "Full checks".

Other lanes' items in `review/review-latest.md`, checked at their fix sites:

- R1: as my C1 above. R2 resolved: the AC-2.5 rows with `PureWindowsPath` `C:\t\.git\hooks\pre-commit`, and
  `first_line` resolved at call time (C2 step 4). Its `as_posix()` is `C:/t/.git/hooks/pre-commit`.
- R3 resolved: § Testing Strategy seams and "Existing tests that change" name the `python <script file name>` key.
  Today `set_statuses` refuses every key outside `TOOL_PROGRAMS` (`refuse_unknown_programs`), so naming the change is
  needed, and it is named. AC-4.2 has three rows. C3 step 5 runs both commands, so `calls.log` holds both in every row.
- Test-architect C1 and C2 applied. Security C1 applied (C2 step 1, the glossary, the AC-2.4 row, the agreement row).
  Devops C1 to C3 applied (§ Rollback, § Residuals). Standards C1 applied: `samefile(other_path=...)`, the parameter
  name in Python 3.9. Standards C2 applied. Standards C3 applied: the list in `MESSAGE_NO_COMMIT_VENV_REMEDY` equals the
  `pip install ruff mypy "bandit[toml]" detect-secrets pytest pytest-xdist` of the `prompts/setup-claude.txt` Rule 8
  Part 4 row. Best-practice D1 applied (C2 step 1).
- Security C2 is in § Residuals and in the ledger row "no-commit hooksPath -c scope" (`docs/findings-ledger.md`).

Caps at 1217470: requirements.md 18,237 B and design.md 57,088 B, both within the tier-M caps.

Checked with no defect found:

- The last sentence of § Rollback holds. With `framework-hooks/` deleted, an unreverted repair raises
  `NoFrameworkHooksError`, which prints `GIT HOOKS NOT ENABLED ... --hook-source` (C5 step 3.1, AC-5.3).
- The C5 failure rows match `SESSION_FAILED` and the messages.
- The command-scope residual matches C4 steps 5 and 6: the record is written, the local value is written, and the
  read-back refuses.

## Findings

### C1 — For a received push, the glossary and C2 step 1 now join a relative value to different directories
Severity: C
Location: requirements.md § Glossary "Chained directory"; design.md § C2 step 1, § C4 `chained_directory` and
`mirror_names` (the setup step passes `top=root`)
Defect: The revised C2 step 1 joins a relative value to `Path.cwd()`. For the hooks of a received push that directory
is `$GIT_DIR` (git-scm githooks, DESCRIPTION: "hooks triggered during a push (pre-receive, update, post-receive,
post-update, push-to-checkout) which are always executed in $GIT_DIR"). The glossary joins the value to the work
tree's top, and so do the setup step's and the repair's `mirror_names`. For those five names with a relative recorded
value, the mirror copy is decided from `<top>/<value>`, while the hook chains `$GIT_DIR/<value>`.
Proposed-edit: Glossary "Chained directory": "the chain record's value, joined, when it is relative, to the directory
git runs the hook in: the work tree's top, or `$GIT_DIR` for the hooks of a received push (git-scm githooks,
DESCRIPTION)." design.md § Residuals gains the bullet: "The hooks of a received push, which git runs in `$GIT_DIR`:
their mirror names are judged from the work tree's top."

### C2 — The empty-value row cannot tell "nothing is chained" from "the default directory is chained"
Severity: C
Location: design.md § Correctness Properties AC-2.4 (the empty recorded value row); requirements.md § Glossary
"Chained directory"
Defect: The row puts stubs only at the work tree's top. An implementation that maps an empty value to `<common>/hooks`
(the None branch of C2 step 1) writes no stub log there either, so the row passes on it, but the glossary says that
nothing is chained.
Proposed-edit: "and an empty recorded value, with stubs at the work tree's top and in `<common>/hooks`".

### D1 — "An empty `value` gives None" can be read as "is treated as None"
Severity: D
Location: design.md § C2 step 1
Defect: The sentence follows "`common / "hooks"` when `value` is None", so "gives None" can be read as the None input,
which yields `<common>/hooks`. The clause after it means the function's result.
Proposed-edit: "For an empty `value` it returns None, so the work tree's top is never the chained directory: ..."

READY — CLEAN (0 A, 0 B)
