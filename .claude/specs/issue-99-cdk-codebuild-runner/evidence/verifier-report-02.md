# Verifier report 02: delta re-verification of d015335

Subject: commit `d0153353ee6ee0f2577613440c955298060f193a` (tests only, `git diff c3df4f1..d015335`), worktree HEAD equal <!-- pragma: allowlist secret -->
to it, porcelain empty at the start. Every run went through `scripts/run_tests.py` with named files and the worktree
interpreter. No AWS call, no deploy, no token file, no read of the repository's `credentials/`. Output is quoted inline
because this report is the only file I write. Each mutant was applied alone, run, and reverted with
`git checkout -- <file>`, and `git status --porcelain` was empty after each one.

## Claims

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| V1 | Suite green on the pushed SHA | wrapper `ci runs --sha d0153353…`, `wait-run 52159116377`, `get-jobs`, `ci grep --failed-only` | REFUTED | run 52159116377, ci, pull_request, head_sha = HEAD: `completed`, `failure` (wait-run exit 10). Job `forge` failed: `FAILED test/forge/forge_merge_steward.py::test_two_stacked_batches_land - AssertionError: after tick 2 the train branches {'steward/train-20261227193128be32d6c-1': 'be32d6cad003f83516d68e45dade58a751cf3187'} remain`, `1 failed, 51 passed in 492.44s`. Job `report` failed after `CHECK SUMMARY - 7 passed, 0 failed, 0 skipped` and `forge job: failure`. `verify (tests)`: `7965 passed in 210.42s`, `1273 passed in 17.33s`, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`. lint, types, security and forge-gitlab: success | <!-- pragma: allowlist secret -->
| R1 | The new tests prove AC-2.1 and AC-8.2 through `main` | S1: `cdk/app.py` `main` drops `, app=app` from its `build_app` call; test_app.py | FAILED-TO-REFUTE (killed) | `2 failed, 13 passed`; `AssertionError: main synthesized the stacks [], not ['SffRunner-dev', 'SffRunnerToken-dev', 'SffRunnerToken-staging']`, in both the in-process test and the `runpy` `__main__` test |
| R1-N1 | as R1, for every entry's context key | N1: `main` calls `read_token_versions(app=app, accounts=accounts[:1])`; all 8 test/cdk files | REFUTED (survived) | `259 passed in 40.05s`, exit 0 |
| R2 | A not-UTF-8 token file's refusal holds none of its bytes | S2: `_file_text` reason `f"{_REASON_NOT_UTF8}: {decode_error.object!r}"`; test_token_store.py | FAILED-TO-REFUTE (killed) | `1 failed, 26 passed`; `AssertionError: a refusal or a captured record holds the file's bytes ["b'sentinel-not-a-token-\\xff'", 'sentinel-not-a-token-', …]` |
| R2-N2 | as R2, a leak through `details` alone | N2: the message unchanged; the refusal's `details` gain `"content": decode_error.object`; it is raised outside the handler, so there is no cause or context | FAILED-TO-REFUTE (killed) | `1 failed, 26 passed`; `_refusal` helper: `AssertionError: the refusal's details are {… 'content': b'sentinel-not-a-token-\xff'}, not exactly ['path', 'reason']` |
| R3 | The verifier reports a list-valued trust that differs from AC-4.2 | S3: `_canonical` returns a list's first element (`len(value) >= 1`, `value[0]`); test_verify.py | FAILED-TO-REFUTE (killed) | `4 failed, 62 passed`; `Failed: DID NOT RAISE VerificationError` for principal, source-account, action and source-arn with another value |
| R3-N3 | as R3, in either order | N3: `_canonical` returns a list's last element (`value[-1]`); test_verify.py | FAILED-TO-REFUTE (killed) | `1 failed, 65 passed`; only `[trust-principal-of-another-service-and-codebuild]` fails, `DID NOT RAISE VerificationError` |
| R4-N4 | A `describe_secret` refusal other than not-found fails its entry and the next entry runs | N4: `current_version_id` `raise` becomes `raise RuntimeError(str(error)) from None`; test_deploy.py | FAILED-TO-REFUTE (killed) | `2 failed, 47 passed`; under `[synth]` and `[diff]`, `RuntimeError: An error occurred (AccessDeniedException) when calling the DescribeSecret operation` escapes `run`, so the command neither returns 1 nor runs the next entry |
| R5-N5 | A not-UTF-8 accounts file is refused naming UTF-8 | N5: `_read_document` reason `not UTF-8 JSON` becomes `not valid JSON`; test_accounts.py | FAILED-TO-REFUTE (killed) | `1 failed, 43 passed`; `AssertionError: the refusal '…aws_accounts.json: not valid JSON: invalid continuation byte' does not name its defect: it lacks ['utf-8']` |
| C | The lines R1-R5 named now run | `run_tests.py "-oaddopts=-ra --import-mode=importlib --cov=cdk --cov-report=term-missing"` over the 8 test/cdk files | FAILED-TO-REFUTE | `259 passed in 40.99s`, exit 0. accounts, app, token_store and verify are at 100%. deploy.py is at 99%, missing only 380 (pass 1's unreachable `ValueError`, which serves no criterion). TOTAL 99%. `.coverage` deleted |
| G | The restored tree is green | the 8 test/cdk files, HEAD `d0153353…`, porcelain empty | FAILED-TO-REFUTE | `259 passed in 39.81s`, exit 0 |
| X | The added tests are not vacuous and write no environment variable | Read and Grep of the five changed test files | FAILED-TO-REFUTE | see below |

R1-N1 detail. `MAIN_CONTEXT` in `test/cdk/test_app.py` sets the version context key of `dev` only. `dev` is the first
entry `fixture_accounts` returns, and no test of `main` sets a later entry's key. Under N1, `main` reads no context key
except the first entry's, so `staging`'s key is never read. That breaks AC-2.1 ("SHALL add the runner stack of an entry
only WHEN its version context key is set") and the test module's own claim "the runner stack of exactly the entry
whose version id the context holds", and all 259 tests still pass. `build_app` and `read_token_versions` are tested
directly with both entries. What no test reaches is `main`'s use of them for any entry but the first.

N3 detail. This kill depends on the one reversed-order case. For Action, SourceAccount and SourceArn only the order
`[AC-4.2's value, another]` is tested. I did not run a non-recursive "drop the last element" or a "sort" mutant of
`_canonical`, because both are equivalent mutants: no expected trust value is a list, so a list of two or more stays
unequal either way.

## Vacuity and forbidden-access scan (X)

- No `skip`, `xfail`, `importorskip`, deselect, `assert True` or commented-out test was added.
- No added `pytest.raises` is over-broad. `UnicodeDecodeError` and `OSError` appear only as preconditions on the
  fixture's own bytes or directory. The oracles are `TokenFileError`, `AccountsFileError`, `VerificationError` and
  `SystemExit` with `code == 0`.
- The added field-name check `field.lower() in mismatch.lower()` is not satisfied by accident. The role name
  `sff-codebuild-runner-role-dev` and the subject contain none of `effect`, `principal`, `action` or `condition`.
- The `--help` test leaves argparse inside `main` at `build_parser().parse_args`, before any seam. So its
  `which_names`, `boto3_sessions`, `subprocess_calls` and `journal` assertions hold for any `main` that parses first.
  Its oracle is the exit code and the usage. It runs no command through `python -m`. This is noted, not graded.
- No `os.environ` write, `setenv`, `delenv` or `putenv` was added. `os.environ` is only read, in the pre-existing
  harness. Every token and accounts file the new tests write is under `tmp_path`. `runpy` of `cdk.deploy --help` exits
  before `find_token_file(checkout=REPOSITORY_ROOT)` is evaluated.

## Not graded

T4.1's `credentials/README.md` row (AC-8.6) was graded by the conductor, per the dispatch. The commit's diffstat over
`test/forge src scripts .github config cdk` is empty, and run 52154800370 on c3df4f1 had job `forge` = success. V1 is
recorded as observed and not diagnosed, per the coordinator.

## Tree

Every mutation (S1, N1, S2, N2, S3, N3, N4, N5) was reverted with `git checkout -- <file>`, and porcelain was empty
after each one. After the last run, HEAD is `d0153353…`, `git status --porcelain` is empty apart from this report,
`.coverage` is absent, and nothing under `.kiro/` was touched.

REFUTED V1 R1-N1
