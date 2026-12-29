# Tasks — issue #182: a configurable framework root for the hooks and the scripts

Tier: M. Inputs: `requirements.md`, `design.md` (approved at iteration 03, `review/review-latest.md`; P6 applied,
DL-022). A TEST task writes the rows design § Testing strategy gives its file, its records in D1's `json.dumps` form
(D2); paths and messages are each test's own literals. E2E: `test/e2e_installer/e2e_framework_root.py`, written in
T17, red then green in wave 2 through the `installer-e2e` job's command, and run by that job on `ubuntu-latest` and
`windows-latest` (T25).

Red for the right reason: a red row fails in its test body on an assertion, never on collection or import. Every
module a test loads exists today: `hooklib` and `hooks` in the hook suites, each payload script by path through its
test module's existing loader, and in T1 `src/hooks/hooklib.py` and `src/payload/scripts/framework_settings.py` by
path inside each test body. A new name is read after an `assert hasattr(...)` naming it; a new keyword (`marker_dir`,
`framework_root`) is passed after an assert that `inspect.signature(...).parameters` holds it; a counting stand-in is
installed only after its `hasattr` assert. Each "Red" names the assertion today's code fails. Rows that hold today
pass in the red run, which is valid with them passing: the not-configured (UB-1), `KIRO` (UB-4) and fail-open (UB-2)
rows, and the rows of `e2e_installer.py`, which T17's command also collects.

Green runs follow `git add` of the wave's new files (`test/test_layout.py` judges `git ls-files`) and add the
regression readers: after waves 1 and 2, `src/hooks/tests` and `src/payload/test` (every hook module imports
`hooklib`; the wrappers, the steward and the update scripts import `framework_settings`), `test/cdk/test_boundaries.py`
and `test/test_mypy_baseline.py`;
after every wave, each `test/test_*.py` that names a file the wave changes (a Grep for the changed file names).

## Wave 1 — the record and its four readers (§ D1, § D3, § D4, § D6, § D10; D5's `_degraded_stop`)

Capture on this Windows host, red then green, so T1's Windows rows are captured here and `verify` runs its Linux
rows; the red run is valid when every failing row is a row of T1 to T4:

```
python scripts/run_tests.py test/test_framework_root_agreement.py src/hooks/tests/test_{dispatcher,round3}.py \
    src/payload/test/test_framework_settings.py
```

- [ ] T1 TEST: `test_framework_root_agreement.py` (new), § Testing strategy's first row: the layout table for the
  launcher (stub dispatchers printing their own path), both resolvers and `pre-commit` (a copy of
  `templates/githooks/`, stub venv executables and `scripts/run_tests.py` under the root); the two pre-push rows; the
  property (`@settings(deadline=None)`, no function-scoped fixture in the `@given` signature, as in
  `test/test_github_api_call_properties.py`; `pre-commit` on a bounded `max_examples`); the file-name equality. Every
  git call passes `-C` and `UpdateProject.identity`'s options; only the commit and push add
  `-c core.hooksPath=<copy>`. Red: the launcher's stub prints the target's path; the hook refuses naming the target's
  venv. — Files: `test/test_framework_root_agreement.py` — Depends: none — Validates: AC-1.1, AC-2.4, AC-3.2,
  AC-3.3, AC-4.3, UB-5
- [ ] T2 TEST: `test_dispatcher.py` (extend `_install`, `_spawn`), its row: the root without a dispatcher, no
  backslash in `test_registration_block_is_the_launcher_in_exec_form`, the previous-launcher rows. Red: today's
  launcher runs the target's stub, which prints its path. — Files: `src/hooks/tests/test_dispatcher.py` — Depends:
  none — Validates: AC-1.1, UB-2, UB-3
- [ ] T3 TEST: `test_round3.py` (extend `_install(truncate_library=True)`), its row. Red: the Stop counter is in the
  target. — Files: `src/hooks/tests/test_round3.py` — Depends: none — Validates: AC-1.2, AC-4.1
- [ ] T4 TEST: `test_framework_settings.py` (extend `run_main`), its row, with an unusable case and a counting case
  as wave 2 states them (`EXIT_SETTINGS_ERROR`). Red: `get` prints the default. — Files:
  `src/payload/test/test_framework_settings.py` — Depends: none — Validates: AC-2.1, AC-3.1, AC-4.2, UB-1
