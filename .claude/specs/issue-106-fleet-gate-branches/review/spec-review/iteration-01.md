# spec-review — design iteration 01 — issue #106

### A1 — P-AC3 generates a drain command the gate must refuse
Severity: A
Location: design.md § Correctness Properties, P-AC3 `MESSAGE`
Defect: `MESSAGE`'s alphabet holds `$` and `(`, so `test_drain_commands_are_allowed` can draw `git commit -m "$("`, which the Glossary "Drain command" and D5 (`FORBIDDEN_ANYWHERE = ("\\", "`", "$(")`, raised "first") refuse anywhere; the comment "quoted: inert" is false for `$(` (D5 itself cites the Bash manual: command substitution runs inside double quotes).
Material-because: AC-3.2's property and AC-3.3 cannot both hold, so a correct gate fails or flakes its own suite, and the only way to green admits `$(` inside quotes — security.
Proposed-edit: `MESSAGE = st.text(alphabet=string.ascii_letters + " ;&|<>()#'", min_size=1, max_size=20)  # quoted: inert`

### B1 — a Hypothesis property in a test module that ships to every project
Severity: B
Location: design.md § Correctness Properties (P-AC3); § Testing Strategy, `test_fleet_gates.py` rows `test_drain_commands_are_allowed`, `test_one_poison_refuses_a_drain_command`
Defect: `src/hooks/` ships whole, `tests/` included (`framework_installer/layout.json` rows `src/hooks/` → `.claude/hooks/`, `.kiro/hooks-bin/`), and projects run that suite with pytest only (`prompts/setup-claude.txt`: `python -m pytest .claude/hooks/tests`; `run_checks.py` runs `.claude/hooks/tests`). No `src/hooks/tests` module imports Hypothesis, and `test_gate_framework_paths.py` states the rule: "This file ships to every project: pytest and the standard library only (the Hypothesis property … live in the unshipped `test/test_gate_framework_paths_contract.py`)".
Material-because: regression — `.claude/hooks/tests` fails to collect in an installed project without Hypothesis; unmaintainable-by-rule `tech-stack.md` ("only the test suites need pytest").
Proposed-edit: § Testing Strategy, replace the P-AC3 row with "`test/test_gate_fleet_stop_contract.py` (unshipped; loads `gate_fleet_stop` from `src/hooks/` as `test/test_gate_framework_paths_contract.py` loads its gate): P-AC3 below. `test_fleet_gates.py` is pytest and the standard library only."; § Acceptance Criteria Mapping, AC-3.1 to AC-3.4: "`test_fleet_gates.py`; P-AC3 in `test/test_gate_fleet_stop_contract.py`".

### B2 — AC-1.3 contradicts AC-5.2 for the issue-loop gate
Severity: B
Location: requirements.md § AC-1.3
Defect: AC-1.3 requires the fleet waits in the contract "the issue-loop gate gives a live fleet leg", with no MODE condition; AC-5.2 and D3 (`fleet_leg()` = `mode_is_fleet(mode) and ctx.live_fleet_leg()`, C2) give a live leg outside the fleet mode today's `CONTRACT_TEXT`, which holds `wait-landed`. AC-1.2, AC-1.4, AC-1.5 and AC-4.2 say "in the fleet mode"; AC-1.3 does not.
Material-because: AC-1.3 is contradicted by AC-5.2 and by D3, so either implementation is wrong-behaviour against one criterion.
Proposed-edit: "**AC-1.3** WHEN the session-start gate gives a live fleet leg, or the issue-loop gate gives a live fleet leg in the fleet mode, the continuous-work contract, THE contract SHALL tell the leg to park at a wait it does not hold in the session, and SHALL tell it to arm no watchdog."

### C1 — the AC-3 residual is routed to an issue that does not own it
Severity: C
Location: requirements.md § Residuals (second bullet); design.md § Residuals; C3
Defect: the plan's K1 #107 section holds no settings; the Claude fleet settings template is K2 #110's (`templates/fleet/`), whose criteria hold no hook registration; and "a wider `TOOLS`" widens the shared matcher (`hooks.tool_matcher` is the union), which is not leg-only and is the cost C3 rejects. The narrowing itself (shell and write tools) is sound per C3.
Proposed-edit: "Tools outside today's PreToolUse matcher (Read, Grep, Glob, Task, WebFetch, MCP tools) are not refused, which narrows the issue's AC-3; refusing them needs a registration only legs load, which no open issue's criteria hold: a findings-ledger row and a comment on K2 #110, which writes the fleet settings template."

