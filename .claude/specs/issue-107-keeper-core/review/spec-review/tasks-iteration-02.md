# Tasks review — iteration 02 (spec-review-agent, tier L, delta 52d5de6..a4a4837)

## Disposition of iteration 01

- A1 — resolved. The trigger pair is now 3.2 TEST and 3.4 IMPL in wave 3, and 3.3 creates `fleet.py` in the same
  wave. Wave 1's Red line drops the row, wave 3's Red line names both failures, and the Layered bullet bars waves 1
  and 2 from naming the path. Checked against `test/test_layout.py`, loaded at a4a4837. `FRAMEWORK_PATH` matches
  `src/payload/...` after a quote or a backtick, so it matches `"src/payload/scripts/fleet.py"` in `SUITE_PATHS` and
  `'src/payload/scripts/fleet_keeper/**'` in the workflow. It does not match `scripts/fleet.py` (2.1 `stub_copy`,
  2.4 D6 `root / "scripts" / "fleet.py"`). `resolves` answers False for both new tokens today. The `**` token
  resolves once 1.2 creates `fleet_keeper/`, and `fleet.py` once 3.3 creates it. The only other non-historical
  files that name `src/payload/scripts/fleet` are two `docs/reports/` files, which `HISTORICAL` excludes. Every
  `src/` path the waves name already exists: `src/payload/scripts`, `src/hooks/hooklib.py`,
  `src/hooks/supervisor.py`, `src/hooks/tests/test_framework_root.py`, and both wrappers' `commands/_common.py`.
  `docs/forLLMConsumption.md` (5.4) is not a key of `config/toolchain.json` `files`. The
  `test_the_workflow_runs_on_suite_pull_requests_and_weekly_only` assertion compares
  `sorted(paths) == sorted(SUITE_PATHS)`. No other row of `test/test_client_contract_layout.py` reads `SUITE_PATHS`.
  So waves 1 and 2 stay green, and wave 3 is red on assertions and green after 3.3 and 3.4.
- B1 — resolved as proposed. 3.3 owns `TickContext` and the entry of its `projects` (the D4 `Project`, D10 `cache`,
  D15 `projects` fields), and `state.py` (the cache's `IssueCache`). 4.2 and 4.3 each name 3.3's entries and
  neither names the other. The entry's parts come from earlier waves or from 3.3: `registry.Project` (2.6) and
  `state.IssueCache`/`FleetRun` (3.3).
- C1 — resolved. `commands/status.py` reads `stage.CONDITION_*` (D9, D14) and now sits in 3.3 with `stage.py`.
  `registry.py` sits in 2.6 with `forge.select_forge`, which reads `project.framework_root` (D11). The author's
  number 3.3 (not my 3.2) follows `.claude/specs/_workflow/phases/spec-phase-tasks.md` "Test-first inside each
  wave" (DL-034). The 2.2, 2.6 and 3.3 Validates lists and the Coverage rows AC-1.3, AC-2.5/3.2, AC-2.7, AC-4.1 to
  AC-4.4, AC-5.2 and AC-5.3 cite the new numbers. No old number (1.6, 1.7, "3.2 to 3.4") remains in tasks.md.
- C2 — resolved as proposed. F.1 names `get-logs <id>` and `list-runs --workflow client-contract.yml` with
  `get-run`. `scripts/github_api/commands/ci.py` registers `CMD_GET_LOGS` with `ARG_RUN_ID` and `CMD_LIST_RUNS`
  with `OPTION_WORKFLOW`.

## Delta checks (no finding)

- Layering. No module imports one from a later wave. Inside wave 2, `release.copy_of(*, root)` and
  `highest(*, own, candidates)` take paths and `Copy` objects, not `registry.Project` (D6). Only `forge.py` reads
  `Project`, and it shares 2.6 with `registry.py`. Inside wave 1, only `installed_hooks.py` raises a keeper error
  (`HooksImportError`), and it shares 1.2 with `errors.py`.
- File ownership. The parallel tasks of each wave own disjoint files. Wave 3: 3.1 owns the fixtures and
  `…keeper.py`, 3.2 owns `test/test_client_contract_layout.py`, 3.3 owns six keeper files and 3.4 owns
  `client-contract.yml`. Wave 5: 5.3 owns its three files and the earlier files that P-5.1 refuses, and 5.4 owns
  `docs/forLLMConsumption.md`.
- Design coverage. Every path in design § Files has exactly one IMPL task. The new text introduces no work beyond
  the design: the 4.1 row is P-4.3's stage part, the 5.3 ownership sentence is P-5.1, and the signal bullet is D14
  step 7's `signal_module`.
- Pairs and Validates. Every Pair cites its partner. Every AC and UB has a TEST and an IMPL row in Coverage, and the
  rows match the tasks' `Validates:` (AC-5.1 is now in 5.3, AC-4.3 in 4.1).
- Figures. tasks.md (28,012 B, under the 30,000 B L cap) adds no line number or measurement. "Start-up step 7" is a
  step id of design D14.

## D — Minor nits

### D1 — Two reflowed lines break the 120-column wrap
Severity: D
Location: tasks.md § Every wave, "No skip, no xfail" bullet; § Wave 5, 5.1 `test_keep_holds_the_lock_and_stops_cleanly`
Defect: The inserted sentence "Every in-process row that reaches start-up step 7 …" leaves that line far longer than
the file's 120-column wrap. Removing the signal clause from 5.1 leaves a short line ("… through `monkeypatch`; a
scripted action records").
Proposed-edit: Reflow both paragraphs to the 120-column wrap; the words stay the same.

Counts: 0 A, 0 B, 0 C, 1 D — CLEAN

Verdict: READY
