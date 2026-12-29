# Tasks — issue #99: the client-contract suite (plan key X1)

Tier: M. Sources: `requirements.md` (frozen) and `design.md` (approved at iteration 03). Each test's oracle is its
design Correctness Properties entry; each IMPL builds the design section it names. Kinds: TEST, IMPL, and FINAL (the
conductor's work after CI, which no implementer runs).

- **Runs.** From the worktree root `D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99`:
  `venv/Scripts/python.exe scripts/run_tests.py <the wave's run set>`. Per wave: the TEST tasks together, the run red
  on assertions (never an import or collection error), the IMPL tasks together, the run green, one commit through the
  hooks. A line the secret scan flags carries `# pragma: allowlist secret`, as `test/test_forge_suite_layout.py`
  `SECRET_NAME` does.
- **Red without stubs.** A default test loads each subject by path inside its body (design "Collection"), and the
  loader first asserts that the file exists. Each AST rule over `contract_*.py` first asserts that the scanned set is
  Components' scenario modules. A missing subject is therefore an assertion failure, and no TEST task writes a stub.
- **Live tests.** `test/client_contract/contract_*.py` are collected only by the suite path and run only in the CI
  `client-contract` job on the dev CodeBuild runner, never locally. Their verdicts are read from that job's log through
  the wrapper (F.1). Locally, the default tests read them by AST and by collection.
- **Guards and bounds.** T1.4 joins every wave's red and green runs. No task touches `CLAUDE.md`, `cdk/`,
  `test/forge/`, `.github/workflows/ci.yml`, `test/test_forge_suite_layout.py` or a path `config/toolchain.json` lists.

## Wave 1 — the installed clone, the suite's conftest, the toolchain row

Run set: `test/test_client_contract_layout.py`, `test/test_installed_clone.py`, and T1.4's.

- [ ] T1.1 TEST — `test/test_client_contract_layout.py`, created: the by-path loader (a `sys.modules` entry reused only
  for the same `__file__`); the UB-3 guard fixture; AC-1.3's guarded conftest load, and `skipping_outcomes` and
  `collection_hooks` (`test/test_forge_suite_layout.py` loaded by path as `forge_suite_layout`) over both trees;
  AC-2.1's conftest and `installed_clone.py` rules; UB-1's scan (a guard, green when written). Files:
  `test/test_client_contract_layout.py`. Validates: AC-1.3, AC-2.1, UB-1, UB-3. Done-when: red on assertions.
- [ ] T1.2 TEST — `test/test_installed_clone.py`: AC-2.2 and AC-2.4 (`install_framework` into `tmp_path` over a seeded
  `settings.json` with one extra key, the expected set derived without `hook_files`); AC-2.3 (a stub `provision` that
  records its exit); all under the UB-3 guard. Files: `test/test_installed_clone.py`. Validates: AC-2.2, AC-2.3,
  AC-2.4, UB-3. Done-when: red on assertions.
- [ ] T1.3 TEST — record check, no file written: AC-10.1's Grep oracle on `.claude/rules/project-specific.md`. Files:
  none. Validates: AC-10.1. Done-when: fails before T1.7 and holds after it.
- [ ] T1.4 TEST — the unchanged-behaviour guards, unedited, green before and after: `test/test_forge_suite_layout.py`
  and `test/cdk/test_boundaries.py` (UB-2, UB-6), `test/test_toolchain_integrity.py` (UB-4); `git diff --name-only
  origin/main -- cdk .github/workflows/ci.yml test/forge/pytest.ini` prints nothing (UB-2, UB-5, UB-6), and
  `git diff --name-only origin/main` names no path `config/toolchain.json` lists (UB-4). Files: none. Validates: UB-2,
  UB-4, UB-5, UB-6. Done-when: green in every wave's red and green run.
- [ ] T1.5 IMPL — design "Collection" and the conftest fixture of "The installed clone" (`_load_installed_clone`,
  fixture `installed_clone`). Files: `test/client_contract/conftest.py`. Validates: AC-1.3, AC-2.1. Paired: T1.1.
  Done-when: T1.1's tests green.
- [ ] T1.6 IMPL — design "The installed clone": `hook_files`, `install_framework`, `installed_clone`, `InstalledClone`.
  Files: `test/fleet_support/installed_clone.py`. Validates: AC-2.1, AC-2.2, AC-2.3, AC-2.4. Paired: T1.1, T1.2.
  Done-when: T1.1's and T1.2's tests green.
- [ ] T1.7 IMPL — design "Recording verdicts", the first-wave bullet: the table's Toolchain cell and rule 1's clause.
  Files: `.claude/rules/project-specific.md`. Validates: AC-10.1. Paired: T1.3. Done-when: T1.3 holds.

## Wave 2 — the helpers and the shape fixtures (after wave 1)

Run set: `test/test_client_contract_layout.py`, `test/test_payload_shapes.py`, and T1.4's.

- [ ] T2.1 TEST — `test/test_client_contract_layout.py`, extended: `stream_reader.py`, `session_builder.py`,
  `settings_writer.py` and `verdict_log.py` loaded by path in that order; AC-3.1's oracle on synthetic `SessionPlan`s
  covering both values of `resume` and of `include_hook_events`; AC-3.3, the region read from
  `config/aws_accounts.json` in the test; AC-7.4's recipe on `tmp_path`; AC-3.4's `require` cases; AC-4.1's caplog
  record; AC-4.2's agreeing and mismatched verdicts; all under the UB-3 guard. Files:
  `test/test_client_contract_layout.py`. Validates: AC-3.1, AC-3.3, AC-3.4, AC-4.1, AC-4.2, AC-7.4, UB-3. Done-when:
  red on assertions.
- [ ] T2.2 TEST — `test/test_payload_shapes.py`: `payload_shapes.py` and `stream_reader.py` loaded by path; AC-6.4's
  content rule over every `schemas/*.json`, first asserting that both fixture files exist; example tests of
  `json_type`, `shape_of`, `kind_of` and `compare` (an unrecorded kind; an unrecorded key logged as `CONTRACT-SHAPE`
  only); AC-6.3's Hypothesis property; all under the UB-3 guard. Files: `test/test_payload_shapes.py`. Validates:
  AC-6.2, AC-6.3, AC-6.4, UB-3. Done-when: red on assertions.
- [ ] T2.3 IMPL — design "Sessions": `stream_reader.py` (`read_events`, `kind_of`, `init_event`, `final_result`,
  `index_of`, the stream and result key constants) and `session_builder.py` (`CLAUDE`, `SessionPlan`, `arguments`,
  `start`, `SessionRun`, `require`, `ContractSuiteError`, `ContractSessionError`, `SESSION_TIMEOUT_SECONDS`, and
  `MAX_TURNS_REPLY`, which `contract_resume.py` and `contract_cold_resume.py` share). Files:
  `test/client_contract/stream_reader.py`, `test/client_contract/session_builder.py`. Validates: AC-3.1, AC-3.4.
  Paired: T2.1, T2.2. Done-when: T2.1's and T2.2's tests of these modules green.
- [ ] T2.4 IMPL — design "Sessions" (`BASE_ENV`, `dev_entry`, `write_settings`) and "Scenario:
  `contract_broken_credentials.py`" (`broken_credentials_env`). Files: `test/client_contract/settings_writer.py`.
  Validates: AC-3.3, AC-7.4. Paired: T2.1. Done-when: T2.1's tests of this module green.
- [ ] T2.5 IMPL — design "Verdict lines": `VERDICT_PREFIX`, `Verdict`, `log_verdict`, `expectation_problem`. Files:
  `test/client_contract/verdict_log.py`. Validates: AC-4.1, AC-4.2. Paired: T2.1. Done-when: T2.1's tests of this
  module green.
- [ ] T2.6 IMPL — design "The capture hook and the shapes": `payload_shapes.py`, and the seed fixtures from the
  documented fields it cites, `required` true only for the keys it lists. Files:
  `test/client_contract/payload_shapes.py`, `test/client_contract/schemas/stream_events.json`,
  `test/client_contract/schemas/hook_payloads.json`. Validates: AC-6.2, AC-6.3, AC-6.4. Paired: T2.2. Done-when:
  T2.2's tests green.

## Wave 3 — the probe and the workflow (after wave 2)

Run set: `test/test_client_contract_layout.py` and T1.4's.

- [ ] T3.1 TEST — `test/test_client_contract_layout.py`, extended: `runner_probe.py` loaded by path after wave 2's
  helpers; `.github/workflows/client-contract.yml` read through `forge_suite_layout.WorkflowReader`, first asserting
  that the file exists, with `cdk.settings` imported; the oracles of AC-8.1 to AC-8.5, AC-8.7 and AC-8.8; AC-8.6's step
  order, `PROBE_PLAN`'s `--max-turns 1`, and its `identity_problem` and `session_problem` cases; all under the UB-3
  guard. Files: `test/test_client_contract_layout.py`. Validates: AC-8.1, AC-8.2, AC-8.3, AC-8.4, AC-8.5, AC-8.6,
  AC-8.7, AC-8.8, UB-3. Done-when: red on assertions.
- [ ] T3.2 IMPL — design "The probe": `PROBE_PLAN`, `identity_problem`, `session_problem`, `main`. Files:
  `test/client_contract/runner_probe.py`. Validates: AC-8.6. Paired: T3.1. Done-when: T3.1's probe tests green.
- [ ] T3.3 IMPL — design "The workflow", the file as written there. Files: `.github/workflows/client-contract.yml`.
  Validates: AC-8.1, AC-8.2, AC-8.3, AC-8.4, AC-8.5, AC-8.7. Paired: T3.1. Done-when: T3.1's workflow tests green.

## Wave 4 — the scenarios and the suite's configuration (after wave 3)

Run set: `test/test_client_contract_layout.py`, `test/test_installed_clone.py`, `test/test_payload_shapes.py`, and
T1.4's. T4.2 to T4.5 are live tests, written with T4.1 and never run locally; their verdicts are F.1's.

- [ ] T4.1 TEST — `test/test_client_contract_layout.py`, extended: AC-1.1 (the suite ini parsed with
  `CaseKeepingParser`, first asserting that it exists; the file-name rule); AC-1.2 (both `collect_only` runs); AC-2.1's
  clause on `contract_*.py`; AC-3.2 (each scenario module loaded by path after the helpers; AC-3.1's oracle over every
  `PLANS` entry and `PROBE_PLAN`; its AST rules); AC-4.1's and AC-4.2's AST rules, the `settings-again` ordering
  included; UB-3 through AC-1.2's default collection. Files: `test/test_client_contract_layout.py`. Validates: AC-1.1,
  AC-1.2, AC-2.1, AC-3.1, AC-3.2, AC-4.1, AC-4.2, AC-5.4, UB-3. Done-when: red on assertions, since without the suite
  ini the suite path collects no scenario.
- [ ] T4.2 TEST (live) — design "Scenario: `contract_resume.py`": `PLANS`, `RELIED_ON` and
  `test_a_resumed_session_keeps_its_run`. Files: `test/client_contract/contract_resume.py`. Validates: AC-2.2,
  AC-2.3, AC-4.1, AC-4.2, AC-5.2, AC-5.3, AC-5.4, AC-6.1, AC-6.2, AC-6.3, AC-7.1, AC-7.2. Done-when: T4.1's rules
  pass over it in the wave's green run.
- [ ] T4.3 TEST (live) — design "Scenario: `contract_stop_gate.py`", with `SCENARIO_ISSUE` and `MAX_TURNS_STOP`. Files:
  `test/client_contract/contract_stop_gate.py`. Validates: AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-5.1, AC-6.2, AC-6.3.
  Done-when: T4.1's rules pass over it in the wave's green run.
- [ ] T4.4 TEST (live) — design "Scenario: `contract_cold_resume.py`", with its constants and its module-level prompt.
  Files: `test/client_contract/contract_cold_resume.py`. Validates: AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-6.2, AC-6.3,
  AC-7.3. Done-when: T4.1's rules pass over it in the wave's green run.
- [ ] T4.5 TEST (live) — design "Scenario: `contract_broken_credentials.py`", with `MAX_TURNS_BROKEN`. Files:
  `test/client_contract/contract_broken_credentials.py`. Validates: AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-6.2, AC-6.3,
  AC-7.4. Done-when: T4.1's rules pass over it in the wave's green run.
- [ ] T4.6 IMPL — design "Collection": the suite ini. Files: `test/client_contract/pytest.ini`. Validates: AC-1.1,
  AC-1.2. Paired: T4.1. Done-when: T4.1's tests green.
- [ ] T4.7 IMPL — design "The capture hook and the shapes": `capture_hook.py`. Files:
  `test/client_contract/capture_hook.py`. Validates: AC-5.2, AC-5.4, AC-6.3. Paired: T4.2 and T4.3 (verdicts in
  F.1), T4.1. Done-when: T4.1's tests green.

## Final — the end-to-end run and the records (conductor, after wave 4)

Before the push: `venv/Scripts/python.exe scripts/run_checks.py --group lint --group types --group security`, every
failure fixed in one pass. F.3 to F.5 follow F.1's green run; F.2 is checked before F.3 and after F.5.

- [ ] F.1 FINAL — the end-to-end check: one push and the pull request. The `client-contract` job runs the probe and
  `python scripts/run_tests.py --workers 1 test/client_contract` on the dev runner, and `ci.yml`'s jobs run the full
  suite on the same SHA. Wait with the wrapper's bounded `wait-run`; read `get-run`, `get-pr-checks`, and `ci grep`
  for `CONTRACT-VERDICT` and `CONTRACT-SHAPE`. A red run is read whole, its failures grouped by cause and all fixed
  before one more push. Files: none. Validates: the live criteria of T4.2 to T4.5, and AC-8.6 through the probe step.
  Done-when: both runs are `success` on the head SHA, with their run ids recorded.
- [ ] F.2 TEST — record check, no file written: the AC-9.1 to AC-9.4 oracles, against F.1's `ci grep` hits, the design
  note and wrapper reads. Files: none. Validates: AC-9.1, AC-9.2, AC-9.3, AC-9.4. Done-when: fails before F.3 (no
  dated §6 line) and holds after F.5.
- [ ] F.3 FINAL — AC-9.2's results: design note §6 gains one dated `Result <date>: …` line per judged assumption (§2
  Hook check, §6.1, §6.2, §6.5, §6.7), naming each signal's verdict, the client version and F.1's run id; and the
  one-line pointers to the suite and the job (design "Recording verdicts"), the map under its cap. One commit, one
  push. Files: `docs/reports/fleet-keeper-design-2026-12-04.md`, `docs/forLLMConsumption.md`, `docs/aws-runner.md`.
  Validates: AC-9.2. Paired: F.2. Done-when: F.2's AC-9.2 oracle holds for the design note, and
  `scripts/run_tests.py test/test_layout.py test/test_instruction_corpus_budget.py` passes.