- [ ] T5 IMPL: § D1, § D4 — `ROOT_RECORD_FILENAME`, `ROOT_RECORD_FIELD` and `framework_root(project_dir, host)`
  (`Context.framework_root` is T18's). — Files: `src/hooks/hooklib.py` — Depends: T1 (red captured) — Validates: as
  T1
- [ ] T6 IMPL: § D1, § D3, D7's `framework_settings.py` row — `ROOT_RECORD_FILE_NAME`, `ROOT_MEMBER`,
  `FrameworkRoots`, `FrameworkRootError`, `framework_roots`; `main` calls it once after argument parsing. Standard
  library only, Python 3.9. — Files: `src/payload/scripts/framework_settings.py` — Depends: T1, T4 (red captured) —
  Validates: as T1, T4
- [ ] T7 IMPL: § D6 — `LAUNCHER`, `PREVIOUS_LAUNCHERS`, `_is_launcher_hook`, `_is_framework_entry`,
  `_is_dispatcher_entry`, `_launch_event`, `_launch_fields`; D5's `_degraded_stop`. — Files: `src/hooks/hooks.py` —
  Depends: T1, T2, T3 (red captured) — Validates: as T1, T2, T3
- [ ] T8 IMPL: § D10 — `FRAMEWORK_ROOT` and its block, the venv, `run_tests.py` and `.pre-commit-config.yaml` as D10
  gives them, the refusal texts on `$FRAMEWORK_ROOT`, `OUTAGE_MARKER` unchanged. — Files:
  `templates/githooks/pre-commit`, `templates/githooks/pre-push` — Depends: T1 (red captured) — Validates: AC-2.4,
  AC-3.2, AC-4.3, UB-5

## Wave 2 — the readers move under the root (§ D5, § D7 to § D9)

Capture, red then green, the three started together; the red run is valid when every failing row is a row of T9 to
T17:

```
python scripts/run_tests.py src/hooks/tests/test_{framework_root,framework_follow,delivery_gates,reinject}.py
python scripts/run_tests.py src/payload/test/test_{framework_update_check,framework_update_issue}.py \
    src/payload/test/test_{github_wrapper_compat,gitlab_wrapper_compat,wrapper_delivery,merge_steward}.py \
    src/payload/test/test_{run_checks,memory_compile_root}.py
python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=
```

T12 to T16 each also write § Testing strategy's closing paragraph: an unusable case (a record naming a missing
directory; the message names the record and that directory; the script's refusal exit of D7) and a configured case
whose counting stand-in for `framework_settings.framework_roots` `main` calls once.

- [ ] T9 TEST: `test_framework_root.py` (new), its row, the patched `lib.framework_root` case included. Red:
  `state_base` is under the target. — Files: `src/hooks/tests/test_framework_root.py` — Depends: wave 1 — Validates:
  AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-4.1, UB-4
- [ ] T10 TEST: `test_framework_follow.py` (extend), its row. Red: the signature asserts for `marker_dir` and
  `framework_root`. — Files: `src/hooks/tests/test_framework_follow.py` — Depends: wave 1 — Validates: AC-1.2,
  AC-1.4, AC-1.5
- [ ] T11 TEST: `test_delivery_gates.py` (extend `arena`, `ACCESSOR_SOURCES`) and `test_reinject.py` (extend `arena`),
  their rows. Red: the recording wrapper stub under the root records no call; no FRAMEWORK UPDATE line. — Files:
  `src/hooks/tests/test_delivery_gates.py`, `src/hooks/tests/test_reinject.py` — Depends: wave 1 — Validates: AC-1.3,
  AC-1.4, AC-1.5, UB-2
- [ ] T12 TEST: `test_framework_update_check.py` (extend `call_main`) and `test_framework_update_issue.py` (extend),
  their rows. Red: the result record lands in the target's common directory; `Project` is the target. — Files:
  `src/payload/test/test_framework_update_check.py`, `src/payload/test/test_framework_update_issue.py` — Depends:
  wave 1 — Validates: AC-2.3, AC-3.1, AC-4.2
- [ ] T13 TEST: `test_github_wrapper_compat.py` (extend `run_main`, through `github_wrapper_fixtures.enter_project`),
  `test_gitlab_wrapper_compat.py` (through `gitlab_wrapper_fixtures.run_main`) and `test_wrapper_delivery.py` (extend
  `run_main`), their rows; both fixture modules are used as they are. Red: the target's token file and settings are
  read; the delegate runs the working directory's `scripts/merge_steward.py`. — Files:
  `src/payload/test/test_github_wrapper_compat.py`, `src/payload/test/test_gitlab_wrapper_compat.py`,
  `src/payload/test/test_wrapper_delivery.py` — Depends: wave 1 — Validates: AC-2.1, AC-2.2, AC-3.1, AC-4.2
- [ ] T14 TEST: `test_merge_steward.py` (extend `make_world`, `run_steward_main`), its row. Red: `--config`'s default
  is the script's parent directory's file. — Files: `src/payload/test/test_merge_steward.py` — Depends: wave 1 —
  Validates: AC-2.1, AC-2.2, AC-3.1, AC-4.2
- [ ] T15 TEST: `test_run_checks.py` (extend `isolate`), its row; not configured, `-o reports/bandit.txt` stays in
  `--list`. Red: the framework paths in argv are relative. — Files: `src/payload/test/test_run_checks.py` — Depends:
  wave 1 — Validates: AC-2.1, AC-2.2, AC-3.1, AC-4.2, UB-1
- [ ] T16 TEST: `test_memory_compile_root.py` (new), its row: checkout `A` with both scripts copied into `A/scripts`,
  a record naming `B`. Red: the ledger row lands in `A/docs`. — Files: `src/payload/test/test_memory_compile_root.py`
  — Depends: wave 1 — Validates: AC-2.1, AC-2.2, AC-3.1, AC-4.2, UB-1
- [ ] T17 TEST (E2E): `e2e_framework_root.py` (new), design § End-to-end check steps 1 to 6; at import it loads only
  `src/payload/test/test_framework_update_check_e2e.py`, by path under its own `sys.modules` key as
  `e2e_installer._load_by_path` does, and it builds the root and the target under `tmp_path` inside the test body.
  Red (after wave 1): step 3 finds no `NO_VERDICT` line under `root/.claude/agent-state`. — Files:
  `test/e2e_installer/e2e_framework_root.py` — Depends: wave 1 — Validates: AC-1.1, AC-1.2, AC-2.1, AC-5.1, AC-5.2
- [ ] T18 IMPL: § D5 — `Context.framework_root` (once per dispatch), `Context.state_base`, `Context.contract_version`
  and the reader table's keyword-only parameters, `None` by default; `gate_claim`, `gate_issue_loop` and
  `gate_merge_steward` pass `ctx.framework_root` to `delivery_settings`, `project_wrapper`, `python_interpreter`,
  `wrapper_text` and the freshness calls; `gate_reinject.update_report` and `update_record` read the root; every git
  call, the wrapper's working directory and the harness files stay in the project directory. — Files:
  `src/hooks/hooklib.py`, `src/hooks/gate_claim.py`, `src/hooks/gate_issue_loop.py`, `src/hooks/gate_merge_steward.py`,
  `src/hooks/gate_reinject.py` — Depends: wave 1; T9, T10, T11, T17 (red captured) — Validates: as T9 to T11; T17
  step 3
- [ ] T19 IMPL: § D9 — each `main` calls `framework_roots` once and gives `roots.framework` to `run_check`,
  `record_source` and `Project(root=…)`. — Files: `src/payload/scripts/framework_update_check.py`,
  `src/payload/scripts/framework_update_issue.py` — Depends: T12 (red captured) — Validates: as T12
- [ ] T20 IMPL: § D7, § D8 — the two wrapper rows: `CREDENTIALS_FILE`, `_read_settings`, `gitlab_token`, the delivery
  settings and `STEWARD_SCRIPT` under `roots.framework`; `GIT_CONFIG_FILE` and the steward's working directory in the
  target. — Files: `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/gitlab_wrapper.py` — Depends: T13
  (red captured) — Validates: as T13
- [ ] T21 IMPL: § D7 — the `merge_steward.py` row and its bullet (`default=ROOT`, the constants rebound in `main`, an
  explicit `--config` still wins). — Files: `src/payload/scripts/merge_steward.py` — Depends: T14 (red captured) —
  Validates: as T14
- [ ] T22 IMPL: § D7 — the `run_checks.py` row and its bullet; the `framework_settings` import by
  `framework_update_check.py`'s idiom. — Files: `src/payload/scripts/run_checks.py` — Depends: T15 (red captured) —
  Validates: as T15
- [ ] T23 IMPL: § D7 — the `memory_compile.py` row and its bullet (`default=ROOT`, `_rel`), the same import idiom. —
  Files: `src/payload/scripts/memory_compile.py` — Depends: T16, T17 (red captured) — Validates: as T16; T17 step 4

## Wave 3 — the docs (design § Documentation to update)

Capture, green once after T24: the readers the header names, `src/hooks/tests/test_dispatcher.py` (it reads
`hooks.__doc__`), `src/payload/test/test_{framework_settings,framework_update_check,memory_compile_root}.py`, and the
`installer-e2e` command, whose configfile changes.

- [ ] T24 DOC: every bullet of § Documentation to update — the map's `## Layout` line, the map under its cap
  (`post-activity.md`); `src/hooks/MIGRATION.md` §8; the `prompts/setup-claude.txt` paragraph that opens
  "`<LAUNCHER>` is a fixed one-line Python program"; the `pytest.ini` comment; the docstrings, D7's restated
  `memory_compile.py` line included, and `LAUNCHER`'s comment. — Files: `docs/forLLMConsumption.md`,
  `src/hooks/MIGRATION.md`, `prompts/setup-claude.txt`, `test/e2e_installer/pytest.ini`,
  `src/payload/scripts/framework_settings.py`, `src/payload/scripts/memory_compile.py`,
  `src/payload/scripts/framework_update_check.py`, `src/hooks/hooks.py` — Depends: wave 2 — Validates: no criterion
  (the docs); wave 3's green run

## Close (the conductor)

- [ ] T25 VERIFY: `python scripts/run_checks.py --group lint --group types --group security`, every failure fixed in
  one pass; `post-activity.md` items 4 and 5; one findings-ledger row for requirements § Residuals' `OS` line (D10)
  and one for the `::$INDEX_ALLOCATION` observation of `review/security/iteration-03.md` (DL-021), each written with
  `python scripts/memory_compile.py ledger add --subject S --finding F --evidence E --why W` and committed before the
  push; push once; the CI run on the pushed head green in every job, `installer-e2e` on `ubuntu-latest` and
  `windows-latest` each reporting `e2e_framework_root.py`'s tests passed and none skipped, and `verify`'s `tests` leg
  reporting `test_framework_root_agreement.py`, `test_framework_root.py` and `test_memory_compile_root.py` passed. —
  Files: `docs/findings-ledger.md` (by the tool) — Depends: T1 to T24 — Validates: AC-5.1, AC-5.2 (the E2E, in CI);
  AC-4.3 (T1's Linux rows)

## Coverage

| Criterion | TEST tasks | IMPL tasks |
|---|---|---|
| AC-1.1 | T1, T2, T17 | T7 |
| AC-1.2 | T3, T9, T10, T17 | T7, T18 |
| AC-1.3 | T9, T11 | T18 |
| AC-1.4, AC-1.5 | T9, T10, T11 | T18 |
| AC-2.1 | T4, T13, T14, T15, T16, T17 | T6, T20 to T23 |
| AC-2.2 | T13, T14, T15, T16 | T20 to T23 |
| AC-2.3 | T12 | T19 |
| AC-2.4, AC-3.2 | T1 | T8 |
| AC-3.1, AC-4.2 | T4, T12 to T16 | T6, T19 to T23 |
| AC-3.3 | T1 | T5, T7 |
| AC-4.1 | T3, T9 | T7, T18 |
| AC-4.3 | T1 (T25 in CI) | T5 to T8 |
| AC-5.1, AC-5.2 | T17 (T25 in CI) | T6, T7, T18, T23 |
| UB-1 | T4, T15, T16; the regression readers | T6, T22, T23 |
| UB-2 | T2, T11 | T7, T18 |
| UB-3 | T2 | T7 |
| UB-4 | T9 | T18 |
| UB-5 | T1 | T8 |
