# Test architect: design review 01

### B1 — Template and verifier oracles are the code's own constants
Severity: B
Location: design.md § Correctness Properties AC-4.6 (also AC-2.2, AC-4.2, AC-4.5, AC-4.8, AC-7.1)
Defect: AC-4.6 expects `[FILTER_GROUP]` and AC-2.2 expects `tag_values()[TAG_KEY]`. AC-4.5's values and AC-7.1's fake have no named source. A slip in `cdk/settings.py` (unanchored `ACTOR_ACCOUNT_ID`, swapped filters, no `-<env>`) changes stack and expectation together, and the test passes.
Material-because: AC-4.6. The filter group decides which jobs get the Bedrock role.
Proposed-edit: Testing Strategy gains "Oracles: each test writes as a literal every value a criterion spells (filter group, names, AC-4.5's values, tag). It never uses a `cdk/settings.py` constant or helper." In AC-4.6, `[FILTER_GROUP]` becomes "the glossary's group, written in the test".

### B2 — A managed policy on the role escapes the action-set test
Severity: B
Location: design.md § Correctness Properties AC-4.3
Defect: The test collects actions only from `Policies` and `AWS::IAM::Policy`. `ManagedPolicyArns: [AdministratorAccess]` on the role passes, and UB-4's type set does not change.
Material-because: AC-4.3 "across all the role's policies"; security.
Proposed-edit: Append to AC-4.3: "; the role has no `ManagedPolicyArns`".

### B3 — Two separate recordings cannot show the step order
Severity: B
Location: design.md § Testing Strategy "Fakes"; AC-6.1
Defect: The clients and the runner record separately. A token store run before the token-stack deploy still leaves each list in order.
Material-because: AC-6.1 fixes the per-entry order.
Proposed-edit: In "Fakes", write "both append to one ordered journal". In AC-6.1, "follow the step table" becomes "are the step table's sequence in that journal".

### B4 — AC-6.7 is exercised by one exit code only
Severity: B
Location: design.md § Correctness Properties AC-6.7
Defect: Two wrong `run`s pass: one where an in-process `RunnerAppError` ends the whole command, and one that logs only the first failure.
Material-because: AC-6.7 "go on with the next … naming every failed entry and its step".
Proposed-edit: Append: "; with three entries, `AccountMismatchError` at `identity` for the 1st and `VerificationError` at `verify` for the 2nd: the 3rd runs every step, `run` returns 1, and the log names both failed entries and their steps".

### B5 — The leak tests run only where nothing is raised
Severity: B
Location: design.md § Correctness Properties AC-5.4, AC-7.3
Defect: AC-5.4 uses only a successful `deploy` and no stored-value sentinel. AC-7.3 names no mismatch. An error that quotes the put's arguments, or a mismatch line that prints `webhook`, passes.
Material-because: AC-5.4 and AC-7.3: nothing secret may reach an error.
Proposed-edit: AC-5.4: "token and stored-`SecretString` sentinels, with a successful run and with `put_secret_value` raising `ClientError`: neither in `caplog`, an error or `details`, or argv". AC-7.3: "the sentinels while the filter groups deviate".

