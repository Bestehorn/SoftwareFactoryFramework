# Standards review — iteration 02 (delta 4563211..95e4337) — issue #209

## Iteration-01 findings

- S-B1 resolved. § C4 now asks `lib.hook_interpreter(which=which, names=(GIT_HOOK_INTERPRETER,))`, and the gate no
  longer calls `which` or `lib.is_store_alias` itself. `src/hooks/tests/test_hook_interpreter.py` is in "Existing tests
  that change". `HookInterpreterNotFoundError` has `details=resolved`, a name-to-path map (`src/hooks/hooklib.py`
  `hook_interpreter`), so `error.details[GIT_HOOK_INTERPRETER]` names a real key. The `# noqa: SLF001` form matches
  `gate_merge_steward._current_branch`, `gate_reinject` and `gate_tdd._git_common_dir`.
- S-B2 resolved. § C2 `resolves` is a plain `Path` equality, and `os.path` is gone from the design.
- S-C1 resolved: Deviations item 1 is restated, and the rule-3 wording is on the combined Residuals line.
- S-C2 resolved, with the clarification in S2-C1 below.
- S-C3 resolved. The `LocalGit` environment matches `framework_settings.isolated_git_env` (it drops `GIT_LOCAL_ENV`
  and the `GIT_CONFIG_KEY_`/`GIT_CONFIG_VALUE_` prefixes), and Deviations item 5 flags the copy.
- S-D1 resolved. `InstallerError(message=..., details=...)` matches `framework_installer/errors.py`
  `InstallerError.__init__`, and `lib._git(args=..., cwd=...)` matches the parameter names of `hooklib._git`.

Also checked in the delta, with no finding:
- `install_mode.MODES` exists.
- `docs/releasing.md` has the `Operator action needed:` line.
- `Context.framework_root` exists.
- The deferred `docs/forLLMConsumption.md` line names `bash scripts/setup-hooks.sh`, which this checkout's toolchain
  still holds until promotion.
- The `GIT_CEILING_DIRECTORIES`/`MonkeyPatch` form has a precedent in `src/payload/test/test_install_mode.py`.
- `Step.described` exists in `test/e2e_installer/e2e_installer.py`.

## Findings

### S2-C1 — `GitAnswer` written with plain attributes does not accept the frozen `GitResult` under `mypy src`
Severity: C
Location: design.md § C2, "A git runner (Strategy)"
Defect: The text says `ProjectGit` satisfies `GitRunner` structurally. `ProjectGit.run` returns
`framework_installer.git.GitResult`, which is `@dataclass(frozen=True)`. mypy in this venv rejects a frozen dataclass
for a Protocol that declares `returncode: int` and the other members as plain attributes:
`Protocol member GitAnswer.errors expected settable variable, got read-only attribute` (exit 1). It accepts the same
dataclass against `@property` members (no error on that line). Read the plain way, C3's
`setup_hooks.enable(root=root, git=ProjectGit(root=root))` fails `mypy src`, which must stay clean with no override
(CLAUDE.md, `test/test_mypy_baseline.py`). This edit came from my own S-C2 text.
Proposed-edit: Replace "returns a `GitAnswer(Protocol)` with `returncode`, `output` (bytes) and `errors` (text)" with
"returns a `GitAnswer(Protocol)` whose read-only properties are `returncode`, `output` (bytes) and `errors` (text), so
the frozen `framework_installer.git.GitResult` satisfies it".

### S2-C2 — Step 1 of the gate does not say how it compares git's top level with `ctx.project_dir`
Severity: C
Location: design.md § C4, `run(ctx)` step 1 (UB-11, changed in this delta by R-C9)
Defect: "names a directory other than `ctx.project_dir`" does not say how the two are compared. `lib._git` returns
text, and on this host it prints `D:/Code Workspace/...` with forward slashes. `Context.project_dir` is `Path(env_dir)`
from the harness variable, unresolved (`hooklib.Context._candidates`). A text comparison never matches on Windows, so
the gate would always allow and never repair. `coding-standards.md` rule 8 asks for `pathlib`, and § C2 `resolves`
already compares resolved `Path` values.
Proposed-edit: After "names a directory other than `ctx.project_dir`", add: "(compared as
`Path(<answer>.strip()).resolve() != ctx.project_dir.resolve()`, as `resolves` compares)".

### S2-D1 — The "Existing tests that change" list is split by a blank line
Severity: D
Location: design.md § Testing Strategy, "Existing tests that change"
Defect: A blank line after the `test_hook_interpreter.py` bullet splits one list into two.
Proposed-edit: Delete the blank line between the `src/hooks/tests/test_hook_interpreter.py` bullet and the
`test/test_framework_install_layout.py` bullet.

### S2-D2 — `_affirms` does not name its module
Severity: D
Location: design.md § Correctness Properties, AC-1.5
Defect: `_affirms` is a private helper of `test/test_install_mode_texts.py`, and the text does not name that module.
Proposed-edit: Replace "(`_affirms`)" with "(`test_install_mode_texts.py` `_affirms`)".

Counts: A 0, B 0, C 2, D 2.

Verdict: CLEAN
