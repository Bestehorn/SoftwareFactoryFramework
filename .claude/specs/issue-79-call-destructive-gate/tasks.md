# Tasks — issue #79: `call` refuses destructive and whole-set label records on both forges

Tier: M. Derived from `requirements.md` (frozen) and `design.md` (approved); nothing is added. Each TEST task writes the
tests design § Correctness Properties states for its criteria, with those cases and oracles: the issue's IDs, the gated
members, the subcommands, D1's reasons and D4's Match keys and gate rows are literals in the test, never read from
`DESTRUCTIVE_OPERATIONS`. A name this change adds (`DESTRUCTIVE_OPERATIONS`, `marker_set`, `is_ephemeral_project`) is
read only inside a test body, as `getattr(module, NAME, None)` and an assertion, the product modules loaded as the
neighbouring tests load them, so the base fails a new test by assertion, never at collection. No task edits
`test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py` or a subcommand module (UB-1, UB-3), or an existing
assertion but D5's (UB-4). The IMPL tasks are standard library only (UB-5) and write the names design § Files gives
each file; an IMPL task that reads another's names reads them as D1, D3, T15 and T16 spell them, so no IMPL task
depends on another.

## Wave 1 — the class refusal on both forges

All files are disjoint: the TEST tasks are dispatched together (red), then the IMPL tasks together (green).

