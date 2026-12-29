# DevOps / IaC review — iteration 01 (design.md, requirements.md)

### A1 — Two tests in the shipped hook suite cannot pass in an installed project
Severity: A
Location: design.md § Testing Strategy "The gate" (`test_unreadable_lock_is_allowed`, `test_gate_names_the_lock_fields_the_engine_writes`); § Correctness Properties AC-8.5
Defect: `src/hooks/tests/` ships to every project (layout.json rows `src/hooks/` → `.claude/hooks/` and `.kiro/hooks-bin/`; setup-claude.txt Part 12.1 `cp src/hooks/tests/*.py`). There it runs as the `tests` group's `hook-suite` check (`run_checks.py` `hook_suite_argv`) and in update.txt memory-compile item 8. The design gives that suite:
- a Hypothesis import, when no module of `src/hooks/tests/` imports `hypothesis` today and setup-claude.txt installs none;
- a test that loads the engine's `lock` and `ownership` from this repository's `src/payload/`, which no installed project holds.

Material-because: regression — after this release the vendored hook suite fails in installed projects, so their CI and the update run's "Prove it" step go red (`tech-stack.md` "only the test suites need pytest"; `dependencies.md` rule 1).
Proposed-edit: Replace the two bullets with: "`test/test_gate_framework_paths_contract.py` (new, not shipped): `test_unreadable_lock_is_allowed` (Hypothesis) and `test_gate_names_the_lock_fields_the_engine_writes`. It loads `src/hooks/gate_framework_paths.py`, `framework_installer/lock.py` and `ownership.py` by path, as `test/test_kiro_hook_commands.py` loads `kiro_hooks.py`, for the reason its docstring gives. `src/hooks/tests/test_gate_framework_paths.py` imports pytest and the standard library only." Name the new file in Correctness Properties AC-8.5 and in the mapping rows AC-8.2 and AC-8.5.

### B1 — The Kiro registration reaches 8 of the 20 descriptors
Severity: B
Location: design.md § D13 "Kiro"; requirements.md AC-8.1
Defect: D13 adds the `fs_write` entry "beside the `execute_bash` entry", which only 8 descriptors carry: dead-code-removal-agent, doc-reviewer-agent, issue-housekeeping-agent, issue-intake-agent, issue-work-orchestrator, product-management-agent, spec-conductor and spec-implementer. The other 12 have empty `hooks`. All 12 name `write` or `fs_write` in `tools`; spec-author, ci-workflow-agent and code-merge-reviewer are among them.
Material-because: AC-8.1 ("Each `clients/kiro/agents/*.json` descriptor SHALL run its `preToolUse` hook for Kiro's write tools"). Built as written, 12 writer agents are ungated, and `test_every_descriptor_runs_pre_tool_use_for_fs_write` cannot pass.
Proposed-edit: Replace D13's first Kiro sentence with: "Each `clients/kiro/agents/*.json` gains `{"command": kiro_command("preToolUse"), "matcher": "fs_write"}` in `hooks.preToolUse`. It is the second entry in the eight descriptors that carry `execute_bash`, and the only entry in the twelve whose `hooks` is empty. setup-kiro.txt PART 8A.2's `preToolUse` bullet says so."

### C1 — Every write-tool call now starts the dispatcher
Severity: C
Location: design.md § Operability; § Components
Defect: The matcher now names `Write`, `Edit`, `MultiEdit` and `NotebookEdit`, so each such call starts `hooks.py`, even in a project with no lock, where the gate always allows. The `hooks.py` docstring puts a Windows start at "the better part of a second". `clients/claude/rules/native-tools-over-shell.md` ("Write and Edit tools spawn nothing and fire no hook") becomes false.
Proposed-edit: State the cost in Operability "Deployment", and add a Components row that restates that rule sentence.