### B6 — AC-1.3's profile and type clauses have no killing test
Severity: B
Location: design.md § Correctness Properties AC-1.3
Defect: The property omits the profile and does not say which pattern it checks against. No example holds a `cmd.exe` metacharacter or a numeric `account_id`. A loader that accepts `a&b` or `str()`-coerces a number passes.
Material-because: AC-1.3; security ("Process launch").
Proposed-edit: "a generated name, account id, region or profile is accepted exactly when it full-matches AC-1.3's pattern, written in the test". Add examples: "`&`, `"` or a space in a profile; a number as `account_id`, `region` or `profile`".

### B7 — The entry's session and the environment are untested
Severity: B
Location: design.md § Correctness Properties AC-6.6, AC-5.2
Defect: No test checks that `main`'s factory sets `profile_name` and `region_name`, or that `os.environ` stays unchanged. A factory without a region passes, and so does a `run` that sets `AWS_PROFILE`.
Material-because: AC-5.2 "session of the entry's profile and region"; AC-6.6 "no environment variable set".
Proposed-edit: Append to AC-6.6: "; with `Session` replaced, `main`'s factory gets each entry's profile and region; `os.environ` is equal before and after".

## C (no gate)
- C1: The fixture should key "per app, by stack id". One shared map makes AC-2.4 compare a template with itself. Add an AC-2.1 example that goes through `read_token_versions` into `build_app`.
- C2: AC-5.1 should draw "contents in neither the path nor a reason". Otherwise one-character content fails on correct code.
- C3: AC-7.4 should copy the forge layout test's oracles:
  - The default collection exits `NO_TESTS_COLLECTED` with no collection errors.
  - The ini collection exits 0 with one id per entry.
  - The ini holds exactly `[pytest]` and its two keys.

  `-o addopts=` in `e2e_argv` empties the ini's `addopts` (`findpaths.determine_setup`).
- C4: AC-6.2: give `sys.executable` a space; CI's path has none.
- C5: AC-6.3: put an `AWSPREVIOUS` version first.
- C6: AC-6.5: add `--env a --env x` and `--env b --env a`.
- C7: AC-5.3: the file ends in a newline; the put equals the stripped token.
- C8: AC-8.1: the markers and the self-reference go to the verifier.
- C9: AC-8.6: the README row goes to the verifier.
- C10: `test/cdk/` must have no `__init__.py`. With one, importlib mode names its modules `cdk.*`, which shadows the app. Otherwise the fixture is sound under xdist: each worker has its own session and `tmp_path_factory`, and `App()` without `outdir` uses a temporary directory.

The remaining verifier and inspection items are docs or unchanged files, so inspection is acceptable.

## Coverage (`test/cdk/` modules)

| Criterion | Test | Falsifiable? (mutant) | Gap |
|---|---|---|---|
| AC-1.1 | accounts | Yes: sorted | — |
| AC-1.2 | accounts | Yes: `json.load` | — |
| AC-1.3 | accounts | Partly | B6 |
| AC-1.4 | accounts | Yes: id-only key | — |
| AC-2.1 | app | Yes: always runner | C1 |
| AC-2.2 | app | Partly | B1 |
| AC-2.3 | app | Yes: `str()` | — |
| AC-2.4 | app | Yes: shared value | C1 |
| AC-3.1 | token_stack | Yes: L2 `Secret` | — |
| AC-4.1 | runner_stack | Yes: stage field | — |
| AC-4.2 | runner_stack | Partly | B1 |
| AC-4.3 | runner_stack | Partly | B2 |
| AC-4.4 | runner_stack | Yes: `ONE_MONTH` | — |
| AC-4.5 | runner_stack | Partly | B1 |
| AC-4.6 | runner_stack | No | B1 |
| AC-4.7 | runner_stack | Yes: no dependency | — |
| AC-4.8 | runner_stack | Partly | B1 |
| AC-5.1 | token_store | Yes: echo | C2 |
| AC-5.2 | token_store | Partly | B7 |
| AC-5.3 | token_store | Yes: put on equal | C7 |
| AC-5.4 | token_store, deploy | Partly | B5 |
| AC-6.1 | deploy | Partly | B3 |
| AC-6.2 | deploy | Yes: no `--profile` | C4 |
| AC-6.3 | deploy | Yes: get call | C5 |
| AC-6.4 | deploy | Yes: a process | — |
| AC-6.5 | deploy | Yes: ignore name | C6 |
| AC-6.6 | deploy | Partly | B7 |
| AC-6.7 | deploy | Partly | B4 |
| AC-7.1 | verify | Partly | B1 |
| AC-7.2 | verify | Yes: first only | — |
| AC-7.3 | verify | Partly | B5 |
| AC-7.4 | test_e2e_layout | Yes: module name | C3 |
| AC-8.1 | CI | Partly | C8 |
| AC-8.2 | app | Yes: key dropped | — |
| AC-8.3 | test_layout | Yes: allowlist | — |
| AC-8.4 | verifier | Inspection | — |
| AC-8.5 | verifier | Inspection | — |
| AC-8.6 | token_store | Yes | C9 |
| UB-1 | boundaries | Yes: `boto3` in `src/` | — |
| UB-2 | boundaries | Yes: `runs-on` | — |
| UB-3 | deploy | Yes: `create_secret` | — |
| UB-4 | token_stack, runner_stack | Yes: OIDC provider | — |
| UB-5 | test_toolchain_integrity | Yes | — |
| UB-6 | verifier | Inspection | — |

Verdict: NOT-READY (A+B: 7; 0 A, 7 B)