Red run (the TEST tasks' files):

```
python scripts/run_tests.py src/payload/test/test_github_api_call_destructive.py \
  src/payload/test/test_gitlab_api_call_destructive.py src/payload/test/test_github_api_call.py \
  src/payload/test/test_github_api_git.py src/payload/test/test_gitlab_api_call.py \
  test/test_github_wrapper_contract.py test/test_gitlab_wrapper_contract.py \
  test/test_github_api_call_properties.py test/test_gitlab_api_call_properties.py
```

Green run (the red run's files and the suites UB-1, UB-3, UB-4 and UB-5 rest on):

```
python scripts/run_tests.py src/payload/test/test_github_*.py src/payload/test/test_gitlab_*.py \
  test/test_github_*.py test/test_gitlab_*.py test/test_forge_support.py test/test_forge_gitlab_support.py \
  test/test_instruction_corpus_budget.py
```

- [x] T1 TEST: `src/payload/test/test_github_api_call_destructive.py` (new), through `main` against
  `github_wrapper_fixtures.py`'s fake host, the marker set with `monkeypatch.setitem` on `sys._xoptions`. AC-1.1: each
  GitHub Where ID, every path parameter valued, exits 2, the host receives nothing, one ERROR record names it. AC-1.2:
  `repos/update` × `visibility`, `private`, `archived` and `issues/update` × `labels`, each alone and all together,
  over `-f` and `-F`, each ERROR record AC-2.1's (`json.dumps(id)`, the members given, D1's reason as a literal).
  AC-1.3: D4's GitHub gate rows; the table's IDs, members and subcommands (from AC-2.1's literal list) equal the
  literal union (UB-2). AC-1.4, AC-3.2: under the marker, origin `bestehorn-sff-test/sff-test-x`, `call repos/delete`,
  the teardown's `--path owner=bestehorn-sff-test --path repo=sff-test-x` and the sweep's `--path repo=sff-test-y`
  each send one `DELETE`, exit 0 (UB-3); `--path repo=SoftwareFactoryFramework` is refused; without the marker the
  ephemeral calls are refused. AC-2.1: ID, members given, reason and the `use the <subcommand> subcommand, which sends
  it` / `no subcommand sends it` ending, from literals. AC-4.1: `destructive_matches(*, record)` on synthetic records,
  one match and two misses per arm, one match per branch of arm (a) and a two-parameter miss; the base scan holds
  every GitHub D4 Match key. AC-4.2: every match covered or in `ALLOWED`, no stale `ALLOWED` key, the synthetic
  table's three faults reported. AC-5.1: the `call.py` docstring names `DESTRUCTIVE_OPERATIONS` and `sff-test-`; the
  usage names `repos/delete` in its refused list. Red: the base sends every class call, so the exit-2 and
  nothing-received assertions fail (the fake host fails an unrouted request too); the table read is `None`, so the
  equality and coverage assertions fail; neither docstring nor usage holds the names. AC-1.4's sent cases and AC-4.1's
  synthetic and base-scan cases pass on the base by design. Files: src/payload/test/test_github_api_call_destructive.py.
  Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-3.1, AC-3.2, AC-4.1, AC-4.2, AC-5.1, UB-2, UB-3. Depends: none
- [x] T2 TEST: `src/payload/test/test_gitlab_api_call_destructive.py` (new), the same criteria against
  `gitlab_wrapper_fixtures.py`'s `FakeGitLab`, configured `project_id` `bestehorn-sff-test/sff-test-x` for the marker
  cases: the GitLab Where IDs; `plan#update-an-issue` × `labels` and `tenant-scale#update-a-project` × `visibility`
  over `--query`, `-f`, `-F` and `--file`, each ERROR record AC-2.1's; D4's GitLab gate rows and the table equality;
  under the marker, `call tenant-scale#delete-a-project`, `--path id=bestehorn-sff-test/sff-test-x` and
  `--path id=bestehorn-sff-test/sff-test-y` sent, `--path id=bestehorn-sff-test/other`, `--path id=12345` and
  `tenant-scale#transfer-a-project-to-a-group` refused; the `; no subcommand sends it` and `delete-branch` endings; the
  GitLab D4 Match keys and `ALLOWED`; the `call.py` docstring and the usage naming `tenant-scale#delete-a-project`.
  Red: as T1, but the `--query` and `--file` member cases and a `-F` value that is not a JSON scalar: on the base
  `check_parameters` refuses a body member given with `--query`, and `registry.encode` a path or a non-scalar value
  for a SCALAR member (exit 2, nothing sent), so they are red on the AC-2.1 record, whose reason and members the base's
  message lacks. Files: src/payload/test/test_gitlab_api_call_destructive.py. Validates: AC-1.1, AC-1.2, AC-1.3,
  AC-1.4, AC-2.1, AC-3.1, AC-3.2, AC-4.1, AC-4.2, AC-5.1, UB-2, UB-3. Depends: none
- [x] T3 TEST: D5's GitHub rows — `empty-body` sends `call repos/delete-branch-protection --path
  branch=feature/topic`, `TOPIC_REF_PATH` renamed `TOPIC_PROTECTION_PATH`, `OP_DELETE_REF` giving way to the new ID's
  constant; `string-and-json-body-members` gives `-F assignees=["octocat"]`, `update_body` following; the comment above
  `test_github_api_git.py` `BRANCH_WRITING_IDS` says `call` refuses `git/delete-ref` (#79). Green on the base by
  design: each new row sends a record outside the class, so it passes before and after; the rows it replaces would
  turn red after T13 (exit 2). T13's green run falsifies it: it fails if T13 refuses a record outside the class.
  Files: src/payload/test/test_github_api_call.py, src/payload/test/test_github_api_git.py. Validates: UB-2, UB-4.
  Depends: none
- [x] T4 TEST: D5's GitLab rows — `delete-one-encoded-segment`, `empty-204` and `empty-204-json-content-type` send
  `create#unprotect-repository-branches-1 --path name=feature/x`, `BRANCH_URL` the `/protected_branches/feature%2Fx`
  URL, `OP_DELETE_BRANCH` giving way to the new ID's constant. Green on the base by design, as T3; T14's green run
  falsifies it. Files: src/payload/test/test_gitlab_api_call.py. Validates: UB-2, UB-4. Depends: none
- [x] T5 TEST: `test/test_github_wrapper_contract.py` — the send test also skips a `DESTRUCTIVE_OPERATIONS` entry
  without members and calls an entry with members without them, judged against its section less them (D5); a map
  test, reading the map as `test/test_gitlab_wrapper_contract.py` `test_the_map_names_the_request_forms` does, asserts
  the GitHub `call` bullet names `DESTRUCTIVE_OPERATIONS`, `workflow run` and `secret` (AC-5.2). Red: the bullet holds
  none of the three; the send test reads `getattr(call, "DESTRUCTIVE_OPERATIONS", {})` and stays green on the base.
  Files: test/test_github_wrapper_contract.py. Validates: AC-5.2, UB-2. Depends: none
- [x] T6 TEST: `test/test_gitlab_wrapper_contract.py` — the same send-test change, and a map test beside
  `test_the_map_names_the_request_forms`: the GitLab `call` bullet names `DESTRUCTIVE_OPERATIONS` and `moves an
  issue`, and neither `workflow run` nor `secret`. Red: the bullet lacks the first two; the "neither" half passes on
  the base. Files: test/test_gitlab_wrapper_contract.py. Validates: AC-5.2, UB-2. Depends: none
- [x] T7 TEST: AC-2.2's GitHub property, `@given(st.text())` over the path and body values of
  `actions/create-or-update-repo-secret`: both calls exit 2 with a record holding `json.dumps(id)`, and their messages
  are equal. Red: the base sends the secret write, so the exit-2 assertion fails on the first example. Files:
  test/test_github_api_call_properties.py. Validates: AC-2.2. Depends: none
- [x] T8 TEST: AC-2.2's GitLab property over the path and body values of `plan#update-an-issue` with `labels` and the
  query value of `tenant-scale#delete-a-project --query full_path=<text>`. Red: as T7. Files:
  test/test_gitlab_api_call_properties.py. Validates: AC-2.2. Depends: none
- [x] T9 IMPL: GitHub `_common.py` per D3 — `TEST_MARKER_OPTION`, `EPHEMERAL_REPOSITORY_PREFIX`, `marker_set()`; the
  docstring names them. Files: src/payload/scripts/github_api/commands/_common.py. Validates: AC-1.4. Depends: T1
- [x] T10 IMPL: GitLab `_common.py` per D3 — `TEST_MARKER_OPTION`, `EPHEMERAL_PROJECT_PREFIX`,
  `PROJECT_PATH_SEPARATOR`, `marker_set()`, `is_ephemeral_project(*, project_id)`; the docstring names them. Files:
  src/payload/scripts/gitlab_api/commands/_common.py. Validates: AC-1.4. Depends: T2
- [x] T11 IMPL: `github_wrapper.py` per D3 and D6 — imports T9's three names, `_test_marker_set` bound to
  `marker_set`; the `call issues/get` block's refused list and the `Layout` marker sentence name the class and the
  exception. Files: src/payload/scripts/github_wrapper.py. Validates: AC-1.4, AC-5.1, UB-4. Depends: T1
- [x] T12 IMPL: `gitlab_wrapper.py` per D3 and D6 — imports `TEST_MARKER_OPTION`, `EPHEMERAL_PROJECT_PREFIX`,
  `marker_set` and `is_ephemeral_project`, `_test_marker_set` and `_is_ephemeral_project` bound to the last two;
  `PROJECT_PATH_SEPARATOR` neither defined nor imported (nothing in the script reads it; ruff F401 would refuse the
  import); the `call plan#retrieve-a-project-issue` block's refused list names the class and the exception. Files:
  src/payload/scripts/gitlab_wrapper.py. Validates: AC-1.4, AC-5.1, UB-4. Depends: T2
- [x] T13 IMPL: GitHub `call.py` per D1, D2, D3 — `Destructive`, `REASON_*`, `MEMBER_*` (`labels` is
  `_common.FIELD_LABELS`), `DESTRUCTIVE_OPERATIONS` as D1's GitHub table, `refuse_destructive` and `marker_exception`
  after `path_values` and before `check_call` in `cmd_call`; the module and `cmd_call` docstrings per D6. Files:
  src/payload/scripts/github_api/commands/call.py. Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-2.2, AC-5.1,
  UB-2. Depends: T1, T3, T5, T7
- [x] T14 IMPL: GitLab `call.py` per D1, D2, D3 — the same names (`labels` is `issue.FIELD_LABELS`), D1's GitLab table
  read from `branch.OP_DELETE_BRANCH`, `issue.OP_UPDATE_ISSUE` and the ten names T15 and T16 spell (`tenant_scale`
  imported beside the other families), the step after `call_values` and before `check_parameters` in `prepare_call`;
  the module and `prepare_call` docstrings per D6. Files: src/payload/scripts/gitlab_api/commands/call.py. Validates:
  AC-1.1, AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-2.2, AC-5.1, UB-2. Depends: T2, T4, T6, T8
- [x] T15 IMPL: `create.OP_DELETE_ALL_MERGED_BRANCHES`, `create.OP_DELETE_A_TAG`, `plan.OP_MOVE_AN_ISSUE` and
  `verify.OP_DELETE_A_RELEASE` (D1's rule), each record's `operation_id` reading its constant, under a comment naming
  `DESTRUCTIVE_OPERATIONS` (D6). Files: src/payload/scripts/gitlab_api/families/create.py, plan.py, verify.py.
  Validates: AC-1.1, AC-1.3. Depends: T2
- [x] T16 IMPL: the same for `tenant_scale.OP_DELETE_A_PROJECT`,
  `tenant_scale.OP_TRANSFER_A_PROJECT_TO_A_NEW_NAMESPACE`, `tenant_scale.OP_TRANSFER_A_PROJECT_TO_A_GROUP`,
  `tenant_scale.OP_UPDATE_A_PROJECT`,
  `tenant_scale.OP_UPLOAD_A_PROJECT_AVATAR` and `gitlab_dedicated.OP_DELETE_PROJECT_WEBHOOK`. Files:
  src/payload/scripts/gitlab_api/families/tenant_scale.py, gitlab_dedicated.py. Validates: AC-1.1, AC-1.2, AC-1.3.
  Depends: T2
- [x] T17 IMPL: the GitHub family docstrings per D6 name their `DESTRUCTIVE_OPERATIONS` records as refused. Files:
  src/payload/scripts/github_api/families/actions.py, agents.py, codespaces.py. Validates: none by test (D6 keeps
  these docstrings true; F.2 checks them on the diff). Depends: T1
- [x] T18 IMPL: the same for the other three. Files: src/payload/scripts/github_api/families/dependabot.py, git.py,
  issues.py. Validates: none by test, as T17. Depends: T1
- [x] T19 IMPL: `docs/forLLMConsumption.md` per D6 — one sentence per forge's `call` bullet naming that forge's class
  in D6's words (GitHub: archiving, workflow runs, secrets; GitLab: moving an issue, none of the GitHub-only words)
  and `DESTRUCTIVE_OPERATIONS`, the marker sentence, the GitHub bullet's installed-wrapper sentence restated; the map
  under its cap. Files: docs/forLLMConsumption.md. Validates: AC-5.2. Depends: T5, T6

## Final

- [ ] F.1 E2E: the CI jobs `forge` and `forge-gitlab` of `.github/workflows/ci.yml` (`python scripts/run_tests.py
  --workers 1 test/forge`, `… test/forge_gitlab`) on the change's pull request: the teardown's class delete through
  the marker exception whenever the run created one, the sweep's for each leftover older than
  `test/forge/ephemeral.py` `LEFTOVER_AGE` (on GitLab, one not yet scheduled for deletion); a refusal (exit 2) fails
  the job on either path. Files: none. Validates: AC-1.4, UB-3. Depends: wave 1
- [ ] F.2 VERIFY: on the pushed SHA, CI's `tests` leg passes the unedited tests of the notes below (UB-1, UB-5), the
  marker suites and every family gate test (UB-4); `git diff --name-only origin/main...HEAD` names no file of UB-1 or
  UB-3 and edits no assertion but D5's; the six family docstrings of T17 and T18 name their class records. Files:
  none (read-only). Validates: UB-1, UB-3, UB-4, UB-5. Depends: wave 1

Notes on UB-1 and UB-5: no task writes a test for them; the existing tests design § Correctness Properties names hold
them unedited, on wave 1's green run and in CI's `tests` leg (F.2). UB-1: the golden cases
`update-issue/exit-0/title-body-file-labels`, `delete-remote-branch/exit-0/branch` and `…/branch-with-slashes`
(`src/payload/test/github_wrapper_fixtures.py`, run by `test_github_wrapper_compat.py`) and the `delete-branch` case of
`test_gitlab_wrapper_compat.py`. UB-5: `test/test_gitlab_api_properties.py` `test_standard_library_only` and
`test/test_github_wrapper_coverage.py` `test_the_wrapper_imports_only_the_standard_library`.

## Coverage

| Criterion | TEST / VERIFY tasks |
|---|---|
| AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-3.1, AC-4.1, AC-4.2, AC-5.1 | T1, T2 |
| AC-1.4, AC-3.2 | T1, T2, F.1 |
| AC-2.2 | T7, T8 |
| AC-5.2 | T5, T6; `test_llm_map_within_cap` on the green run |
| UB-1, UB-5 | F.2 (the existing tests of the notes, on the green run) |
| UB-2 | T1 to T6 |
| UB-3 | T1, T2, F.1, F.2 |
| UB-4 | T3, T4, F.2 |
