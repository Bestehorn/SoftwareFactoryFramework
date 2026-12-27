# Verifier report: issue-99-cdk-codebuild-runner

Subject: branch `issue-99-cdk-codebuild-runner`, HEAD `c3df4f105a29a3db1984aec21d95fb0da7fd5fdf`, change
`git diff 4c19576..HEAD`. Every test ran through `scripts/run_tests.py` with named files, using the worktree venv.
No AWS call, no deploy, no read of the token file. Output is quoted inline, because this report is the only file the
launcher let me write.

## Claims

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| V1 | Suite green on the pushed SHA | wrapper `ci runs --sha c3df4f1…`, `get-run 52154800370`, `ci grep … --job "verify (tests)"` | FAILED-TO-REFUTE | run 52154800370, ci, pull_request, head_sha = HEAD, completed/success; `7936 passed in 202.93s`; `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped` |
| V2 | Wave 1 tests guard full-match validation | M1: `cdk/accounts.py` `_field_value` `pattern.fullmatch`→`pattern.match`; test_accounts, test_boundaries, test_layout, test_toolchain_integrity | FAILED-TO-REFUTE (killed) | `10 failed, 291 passed`; `Failed: DID NOT RAISE AccountsFileError` (account-id-trailing-newline) |
| V3 | Wave 2 tests guard the trust conditions | M2: `cdk/runner_stack.py` `runner_trust_principal` without the `ArnLike` `aws:SourceArn` condition; test_app, test_token_stack, test_runner_stack | FAILED-TO-REFUTE (killed) | `2 failed, 59 passed` (`test_the_role_is_assumable_only_by_codebuild_for_this_project_of_this_account[dev|staging]`) |
| V4 | Wave 2 tests keep the token out of logs | M3: `cdk/token_store.py` log argument `outcome`→`token`; test_token_store | FAILED-TO-REFUTE (killed) | `3 failed, 22 passed`; "captured log records hold the token or the stored value" |
| V5 | Wave 2 tests guard the verifier's trust check | M4: `cdk/verify.py` `_trust_mismatches` without the `Condition` tuple; test_verify | FAILED-TO-REFUTE (killed) | `5 failed, 40 passed` |
| V6 | Wave 3 tests guard the version-id argv check | M5: `cdk/deploy.py` `VERSION_ID_PATTERN` admits `&`; test_deploy, test_e2e_layout | FAILED-TO-REFUTE (killed) | `3 failed, 46 passed` (ampersand under deploy, under synth, the DL-010 property) |
| V7 | Wave 4 docs paths are checked | M6: `docs/aws-runner.md` plan path `-2026-12-20.md`→`-2026-12-21.md`; test_layout, test_instruction_corpus_budget, test_toolchain_integrity | FAILED-TO-REFUTE (killed) | `1 failed, 256 passed`; `docs/aws-runner.md:4: docs/reports/fleet-implementation-plan-2026-12-21.md` |
| V8 | Restored tree green | all 12 paired test files, clean tree | FAILED-TO-REFUTE | `490 passed in 46.81s`, exit 0 |
| V9 | No vacuous tests | Grep of the changed tests for skip, xfail, importorskip, deselect, `assert True`, collect_ignore, commented-out tests | FAILED-TO-REFUTE | no match |
| V10 | Red captures failed for the right reason | Read wave-1/2/3-red.txt (wave 4 has no red run, per T4.1) | FAILED-TO-REFUTE | wave 1 `44 failed, 257 passed`, wave 2 131 failed of 131, wave 3 49 failed of 49; every `E   ` line is `AssertionError` or `Failed: DID NOT RAISE`; no ImportError, ModuleNotFoundError, `ERROR collecting` or `ERROR at setup` |
| R1 | AC-2.1 and AC-8.2: the CLI entry synthesizes the stacks | coverage run (C below) and survivor run (S below) | REFUTED | `cdk/app.py` `main` lines 95-98 and 102 never run. S1 (`, app=app` dropped from the `build_app` call in `main`, so `app.synth()` synthesizes an App with no stacks) survives |
| R2 | AC-5.1 and AC-5.4: a refusal names only the path and the reason | C, S | REFUTED | `cdk/token_store.py` `_file_text` lines 159-162 (the `UnicodeDecodeError` and `OSError` refusals) never run. S2 (`except UnicodeDecodeError as decode_error: reason = f"{_REASON_NOT_UTF8}: {decode_error.object!r}"` puts the file's bytes, i.e. the token, into the message and details) survives |
| R3 | AC-7.1: the verifier reports a trust that differs from AC-4.2 | C, S | REFUTED | `cdk/verify.py` lines 186, 193, 239, 242, 272-273, 282-284 never run, so no test passes `_canonical` a list. S3 (`_canonical` returns a list's first element only) survives. Under S3, a trust whose `Principal.Service` is `["codebuild.amazonaws.com", <another service>]` compares equal to the expected value |
| R4 | AC-6.3 and AC-6.7: the deploy command's describe_secret failure and CLI entry | C | REFUTED | `cdk/deploy.py` `current_version_id` line 218 (re-raising a `ClientError` other than `ResourceNotFoundException`) and line 466 (the `__main__` call behind `python -m cdk.deploy`) never run |
| R5 | AC-1.2: an accounts file that is not UTF-8 is refused | C | REFUTED | `cdk/accounts.py` `_read_document` lines 98-99 (the `UnicodeDecodeError` refusal) never run |

C (coverage of the change). The command was `run_tests.py @tmp/verify-cov-args.txt` over the 8 test/cdk files, the
args file holding `--cov=cdk --cov-report=term-missing` (argparse reads `--cov=cdk` as a prefix of `--coverage`).
Both it and `.coverage` are deleted. Result: `230 passed in 98.04s`, exit 0, TOTAL 97%. Missing lines: accounts.py 98-99, app.py 95-98 and 102, deploy.py 218, 380 and 466, token_store.py
159-162, verify.py 186, 193, 239, 242, 272-273 and 282-284. errors, runner_stack, settings and token_stack are at 100%.
deploy.py 380 is a `ValueError` branch that no input can reach and that serves no criterion, so it is a note, not a
refutation.

S (survivors). I applied S1, S2 and S3 together and ran the 8 test/cdk files plus test/test_e2e_layout.py:
`233 passed in 63.75s`, exit 0. All three survived. All three were then reverted.

## Security spot-checks (read from code and tests)

- No `shell=True` and no `env=` anywhere in `cdk/`. `run_cli` calls `subprocess.run(args=argv, cwd=REPOSITORY_ROOT,
  check=False)`.
- No `os.environ` read or write in `cdk/`, and the tests assert that `os.environ` is unchanged.
- The only AWS write is `put_secret_value`. The UB-3 test passes.
- Token kept out of argv, logs and the template (M3 killed; dynamic reference plus version id). Messages: R2.
- The trust and the four statements match plan section 11 (a JSON literal in a test). The role has no
  `secretsmanager:` or `codebuild:` action and no `ManagedPolicyArns`, and the UB-4 identity resources are absent.
- `deploy.main` sets logging to INFO, so botocore's DEBUG request-body records are not emitted.

## T4.1 inspection

- AC-8.3: confirmed. The rule-2 line for `cdk/` is in `.claude/rules/file-organization.md` (it is not listed in
  `config/toolchain.json`). The map lists `cdk/`, `cdk.json`, `test/cdk`, `test/e2e` and
  `python -m cdk.deploy deploy`. `test_layout` allows `cdk/` and names it.
- AC-8.4: confirmed. `docs/aws-runner.md` covers the per-entry contents, the fine-grained token scopes, expiry, the
  classic `repo` fallback, the deploy, add, rotate and verify commands, what stays outside CDK, and the token saved
  once in the main checkout (DL-011).
- AC-8.5: confirmed. Plan section 11 has a dated paragraph "The CDK app (2026-12-27)" with the role, project, log
  group and label names.
- AC-8.1: confirmed. The three `python_version >= '3.10'` markers are present, `dev` includes
  `software-factory-framework[cdk]`, and CI installed aws-cdk-lib 2.279.0, constructs 10.8.1 and boto3 1.45.8 through
  `.[dev]`.
- UB-2 and UB-6: confirmed. `git diff --stat 4c19576..HEAD -- .github/ config/ src/ scripts/` is empty.
- AC-8.6 template: confirmed by `test_the_template_holds_the_placeholder_the_store_refuses`, which passed in V8.
- AC-8.6 `credentials/README.md` row: NOT INSPECTED. The permission system denied
  `git diff 4c19576..HEAD -- credentials/README.md`. The diffstat shows `credentials/README.md | 1 +`. Not graded.
- The done-when run (test_layout, test_instruction_corpus_budget, test_toolchain_integrity) is inside V8 and green.

## Tree

Every mutation is reverted and was checked after each one; my tool inputs are deleted. `git status --porcelain` and
`git diff` are empty apart from this report, HEAD is `c3df4f1…`, and nothing under `.kiro/` was touched.

REFUTED R1 R2 R3 R4 R5