- [ ] F.4 FINAL — only for a `refuted` line (AC-9.1, AC-9.3, AC-9.4): the decision-log entry; the `RELIED_ON` rewrite
  in its scenario module and one more green F.1; the body revision, through the wrapper's `update-issue` while the
  issue is unclaimed, of each issue the AC-9.3 map names; if §6.1 is refuted, the `call` operations of design
  "Recording verdicts" and the revised `Blocked-by:` lines. Files: `decisions/decision-log.md`, the refuted scenario's
  `contract_*.py`. Validates: AC-9.1, AC-9.3, AC-9.4. Paired: F.2. Done-when: no line is refuted, or F.2's oracles
  hold for each refuted line.
- [ ] F.5 FINAL — one #89 comment through the wrapper's `comment-issue`: every verdict, each F.4 revision, and K5 #115
  (requirements Residuals). Files: none. Validates: AC-9.2, AC-9.3. Paired: F.2. Done-when: F.2 holds.

## Coverage (id → TEST tasks; live verdicts are read from F.1)

| Ids | TEST tasks |
|---|---|
| AC-1.1, AC-1.2, AC-3.2 | T4.1 |
| AC-1.3, UB-1 | T1.1 |
| AC-2.1 | T1.1, T4.1 |
| AC-2.2, AC-2.3 | T1.2; live T4.2 to T4.5 |
| AC-2.4 | T1.2 |
| AC-3.1 | T2.1, T4.1 |
| AC-3.3, AC-3.4 | T2.1 |
| AC-4.1, AC-4.2 | T2.1, T4.1; live T4.2 to T4.5 |
| AC-5.1 | live T4.3 |
| AC-5.2, AC-5.3, AC-6.1, AC-7.1, AC-7.2 | live T4.2 |
| AC-5.4 | T4.1 (the ordering); live T4.2 |
| AC-6.2, AC-6.3 | T2.2; live T4.2 to T4.5 |
| AC-6.4 | T2.2 |
| AC-7.3 | live T4.4 |
| AC-7.4 | T2.1; live T4.5 |
| AC-8.1 to AC-8.8 | T3.1 |
| AC-9.1 to AC-9.4 | F.2 |
| AC-10.1 | T1.3 |
| UB-2, UB-4, UB-5, UB-6 | T1.4 |
| UB-3 | T1.1, T1.2, T2.1, T2.2, T3.1, T4.1 |
