# Standards review — design iteration 01 (issue #178)

### C1 — The shared readers raise companion-classed errors under `worktree-install`
Severity: C
Location: design.md § D1 (the paragraph on the readers shared with `companion bind`); § Error handling
Defect: `CheckoutWalk._names` raises `CompanionBindRefusalError`, and `_tracked` and `_working_trees` raise
`CompanionGitError`. D1 gives these readers a `command` keyword that changes only their message text, so under
`worktree-install` they still raise classes from the companion hierarchy. § Error handling, though, makes
`WorktreeInstallError` the base class of the verb's errors (`coding-standards.md` items 6 and 9). The design also does
not name the reader that "reads every source's bytes into memory". The existing one, `_read_bytes`, raises
`CompanionBindError` with a `companion bind:` text, which contradicts "each line starting `worktree-install:`". The
exit status is unaffected: `_collected` catches every `InstallModeError`, and `main` exits 1.
Proposed-edit: append to that D1 paragraph: "`_read_bytes` takes the same keyword. `worktree_request` and
`worktree_plan` collect (`_collected`) every error these readers raise into the one `WorktreeRefusalError`, so no
companion class leaves `worktree-install`."

### C2 — "EXIT CODES is unchanged" leaves the verb's failed write undocumented
Severity: C
Location: design.md § D1 ("The module docstring gains the verb under USAGE and its reasons under REFUSALS; EXIT CODES
is unchanged.")
Defect: in `install_mode.py`'s module docstring, REFUSALS is headed "(each before any write)". EXIT CODES lists each
verb's exit-1 causes other than a refusal ("for companion bind also a copy that reads back other bytes, …").
`WorktreePlaceError` (a failed write or read-back, raised after `_undo`) is such a cause. With EXIT CODES unchanged,
the shipped docstring names it nowhere, and the docs no longer agree with the implementation (`post-activity.md`
item 4).
Proposed-edit: replace "EXIT CODES is unchanged" with "EXIT CODES keeps its codes and gains, for worktree-install, a
failed write or read-back (the run's writes undone, or each path `_undo` could not delete named); the docstring's
first line names the worktree install."

### D1 — A positional call in D3's prose
Severity: D
Location: design.md § D3 ("`carried_roots(*, clone)` returns `_runtime_roots(clone)`")
Defect: the call is written with a positional argument, but `coding-standards.md` item 4 requires named parameters
at every call site.
Proposed-edit: "`_runtime_roots(clone=clone)`".

### D2 — New constants restate existing ones
Severity: D
Location: design.md § D3 (`RULES_RELATIVE`), § D4 (`LOCAL_SETTINGS_RELATIVE`, `LOCAL_SETTINGS_PER_WORKTREE`,
`SCOPED_TEMP_PARTS`)
Defect: these constants repeat values the code already holds:
- `install_mode.py` builds its `.claude` paths as `f"{CLAUDE_DIR_NAME}/…"` (`HOOKS_RELATIVE`, `SPECS_RELATIVE`).
- It already defines `SCRATCH_DIR_NAME = "tmp"`.
- It imports `framework_settings`, which defines `WINDOWS_OS_NAME = "nt"`.
Proposed-edit:
- `RULES_RELATIVE = f"{CLAUDE_DIR_NAME}/rules"`
- `LOCAL_SETTINGS_RELATIVE = f"{CLAUDE_DIR_NAME}/settings.local.json"`
- `LOCAL_SETTINGS_PER_WORKTREE = os.name == framework_settings.WINDOWS_OS_NAME`
- `SCOPED_TEMP_PARTS = (SCRATCH_DIR_NAME, "os-temp")`

Verdict: READY — CLEAN (0 A, 0 B)
