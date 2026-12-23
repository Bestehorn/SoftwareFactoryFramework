# Standards review — issue #96 design, iteration 02 (delta)

## Iteration-01 B findings

- Iteration-01 B1 (a third atomic JSON writer) — RESOLVED. design.md § D3 step 4 writes through
  `lib.write_json_atomic(path=..., data=..., sort_keys=False)`; the helper gains a `sort_keys: bool = True` keyword and
  the temp-file removal `gate_scoped_temp.run` carries inline. Its callers (`gate_session_register`,
  `gate_stop_failure`, `supervisor`, `hooklib.framework_stale_cached`) pass two positional arguments and keep the
  default. The applied edit left out the proposal's outcome for a `False` return; see C1.

## Findings in the changed text

### B1 — `local_settings_file` re-implements the spawn-free common-dir reader hooklib already has
Severity: B
Location: design.md § D1 (`local_settings_file`)
Defect: The paragraph specifies a second parse of the `gitdir:` line of `<project>/.git` and the worktree's
`commondir` file. `hooklib._git_common_dir_noexec(project_dir)` already does this parse for `refs_fingerprint`,
without starting a process: it handles a relative `gitdir:` and a relative `commondir` value, and returns `None` on a
read failure. The design names neither the helper nor any reuse of it.
Material-because: unmaintainable-by-rule `design-principles.md` (rule 2, "reuse before adding new abstractions"). The
module would hold two readers of the same two git files, and they can disagree on a relative path or a missing
`commondir`.
Proposed-edit: replace the paragraph's text from "on Windows, or when" to its end with "`<root>/.claude/
settings.local.json`. `<root>` is `project_dir` on Windows, or when `<project>/.git` is not a file. Otherwise it is
the parent of the resolved directory that `_git_common_dir_noexec(project_dir)` returns, when that directory is named
`.git` (the main checkout of a linked worktree; code.claude.com settings, "Where Claude Code keeps the local file in a
git repository"). A `None` answer, or a common dir with any other name, falls back to `project_dir`."

### C1 — D3 gives no outcome when `write_json_atomic` returns `False`
Severity: C
Location: design.md § D3 step 4; requirements.md AC-1.1
Defect: `write_json_atomic` catches `OSError` and reports a failed write by returning `False`, but step 4 names only
"Exit 0". `gate_scoped_temp.run` records a measured case on Windows: `os.replace` refused to replace this same file
while another process held it open.
Proposed-edit: in step 4, after "as `gate_scoped_temp` does", insert "; a `False` return exits 2 naming the file, which
stays as it was".

### C2 — the subclass name of the new exception pair does not show its base
Severity: C
Location: design.md § D1 (`HookSetupError`, `InterpreterNotFoundError`)
Defect: `coding-standards.md` rule 9 requires the hierarchy to be visible from class names. The project's own
hierarchies carry the base's stem into every subclass (`CiError` → `CiUsageError`, `GitHubAPIError` →
`GitHubRateLimitError`, `GitLabAPIError` → `GitLabClaimError`). `InterpreterNotFoundError` does not name
`HookSetupError`.
Proposed-edit: `HookInterpreterError(Exception)` and `HookInterpreterNotFoundError(HookInterpreterError)`, renamed
wherever § D3 and § D5 use them.

### D1 — one line over 120 columns
Severity: D
Location: design.md § D5 (`_selftest_checks` bullet, the sentence "On `InterpreterNotFoundError` the first line FAILs")
Defect: The line is longer than the 120 columns every other line of the spec keeps to.
Proposed-edit: rewrap the bullet.

### D2 — "rejects not"
Severity: D
Location: design.md § D1 (the `hook_interpreter` paragraph)
Defect: "a path `is_store_alias` rejects not" reads as a typo.
Proposed-edit: "a path for which `is_store_alias` is false".

Verdict: NOT-READY (A+B = 1)
NOT-CLEAN (0 A, 1 B)
