# Security review — design iteration 03 (delta 95e4337..58c87bd)

Lens: the programs the hooks and the gate start, the framework-root record, the gate's local config write,
`gate_tdd`'s refusals, the E2E's environment, and what gets printed. The scope is the delta and the fix sites.

## Iteration-02 findings

- **C1 (R2-C2): resolved.** C2 `session_start` step 1 now returns status 3 when there is no work tree, or when its
  top level is not `cwd`, compared as resolved `Path` values. That check runs under `LocalGit`'s environment, which is
  also the environment of the write. When the gate's check (inherited environment) and the child's check (stripped
  environment) disagree, the child returns 3 and the gate allows, so nothing is written.
- **C2 (R2-C1): resolved.** C4 step 1 compares `Path(top.strip()).resolve() == ctx.project_dir.resolve()`, so the
  forward-slash answer git prints on Windows matches the project directory.

## New text in the delta

None of these changes opens an exposure. The reasons:

- **`resolves` is False when `<top>/.githooks` is not a directory (R2-C5).**
  - In `session_start`, a clone whose value is `.githooks` but that has no directory no longer passes step 3 silently.
    It reaches step 4, which returns status 1 and writes nothing. The B1 property of iteration 01 still holds: a
    foreign system or global tool is never replaced when the tracked hooks are missing.
  - In `enable`, step 3 raises `NoHooksDirectoryError` before any read or write, so steps 6 and 8 always see a present
    directory. Their results do not change.
  - Steps 4 and 6 of `session_start` are consistent with the new rule. Step 4 has already established the directory
    before the read-back in step 6.
- **AC-2.1 gains "that holds `.githooks`" (R2-B2), and the no-`.githooks` example moves to UB-8.** The refusal and its
  unchanged config bytes and listing are still asserted, now under UB-8, with `test_gate_git_hooks.py` in its mapping
  row.
- **`GIT_CEILING_DIRECTORIES` is `tmp_path.parent` (R2-B1).**
  - On this host the scoped temp lies inside the checkout, so the ceiling is what keeps a unit row of the setup step
    or the gate from discovering, and writing `core.hooksPath` into, the real checkout's local config.
  - The variable is not in `GIT_LOCAL_ENV`, so it reaches both `hooklib._git` and `LocalGit`.
  - The UB-11 subdirectory row now asserts that the enclosing tree's `<common>/config` bytes are unchanged (R2-C4).
- **AC-4.3 unsets the local value in its fixture (R2-C8).** That is test code in pytest, not an agent command.
  `gate_tdd`'s refusals (UB-9) are unchanged.
- **The remaining edits** (R2-C3 `GitAnswer` read-only properties, R2-C6 `OSError` on the UB-2 write, R2-C7 residual
  wording, R2-D1 and R2-D2) touch no trust boundary, no input that reaches a child, and no printed text.

No finding.

Counts: A 0, B 0, C 0, D 0.

CLEAN
