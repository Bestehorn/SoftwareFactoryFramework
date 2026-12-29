# spec-review — design iteration 01 (issue #99, client-contract suite, tier M)

### A1 — The AC-2.4 and UB-3 oracles forbid every process start, but `install_framework` starts two
Severity: A
Location: design.md § Correctness Properties AC-2.4, UB-3
Defect: AC-2.4 runs `install_framework` with "the AC-1.3 guard" active, which patches `subprocess.Popen.__init__` to raise, while `hook_files` runs `git ls-files` and `install_framework` runs `hooks.py registration` as subprocesses (§ The installed clone); UB-3 wraps every new default test's subject in the same guard, the AC-1.2 `collect_only` subprocess included.
Material-because: AC-2.4 — the default test cannot pass as specified.
Proposed-edit: AC-2.4: replace "(the AC-1.3 guard is active)" with "(`socket.socket.connect` and every open under `credentials/` patched to raise)". UB-3: replace "the AC-1.3 guard around every new default test's subject" with "the AC-1.3 socket and credential patches around every new default test's subject, and no default test's subprocess argv names `claude`".

### A2 — The registration subprocess writes `__pycache__/` into `.claude/hooks/`, which the AC-2.2 oracle forbids
Severity: A
Location: design.md § Correctness Properties AC-2.2 (and AC-2.4, which applies it)
Defect: the oracle requires "no other file exists under `.claude/hooks/`", but `[sys.executable, "-I", "<clone>/.claude/hooks/hooks.py", "registration"]` imports `hooklib` from that directory (`src/hooks/hooks.py`: `sys.path.insert(0, str(HERE))`, `import hooklib`), and `-I` does not imply `-B`, so `.claude/hooks/__pycache__/` exists after every install.
Material-because: AC-2.4 — the check fails on a correct install.
Proposed-edit: "every `hook_files` target exists with identical bytes, and every other path under `.claude/hooks/` lies in a `__pycache__/` directory."

### A3 — UB-1's oracle is red on the unchanged shipped code
Severity: A
Location: design.md § Correctness Properties UB-1
Defect: the oracle bans any "path literal naming `test/`" under `src/hooks/` and `src/payload/`, but `src/payload/scripts/run_checks.py` already returns the argv literal `"test/e2e"` for the e2e group, and the suites `src/payload/test/` and `src/hooks/tests/` hold many `test/` literals.
Material-because: UB-1 — a test that fails before and after the change protects nothing (regression).
Proposed-edit: "an AST scan of `src/hooks/` and `src/payload/` finds no import of a module under `test/`, and no import of, or string literal naming, `fleet_support`, `client_contract` or `forge_ephemeral`."

### A4 — `message.usage` is both flattened away and required
Severity: A
Location: design.md § The capture hook and the shapes (`shape_of`; the required keys)
Defect: `nested` flattens `message.usage` of `assistant` "into dotted keys", as it flattens `usage` of `result` (whose required list names only `usage.*` children), so no shape holds a `message.usage` key, yet `assistant` marks `message.usage` required; `compare` reports it missing on every `assistant` event.
Material-because: AC-6.3 / wrong-behaviour — every scenario ends in a failing `assert not problems`.
Proposed-edit: "A key named in `nested` is flattened one level into dotted keys: `usage` for `result`, `message` for `assistant` and `user`."

### A5 — The held session's prompt needs a runtime path, but plans are module-level constants
Severity: A
Location: design.md § Scenario: `contract_cold_resume.py` (`H`); § Correctness Properties AC-3.2
Defect: AC-3.2's AST rule allows `SessionPlan(...)` only at module level and `arguments` passes `plan.prompt` verbatim, but H's prompt names `<workspace>/never-written`, a `tempfile.mkdtemp` directory that exists only once the fixture runs.
Material-because: AC-3.2 — H's plan either escapes the argument-list test (built at run time) or cannot be written.
Proposed-edit: in H's bullet, replace "`--file <workspace>/never-written`" with "`--file never-written` (relative to the clone, the session's working directory, so the prompt is a module-level constant)".