### C2 — #104 clauses narrowed but not named
Severity: C
Location: requirements.md § Overview (last sentence); § UB-4
Defect: a working live leg now gets other issue-loop texts and no stop-failure request, which also narrows #104's UB-1 and AC-2.3 ("IF a run is not an owned parked fleet leg, THEN … `gate_stop_failure` … SHALL answer as they do today"); only UB-9 is named. "Stop gate" is undefined here, while D4/C8 read ownership with no MODE test in the StopFailure gate.
Proposed-edit: Overview: "…so #104's UB-9 now holds for runs outside the fleet mode (UB-4), and #104's UB-1 and AC-2.3 for every session that is not a live fleet leg." UB-4: "No Stop gate (#104's Glossary) SHALL …".

### C3 — a stopped leg outside the fleet mode cannot park
Severity: C
Location: design.md § Error handling, `gate_fleet_stop` bullet
Defect: "the Stop gates release its `Phase: PARKED` with `PARKED_ON: drain` while its keeper owns it" holds only in the fleet mode (`hooklib.owned_parked_leg` tests `mode_is_fleet`), while the stop gate refuses a live leg in any MODE (C1); a leg that claimed an issue in another MODE is held by the brake.
Proposed-edit: "…while its keeper owns it and its MODE is the fleet mode (#104 D5); a leg that claimed an issue in another MODE is held by the brake until its cap or K6 #117's kill." — and the same as one Residuals line.

### C4 — the AC-1.1 control cannot hold `merge --ff-only`
Severity: C
Location: design.md § Testing Strategy, `test_a_live_leg_is_given_no_desktop_instruction`
Defect: `merge --ff-only` comes only from `hooklib.framework_follow_lines` on a FOLLOW verdict; the row replaces `framework_stale_cached` and `is_main_checkout` only, so the record-less control gets the arena's real verdict.
Proposed-edit: "…and `lib.is_main_checkout` to answer true, and in the control `lib.framework_follow_verdict` to answer FOLLOW: …"

### C5 — prompt texts the change contradicts are not in Files
Severity: C
Location: design.md § Files
Defect: `prompts/setup-claude.txt`'s "The gates the PreToolUse dispatcher runs" list and its StopFailure paragraph ("leaves a resume request for `/supervise`"), and `prompts/setup-kiro.txt`'s PreToolUse paragraph (D5: the gate runs under Kiro) stay as they are.
Proposed-edit: Changed: "`prompts/setup-claude.txt` (the hook inventory, the PreToolUse gate list, the StopFailure paragraph), `prompts/setup-kiro.txt` (its PreToolUse gate list)".

### D1 — AC-1.4: "WHEN the issue-loop gate refuses … at `Phase: QUEUED`" also covers the contract and freshness refusals, which carry no landing text → "WHEN the issue-loop gate's brake refuses …".
### D2 — Glossary "Drain command": "each may carry `-C <dir>`" vs D5 "every `-C` that follows is consumed" → "each may carry one or more `-C <dir>` after `git`".
### D3 — AC-3.1 "names the stop file and the state file" vs D6's no-state variant → "names the stop file and, when the gates name one, the state file".

## Points weighed (no further finding)
- (1) The UB-9 narrowing is required: the ask's AC-5 keys "as today" on the ownership record, so MODE alone (C2's alternative) would give a record-less fleet-mode run the fleet texts. It is stated (Overview, D3, UB-4), and the restated `test_session_verdict.py` test keeps the `owned_parked_leg` assertion in every row; the gap is C2 only.
- (2) Tools not routed: C1.
- (3) `git add` in "the commit": sound — a new file cannot be committed without it, and `hooks.dispatch` runs every later PreToolUse gate on an allowed call (it breaks only on a block).
- (4) The `/work-issue` Fleet leg section: G2 #108's (plan § G2; design report: "a PR CI wait stays in-session (G2 #108)").
- (5) `CONTRACT_VERSION`: `src/hooks/MIGRATION.md` §3 bumps it for a contract change; `CONTRACT` and `CONTRACT_TEXT` are unchanged.

Verdict: NOT-READY — A+B = 3 — NOT-CLEAN (1 A, 2 B)
