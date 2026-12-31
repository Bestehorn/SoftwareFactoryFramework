# Standards review — issue #106, VERIFY iteration 01 (the implemented diff)

Reviewed: `283b33a..0ec4326` as committed (`git show 0ec4326:<path>`), against `.claude/rules/` and `CLAUDE.md`.

No finding on these points:
- `ruff check` and `ruff format --check` pass on all eleven changed Python files (HEAD's copies through stdin), so the
  120 columns and the py39 profile hold.
- Shipped code imports only the standard library and `hooklib`. Hypothesis appears only in the unshipped
  `test/test_gate_fleet_stop_properties.py`.
- `pathlib` is used throughout. There is no `print`, and no environment variable is read or set.
- `FleetStopError(lib.FleetError)` inherits `details=None`.
- The gate's `HOOK`/`EVENT`/`ORDER`/`SHELL_TOOLS`/`TOOLS` header follows its siblings.
- No `config/toolchain.json` installed path is edited.
- No commit carries an attribution trailer, and the branch name is descriptive.
- The scanner is design C4's choice over `lib.command_segments` and `shlex`, so it is not a duplication.

### S-C1 — Calls the diff edits or adds keep positional arguments
Severity: C
Location: src/hooks/gate_reinject.py § run: the `INJECTED`, `BROKEN`, `UNREGISTERED_SINGLETON` and `UNREGISTERED`
  `ctx.log` calls. src/hooks/gate_fleet_stop.py § _is_branch_push, stop_message: `lib.is_placeholder(branch)`.
  src/hooks/gate_issue_loop.py § _brake_message, _handoff_message: `_first_number(pr)`.
Defect: `coding-standards.md` §4 requires named parameters at every call site. The diff extends the detail of four
  `ctx.log(HOOK, "<DECISION>", …)` calls with `fleet_log`, and each still passes three positional arguments. The new
  `is_placeholder` and `_first_number` calls pass their single argument positionally.
Why C: these shapes are the codebase's dominant form. `src/hooks/gate_*.py` has 49 `ctx.log(HOOK, …)` calls against 8
  named ones, and every `is_placeholder` call in `src/hooks/` is positional. Every call with two or more arguments that
  the diff adds is named: `ctx.log(hook=…)` in `gate_stop_failure.run` and `gate_fleet_stop.run`, and the
  `_handoff_message`, `_brake_message` and `_contract_message` calls.
Proposed-edit: `ctx.log(hook=HOOK, decision="INJECTED", detail=…)`, and the same for `BROKEN`,
  `UNREGISTERED_SINGLETON` and `UNREGISTERED`; `lib.is_placeholder(value=branch)`; `_first_number(value=pr)`.

### S-C2 — Lines the diff rewrote still use literal JSON keys
Severity: C
Location: src/hooks/gate_issue_loop.py § run, the brake's `watchdog=lib.watchdog_armed(ctx.payload.data.get(
  "session_crons"))`. src/hooks/tests/test_stop_gates.py § Freshness.ctx, `json.dumps(obj={"session_id": …, "cwd":
  …, "hook_event_name": "Stop"})`.
Defect: `coding-standards.md` §1 requires constants for JSON fields. The diff rewrites both lines (named arguments, and
  `ctx` split out of `Freshness.run`) but keeps the literal keys. The same diff adds `PAYLOAD_SESSION_ID`,
  `PAYLOAD_CWD`, `PAYLOAD_EVENT`, `STOP_EVENT_NAME` and `PAYLOAD_SESSION_CRONS` to `test_stop_gates.py`.
Why C: both literals predate the change, in the base `run` and `Freshness.run`. The module's older builders
  (`NO_SID_PAYLOAD`, `Arena.payload`, `Arena.register`) use the same literals, and hooklib defines no `session_crons`
  constant.
Proposed-edit: in `Freshness.ctx`, `json.dumps(obj={PAYLOAD_SESSION_ID: SID, PAYLOAD_CWD: self.root.as_posix(),
  PAYLOAD_EVENT: STOP_EVENT_NAME})`. In `gate_issue_loop.py`, add a module constant
  `FIELD_SESSION_CRONS = "session_crons"` and read `ctx.payload.data.get(FIELD_SESSION_CRONS)`.

### S-C3 — The design doc's hook table still queues a resume request for every resumable failure
Severity: C
Location: docs/design/agents/spec-workflow.md § The hooks (in `src/hooks/`), the `gate_stop_failure.py` row
Defect: The row says the gate writes `.resume-requests/<run-id>.json` "for claimed, unreleased work with a resumable
  error class". Since `gate_stop_failure.run` gained its `ctx.live_fleet_leg()` branch, it writes none while the fleet
  keeper owns the session. The diff adds that clause to `prompts/setup-claude.txt` and
  `clients/claude/docs/run-identity.md`, but not to this row (`post-activity.md` §3, §4).
Why C: design.md § Files does not name this doc. Its table is not an inventory: it has no row for `gate_claim.py`,
  `gate_filing.py`, `gate_no_env_vars.py`, `gate_scoped_temp.py` or `gate_framework_paths.py`. So no
  `gate_fleet_stop.py` row is owed; only the existing row needs narrowing.
Proposed-edit: append to that row's "Does" cell: "None is written while the fleet keeper owns the session: the keeper
  resumes the leg."

CLEAN

Verdict: READY (A+B = 0)
