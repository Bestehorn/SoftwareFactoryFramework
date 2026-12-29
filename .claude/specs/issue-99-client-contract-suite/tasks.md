# Tasks — issue #99: the client-contract suite (plan key X1)

Tier M. A test's oracle is its design Correctness Properties entry; an IMPL builds the design section it names, with
the symbols Components gives its files; FINAL is the conductor's work after CI.

- **Runs.** From the worktree root: `venv/Scripts/python.exe scripts/run_tests.py <the wave's run set>`. Per wave: the
  TEST tasks together, the run red on assertions (never an import or collection error), the IMPL tasks together, the
  run green, one commit through the hooks.
- **Red without stubs.** A default test loads each subject by path inside its body (design "Collection") after
  asserting that the file exists; each AST rule over `contract_*.py` first asserts that the scanned set is Components'
  scenario modules. A missing subject is an assertion failure, so no TEST task writes a stub.
- **Live tests** (T4.2 to T4.5) run only in the CI `client-contract` job, collected by the suite path; F.1 reads
  their verdicts.
- **Bounds.** No task touches `CLAUDE.md`, `cdk/`, `test/forge/`, `.github/workflows/ci.yml` or a path
  `config/toolchain.json` lists.

## Wave 1 — the installed clone, the conftest, the rule row

Run set: `test/test_client_contract_layout.py`, `test/test_installed_clone.py`, `test/test_layout.py` (it scans
T1.7's rule edit), and T1.4's.

- [x] T1.1 TEST — `test/test_client_contract_layout.py`, created: the by-path loader (a `sys.modules` entry reused only
  for the same `__file__`); the UB-3 guard, context manager `offline_guard()` with fixture `offline` over it;
  AC-1.3's guarded conftest load, and `skipping_outcomes` and `collection_hooks` (`test/test_forge_suite_layout.py`
  loaded by path as `forge_suite_layout`) over both trees; AC-2.1's conftest and `installed_clone.py` rules; UB-1's
  scan (a guard, green when written). Files: `test/test_client_contract_layout.py`. Validates: AC-1.3, AC-2.1, UB-1,
  UB-3. Done-when: red on assertions.
- [x] T1.2 TEST — `test/test_installed_clone.py`: AC-2.2 and AC-2.4 (`install_framework` into `tmp_path` over a seeded
  `settings.json` with one extra key, the expected set derived without `hook_files`); AC-2.3 (a stub `provision` that
  records its exit); each subject inside T1.1's `offline_guard()`, loaded by path in the body. Files:
  `test/test_installed_clone.py`.
  Validates: AC-2.2, AC-2.3, AC-2.4, UB-3. Done-when: red on assertions.
- [x] T1.3 TEST — record check, no file written: AC-10.1's Grep oracle on `.claude/rules/project-specific.md`. Files:
  none. Validates: AC-10.1. Done-when: fails before T1.7 and holds after it.
- [x] T1.4 TEST — the unchanged-behaviour guards, unedited and green: `test/test_forge_suite_layout.py` and
  `test/cdk/test_boundaries.py` (UB-2, UB-6), `test/test_toolchain_integrity.py` (UB-4); `git diff --name-only
  origin/main -- cdk .github/workflows/ci.yml test/forge/pytest.ini` prints nothing (UB-2, UB-5, UB-6), and
  `git diff --name-only origin/main` names no path `config/toolchain.json` lists (UB-4). Files: none. Validates: UB-2,
  UB-4, UB-5, UB-6. Done-when: green in every wave's red and green run.
- [x] T1.5 IMPL — design "Collection" and the conftest fixture of "The installed clone". Files:
  `test/client_contract/conftest.py`. Validates: AC-1.3, AC-2.1. Paired: T1.1. Done-when: T1.1's tests green.
- [x] T1.6 IMPL — design "The installed clone". Files: `test/fleet_support/installed_clone.py`. Validates: AC-2.1 to
  AC-2.4. Paired: T1.1, T1.2. Done-when: T1.1's and T1.2's tests green.
- [x] T1.7 IMPL — design "Recording verdicts", the first-wave bullet: the table's Toolchain cell and rule 1's clause.
  Files: `.claude/rules/project-specific.md`. Validates: AC-10.1. Paired: T1.3. Done-when: T1.3 holds.

