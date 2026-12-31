# DevOps / IaC review: issue 209, design iteration 02 (delta 4563211..95e4337)

Fix sites checked, one line each:

- B1 resolved. § Operability names the previous release's installed engine as the migration's `plan` and `apply`,
  states that it runs no setup step, and credits the value to step 3's run from `<staging>`. "From the next update on"
  agrees with AC-1.2 and C3. The AC-4.3 property now runs step 3's command in the update worktree and reads the listing
  before `apply`. `prompts/update.txt` step 3 already makes the setup step the update run's to run.
- B2 resolved. The foreign value is the absolute, forward-slash path of a `foreign-hooks/` that lies outside both
  clones, so a hook that git chose from it writes the marker. Forward slashes keep the gitconfig value free of
  backslash escapes.
- C1 resolved. The Q001 bullet routes the interpreter to `Operator action needed`, a line that
  `framework_release.py publish` requires and that the update issue quotes (`docs/releasing.md` § The notes).
- C2 resolved. `docs/forLLMConsumption.md` is under "These stay as they are until the promotion run". It is not in
  `config/toolchain.json`, so the promotion run edits it as a project doc.
- C3 resolved through R-C9. Gate step 1 allows when `--show-toplevel` is not `ctx.project_dir`, so the scratch
  project of `hooks.py selftest` under the scoped temp is never judged. UB-11 is restated to match.
- C4 resolved. C3 "Failure" names `python scripts/setup_hooks.py` as the remedy.
- C5 resolved. The e2e failure diagnostics follow `Step.described`.
- Nothing in the delta contradicts text passed in iteration 01:
  - `LocalGit` drops `GIT_CONFIG_COUNT` together with the key and value pairs, because
    `framework_settings.GIT_LOCAL_ENV` lists it, so no git call sees a count without its pairs.
  - `GIT_CONFIG_GLOBAL` passes through, which AC-5.2's repaired line naming `global` needs.
  - The new `session_start` step 4, `line_buffering=True` and the `names` keyword of `hook_interpreter` have no CI or
    deploy effect.
  - The `installer-e2e` workflow is still unchanged, and the rollback and promotion text still holds.

### C1 — Gate step 1 compares two answers of different forms without naming how
Severity: C
Location: design.md § C4 `run(ctx)` step 1
Defect: `hooklib._git` returns git's raw standard output. For this worktree that is
  `D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-209\n`, with forward slashes and a trailing
  newline (`git rev-parse --show-toplevel | od -c`). `Context.project_dir` is the harness variable as given, with no
  resolve (`hooklib.Context._candidates`). A comparison of the unstripped text never matches, and then the gate allows,
  silently, in the very project it should repair. The step also leaves open whether both sides are resolved first, as
  `resolves` resolves both of its sides.
Proposed-edit: After "names a directory other than `ctx.project_dir`" insert "(compared as
  `Path(answer.strip()).resolve() == ctx.project_dir.resolve()`, the form `resolves` uses)".

### C2 — The promotion-run residual leaves out the map line that C6 now defers
Severity: C
Location: design.md § Residuals (the promotion-run bullet); § C6 "These stay as they are until the promotion run"
Defect: C6 now defers the once-per-clone line of `docs/forLLMConsumption.md` to the promotion run. Today that line reads
  "`git config core.hooksPath .githooks` (or `bash scripts/setup-hooks.sh`) — once per clone." The Residuals bullet
  that routes work to that run lists only `.githooks/`, `scripts/setup-hooks.sh`, `config/toolchain.json` and the
  `LAYOUT` and `MAPPING` rows. After promotion, the map would still name a deleted script.
Proposed-edit: In that Residuals bullet, after "`LAYOUT` and `MAPPING` rows for the template", insert ", and the
  once-per-clone line of `docs/forLLMConsumption.md`".

### C3 — No step produces the AC-4.3 precondition "its local value is unset"
Severity: C
Location: design.md § Correctness Properties AC-4.3
Defect: The row runs in process (`test_framework_installer_commands.py`, "in process, fixture releases"), so the
  checkout's `install` installs the fixture release. That `install` now runs `enable` after its writes (C3) and leaves
  `local .githooks`. "Its local value is unset" therefore holds only when the test unsets the value. Without that, the
  listing check after step 3's command passes whether or not the command wrote anything.
Proposed-edit: Replace "is installed and committed, and its local value is unset." with "is installed and committed.
  The test then unsets the local value that the checkout's `install` set, and the listing holds no `local` entry."

Counts: 0 A, 0 B, 3 C, 0 D.

CLEAN