### C2 — The rollout timing is off by one update
Severity: C
Location: design.md § Operability "Deployment"; requirements.md § Residuals, second bullet
Defect: The lock at the update after the first one records no class. Under UB-3 and DL-003 locked files are then `managed`, so the tolerant rule acts one update later. Only structured unions act at the update after, because D4 "Paths judged" reads them from the target.
Proposed-edit: "Structured unions act from the update after it. Classes of locked files act from the update after that (UB-3)."

### C3 — No rollback statement; a revert to an engine without classes turns `framework-verify` red
Severity: C
Location: design.md § Operability; § Residuals, second bullet
Defect: `apply` refuses an older tag (#168 AC-4.3), so a rollback is a revert of the update merge. The older engine reads the new members safely, because `lock._text`, `_names` and `_files` read members by name. But its `check_offline` names each differing `project`, `merged` or `seeded` file that is not in `left_to_merge` as `differs`, which is drift.
Proposed-edit: Add an Operability "Rollback" bullet with these facts, and extend the Residual with "…and its `verify --offline` reports drift for each such file that differs, until `left_to_merge` lists it."

### C4 — Some new failure modes are not visible to the operator
Severity: C
Location: design.md § D6 "A base that is not the recorded one"; § D12; § Operability "Logs"
Defect: Three gaps:
- D6 says "the update run sees the overlay in the lock", but D14 never sends the update run to the overlays, and this `conflict` looks the same as a textual one.
- `gate_merge_steward` records its refusals with `ctx.log(HOOK, "BLOCK", …)`; the new gate records nothing.
- An overlay that does not apply, or a structured copy that cannot be parsed, shows only as `changed since install`, with no reason.

Proposed-edit: Restate the D6 sentence as "…left to the update run, which merges it as a `changed since install` path (D14)". Record the missing reasons and the missing `ctx.log` as a Residual.

### C5 — The reftable branch read fails closed
Severity: C
Location: design.md § D12 "The branch"
Defect: `hooklib._git` returns `None` for a failed or timed-out call as well as for a detached HEAD. "`None` is a detached HEAD" therefore refuses writes on an update branch whenever git fails, which contradicts "A `HEAD` the gate cannot read allows the call".
Proposed-edit: Choose one: `None` allows the call (fail open), or the conflict is recorded as a Residual.

### C6 — The refusal message claims what AC-2.1 rules out
Severity: C
Location: design.md § D12 "The message"
Defect: "states that the next update replaces the file" is wrong. AC-2.1 leaves a changed managed file as it is and hands it to the update run's merge.
Proposed-edit: Delete "states that the next update replaces the file,".

### D1 — Stale inventories
Severity: D
Location: design.md § Components
Defect: The new gate and the new e2e module go unlisted in three places that the Components table leaves out:
- setup-claude.txt Part 12.1's list of shipped gates;
- the `hooks.py` usage docstring's PreToolUse list;
- `docs/forLLMConsumption.md`'s sentence on what the `installer-e2e` job runs.

## Areas checked and CLEAN
- CI collection, no workflow change needed. `test/e2e_installer/pytest.ini` collects `e2e_*.py`, and `run_tests.py` passes no `-c` or `--rootdir`. The pins in `test_framework_install_ci_job.py` and the `report` job's `needs` are unchanged.
- Git on the runners. `merge-file -p -q` and its exit statuses match git-scm.com git-merge-file. The reftable `HEAD` stub matches git-scm.com reftable "Backward compatibility".
- An older engine reading a classed release. `layout._row` and `parse_layout` read members by name, and no row maps `templates/framework-entries/`.
- Claude registration. `tool_matcher` unions every gate's `TOOLS`. The matcher is an exact-name list (code.claude.com hooks, "Matcher"). update.txt items 6 and 8 re-paste the block and run `registration --check`.
- The e2e check is automated and needs no person, credential or network. The `disabled_gates` off switch exists. No CDK or AWS change.

Verdict: NOT-READY — NOT-CLEAN (1 A, 1 B), A+B = 2