## Wave 2 — the helpers and the shape fixtures

Run set: `test/test_client_contract_layout.py`, `test/test_payload_shapes.py`, and T1.4's.

- [ ] T2.1 TEST — `test/test_client_contract_layout.py`, extended: `stream_reader.py`, `session_builder.py`,
  `settings_writer.py` and `verdict_log.py` loaded by path in that order; AC-3.1's oracle on synthetic `SessionPlan`s
  covering both values of `resume` (true gives `--resume S`, false `--session-id S`, S the given id) and of
  `include_hook_events` (`--include-hook-events` present only when it is true); AC-3.3, the region read from
  `config/aws_accounts.json` in the test; AC-7.4's recipe on `tmp_path`; AC-3.4's `require` cases; AC-4.1's caplog
  record; AC-4.2's agreeing and mismatched verdicts; all under the UB-3 guard. Files:
  `test/test_client_contract_layout.py`. Validates: AC-3.1, AC-3.3, AC-3.4, AC-4.1, AC-4.2, AC-7.4, UB-3. Done-when:
  red on assertions.
- [ ] T2.2 TEST — `test/test_payload_shapes.py`: `payload_shapes.py` and `stream_reader.py` loaded by path; AC-6.4's
  content rule over every `schemas/*.json`, first asserting that both fixture files exist; example tests of
  `json_type`, `shape_of`, `kind_of` and `compare` (an unrecorded kind; an unrecorded key logged as `CONTRACT-SHAPE`
  only); AC-6.3's Hypothesis property under `@settings(deadline=None)` with `offline_guard()` in its body,
  never a fixture; every test inside T1.1's `offline_guard()`, loaded by path in the body. Files:
  `test/test_payload_shapes.py`. Validates: AC-6.2, AC-6.3, AC-6.4, UB-3. Done-when: red on assertions.
- [ ] T2.3 IMPL — design "Sessions" and the `kind_of` bullet of "The capture hook and the shapes":
  `stream_reader.py` with the stream and result key constants, and `session_builder.py` with `SESSION_TIMEOUT_SECONDS`
  and the shared `MAX_TURNS_REPLY`; its one process start is in `start`, argv the call `arguments(...)` itself.
  Files: `test/client_contract/stream_reader.py`, `test/client_contract/session_builder.py`. Validates: AC-3.1,
  AC-3.4. Paired: T2.1, T2.2. Done-when: T2.1's and T2.2's tests of these modules green.
- [ ] T2.4 IMPL — design "Sessions" and "Scenario: `contract_broken_credentials.py`" (`broken_credentials_env`).
  Files: `test/client_contract/settings_writer.py`. Validates: AC-3.3, AC-7.4. Paired: T2.1. Done-when: T2.1's tests
  of this module green.
- [ ] T2.5 IMPL — design "Verdict lines". Files: `test/client_contract/verdict_log.py`. Validates: AC-4.1, AC-4.2.
  Paired: T2.1. Done-when: T2.1's tests of this module green.
- [ ] T2.6 IMPL — design "The capture hook and the shapes": `payload_shapes.py`, defining the capture-record keys and
  the name `SFF_CONTRACT_MARKER` for `capture_hook.py` and the scenarios to import (no scenario imports
  `capture_hook`); the seed fixtures from the documented fields it cites, `required` true only for the keys it
  lists. Files: `test/client_contract/payload_shapes.py`, `test/client_contract/schemas/stream_events.json`,
  `test/client_contract/schemas/hook_payloads.json`. Validates: AC-6.2, AC-6.3, AC-6.4. Paired: T2.2. Done-when:
  T2.2's tests green.

## Wave 3 — the probe and the workflow

Run set: `test/test_client_contract_layout.py` and T1.4's.

- [ ] T3.1 TEST — `test/test_client_contract_layout.py`, extended: `runner_probe.py` loaded by path after wave 2's
  helpers; `.github/workflows/client-contract.yml` read through `forge_suite_layout.WorkflowReader`, first asserting
  that the file exists, with `cdk.settings` imported; the oracles of AC-8.1 to AC-8.5, AC-8.7 and AC-8.8; AC-8.6's step
  order, `PROBE_PLAN`'s `--max-turns 1`, its `identity_problem` and `session_problem` cases, and `main`'s exit (1 when
  either, replaced, gives a problem, 0 when neither does; the `aws` runs and `session_builder.start` replaced by
  recorders, `os.geteuid` set with `raising=False`); all under the UB-3 guard. Files:
  `test/test_client_contract_layout.py`. Validates: AC-8.1 to AC-8.8, UB-3. Done-when: red on assertions.
