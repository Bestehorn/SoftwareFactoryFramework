# Tasks — issue #173: release the framework through a workflow that writes release notes

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-4.2, UB-1 to UB-6), `design.md` (approved at iteration 03,
`review/review-latest.md`; T12 applied, DL-023). A TEST task writes the rows design § Testing Strategy gives its file,
with the oracles § Correctness Properties gives their criteria; expected strings, drafts and canned JSON answers are
each test's own literals, held in constants. Hypothesis only for the two properties § Testing Strategy names. No task
edits a file `config/toolchain.json` lists under `files`, `.github/workflows/ci.yml` or `.kiro/` (UB-5, UB-6);
`scripts/framework_release.py` and `.github/workflows/release.yml` are this repository's own files (§ D4, § D9: the
manifest lists neither, and `gate_toolchain_paths.py` reads only `files`). E2E: `test/forge/forge_framework_release.py`
(T5), run by CI's `forge` job (`python scripts/run_tests.py --workers 1 test/forge`), beside the forge update tests of
T2 in the `forge` and `forge-gitlab` jobs (T10).

Red for the right reason: a red row fails inside its test body on an assertion, never on collection or import. T1 reads
each name this change adds to `framework_update_issue.py` (`previous_release_tag`, `contract_text`, `contract_line`,
`CONTRACT_LINE`, `BODY_CONTRACT`, `Crossed`, `CrossedNotes`) through `load_script(names=...)`, whose `require` asserts
`hasattr` for each; a `@given` body loads through `pytest.MonkeyPatch.context()`, under `@settings(deadline=None)`
with no function-scoped fixture in its signature; the body rows fail on `assert_update_body`'s paragraph assertion.
T4 loads `scripts/framework_release.py` by path inside each test body after `assert SCRIPT.is_file()` and `require`s
the names § D4 lists, as `src/payload/test/test_framework_update_issue.py` `load_script` does, its `@given` body as
T1's. T7 asserts in each test body that `release.yml` is a file before reading it, and loads
`test/test_forge_suite_layout.py` by path inside the body, as `test/test_framework_install_ci_job.py` `_layout` does.
Rows that hold on today's code pass in red: T1's existing filing, ask and question rows (UB-2, UB-4); T7's `ci.yml`,
manifest and forge-module rows (UB-5, UB-6). The forge modules of T2 and T5 are never run locally against a forge, so
their red is not captured: locally the layout tests collect them (`test_the_forge_path_collects_every_forge_test`,
`test_the_forge_tests_reach_only_the_ephemeral_repository`, `test_nothing_keeps_a_forge_test_from_running`), and T5
loads the tool in its module fixture, never at import. Captures: `evidence/red/wave-<n>.txt`,
`evidence/green/wave-<n>.txt`; one commit per wave.

## Wave 1 — the contract line and the update issue (§ D2, § D3, § D10)

Capture, red then green; the red run is valid when every failing row is a row T1 adds or changes:

```
python scripts/run_tests.py src/payload/test/test_framework_update_issue.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py
```

Green adds T1's two `framework_update_check` modules, the readers of the script's text
`test/test_framework_update_{issue,command}_texts.py`, and `test/test_mypy_baseline.py`.

- [x] T1 TEST: § Testing Strategy "`src/payload/test/test_framework_update_issue.py`": the `previous_release_tag`
  property; the `contract_line` table; `FrameworkSource.contracts` (default empty); `assert_update_body` with
  `contract`, the paragraph after `## Releases crossed` and before the first `### `, and `NOTES_CASES` passing
  `Contract: unchanged since v2026.01.06`; `CONTRACT_CASES`, the target whose message contradicts git and the
  `WorldSpec(host=<gitlab>)` row included, each recording the git commands that name the framework URL through a
  monkeypatched wrapper around `GitRunner.run` (UB-3); the paragraph in
  `test_file_retargets_without_update_pr_and_waits_with_one`; every other row unedited (UB-2, UB-4);
  `src/payload/test/test_framework_update_check.py` and `src/payload/test/test_framework_update_check_e2e.py` not
  edited, run in this wave's green (UB-1). — Files: `src/payload/test/test_framework_update_issue.py` — Depends:
  none — Validates: AC-3.2, AC-3.4, AC-4.1, AC-4.2, UB-1, UB-2, UB-3, UB-4
- [x] T2 TEST (E2E, CI): `_assert_update_issue` of `test/forge/forge_framework_update.py` and the description check of
  `test_two_filers_leave_one_open_issue` of `test/forge_gitlab/forge_framework_update.py` assert § D10's contract
  paragraph for their target, its line `Contract: unchanged since <the release tag below the target in their source>`,
  as their own literal (§ Testing Strategy "The forge update tests"); no other row changes. — Files:
  `test/forge/forge_framework_update.py`, `test/forge_gitlab/forge_framework_update.py` — Depends: none — Validates:
  AC-4.2
