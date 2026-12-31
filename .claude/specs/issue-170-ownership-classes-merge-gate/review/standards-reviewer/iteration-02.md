# Standards review — iteration 02 (delta, issue #170, tier L)

Measured: requirements.md 21,306 B (cap 40,000), design.md 66,641 B (cap 120,000). `## Residuals` holds 10 lines in each
file. A grep finds no line number, byte count or duration in either file. DL-020 to DL-023 give one sentence per field,
number on from DL-019, and supersede DL-012 and DL-017 where they replace them. Every edit is still to a product path.
The User Prompts sections are unchanged, and no new operator prompt drove this revision.

## Closure of iteration 01

| Id | Status | Revised text |
|---|---|---|
| B1 | CLOSED | requirements § Residuals is 10 lines. The Q-001 bullet is gone, and the shell bullet reads "The gate judges write tools only, not a shell command that writes a managed file." |
| B2 | CLOSED | D12: "A test pins them to the engine's `lock`, `ownership` and `project.BRANCH_PREFIX`". Testing Strategy: "`UPDATE_BRANCH_PREFIX` equals `project.BRANCH_PREFIX`" (`framework_installer/project.py` `BRANCH_PREFIX` exists). |
| B3 | CLOSED | "`test_framework_installer_release.py::test_read_target_reads_structured_sources`: … a CR LF source refused as `read_contents` refuses it; a prefix row's class on each `ReleaseFile` it maps; `read_release` equal to `read_target(...).files`". Mapped under AC-1.2 and AC-4.1. |
| C1 | CLOSED | DL-020 to DL-023 cite no `tmp/` path and no worktree path. Design Residuals names #171 by "branch `issue-171-rollback-hold-in-lock`". |
| C2 | CLOSED | A grep finds no "(choice" and no "brief" in either file. D15's heading is "The end-to-end check (DL-008)." |
| C3 | CLOSED (forward) | The new entries hold one sentence per field. |
| C4 | CLOSED | Components: "`src/payload/scripts/framework_install.py` \| D5, D6, D9 \| the USAGE docstring: `own PATH --reason TEXT`, the `merge` category, `apply`'s `conflict` line, 22 for `own`". |
| C5 | CLOSED | D15: "The class files are the module's own release additions, as `e2e_installer.OLDER_ADDITIONS` are, never tracked in this checkout". |
| C6 | CLOSED | D6: "a conflict, an outcome and not an error, so `merge_file` returns None, as `planning.locked_category` returns None for an unnamed path". |
| D1 | CLOSED | D12: "`lib._git_dir_noexec(project_dir=root)`". |
| D2 | CLOSED | D4: "keys `FIELD_PERMISSIONS`, `FIELD_HOOKS`". D3: "(`FIELD_TARGET`, `FIELD_SOURCE`)". |

## New findings

### N1 — The reftable HEAD read re-implements `hooklib._git_bytes`
Severity: B
Location: design.md § D12 "The branch"; § Testing Strategy "The gate" `test_reftable_head_is_asked_of_git`; decision-log.md DL-021
Defect: D12 has the gate run its own `subprocess.run` of `git symbolic-ref --quiet --short HEAD` to read an exit status. `src/hooks/hooklib.py` `_git_bytes` already does this. It runs git with a fixed argv and no shell, returns `(exit status, stdout bytes)`, and raises `GitCallError` when git cannot start or finish. `hooklib` reads an exit status this way itself (`_git_bytes(args=["merge-base", "--is-ancestor", ...])`), and every gate's git call goes through `lib._git*`. DL-021 considers only `lib._git`.
Material-because: unmaintainable-by-rule design-principles.md (rule 2, reuse before adding new abstractions). It adds a second git runner, with its own timeout and failure mapping, beside the library's.
Proposed-edit: D12 → "For that stub only, the gate calls `lib._git_bytes(args=["symbolic-ref", "--quiet", "--short", "HEAD"], cwd=root)` (`# noqa: SLF001 — library helper`) and reads its status: 0 names the branch (its standard output), 1 is a detached HEAD, and any other status, or the `lib.GitCallError` it raises when git cannot start or finish, is a `HEAD` the gate cannot read". Test → "a `HEAD` stub with `lib._git_bytes` replaced: `(0, b"main\n")` is that branch, `(1, b"")` is refused as detached, and `(128, b"")` and a raised `GitCallError` are allowed". Append a DL entry that supersedes DL-021's own `subprocess.run`.

### N2 — structured.py copies the dispatcher recognition from `hooks.py`, and nothing pins the copy
Severity: B
Location: design.md § D4 `SettingsEntriesFormat`; § Components row `framework_installer/structured.py`; § Testing Strategy `test/test_framework_entries.py`
Defect: D4 identifies the framework's hook group "as `hooks._is_dispatcher_entry` recognises it": the launcher in `args`, or `.claude/hooks/hooks.py` in either separator. But the engine imports nothing from `src/hooks/` (no reference to `hooks.py`, `LAUNCHER` or `DISPATCHER_PATHS` under `src/payload/scripts/`). So `structured.py` must hold its own copies of `hooks.LAUNCHER` and `hooks.DISPATCHER_PATHS`, and neither the Components row nor any test names or pins them. D12 does pin the gate's copied constants.
Material-because: unmaintainable-by-rule design-principles.md (rule 2). A duplicated `hooks.py` value is left unpinned, which repeats the defect of iteration 01 B2 at the security B1 fix site.
Proposed-edit: D4 → after "as `hooks._is_dispatcher_entry` recognises it" insert ", through `structured.LAUNCHER` and `structured.DISPATCHER_PATHS`, the engine's copies of `hooks.LAUNCHER` and `hooks.DISPATCHER_PATHS`". Components `structured.py` symbols gain `LAUNCHER` and `DISPATCHER_PATHS`. `test/test_framework_entries.py` gains "`test_dispatcher_recognition_is_the_hooks_one`: `structured.LAUNCHER` and `DISPATCHER_PATHS` equal `hooks.py`'s, both loaded by path".

### N3 — A product rule this change makes false is parked as a residual
Severity: C
Location: design.md § Residuals, last bullet
Defect: `clients/claude/rules/native-tools-over-shell.md` says "the Read, Grep, Glob, Write and Edit tools spawn nothing and fire no hook". Today no `TOOLS` in `src/hooks/gate_*.py` names a write tool. D12 and D13 make every Write and Edit start the dispatcher, so this change falsifies the sentence. The bullet names no route, and under `issue-filing-discipline.md`'s fix-first evaluation a one-clause doc fix is "small and clear".
Proposed-edit: add the Components row "`clients/claude/rules/native-tools-over-shell.md` \| D13 \| its "Why" sentence: Write and Edit start the PreToolUse dispatcher" and delete the bullet. If the fix stays out of this change, end the bullet with "— a findings-ledger row".

Verdict: NOT-READY
A+B = 2
NOT-CLEAN (0 A, 2 B)
