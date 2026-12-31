# Standards review — verify iteration 01 (issue #107, keeper core, tier L)

Lane: standards-reviewer. Scope: `git diff origin/main...HEAD` at 44324e3.

### ST-V1-B1 — The forge modules re-implement the package's contract checks and `json_kind`
Severity: B
Location: `src/payload/scripts/fleet_keeper/forge.py` § `ForgeModuleError`, `module_name`, `module_member`,
  `string_member`, `check_forge_module`; `fleet_keeper/forges/github.py` § `JSON_KINDS`, `JSON_NULL`, `json_kind`
Defect: `adapter.py` defines the member checks that its docstring says "D2's checks of this chain share"
  (`owner_name`, `required_member`, `text_member`, `class_member`), and `cli.check_command_module`,
  `stage.check_stage_module` and `runtime.check_runtime_module` use them. `forge.py` instead writes its own set, plus
  an exception class outside `errors.py`, and its copy behaves differently. `string_member` accepts an empty `FORGE`
  or `WRAPPER`, which `text_member` refuses. The `FORGE_CLIENT` test has no `inspect.isabstract` refusal, so an
  abstract client passes discovery and fails later, when `select_forge` constructs it. In `forges/github.py`,
  `json_kind`, `JSON_KINDS` and `JSON_NULL` are identical to `registry.json_kind`'s, which `state.py` already imports.
Material-because: unmaintainable-by-rule `design-principles.md` rule 2 ("reuse before adding new abstractions") and
  `coding-standards.md` rule 9. Design § Components places every `KeeperError` subclass in `errors.py`. DL-040 left
  `ForgeModuleError` local until wave 3, and wave 3's checks then adopted `adapter`'s helpers, which raise `KeeperError`.
Proposed-edit: In `forge.py`, delete `ATTRIBUTE_NAME`, `ABSENT`, `MEMBER_MISSING`, `MEMBER_NOT_STRING`,
  `CLIENT_NOT_FORGE_CLIENT`, `ForgeModuleError`, `module_name`, `module_member` and `string_member`, and the imports
  this leaves unused (`KeeperError`, `Any`). Import `class_member`, `owner_name`, `required_member` and `text_member`
  from `fleet_keeper.adapter`. Replace the body of `check_forge_module` with:
  `owner = owner_name(module=module)`;
  `forge = text_member(owner=owner, member=MEMBER_FORGE, value=required_member(module=module, member=MEMBER_FORGE))`;
  the same line for `wrapper` with `MEMBER_WRAPPER`;
  `class_member(module=module, member=MEMBER_FORGE_CLIENT, base=ForgeClient)`; `return (forge, wrapper)`.
  In the module docstring and in `check_forge_module`'s docstring, replace "``ForgeModuleError``" with
  "``KeeperError``". In `forges/github.py`, delete `JSON_KINDS`, `JSON_NULL` and `json_kind` and add
  `from fleet_keeper.registry import json_kind`. `test_package_contracts_refuse_a_miss` keeps passing: its
  `ProbeForgeClient` is concrete, and discovery refuses a module on any exception.

### ST-V1-B2 — Added call sites pass keyword-capable arguments positionally
Severity: B
Location: `fleet_keeper/installed_hooks.py`, `fleet_keeper/snapshot.py` and `test/e2e/e2e_keeper.py` § module
  `logger`; `fleet_keeper/adapter.py` § `class_member`; `fleet_keeper/commands/_start.py` § `start`;
  `src/payload/test/test_fleet_keeper.py` § `secret_texts`, `wrong_values`, `field_corrupted`, `entry_corrupted`,
  `top_corrupted`, `answer_cases`, `name_tuples`, `issue_summaries`, `run_summaries`, `stamps`, `forge_names`,
  `rule_hits`