- [x] T3 IMPL: § D2 `previous_release_tag`, `contract_text`, `contract_line`; § D3's constants and step names; § D10
  `Crossed`, `CrossedNotes`, `crossed_tags`, `release_notes` (the previous tag's refspec in the one depth-one fetch,
  the contract line read inside the same temporary directory), `render_body` with `BODY_CONTRACT`, `Filing._body`,
  and the module docstring's account of the body. `framework_update_check.py` is not edited (UB-1). Standard library
  only, Python 3.9, `mypy src` clean. — Files: `src/payload/scripts/framework_update_issue.py` — Depends: T1 (red
  captured), T2 (written) — Validates: as T1, T2

## Wave 2 — the release tool and the end-to-end check (§ D1, § D4 to § D8, § D12)

Capture, red then green; the red run is valid when every failing row is a row of T4:

```
python scripts/run_tests.py test/test_framework_release.py test/test_forge_suite_layout.py
```

The green run follows `git add` of the wave's new files (`test/test_layout.py` reads `git ls-files`) and adds
`src/payload/test/test_framework_update_issue.py` and `test/test_layout.py`.

- [ ] T4 TEST: `test/test_framework_release.py` (new), § Testing Strategy "`test/test_framework_release.py`": a bare
  `origin` and a clone under `tmp_path`, a fake forge answering `list-workflow-runs`, `list-releases` and
  `create-release` from canned JSON and recording each call; the `check_tag_name` property and the misnamed-tag
  example (AC-1.2); off the trunk, its tip, an ancestor (AC-1.3); the trunk-CI table and the call's arguments
  (AC-1.4); the success path (AC-2.1); a published and a draft release (AC-2.2); the tag moved at the `list-releases`
  answer and before the fetch (AC-2.3); a lightweight tag (AC-3.1); the `check_notes` table, each `details` entry
  naming its part, and the valid message (AC-3.2 to AC-3.6); the table's wrong-contract-value message, tagged on a
  `main` commit whose `src/hooks/CONTRACT_VERSION` differs from the previous tag's and given to `publish_release`
  with the fake forge answering as on the success path → `RefusedNotesError` naming `Contract:`, no
  `repos/create-release` call (AC-3.6, § Correctness Properties); the draft rows, `main notes` with `draft_notes`
  monkeypatched under the `cp1252`, `\r\n` stream; the `token_file` rows and `main publish --token-stdin` with its
  two functions monkeypatched, every file under `tmp_path`; the import row. — Files: `test/test_framework_release.py`
  — Depends: wave 1 — Validates: AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-2.2, AC-2.3, AC-3.1 to AC-3.6