- [ ] T3.2 IMPL — design "The probe": `PROBE_PLAN`, `identity_problem`, `session_problem`, `main`. Files:
  `test/client_contract/runner_probe.py`. Validates: AC-8.6. Paired: T3.1. Done-when: T3.1's probe tests green.
- [ ] T3.3 IMPL — design "The workflow", the file as written there. Files: `.github/workflows/client-contract.yml`.
  Validates: AC-8.1 to AC-8.5, AC-8.7. Paired: T3.1. Done-when: T3.1's workflow tests green.

## Wave 4 — the scenarios and the suite's configuration

Run set: `test/test_client_contract_layout.py`, `test/test_installed_clone.py`, `test/test_payload_shapes.py`, and
T1.4's.

- [ ] T4.1 TEST — `test/test_client_contract_layout.py`, extended: AC-1.1 (the suite ini parsed with
  `CaseKeepingParser`, first asserting that it exists; the file-name rule); AC-1.2 (both `collect_only` runs); AC-2.1's
  clause on `contract_*.py`; AC-3.2 (each scenario module loaded by path after T2.1's four helpers and
  `payload_shapes.py`; AC-3.1's oracle over every `PLANS` entry and `PROBE_PLAN`; its AST rules, including that the
  one process start in `session_builder.py` is inside `start` and takes a call of `arguments` as its argv); AC-4.1's
  and AC-4.2's AST rules, the `settings-again` ordering included; UB-3 through AC-1.2's default collection. Files:
  `test/test_client_contract_layout.py`. Validates: AC-1.1, AC-1.2, AC-2.1, AC-3.1, AC-3.2, AC-4.1, AC-4.2, AC-5.4,
  UB-3. Done-when: red on assertions.
- [ ] T4.2 TEST (live) — design "Scenario: `contract_resume.py`": `PLANS`, `RELIED_ON` and
  `test_a_resumed_session_keeps_its_run`. Files: `test/client_contract/contract_resume.py`. Validates: AC-2.2,
  AC-2.3, AC-4.1, AC-4.2, AC-5.2 to AC-5.4, AC-6.1 to AC-6.3, AC-7.1, AC-7.2. Done-when: T4.1's rules pass over it.
- [ ] T4.3 TEST (live) — design "Scenario: `contract_stop_gate.py`": `PLANS`, `RELIED_ON`,
  `test_a_blocking_stop_gate_holds_the_turn`, `SCENARIO_ISSUE` and `MAX_TURNS_STOP`. Files:
  `test/client_contract/contract_stop_gate.py`. Validates: AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-5.1, AC-6.2, AC-6.3.
  Done-when: T4.1's rules pass over it.
- [ ] T4.4 TEST (live) — design "Scenario: `contract_cold_resume.py`": `PLANS`, `RELIED_ON`,
  `test_a_cold_resume_against_a_held_wait`, `CHUNK_SECONDS`, `CHUNKS`, `MAX_TURNS_HELD`, `OUTPUT_BURNDOWN_FACTOR` and
  the module-level prompt. Files: `test/client_contract/contract_cold_resume.py`. Validates: AC-2.2, AC-2.3, AC-4.1,
  AC-4.2, AC-6.2, AC-6.3, AC-7.3. Done-when: T4.1's rules pass over it.
- [ ] T4.5 TEST (live) — design "Scenario: `contract_broken_credentials.py`": `PLANS`, `RELIED_ON`,
  `test_a_session_without_credentials_names_the_category` and `MAX_TURNS_BROKEN`. Files:
  `test/client_contract/contract_broken_credentials.py`. Validates: AC-2.2, AC-2.3, AC-4.1, AC-4.2, AC-6.2, AC-6.3,
  AC-7.4. Done-when: T4.1's rules pass over it.
- [ ] T4.6 IMPL — design "Collection": the suite ini. Files: `test/client_contract/pytest.ini`. Validates: AC-1.1,
  AC-1.2. Paired: T4.1. Done-when: T4.1's tests green.
