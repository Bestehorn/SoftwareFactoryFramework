# Security review — design iteration 01

### X1 — The committed/local decision inherits the `hooks.py` substring test, so a target repository's own hook switches off the new fail-closed verdict
Severity: B
Location: design.md § D3 `_shared_file_registers` (third bullet); requirements.md § Glossary "Framework entry"
Defect: `_shared_file_registers` decides "committed" with `_is_framework_entry`, which matches any hook whose `command`
and `args` text contains `hooks.py` (`src/hooks/hooks.py` `_is_framework_entry`). A no-commit target repository's own
hook, such as `python .claude/hooks/format_hooks.py` or `args: ["tools/git_hooks.py", ...]`, therefore puts the checkout
on the committed path: both return `True` from the worktree's `hooks._is_framework_entry`, and `scripts/project_guard.py`
returns `False`. On that path, on a `python` host, `_hooks_start_line` passes without reading a file and
`_registration_line` only WARNs (D4 row "Committed rows"). So `selftest` exits 0 with no gate registered, and AC-4.2
never fires. With the full local registration recorded, `_doubled_half` reports "Both" and names two remedies. Plain
`registration --local` removes the no-commit hooks and writes none on a `python` host, which leaves the checkout
ungated while `selftest` still exits 0. The other remedy, deleting the "framework entries", deletes the repository's
own hook from a tracked file.
Material-because: security — an ordinary project hook name bypasses the fail-closed verdict this change adds for an
unregistered no-commit checkout (AC-4.2), and the check's own printed remedy then unregisters the gates.
Proposed-edit: In requirements.md § Glossary, replace the "Framework entry" bullet with: "**Framework entry** — a
settings hook entry holding a hook whose `args` hold `hooks.LAUNCHER`, or whose `command` or `args` name the dispatcher
path `.claude/hooks/hooks.py` (with `/` or `\`)." In design.md § D3, replace the third `_shared_file_registers` bullet
with: "an object → `True` exactly when an event array of its `hooks` object holds a framework entry as the Glossary
defines it. `_is_framework_entry`'s wider `hooks.py` substring test does not decide which file registers; it still
selects the entries `registration_check` compares."

### X2 — The "Both" state runs every gate twice on a `python` host while both selftest lines stay PASS
Severity: C
Location: design.md § D4 table, row "Committed rows, Both, Shared file broken"
Defect: The no-commit hook never steps aside, and its args differ from the shared handler's, so Claude Code's
de-duplication ("If you define the same handler in more than one settings file, it runs once", code.claude.com/docs/en/hooks)
does not apply. On a `python` host both dispatchers run every Stop gate. Each process bumps the same block counter
(`gate_no_idle_wait`, `gate_session_verdict`: `lib.counter_bump`), so the gates stand down after fewer refusals. AC-3.2
makes `--check` exit 1, but D4 keeps `_registration_line` and `_hooks_start_line` PASS for this state.
Proposed-edit: In that D4 row, change the `_registration_line` cell to: "today, except the Both case: WARN carrying
`_doubled_half`'s report (AC-3.2)".

### X3 — On macOS and Linux, a linked worktree of a real no-commit install reads the full registration but has no dispatcher
Severity: C
Location: design.md § End-to-end check, steps 1 and 4; § Residuals
Defect: E2E step 1 commits `.claude/hooks/*.py`, which a no-commit install never does. Step 4's Linux branch ("`--check`
in `linked` exits 0") therefore models a worktree that holds the dispatcher. In the real install the worktree reads the
main checkout's local file (`hooklib.local_settings_file`), and `hooks.LAUNCHER` finds no
`<worktree>/.claude/hooks/hooks.py` there and exits 0. No gate runs, and no check can be run from that worktree.
Proposed-edit: Add to § Residuals: "On macOS and Linux, a linked worktree of a no-commit install reads the main
checkout's full registration but holds no `.claude/hooks/hooks.py` until N6 copies it, so the launcher exits 0 there
and no gate runs. E2E step 4 commits the hooks, so it does not model that worktree."

### X4 — Security Considerations overstates what the local verdict proves
Severity: C
Location: design.md § Security Considerations, third bullet
Defect: The local verdict reads only `hooks`. A `"disableAllHooks": true` in the local file turns every hook off
(code.claude.com/docs/en/hooks, `disableAllHooks`), and `registration --local --no-commit` keeps it (UB-2), yet
`--check` exits 0 and `selftest` passes. "The checks now FAIL an ungated checkout" is therefore not true as written.
Judging `disableAllHooks` would be a new guard, so it is a residual and not part of this change.
Proposed-edit: Replace the bullet with: "The checks now FAIL a checkout whose settings files register no launcher hook
(AC-4.2), on a `python` host too. They judge the `hooks` value only; a `disableAllHooks` setting is not judged." Add to
§ Residuals: "The checks do not judge `disableAllHooks`, which turns every registered hook off."

NOT-CLEAN (0 A, 1 B)
