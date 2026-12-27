# Tasks — issue #99: the CodeBuild runner of plan §11, through CDK only

Tier: M. Per wave: the TEST tasks together, the wave's tests red on assertions (never an import error), the IMPL tasks
together, the tests green, one commit. A TEST task's stub holds only the names its tests import; a test first asserts
that what it reads exists. Commands run from the worktree root
`D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99`.

## User Prompts

The operator's ruling on the AWS route (verbatim, #99, 2026-12-21, `prompts.md`):

> We CANNOT use github as an identity provider. This will cause issues with the security scanning on these AWS
> accounts. The project "AWSBedrockGateway" already has a mechanism in place to run CI on CodeBuild and also how to
> access AWS resources such as Bedrock. Investigate how we can do this.

The account (verbatim, #99 comment of 2026-12-26 10:28), answering "Issue 99 needs an AWS CodeBuild runner whose
service role can call Bedrock, with no GitHub identity provider. You create it in the AWS console. Which AWS account
should host it?":

> We should set this up properly. I have added a file aws_accounts.json in the "config" file with an entry for a dev
> account. This account and CLI profile should be used to run the CodeBuild pieces. What configurations do we need to
> make, so that the github-hosted CI uses the CodeBuild infrastructure on this account? Include the JSON file with the
> account data in the repo.

The answer that started this spec (verbatim, #99 comment 8123716714, 2026-12-27):

> "Shall I create the runner role and the webhook filter group with the dev profile?" - yes, but make sure that this
> is done using CDK. Generally, we do not want to make manual changes to AWS infrastructure (this is one of the rules
> in our framework). All changes happen through CDK, so that if we decide later on add additional accounts to
> aws_accounts.json, then this will only be one single addition to this file and not a bunch of follow-up
> configurations.

## Wave 1 — foundation: errors, settings, the accounts loader, the layout, the boundaries

- [x] T1.1 TEST — `test/cdk/conftest.py`: the root on `sys.path` (D0.10) and Testing Strategy's session fixture, which
  imports `cdk.app` inside its body (wave 2 uses it); `test/cdk/test_accounts.py`: Correctness Properties AC-1.1 to
  AC-1.4, AC-1.3 as a property (files via `tmp_path_factory`). Stubs: `cdk/__init__.py`; `cdk/errors.py`
  (`RunnerAppError`, `AccountsFileError`, no `details`); `cdk/accounts.py` (`AccountEntry`, `ACCOUNTS_FILE`,
  `load_accounts` returning `()`). The unchanged `test/test_layout.py` is AC-8.3's red once `cdk/` is staged. Files:
  `test/cdk/conftest.py`, `test/cdk/test_accounts.py`, the three stubs. Validates: AC-1.1, AC-1.2, AC-1.3, AC-1.4,
  AC-8.3. Depends: none. Done-when: after `git add cdk test/cdk`, red on assertions in `test_accounts.py` and in
  `test_python_lives_only_in_src_test_and_scripts`:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_accounts.py test/test_layout.py
  ```
- [x] T1.2 TEST — `test/cdk/test_boundaries.py`: UB-1's `ast` walk over `src/hooks/` and `src/payload/`, UB-2's
  `runs-on:` values of `ci.yml`; the unchanged `test/test_toolchain_integrity.py` beside it (UB-5). Guards: they pass
  when written. Files: `test/cdk/test_boundaries.py`. Validates: UB-1, UB-2, UB-5. Depends: none. Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_boundaries.py test/test_toolchain_integrity.py
  ```
- [x] T1.3 IMPL — `cdk/errors.py` (D1's hierarchy, `details=None`); `cdk/settings.py` (every name, value and helper
  of D1's row, D2's patterns among them); `cdk/accounts.py` (D2). `cdk/__init__.py` stays as stubbed.
  Files: `cdk/errors.py`, `cdk/settings.py`, `cdk/accounts.py`. Validates: AC-1.1 to AC-1.4. Depends: T1.1.
  Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_accounts.py
  ```
- [x] T1.4 IMPL — D10's `test/test_layout.py` change (`allowed`, the message) and `.claude/rules/file-organization.md`
  rule 2 line (`config/toolchain.json` does not list the rule).
  Files: `test/test_layout.py`, `.claude/rules/file-organization.md`. Validates: AC-8.3. Depends: T1.1.
  Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/test_layout.py test/test_toolchain_integrity.py
  ```

## Wave 2 — the stacks and the app, the token store, the verifier (four tracks)

The red run needs T2.1's `cdk/app.py` stub, which wave 1's fixture imports, and the venv's aws-cdk-lib.

- [x] T2.1 TEST — `test/cdk/test_app.py`: Correctness Properties AC-2.1 to AC-2.4 and AC-8.2. Stub `cdk/app.py`:
  `read_token_versions` returning `{}`, `build_app` returning its `app` (else a new `App()`) with no stack, `main` doing
  nothing. Files: `test/cdk/test_app.py`, stub `cdk/app.py`. Validates: AC-2.1, AC-2.2, AC-2.3, AC-2.4, AC-8.2. Depends:
  T1.1, T1.3. Done-when: red on assertions:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_app.py
  ```
- [x] T2.2 TEST — `test/cdk/test_token_stack.py` (AC-3.1, UB-4) and `test/cdk/test_runner_stack.py` (AC-4.1 to
  AC-4.8, UB-4) over the fixture's `Template`s, every oracle a literal (Testing Strategy "Oracles"); in CI their
  `aws_cdk` and `constructs` imports are AC-8.1's check.
  Files: `test/cdk/test_token_stack.py`, `test/cdk/test_runner_stack.py`.
  Validates: AC-3.1, AC-4.1, AC-4.2, AC-4.3, AC-4.4, AC-4.5, AC-4.6, AC-4.7, AC-4.8, UB-4, AC-8.1. Depends: T1.1, T1.3.
  Done-when: red on assertions:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_token_stack.py test/cdk/test_runner_stack.py
  ```
- [x] T2.3 TEST — `test/cdk/test_token_store.py`: Correctness Properties AC-5.1 (the examples, the property with files
  via `tmp_path_factory`, and `find_token_file` over a `git init` repository and a `git worktree add` worktree under
  `tmp_path`), AC-5.2, AC-5.3, AC-5.4's `store_token` checks under `pytest.raises`, AC-8.6's template line. Stub
  `cdk/token_store.py`: D6's names, `find_token_file` returning `Path()`, `read_token` and `store_token` returning `""`.
  Files: `test/cdk/test_token_store.py`, stub `cdk/token_store.py`. Validates: AC-5.1, AC-5.2, AC-5.3, AC-5.4, AC-8.6.
  Depends: T1.1, T1.3. Done-when: red on assertions:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_token_store.py
  ```
- [x] T2.4 TEST — `test/cdk/test_verify.py`: Correctness Properties AC-7.1 to AC-7.3 over a fake session. Stub
  `cdk/verify.py`: `verify_entry` returning `None`.
  Files: `test/cdk/test_verify.py`, stub `cdk/verify.py`. Validates: AC-7.1, AC-7.2, AC-7.3. Depends: T1.1, T1.3.
  Done-when: red on assertions:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_verify.py
  ```
- [x] T2.5 IMPL — `cdk/token_stack.py` (D4), `cdk/runner_stack.py` (D5), `cdk/app.py` (D3).
  Files: those three. Validates: AC-2.1 to AC-2.4, AC-3.1, AC-4.1 to AC-4.8, UB-4. Depends: T2.1, T2.2.
  Done-when: in the wave's green run (T2.6 writes `cdk.json`), passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_app.py test/cdk/test_token_stack.py test/cdk/test_runner_stack.py
  ```
- [x] T2.6 IMPL — `cdk.json` (D1); `pyproject.toml`: D10's `cdk` extra and `dev`'s
  `"software-factory-framework[cdk]"`, then the install below.
  Files: `cdk.json`, `pyproject.toml`. Validates: AC-8.1, AC-8.2. Depends: T2.1, T2.2.
  Done-when: the install exits 0, and in the wave's green run `test/cdk/test_app.py` passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" -m pip install -e ".[dev]"
  ```
- [x] T2.7 IMPL — `cdk/token_store.py` (D6); `credentials/codebuild-github-token.txt.template` holding
  `TOKEN_PLACEHOLDER` as its one line, written by a small Python script that creates that one file; it never lists the
  directory or opens another file in it. Files: `cdk/token_store.py`, `credentials/codebuild-github-token.txt.template`.
  Validates: AC-5.1 to AC-5.4, AC-8.6. Depends: T2.3. Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_token_store.py
  ```
- [x] T2.8 IMPL — `cdk/verify.py` (D8).
  Files: `cdk/verify.py`. Validates: AC-7.1, AC-7.2, AC-7.3. Depends: T2.4.
  Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_verify.py
  ```

## Wave 3 — the deploy command and the end-to-end check

- [x] T3.1 TEST — `test/cdk/test_deploy.py`: Correctness Properties AC-5.4 (the `deploy` runs), AC-6.1 to AC-6.7 and
  UB-3, through `run` with the journal fakes and through `main` with `cdk.deploy.load_accounts`,
  `cdk.deploy.find_token_file`, `subprocess.run`, `shutil.which` and `boto3.session.Session` replaced. Stub
  `cdk/deploy.py`: `app_command` returning `""`, `run` returning `0`, `main` doing nothing; it imports `load_accounts`
  and `find_token_file`. Files: `test/cdk/test_deploy.py`, stub `cdk/deploy.py`. Validates: AC-5.4, AC-6.1, AC-6.2,
  AC-6.3, AC-6.4, AC-6.5, AC-6.6, AC-6.7, UB-3. Depends: T1.3, T2.7, T2.8. Done-when: red on assertions:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_deploy.py
  ```
- [x] T3.2 TEST — `test/test_e2e_layout.py`: Correctness Properties AC-7.4's three oracles, as
  `test/test_forge_suite_layout.py` does for `test/forge`.
  Files: `test/test_e2e_layout.py`. Validates: AC-7.4. Depends: T1.3, T2.8.
  Done-when: red on assertions:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/test_e2e_layout.py
  ```
- [x] T3.3 IMPL — `cdk/deploy.py` (D7).
  Files: `cdk/deploy.py`. Validates: AC-5.4, AC-6.1 to AC-6.7, UB-3. Depends: T3.1.
  Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/cdk/test_deploy.py
  ```
- [x] T3.4 IMPL — the end-to-end check of D9; the module itself runs after the deploy (F.1).
  Files: `test/e2e/pytest.ini`, `test/e2e/conftest.py`, `test/e2e/e2e_runner_deployed.py`. Validates: AC-7.4.
  Depends: T3.2.
  Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/test_e2e_layout.py
  ```

## Wave 4 — documentation

- [ ] T4.1 TEST (inspection by the verifier, no red run): AC-8.3's rule and map lines; AC-8.4's
  contents of `docs/aws-runner.md`, the token saved once in the operator's checkout (DL-011); AC-8.5's dated note
  with the per-entry names; AC-8.6's README row; AC-8.1's markers and self-reference; UB-2 and UB-6: the diff touches
  nothing under `.github/workflows/`, nor `config/aws_accounts.json` or `src/payload/src/aws_config.py`.
  Files: none written. Validates: AC-8.1, AC-8.3, AC-8.4, AC-8.5, AC-8.6, UB-2, UB-6. Depends: T4.2, T4.3, T4.4, T4.5.
  Done-when: the verifier confirms every item, and passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/test_layout.py test/test_instruction_corpus_budget.py test/test_toolchain_integrity.py
  ```
- [ ] T4.2 IMPL — `docs/aws-runner.md` (D10), every framework path it names existing.
  Files: `docs/aws-runner.md`. Validates: AC-8.4. Depends: T3.3, T3.4.
  Done-when: after `git add docs/aws-runner.md`, passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/test_layout.py
  ```
- [ ] T4.3 IMPL — `docs/forLLMConsumption.md` (D10), under its cap.
  Files: `docs/forLLMConsumption.md`. Validates: AC-8.3. Depends: T3.3, T3.4.
  Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/test_instruction_corpus_budget.py test/test_layout.py
  ```
- [ ] T4.4 IMPL — plan §11's dated paragraph (D10).
  Files: `docs/reports/fleet-implementation-plan-2026-12-20.md`. Validates: AC-8.5. Depends: T3.3.
  Done-when: passes:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_tests.py test/test_layout.py
  ```
- [ ] T4.5 IMPL — `credentials/README.md`: D10's row, by a small Python script
  touching that one tracked file, never listing the directory or opening another file in it.
  Files: `credentials/README.md`. Validates: AC-8.6. Depends: T2.7.
  Done-when: the status lists nothing under `credentials/` but `credentials/README.md`:
  ```
  git status --porcelain -- credentials/
  ```

## Verification

- [ ] V.1 Each wave's affected tests, red after its TEST tasks and green after its IMPL tasks (wave 4 green only):
  the tasks' interpreter with `scripts/run_tests.py` and, for wave 1, `test/cdk/test_accounts.py`
  `test/cdk/test_boundaries.py` `test/test_layout.py` `test/test_toolchain_integrity.py`; wave 2 `test/cdk/test_app.py`
  `test/cdk/test_token_stack.py` `test/cdk/test_runner_stack.py` `test/cdk/test_token_store.py`
  `test/cdk/test_verify.py`; wave 3 `test/cdk/test_deploy.py` `test/test_e2e_layout.py`; wave 4 T4.1's paths.
- [ ] V.2 The other checks, every failure fixed in one pass:
  ```
  "D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-99/venv/Scripts/python.exe" scripts/run_checks.py --group lint --group types --group security
  ```
- [ ] V.3 The full suite, `test/cdk/` included: CI's `verify` job (`python scripts/run_checks.py --group tests`) on
  the pushed SHA, its verdict read through `scripts/github_wrapper.py`.
- [ ] F.1 E2E — after the merge, in a linked worktree of merged main, each `python` below being its venv's absolute
  interpreter (D1), once the operator has saved the token (DL-011): the deploy, whose last step is the verifier,
  then `test/e2e/e2e_runner_deployed.py` through the e2e group (DL-007); CI holds no AWS access.
  ```
  python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy
  python scripts/run_checks.py --group e2e
  ```