Defect: These calls pass an argument by position to a parameter that accepts it by keyword:
  - `logging.getLogger(__name__)` at three sites (`name`);
  - `inspect.isabstract(value)` (`object`);
  - `held.enter_context(HostLock(...))` (`cm`);
  - in the test module, Hypothesis `draw(...)` at eight sites (`strategy`), `.map(lambda ...)` at eleven (`pack`) and
    `st.just(...)` at four (`value`), plus `ast.walk(tree)` (`node`).
  Each signature checked with `inspect.signature` and mypy's typeshed. The same change uses the named form in nine other keeper modules (`logging.getLogger(name=__name__)`). The base suites do too:
  `draw(strategy=...)` at 101 sites, and `.map(pack=...)` and `st.just(value=...)` throughout. `typing.cast` is left
  out of this finding, because mypy refuses `cast` with keyword arguments ("must be called with 2 positional
  arguments", `mypy/semanal.py` `check_fixed_args`).
Material-because: unmaintainable-by-rule `coding-standards.md` rule 4, "Named parameters at all call sites" (the
  file is headed "NO EXCEPTIONS"). This lane graded the same class B in issue 93 verify-01 ST-V1-B1, which included
  `logging.getLogger(__name__)`, and in issues 92 and 97.
Proposed-edit: At the three module loggers, use `logging.getLogger(name=__name__)`. Use `inspect.isabstract(object=value)`
  and `held.enter_context(cm=HostLock(path=context.host_paths.lock))`. In `test_fleet_keeper.py`, name the argument
  at every listed site: `draw(strategy=...)`, `.map(pack=...)`, `st.just(value=...)` and `ast.walk(node=tree)`.

### ST-V1-B3 — Four commit subjects exceed 72 characters
Severity: B
Location: commits `8e2863a`, `20ce92c`, `6cdcb41`, `3efbb6d` § subject line
Defect: `git log --format=%s origin/main..HEAD` gives subjects of 77, 109, 77 and 73 characters.
Material-because: unmaintainable-by-rule `no-ai-attribution.md` ("commit subjects imperative, ≤72 chars, describing
  the change"). Issue 93 verify-01 B2, issue 101 verify B2 and issue 96 verify-01 B3 graded the same defect B.
Proposed-edit: Reword the four commits before the push:
  - `8e2863a` → "Add the keeper package root, hooks loader, discovery, schedule, paths" (69);
  - `20ce92c` → "Add the keeper's lock, config, registry, release, adapters and forge" (68), with the full list moved
    into the body;
  - `6cdcb41` → "Add the keeper's stage contract, issue cache, CLI and status command" (68);
  - `3efbb6d` → "Revise the keeper core spec of issue 107 after design review 01" (63).
  `git ls-remote origin refs/heads/issue-107-keeper-core` prints nothing, so the branch is not on the origin and no
  force-push is involved. The rewrite has to replay merge `0e20fe9` (`--rebase-merges`) with DL-044's resolution.

### ST-V1-C1 — The tick loop takes the snapshot's field names from a discovered command module
Severity: C
Location: `fleet_keeper/loop.py` § imports from `fleet_keeper.commands.status`; `commands/status.py` § `FIELD_KEEPER_ID`,
  `keeper_shown`
Defect: `loop.py` writes the status snapshot, but it imports `FIELD_IDLE`, `FIELD_KEEPER_ID`, `FIELD_LAST_TICK`,
  `FIELD_OUTCOME`, `FIELD_PROJECTS` and `FIELD_STARTED_AT` from `commands/status.py`, a D2 plug-in module, so the core
  depends on a module of a discovered package. `snapshot.py` already holds the snapshot's `FIELD_MODE`. Separately,
  `status.keeper_shown` reads the heartbeat's id through its own `"keeper_id"` constant. `loop._write_heartbeat`
  writes that id with `hooklib.FLEET_FIELD_KEEPER_ID`, and `snapshot.beat_is_live` reads it the same way.
Proposed-edit: Move the six constants into `snapshot.py` beside `FIELD_MODE`, and import them from there in
  `loop.py` and `commands/status.py`. In `keeper_shown`, read `hooklib.FLEET_FIELD_KEEPER_ID`.

### ST-V1-D1 — One encoding constant, six definitions
Severity: D
Location: `config.py`, `registry.py`, `state.py`, `snapshot.py`, `commands/status.py` § `TEXT_ENCODING`;
  `forges/github.py` § `STREAM_ENCODING`
Defect: Each module defines `"utf-8"` again.
Proposed-edit: Optional: define it once (for example in `paths.py`) and import it.

No finding on these checks:
- `ruff check` and `ruff format --check` pass on the 39 changed Python files.
- The 35 shipped modules parse with `feature_version=(3, 9)`.
- Nothing calls `print`, `os.path` or `os.environ`, uses a relative import or reads JSON through a literal key, and
  no shipped import is outside the standard library.
- Every module has a docstring, and every `KeeperError` takes `details=None`.
- The map is 26,312 bytes, and the three ledger rows are 230, 226 and 205 bytes.
- No commit carries a tool trailer.

Findings: 0A, 3B, 1C, 1D
Verdict: NOT-READY