- [ ] T5 TEST (E2E): `test/forge/forge_framework_release.py` (new), § D12: the module fixture
  (`refuse_distributed_run`, a `tempfile.mkdtemp` workspace, one `provision` with `SubprocessWrapperRunner` and
  `SubprocessGitRunner`, as `forge_merge_steward.py`'s fixtures); the tool loaded there by path under a fixed
  `sys.modules` key with `sys.path` restored, as `_load_steward`; the counting adapter around `repository.wrapper`;
  `git_options` from `credential_helper_arguments`; the setup in § D12's order, with the module's literal `ci.yml`,
  `CONTRACT_VERSION` and draft and the bounded re-read until the trunk run is `completed`;
  `test_a_checked_tag_is_published_once`, `test_a_second_publish_changes_nothing`,
  `test_a_misnamed_tag_publishes_nothing`, `test_a_tag_without_trunk_ci_publishes_nothing`. No function takes
  `ephemeral_repository`; no `main`, no `subprocess`, no `release.yml` pushed. — Files:
  `test/forge/forge_framework_release.py` — Depends: wave 1 — Validates: AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-2.2,
  AC-3.2 to AC-3.5
- [ ] T6 IMPL: § D1 `check_notes` and its constants; § D4's imports (`src/payload/scripts` first on `sys.path`),
  command line, exit codes, functions and error tree; § D5's draft, `notes` writing `TEXT_ENCODING` bytes to
  `sys.stdout.buffer`; § D6's ten steps in order and its `FIELD_` constants; § D7's three `call` operations through
  `src/payload/scripts/github_wrapper.py`; § D8's `--token-stdin` and `token_file`. Standard library only,
  Python 3.9. — Files: `scripts/framework_release.py` — Depends: wave 1; T4 (red captured), T5 (written) —
  Validates: as T4, T5

## Wave 3 — the workflow and the procedure (§ D9, § D11)

Capture, red then green; the red run is valid when every failing row is a row of T7 that reads `release.yml`:

```
python scripts/run_tests.py test/test_release_workflow.py
```

The green run follows `git add` of the wave's new files and adds the UB-5 tests, unedited
(`test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py`, `test/test_framework_install_ci_job.py`,
`test/cdk/test_boundaries.py`), `test/test_toolchain_integrity.py` (UB-6), `test/test_layout.py`, and the map's
readers: `test/test_{github,gitlab}_{wrapper,graphql}_contract.py`,
`test/test_framework_update_{issue,command,check}_texts.py`, `test/test_toolchain_manifest.py`,
`src/payload/test/test_{merge_steward,framework_settings}.py` and the map's cap,
`test/test_instruction_corpus_budget.py` and `src/payload/test/test_instruction_corpus_budget.py`.

- [ ] T7 TEST: `test/test_release_workflow.py` (new), § Testing Strategy "`test/test_release_workflow.py`":
  `WorkflowReader`, `ForgeModule` and `own_repository_problems` from `test/test_forge_suite_layout.py`; `on`,
  top-level `permissions` and no job-level ones, the concurrency group, the one job's checkout, Python setup and § D8's
  `run` command with its one `env` entry; no `pull_request`, `pull_request_target` or `secrets.`; the manifest's
  `files` naming neither new file; `own_repository_problems` empty for `test/forge/forge_framework_release.py`;
  `ci.yml`'s `permissions` and `concurrency` as today. — Files: `test/test_release_workflow.py` — Depends: wave 2 —
  Validates: AC-1.1, UB-5, UB-6
- [ ] T8 IMPL: § D9's YAML as written there. — Files: `.github/workflows/release.yml` — Depends: T7 (red captured) —
  Validates: AC-1.1
- [ ] T9 DOC: § D11 — `docs/releasing.md` (new): Git Bash, steps 1 to 9 in order, each refusal's remedy as
  § Operability gives it; the map's `## Layout` bullet for `docs/releasing.md`, the map kept under its cap
  (`post-activity.md`). — Files: `docs/releasing.md`, `docs/forLLMConsumption.md` — Depends: wave 2 — Validates: no
  criterion (§ D11); kept by `post-activity.md` item 3 and the requirements' Scope, "the release procedure"; checked
  by the wave's green map readers and `test/test_layout.py`

## Close (the conductor)

- [ ] T10 VERIFY: `python scripts/run_checks.py --group lint --group types --group security`, every failure fixed in
  one pass; `git diff origin/main --stat` names only the files of T1 to T10 and this spec directory, no
  `src/payload/scripts/framework_update_check.py`, no `.github/workflows/ci.yml` and no `files` entry of
  `config/toolchain.json` (UB-1, UB-5, UB-6); any deviation between the docs and the implementation flagged, and
  `tmp/` emptied of what the task created (`post-activity.md` items 4 and 5); one findings-ledger row each for design
  § Residuals' window between the re-read and the create call, for `release.yml` and its `GITHUB_TOKEN` create call
  first running at the first real release, and for the Node 24 majors, each written with
  `python scripts/memory_compile.py ledger add --subject S --finding F --evidence E --why W` and committed before the
  push; push once; the CI run on the pushed head green in every job, `forge` reporting the four tests of
  `forge_framework_release.py` and the tests of `test/forge/forge_framework_update.py` passed, `forge-gitlab` those of
  `test/forge_gitlab/forge_framework_update.py`, and `verify` reporting `test_framework_release.py`,
  `test_release_workflow.py` and `test_framework_update_issue.py` passed, none skipped. — Files:
  `docs/findings-ledger.md` (by the tool) — Depends: T1 to T9 — Validates: AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-2.2,
  AC-3.2 to AC-3.5, AC-4.2 (the E2E, in CI); UB-1, UB-5, UB-6

## Coverage

| Criterion | Tasks |
|---|---|
| AC-1.1 | T7, T8 |
| AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-2.2 | T4, T5, T6, T10 |
| AC-2.3, AC-3.1, AC-3.6 | T4, T6 |
| AC-3.2, AC-3.4 | T1, T3, T4, T5, T6, T10 |
| AC-3.3, AC-3.5 | T4, T5, T6, T10 |
| AC-4.1 | T1, T3 |
| AC-4.2 | T1, T2, T3, T10 |
| UB-1 | T1 (its two `framework_update_check` test modules unedited in wave 1's green); T3; T10 |
| UB-2, UB-4 | T1 (its existing rows unedited), T3; the forge `_assert_question` twins unedited, in CI |
| UB-3 | T1, T3 |
| UB-5 | T7; the four tests unedited in wave 3's green; T10 |
| UB-6 | T7; `test_toolchain_integrity.py` in wave 3's green; T10 |
