# Standards review — issue #106, design iteration 01

### S-B1 — The P-AC3 Hypothesis property sits in a hook-suite file that ships to every project
Severity: B
Location: design.md § Testing Strategy (`src/hooks/tests/test_fleet_gates.py`, the `test_drain_commands_are_allowed`
and `test_one_poison_refuses_a_drain_command` bullet); § Correctness Properties (P-AC3); § Acceptance Criteria
Mapping (AC-3.1 to AC-3.4); § Files
Defect: The design puts a `hypothesis` import into `src/hooks/tests/test_fleet_gates.py`. The installer copies that
file into every project, because `src/payload/scripts/framework_installer/layout.json` copies `src/hooks/` whole to
`.claude/hooks/` and `.kiro/hooks-bin/`. The design does not flag this as a dependency change, and it breaks the hook
suite's convention, stated in the `src/hooks/tests/test_gate_framework_paths.py` module docstring: "This file ships to
every project: pytest and the standard library only (the Hypothesis property and the pin to the engine's constants
live in the unshipped `test/test_gate_framework_paths_contract.py`)". No module under `src/hooks/tests/` imports
`hypothesis` today.
Material-because: regression. `src/hooks/MIGRATION.md` §7 step 4 runs `python -m pytest .claude/hooks/tests` in a
project ("Zero failures is the criterion"), and no file under `templates/` declares Hypothesis, so the module-level
import makes collection fail there. Also unmaintainable-by-rule `dependencies.md` §1: "Shipped code (`src/hooks/`,
`src/payload/`) is Python 3.9+ standard library only; only the test suites need pytest. A third-party import there is
a dependency change for every project that installs the file — flag it explicitly as a design change". `tech-stack.md`
§ Core says the same.
Proposed-edit:
1. In § Testing Strategy under `src/hooks/tests/test_fleet_gates.py`, replace the P-AC3 bullet with
   "`test_fleet_gates.py` uses pytest and the standard library only, because it ships to every project
   (`.claude/hooks/tests/`)."
2. Add the heading "`test/test_gate_fleet_stop_properties.py` (new, unshipped; it loads `src/hooks/gate_fleet_stop.py`
   by path, as `test/test_gate_framework_paths_contract.py` loads its gate): `test_drain_commands_are_allowed` and
   `test_one_poison_refuses_a_drain_command` (AC-3.2, AC-3.3), P-AC3 below."
3. In § Correctness Properties, write "P-AC3 quantifies over shell commands, so it is a Hypothesis property in the
   unshipped `test/test_gate_fleet_stop_properties.py`:".
4. In § Acceptance Criteria Mapping, set the Tests cell of row AC-3.1 to AC-3.4 to "`test_fleet_gates.py`;
   `test/test_gate_fleet_stop_properties.py` (P-AC3)".
5. In § Files › New, add `test/test_gate_fleet_stop_properties.py`.

### S-C1 — The Files list leaves out the Kiro setup prompt's PreToolUse inventory
Severity: C
Location: design.md § Files; § Operability (Deploy); § D5 Registration
Defect: D5 says the gate runs under Kiro (`kiro_hooks.py` dispatches `pre-tool-use` through `hooks.dispatch`). The
`preToolUse` bullet of `prompts/setup-kiro.txt` lists every gate that a Kiro write call or shell call reaches. The
commit that added the last PreToolUse gate (`0dd51ee`, `framework-paths`) changed both setup prompts, but this design
names only `prompts/setup-claude.txt`. This is not material in M1: Kiro legs come later ("Later: Kiro parity",
`docs/reports/fleet-keeper-design-2026-12-04.md`), so no stop file exists for a Kiro session.
Proposed-edit: in § Files › Changed and in § Operability Deploy, add "`prompts/setup-kiro.txt` (the `preToolUse`
bullet names the fleet stop gate)".

### S-C2 — A second base class for fleet errors
Severity: C
Location: design.md § D5 (Exceptions)
Defect: `FleetStopError(Exception)` repeats `hooklib.FleetError` instead of being grouped under it.
`hooklib.FleetError` is "The base of the fleet errors (#104 design D1)" and already takes `details=None`.
`coding-standards.md` §6 says to group related exceptions under a base class, and §9 to use inheritance to avoid
duplication. This is C, not B, because a gate-local base has precedent (`gate_framework_paths.FrameworkPathsError(Exception)`).
Proposed-edit: replace "`FleetStopError(Exception)` taking `details=None`" with "`FleetStopError(lib.FleetError)`,
which inherits `details=None`".

### S-C3 — The decision log the design cites does not exist
Severity: C
Location: design.md header ("Decisions: `decisions/decision-log.md`"); § Design choices C1 to C8
Defect: The spec directory has no `decisions/` directory, in the worktree or in the main checkout. The tier call and
the C1 to C8 choices between alternatives are owed entries (`agent-state-convention.md` §2 Rule 4). The conductor
writes them as the Authoritative Writer (§1c).
Proposed-edit: no design edit. The conductor appends the DL entries for the tier and for C1 to C8.

### S-D1 — Wording
Severity: D
- design.md § Testing Strategy (`test_session_verdict.py`): the restated test keeps the name
  `test_a_run_failing_one_field_test_never_reaches_the_ownership_check`, but its two fleet-mode rows may now reach
  `fleet_ownership` through `live_fleet_leg`. The name and docstring could say "the parked ownership check".
- `prompts/setup-claude.txt` Part 6, the StopFailure paragraph ("leaves a resume request for `/supervise`"): it could
  take the same keeper clause the design gives the Part 12 `gate_stop_failure.py` entry.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
