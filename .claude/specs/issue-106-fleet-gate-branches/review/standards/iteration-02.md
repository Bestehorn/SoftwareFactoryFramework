# Standards review — issue #106, design iteration 02 (delta)

## Iteration-01 findings

S-B1 (Hypothesis in the shipped hook suite): RESOLVED.
- All five parts of the proposed edit are in design.md. § Testing Strategy moves `test_drain_commands_are_allowed` and
  `test_one_poison_refuses_a_drain_command` under the new heading `test/test_gate_fleet_stop_properties.py`, which is
  unshipped and loads the gate by path. § Correctness Properties names that file for P-AC3. The § Acceptance Criteria
  Mapping row AC-3.1 to AC-3.4 and § Files › New list it.
- The file is unshipped. `src/payload/scripts/framework_installer/layout.json` copies `src/hooks/` and the named
  `src/payload/test/*` files into a project. No entry has a repository `test/` file as its source, and no file under
  `config/` names the new module or its precedent `test/test_gate_framework_paths_contract.py`. The precedent's module
  docstring says: "Hypothesis is a dev dependency, so this module lives in `test/` and is never installed into a
  project". `hypothesis` is in `pyproject.toml` `[project.optional-dependencies]` `dev`, and `testpaths` includes `test`.
- `test_fleet_gates.py` is now "pytest and the standard library only, and no sibling test module". The hook suite does
  the same: no module under `src/hooks/tests/` imports a sibling, and `conftest.py` inserts only `HOOKS_DIR`. The
  by-path load names a helper that exists, `test_gate_framework_paths.load_gate`.

Applied C items:
- S-C1 applied. `prompts/setup-kiro.txt` is in § Files › Changed and § Operability Deploy, and its `preToolUse`
  bullet (the `framework-paths`, `no-env-vars` … gate list) is there to take the entry. The `prompts/setup-claude.txt`
  Files entry now also names the PreToolUse gate list and Part 6's StopFailure paragraph (S-D1).
- S-C2 applied. The design now has `FleetStopError(lib.FleetError)`, and `hooklib.FleetError.__init__(self, message,
  details=None)` supplies the inherited default (`coding-standards.md` §5, §6). No `except FleetError` exists under
  `src/hooks/`, so the regrouping changes no handler.
- S-C3 applied. `decisions/decision-log.md` holds DL-001 (the tier) and DL-002 to DL-009 (C1 to C8, the fail
  direction and `ORDER`). Every heading has the shape `## DL-<nnn> — <ISO-timestamp> — <agent-name> — phase:<PHASE>`,
  and the ids rise one at a time. Every entry carries Decision, Driver, Evidence and Artifacts touched. Alternatives
  appear only where some exist (§2 Rule 5), and no Evidence cites a line number. The cited evidence resolves: `prompt.md`
  has "Tier: M", and `review/security/iteration-01.md#C2` and `review/devops/iteration-01.md#C2` exist.

## New in the revision

The revision breaks no project rule. The symbols the revised tests name all exist: `lib.FollowVerdict(verdict, paths,
more, runs)`, `lib.FOLLOW`, `hooks.dispatch(..., host_root=)`, `test_stop_gates.FleetArena.loop_decisions`,
`test_stop_gates.HOOKS_DIR`, and `test_reinject.HOOKS` with its `dispatch` helper. The `<who>` detail follows the
precedents `gate_no_idle_wait` (`run={run_dir.name}`) and `gate_issue_loop` (`run={sid[:8]}`). The rollback switch is a
config file that each dispatch reads (`hooks.disabled_gates`), not an environment variable. The narrowing of #104's
UB-1 and AC-2.3 is flagged in requirements.md § Overview and DL-003, as `design-principles.md` §3 asks. Both artefacts
are under the M caps, and each `## Residuals` is within its 10 lines.

### S-C4 — Three residuals now go to the findings ledger, and § Files does not name it
Severity: C
Location: design.md § Files › Changed; design.md § Residuals; requirements.md § Residuals
Defect: The revision sends three residuals to "a findings-ledger row": the tools the matcher does not route, the
`BRANCH` shape, and the unconstrained `<remote>`. `issue-filing-discipline.md` § The findings ledger requires those
rows to be written with `python scripts/memory_compile.py ledger add` and "committed in the change they came from,
before its push". § Files does not list `docs/findings-ledger.md`. This is C because precedent is split: the Files
lists of `.claude/specs/issue-40-gitlab-openapi-only-records/design.md` and
`.claude/specs/issue-100-steward-solo-retry/design.md` name the ledger, while
`.claude/specs/issue-13-gitlab-wrapper-foundation/design.md` leaves the row to the conductor.
Proposed-edit: in § Files › Changed, add "`docs/findings-ledger.md` (the Residuals' three rows, written with
`python scripts/memory_compile.py ledger add`)".

### S-C5 — The brief's pointer to the applied C and D items does not match the log
Severity: C
Location: review/iteration-02-brief.md, closing sentence; decisions/decision-log.md DL-010, DL-011
Defect: The brief says DL-010 and DL-011 list the C and D items that were applied, and the residuals. They do not:
DL-010 lists the A/B root causes and DL-011 records the one log-line choice. The log is right to leave them out, since
`agent-state-convention.md` §2 Rule 4 owes no entry for an applied finding batch, so the brief's sentence is what is
wrong.
Proposed-edit: none to the spec. In the conductor's next brief, write "The C and D items applied are in the
iteration-01 lane files; the residuals are in `requirements.md` and `design.md` § Residuals."

CLEAN

Verdict: READY (A+B = 0)
