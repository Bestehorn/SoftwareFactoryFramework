# DevOps / IaC review — iteration 02 (delta: design.md, requirements.md Residuals)

## Closure of iteration-01 findings

| ID | Status | Revised text |
|---|---|---|
| A1 | CLOSED | Testing Strategy: "`src/hooks/tests/` ships to every project (`run_checks.py` `hook_suite_argv`), so its new module imports pytest and the standard library only; a test that needs Hypothesis or `src/payload/` is in `test/`". It also says "`test/test_gate_framework_paths_contract.py` (new, not shipped)". Correctness Properties AC-8.5 and mapping row AC-8.5 name that module. `test/` already imports Hypothesis (e.g. `test/test_forge_support.py`), `pyproject.toml` dev extras list `hypothesis`, and `testpaths` holds `test`, so CI collects it. |
| B1 | CLOSED | D13: "Each `clients/kiro/agents/*.json` gains, in `hooks.preToolUse` (created where `hooks` holds none), the entry `{"command": kiro_command("preToolUse"), "matcher": "fs_write"}`; a descriptor with an `execute_bash` entry keeps it beside the new one." Checked against the 20 descriptors: 8 hold a `preToolUse` `execute_bash` entry. The other 12 hold `"hooks": {}`; `spec-prompt-author-agent.json` writes its `{}` across two lines. The sentence covers all 20, and the descriptors that also hold `agentSpawn`/`stop` keep them. |
| C1 | PARTLY | design Residuals: "Write tool calls now start the dispatcher; `clients/claude/rules/native-tools-over-shell.md` says they fire no hook." Operability "Deployment" still states no cost. Does not gate. |
| C2 | CLOSED | Operability "Deployment": "Structured unions act from the update after it, and the classes of locked files, merges included, from the one after that (UB-3)". requirements Residuals has the same timing. |
| C3 | CLOSED | Operability "Rollback" and the Residual "An older engine's `apply` … writes a lock without the new members". The route as stated is safe: a revert restores the lock bytes and the engine of the state before. An older engine meets a classed lock only through a later commit that the revert leaves in place, such as an `own` commit, and the bullet's drift sentence describes that case correctly. |
| C4 | PARTLY | D6: "a `conflict` left to the update run, which merges it as a `changed since install` path (D14)" closes the first point. No Residual records the gate's missing `ctx.log`, or a `changed since install` that carries no reason. Operability "Logs" is unchanged. Does not gate. |
| C5 | CLOSED | D12: "0 names the branch, 1 is a detached HEAD, and any other status, or a git that cannot start or finish, is a `HEAD` the gate cannot read … allows the call". `test_reftable_head_is_asked_of_git` pins 0, 1, 128 and `OSError`. |
| C6 | CLOSED | D12 "The message" names the path and the two routes only. |
| D1 | CLOSED | These Components rows now list the gate and the new e2e module: `src/hooks/hooks.py` usage docstring, `prompts/setup-claude.txt` Part 12.1, and `docs/forLLMConsumption.md` ("the `installer-e2e` job's new module"). |

## New findings

### N1 — The shipped gate test is pointed at a load path that does not exist in an installed project
Severity: C
Location: design.md § Testing Strategy (opening paragraph)
Defect: The paragraph says "gate tests load the gate by path in the test body, as `test/test_kiro_hook_commands.py` loads `kiro_hooks.py`". That module resolves `ROOT / "src" / "hooks"` from the repository root. In an installed project the shipped `test_gate_framework_paths.py` runs from `.claude/hooks/tests/`, where that base does not exist. The shipped suite's own precedent is `HOOKS_DIR = Path(__file__).resolve().parent.parent` (`test_dispatcher.py`, `test_delivery_gates.py`, `test_framework_follow.py`).
Proposed-edit: Replace that clause with: "gate tests load the gate by path in the test body. The shipped module loads it from its own `HOOKS_DIR` (`Path(__file__).resolve().parent.parent`, as `src/hooks/tests/test_dispatcher.py` names it). The `test/` module loads it from `src/hooks/`, as `test/test_kiro_hook_commands.py` loads `kiro_hooks.py`."

### N2 — #171's `apply --rollback` invalidates the Rollback bullet's premise, and a rollback across this release would delete the framework entries
Severity: C
Location: design.md § Operability "Rollback"; § Residuals, first bullet (#171)
Defect: The bullet says "`apply` refuses an older tag (#168 AC-4.3), so a rollback reverts the update's merge". That stops being true when #171 lands. Its branch adds `--rollback` to `plan` and `apply` (`cli.OPTION_ROLLBACK`; #171 design D5, the route for a squash-merged update), and `origin/main` does not have it yet.

Suppose an engine with this change runs `apply --rollback` to a release that has no `structured` member. D4 "Paths judged" then judges the three paths from the lock alone ("its own entries are removed"). The union deletes everything the lock records as the framework's own:
- the dispatcher hook groups;
- the framework `Read(...)` deny rules;
- `## Always` and `## Fleet conventions`, even tailored ones, because AC-4.2's customisation test compares against the target's entries and the target has none;
- the framework `.gitignore` lines.

AC-4.1 requires this removal, so preventing it is beyond this ask. The deletions do appear in the rollback PR's diff (Security Considerations).
Proposed-edit:
- Rollback bullet, first sentence: "A merge-committed update is rolled back by reverting its merge, which restores the lock and the engine of the state before it."
- Append to the #171 Residual: "With #171's `apply --release <older> --rollback`, a target that has no `structured` member removes every entry the lock records as the framework's own (D4, AC-4.1). This is routed with #171."

## Delta checked and CLEAN
- Nothing shipped imports Hypothesis or `src/payload/`:
  - The shipped test is pytest and the standard library only.
  - The contract test is in `test/`, which no layout row ships.
  - The rows that ship `src/payload/test/` are four exact files (`layout.json`), none of them an installer test.
  - No row maps `templates/framework-entries/` (D3).
  - The new engine modules ship through the `scripts/framework_installer/` prefix row and name no third-party import.
- The shipped hook suite still runs in an installed project. `hook_suite_argv` runs `.claude/hooks/tests`, whose `conftest.py` puts `HOOKS_DIR` first on `sys.path`. Shipped tests already start git in temporary repositories (`test_dispatcher.py` `_git`), so the new module's real repositories need nothing the suite does not already need.
- CI is unchanged. `testpaths` collects the new `test/` module in the `verify` job's tests leg, and the e2e module goes through the existing `installer-e2e` collection (iteration 01).

Verdict: READY — CLEAN, A+B = 0