### B1 — `RELIED_ON` cannot record a refutation of one signal of an assumption
Severity: B
Location: design.md § Verdict lines (`RELIED_ON`, `expectation_problem`)
Defect: `RELIED_ON` maps an assumption to one verdict, but one module judges several signals per assumption (`contract_resume.py`: three for `§2 Hook check`, three for `§6.2`, two for `§6.7`); when one signal is refuted and a sibling proven, no `RELIED_ON` value matches both, so the rewritten scenario stays red.
Material-because: AC-9.1 (the rewrite asserts what the amended plan relies on and keeps running) and AC-9.2 (its entries wait for a first green run).
Proposed-edit: "Each scenario module then holds `RELIED_ON`, which maps each (`assumption`, `signal`) pair it judges to the verdict the plan relies on (`proven` today)."

### C1 — `steward_queue` is module-scoped
Severity: C
Location: design.md § The installed clone (conftest fixture)
Defect: `test/forge/forge_merge_steward.py` declares `steward_queue` with `@pytest.fixture(scope="module")`, so "function-scoped, like `steward_queue`" is false.
Proposed-edit: "is function-scoped; like `test/forge/forge_merge_steward.py` `steward_queue`, it provisions a repository of its own."

### C2 — `capture_hook.py` cannot import `payload_shapes` by name under `-I`
Severity: C
Location: design.md § Sessions (`write_settings` `capture`); § The capture hook and the shapes
Defect: the hook runs as `sys.executable -I capture_hook.py`, and `-I` leaves the script's directory off `sys.path`, so the by-name import § Collection gives the scenarios fails there and every capture file stays empty.
Proposed-edit: add to the capture hook paragraph: "It loads `payload_shapes.py` from its own directory by path."

### C3 — How the default tests reach the helpers and `PLANS` is unstated
Severity: C
Location: design.md § Collection; § Testing Strategy
Defect: under `--import-mode=importlib` the default tests cannot import the helpers, nor the `contract_*.py` modules that import them by bare name, to read `PLANS` and `PROBE_PLAN`.
Proposed-edit: add to § Collection: "The default tests load each helper by path under its bare module name, before the modules that import it, then each `contract_*.py` and `runner_probe.py`."

### C4 — The AC-7.4 recipe oracle omits one of the four removals
Severity: C
Location: design.md § Correctness Properties AC-7.4
Defect: AC-7.4 names `AWS_EC2_METADATA_DISABLED` true; the offline oracle does not check it.
Proposed-edit: "…plus the four, empty, `AWS_EC2_METADATA_DISABLED` is `true`, and both files exist empty."

### C5 — The test lists of `test_client_contract_layout.py` disagree with the mapping
Severity: C
Location: design.md § Components (its row); § Testing Strategy
Defect: the Acceptance Criteria Mapping gives AC-3.4, AC-4.1, AC-4.2 (and the AC-7.4 recipe) to `test/test_client_contract_layout.py`; the Testing Strategy list omits AC-3.4, AC-4.1 and AC-4.2, and the Components row omits all four.
Proposed-edit: add those ids to the Components row and a Testing Strategy line "AC-3.4, AC-4.1, AC-4.2: `require`, `log_verdict` and `expectation_problem` on synthetic inputs".

### C6 — One result line per assumption, but verdicts are per signal
Severity: C
Location: design.md § Recording verdicts (first bullet)
Defect: the dated line carries one `<verdict>` per assumption while an assumption has up to three signals with their own verdicts; how they combine is unstated (AC-9.2).
Proposed-edit: "one dated line `Result <date>: <signal> <verdict>, …; Claude Code <version>, run <id>`".

### D1 — `cdk/settings.py` imports more than `re` and `pathlib`
Severity: D
Location: design.md § The probe
Defect: it also imports `typing` (`TYPE_CHECKING`).
Proposed-edit: "it imports only the standard library (`re`, `pathlib`, `typing`)".

NOT-CLEAN (5 A, 1 B)
