# Standards review — verify 01 — issue #179 (diff f4adca0..2bcea0b)

### B1 — Two commit subjects exceed the 72-character cap
Severity: B
Location: commits 9809f48 and 45ceade of `issue-179-external-git-hooks`
Defect: `git log --format=%s f4adca0..2bcea0b` gives 9809f48 "Place no-commit git hooks outside the tree and repair
them at session start" (75 characters) and 45ceade "Chain the no-commit hooks to the target's own and run full checks
at push" (73); `no-ai-attribution.md` sets commit subjects at 72 characters or fewer. Both commits are already on
`origin/issue-179-external-git-hooks`.
Material-because: unmaintainable-by-rule `no-ai-attribution.md` — a merge commit (as d27dd6c, PR #202) keeps both
subjects in the trunk's history as written.
Proposed-edit: Reword 9809f48 to "Place no-commit hooks outside the tree and repair them at session start" (71) and
45ceade to "Chain no-commit hooks to the target's own and run full checks at push" (69), cutting the same series onto
a new branch with no force-push, as #93 DL-025 and #96 DL-009 did. (#209 DL-026 instead left the class to the
findings-ledger row "commit subject cap"; the conductor picks the path.)

### B2 — `NotAConstantError` takes no `details` and is raised with positional arguments
Severity: B
Location: test/test_git_hooks.py § `NotAConstantError`, `constant_value`
Defect: `class NotAConstantError(ValueError)` defines no `__init__(message, details=None)`, and `constant_value` raises
`NotAConstantError(ast.dump(node))`. The test suites' convention is an exception taking `(message, details=None)`,
raised with keywords: `test/git_hook_stubs.py` `GitHookStubsError`, `test/test_github_graphql_contract.py`
`DocumentSyntaxError(ValueError)`, `test/test_forge_support.py` `_BodyFailure`.
Material-because: unmaintainable-by-rule `coding-standards.md` (rule 5: custom exceptions take a `details=None`
default kwarg; rule 4: named parameters at all call sites).
Proposed-edit: Give the class the body

```
    def __init__(self, message: str, details: Optional[Any] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details
```

and replace `raise NotAConstantError(ast.dump(node))` with `raise NotAConstantError(message=ast.dump(node=node))`
(`Any` and `Optional` are already imported).

### B3 — New call sites pass positional arguments
Severity: B
Location: src/hooks/tests/test_bypass_spellings.py § `test_the_hooks_path_refusal_names_no_hooks_directory`;
test/test_git_hooks.py § `work_tree_files`, `stub_log`, `World.chained_stub`
Defect: The new code calls `@pytest.mark.parametrize("command", HOOKS_PATH_BYPASSES)`,
`gate_tdd.run(_ctx(tmp_path, command))`, `top.rglob("*")`, `stub.with_name(f"{stub.name}{STUB_LOG_SUFFIX}")` and
`stub.with_name(f"{name}{STUB_STATUS_SUFFIX}")` with positional arguments. The same change writes the keyword forms
elsewhere: `pytest.mark.parametrize(argnames=..., argvalues=..., ids=...)` in
`src/hooks/tests/test_gate_git_hooks.py` and `root.rglob(pattern="*")` in `src/payload/test/test_setup_hooks.py`
`tree_snapshot`. (The two pre-existing rows of `test_bypass_spellings.py` that use the positional form are outside
this change.)
Material-because: unmaintainable-by-rule `coding-standards.md` rule 4 (named parameters at all call sites).
Proposed-edit: `@pytest.mark.parametrize(argnames="command", argvalues=HOOKS_PATH_BYPASSES)`;
`decision = gate_tdd.run(ctx=_ctx(tmp_path=tmp_path, command=command))`; `for path in sorted(top.rglob(pattern="*"))`;
`return stub.with_name(name=f"{stub.name}{STUB_LOG_SUFFIX}")`;
`write_file(path=stub.with_name(name=f"{name}{STUB_STATUS_SUFFIX}"), data=str(status).encode(encoding=ASCII))`.

### D1 — `HOOK_NAMES` repeats the literals it sits beside
Severity: D
Location: src/payload/scripts/setup_hooks.py § the framework hook directory constants
Defect: `HOOK_NAMES: Tuple[str, ...] = ("pre-commit", "pre-push")` follows `HOOK_PRE_COMMIT` and `HOOK_PRE_PUSH`, which
hold the same strings; `src/payload/test/test_setup_hooks.py` writes `HOOK_NAMES = (HOOK_PRE_COMMIT, HOOK_PRE_PUSH)`.
Proposed-edit: `HOOK_NAMES: Tuple[str, ...] = (HOOK_PRE_COMMIT, HOOK_PRE_PUSH)`.

NOT-CLEAN (0 A, 3 B)