- [ ] T4.7 IMPL — design "The capture hook and the shapes": `capture_hook.py`. Files:
  `test/client_contract/capture_hook.py`. Validates: AC-5.2, AC-5.4, AC-6.3. Paired: T4.1, T4.2, T4.3. Done-when:
  T4.1's module rules pass over it in the wave's green run, and T4.2 and T4.3 judge its behaviour in F.1.

## Final (conductor, after CI)

Before the push: `venv/Scripts/python.exe scripts/run_checks.py --group lint --group types --group security`, every
failure fixed in one pass. F.3, F.5 and F.4's issue revisions and `call` operations follow F.1's green run; F.4's
decision-log entry and `RELIED_ON` rewrite belong to F.1. F.2 is checked before F.3 and after F.5.

- [ ] F.1 FINAL — the end-to-end check: one push and the pull request. The `client-contract` job runs the probe and
  `python scripts/run_tests.py --workers 1 test/client_contract` on the dev runner, and `ci.yml`'s jobs run the full
  suite on the same SHA. Wait with the wrapper's bounded `wait-run`; read `get-run`, `get-pr-checks`, and `ci grep`
  for `CONTRACT-VERDICT` and `CONTRACT-SHAPE`. A red run is read whole, its failures grouped by cause and all fixed
  before one more push; a failure caused by a `refuted` verdict against `RELIED_ON` is fixed by F.4's decision-log
  entry and AC-9.1 rewrite (`RELIED_ON` and what the amended plan relies on), never by changing the verdict
  computation or judging a signal without its precondition (AC-4.2), so the green run still logs `refuted`.
  Files: none. Validates: the live criteria of T4.2 to T4.5, and AC-8.6 through the probe step. Done-when: both runs
  are `success` on the head SHA, with their run ids recorded.
- [ ] F.2 TEST — record check, no file written: the AC-9.1 to AC-9.4 oracles, against F.1's `ci grep` hits, the design
  note and wrapper reads. Files: none. Validates: AC-9.1 to AC-9.4. Done-when: fails before F.3 (no dated §6 line)
  and holds after F.5.
- [ ] F.3 FINAL — AC-9.2's results: design note §6 gains one dated `Result <date>: …` line per judged assumption (§2
  Hook check, §6.1, §6.2, §6.5, §6.7), naming each signal's verdict, the client version and F.1's run id; and the
  one-line pointers to the suite and the job (design "Recording verdicts"), the map under its cap. One commit, one
  push. Files: `docs/reports/fleet-keeper-design-2026-12-04.md`, `docs/forLLMConsumption.md`, `docs/aws-runner.md`.
  Validates: AC-9.2. Paired: F.2. Done-when: F.2's AC-9.2 oracle holds for the design note, and
  `scripts/run_tests.py test/test_layout.py test/test_instruction_corpus_budget.py` passes.
- [ ] F.4 FINAL — only for a `refuted` line (AC-9.1, AC-9.3, AC-9.4): the decision-log entry and the `RELIED_ON`
  rewrite in its scenario module, made inside F.1 before its green run; the body revision, through the wrapper's
  `update-issue` while the issue is unclaimed, of each issue the AC-9.3 map names; if §6.1 is refuted, the `call`
  operations of design "Recording verdicts" and the revised `Blocked-by:` lines. Files: `decisions/decision-log.md`,
  the refuted scenario's `contract_*.py`. Validates: AC-9.1, AC-9.3, AC-9.4. Paired: F.2. Done-when: no line is
  refuted, or F.2's oracles hold for each refuted line.
- [ ] F.5 FINAL — one #89 comment through the wrapper's `comment-issue`: every verdict, each F.4 revision, and K5 #115
  (requirements Residuals). Files: none. Validates: AC-9.2, AC-9.3. Paired: F.2. Done-when: F.2 holds.

## Coverage (live verdicts are read from F.1)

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
| AC-8.1 to AC-8.5, AC-8.7, AC-8.8 | T3.1 |
| AC-8.6 | T3.1; live F.1 (probe step) |
| AC-9.1 to AC-9.4 | F.2 |
| AC-10.1 | T1.3 |
| UB-2, UB-4, UB-5, UB-6 | T1.4 |
| UB-3 | T1.1, T1.2, T2.1, T2.2, T3.1, T4.1 |
