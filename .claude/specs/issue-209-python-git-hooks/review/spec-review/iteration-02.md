# Spec review, iteration 02 (delta 4563211..95e4337): issue 209 (completeness and internal consistency)

Iteration-01 findings A1, B1 and C1 to C5 are resolved at their fix sites. D1 is resolved by DL-017.

### B1 — The new no-`.githooks` step of `session_start` contradicts AC-2.1, which still requires the write
Severity: B
Location: requirements.md § AC-2.1; design.md § C2 `session_start` step 4; § Correctness Properties AC-2.2
Defect: The new step 4 (R-B3) returns status 1 and writes nothing when `<top>/.githooks` is not a directory. AC-2.1, however, has the gate run `git config --local core.hooksPath .githooks` whenever the mode is not `no-commit` and the value does not resolve, and it has no `.githooks` precondition (AC-1.3 has one: "and that holds `.githooks`"). Step 4 cites AC-2.2, but AC-2.2 applies only when the write failed or the value still does not resolve after it, and in step 4 no write ran.
Material-because: AC-2.1 is contradicted for a work tree without `.githooks`, so one implementation cannot meet both AC-2.1 and the design. The delta's behaviour is UB-8's: `templates/setup-hooks.sh.template` exits 1 at its `HOOKS_DIR` check, before its `git config --local` line.
Proposed-edit: requirements.md AC-2.1: "WHEN a session starts in a working tree whose install mode is not `no-commit`, that holds `.githooks`, and whose effective `core.hooksPath` does not resolve to `.githooks`, the session-start gate SHALL run ..." (the rest unchanged). design.md § C2 `session_start` step 4: "(UB-8)" in place of "(UB-8, AC-2.2)". § Correctness Properties: move "With no `.githooks` in the work tree and a global foreign value, the gate prints the setup command and the path. The config bytes and the listing do not change." from AC-2.2 to UB-8. § Acceptance Criteria Mapping, row "UB-7, UB-8": add `test_gate_git_hooks.py`.

### C1 — `resolves` is True for a `.githooks` value whose directory is missing, so step 4 never sees that case
Severity: C
Location: design.md § C2 `resolves`; `session_start` steps 3 and 4
Defect: `Path.resolve()` is non-strict by default. It "is resolved as far as possible and any remainder is appended without checking whether it exists" (docs.python.org pathlib `Path.resolve`). A local `.githooks` in a tree without the directory therefore passes step 3, and the gate prints nothing although git runs no tracked hook. The glossary defines "Resolves to `.githooks`" as "that working tree's own `.githooks` directory", and UB-8 has the setup step exit non-zero, naming the path.
Proposed-edit: `resolves`: "It is False for None and when `<top>/.githooks` is not a directory. Otherwise it is ..." (the rest unchanged).

### C2 — A `GitAnswer` with plain attributes is not satisfied by the frozen `GitResult` under `mypy src`
Severity: C
Location: design.md § C2 "A git runner (Strategy)"
Defect: `GitAnswer(Protocol)` is declared "with `returncode`, `output` (bytes) and `errors` (text)", but the design does not say that these are read-only. `framework_installer.git.GitResult`, which `IsolatedGit.run` returns, is `@dataclass(frozen=True)`. Mypy treats a protocol variable as settable and makes it read-only only through `@property` (mypy docs, Protocols, "Invariance of protocol attributes"). It reports "expected settable variable, got read-only attribute" for a frozen field, so `ProjectGit` fails as a `GitRunner`, while `mypy src` must stay clean (`test/test_mypy_baseline.py`).
Proposed-edit: "returns a `GitAnswer(Protocol)` whose members `returncode`, `output` (bytes) and `errors` (text) are read-only properties".

### C3 — `GIT_CEILING_DIRECTORIES` at `tmp_path` hides a repository made at `tmp_path` itself from its subdirectories
Severity: C
Location: design.md § Testing Strategy, the paragraph after the layer table
Defect: Git does not "chdir up into" a ceiling directory while it looks for a repository, and only the current directory is exempt (git-scm git, `GIT_CEILING_DIRECTORIES`). A row that runs `git init` in `tmp_path` and then starts the command line from a subdirectory therefore finds no work tree. § C2 "The command line" says the command line "works from anywhere in a work tree".
Proposed-edit: append to the paragraph: "Each row's repositories lie below `tmp_path`, never at it."

Residuals: none.

A 0, B 1, C 3, D 0
NOT-CLEAN (0 A, 1 B)
