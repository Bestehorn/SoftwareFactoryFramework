# Test architect: design review 02 (delta)

## Iteration-01 findings

- B1 RESOLVED. Testing Strategy "Oracles": "writes as a literal every value a criterion spells ... never uses a
  `cdk/settings.py` constant or helper"; AC-4.6: "exactly the glossary's group, written in the test".
- B2 RESOLVED. AC-4.3: "the role has no `ManagedPolicyArns`".
- B3 RESOLVED. "Fakes": "both append to one ordered journal"; AC-6.1: "the step table's sequence in the one journal".
- B4 RESOLVED. AC-6.7: "with three entries, `AccountMismatchError` at `identity` for the 1st and `VerificationError`
  at `verify` for the 2nd: the 3rd runs every step, `run` returns 1".
- B5 RESOLVED. AC-5.4: "once each with `get_secret_value` answering `AccessDeniedException`, `put_secret_value`
  answering a `ClientError`, and the runner-stack CDK call exiting 1; with `caplog` at DEBUG"; AC-7.3: "a fake whose
  webhook also holds a wrong filter group".
- B6 RESOLVED. AC-1.3: "full-matches AC-1.3's pattern, written in the test"; "`&`, `"` or a space in a profile, and a
  number as `account_id`, `region` or `profile`".
- B7 RESOLVED. AC-6.6: "with `Session` replaced, `main`'s factory gets each entry's profile and region; `os.environ` is
  equal before and after".
- C1 to C10 RESOLVED: "its stacks and ... `Template`s by stack id" and the `App(context=...)` example (C1); "drawn to
  occur in neither the path nor a reason" (C2); AC-7.4's three oracles (C3); "a `sys.executable` holding a space"
  (C4); "listed after an `AWSPREVIOUS` one" (C5); "`--env b --env a`", "`--env a --env x`" (C6); "ending in a newline
  ... equal to the stripped token" (C7); "the markers and the self-reference by the verifier" (C8); "the README row by
  the verifier" (C9); "`test/cdk/` holds no `__init__.py`" (C10).

## The added examples against D1 to D10

All seven can be written as stated; none contradicts D1 to D10.
- AC-2.2: D3's `Environment` and `Tags.of(scope=stack).add`, read from the fixture's stacks; no text left sets or
  tests termination protection (DL-009).
- Journal: `run`'s `session_factory` and `process_runner` (D1) take the shared fakes; the expected sequence holds
  `store_token`'s own `get_caller_identity` (D6 step 2) after the `identity` step's.
- AC-6.7, three entries: `run` takes `accounts` directly; `VerificationError` is a `RunnerAppError` (D1), which ends
  only its entry (D7).
- Sentinels at DEBUG: the token sentinel must be token-shaped to pass `read_token` (D6); see C1.
- `token_path` on `tmp_path`: D6 `store_token(..., token_path=TOKEN_FILE)`, D7 `run(..., token_path)`; see C2.
- AC-3.1 `Tags`: `CfnSecret` implements `ITaggable` (installed aws-cdk-lib), so D4's `Name` and `Description` plus the
  stack tag are exactly its properties.
- Version id under `synth`: D7 "Every CDK argv" binds every verb, so the entry fails with no argv recorded; see C4, C5.

## C (no gate)

- C1: AC-5.4. `run` catches each `RunnerAppError` and logs only its message (D7), so the `deploy` runs expose no raised
  error to inspect. Restate: "raised errors are read where they surface: `pytest.raises` on `store_token` for the two
  `ClientError`s in `test_token_store`, `caplog` for `run`".
- C2: AC-6.6 `main` example. `main` passes `load_accounts()` and `TOKEN_FILE` (D7); under `deploy` it reads the live
  token file the "Fakes" rule bars. Restate: "`main(argv=["verify"])` with `cdk.deploy.load_accounts` replaced".
- C3: AC-6.6. A `run` that sets `AWS_PROFILE` around the process and restores it passes "equal before and after".
  Append: "and at each fake process call".
- C4: Version-id example. A short id holding `&` is also refused by a length-only `.{32,64}` mutant, so it kills only
  "no check"; and a fake `VersionId` outside `[A-Za-z0-9-]{32,64}` fails correct code at `runner-stack` (AC-6.1, AC-5.4
  runs). Restate: "a 36-character version id holding `&`"; "Fakes" adds "every fake `VersionId` is UUID-shaped".
- C5: D7 names steps for `deploy` only, so the `<step>` a `synth` or `diff` failure logs is unnamed. Restate: "under
  `synth` and `diff` the step is the verb".

## Coverage (`test/cdk/` modules unless named)

| Criterion | Test | Mutant killed | Status |
|---|---|---|---|
| AC-1.1 | accounts | sorted keys | COVERED |
| AC-1.2 | accounts | no pairs hook, duplicate kept | COVERED |
| AC-1.3 | accounts (property) | `\d`; `re.match`; `str()` of a number; profile unchecked | COVERED |
| AC-1.4 | accounts | key on account id alone | COVERED |
| AC-2.1 | app | runner stack always; context not wired | COVERED |
| AC-2.2 | app | wrong tag or env (literal oracle) | COVERED |
| AC-2.3 | app | `str()` coercion; `""` taken | COVERED |
| AC-2.4 | app | a value shared across entries | COVERED |
| AC-3.1 | token_stack | L2 `Secret`; tag dropped | COVERED |
| AC-4.1 | runner_stack | `version_stage`; new construct id | COVERED |
| AC-4.2 | runner_stack | `StringEquals` on the ARN; no `-<env>` | COVERED |
| AC-4.3 | runner_stack | managed policy; `grant_read` on the secret | COVERED |
| AC-4.4 | runner_stack | `ONE_MONTH`; `RETAIN` | COVERED |
| AC-4.5 | runner_stack | privileged; report grants; a settings slip | COVERED |
| AC-4.6 | runner_stack | filters swapped or unanchored; L2 group kept | COVERED |
| AC-4.7 | runner_stack | no dependency | COVERED |
| AC-4.8 | runner_stack | prefix without `codebuild-` | COVERED |
| AC-5.1 | token_store (property) | content in the reason | COVERED |
| AC-5.2 | token_store; deploy `main` | identity after the get; no `region_name` | COVERED |
| AC-5.3 | token_store | put on equal; unstripped put | COVERED |
| AC-5.4 | token_store, deploy | error quoting the put; response logged | COVERED (C1) |
| AC-6.1 | deploy (journal) | store before the token stack | COVERED |
| AC-6.2 | deploy | no `--profile`; hand-quoted `--app` | COVERED |
| AC-6.3 | deploy | `get_secret_value`; first version key | COVERED |
| AC-6.4 | deploy | a process under `verify` | COVERED |
| AC-6.5 | deploy | argv order; refusal after a step | COVERED |
| AC-6.6 | deploy | `shell`/`env=`; `AWS_PROFILE` left set; `&` id | COVERED; set-and-restore survives (C3) |
| AC-6.7 | deploy | first error ends all; first failure only | COVERED |
| AC-7.1 | verify | one check skipped | COVERED |
| AC-7.2 | verify | raise on the first | COVERED |
| AC-7.3 | verify | mismatch prints the webhook | COVERED |
| AC-7.4 | test_e2e_layout | `test_*.py` name; second ini key | COVERED |
| AC-8.1 | CI `verify`; verifier | `dev` without `[cdk]` | COVERED (markers: inspection) |
| AC-8.2 | app | key dropped or added | COVERED |
| AC-8.3 | test_layout; verifier | `cdk/` not allowed | COVERED (message, rule, map: inspection) |
| AC-8.4 | verifier; test_layout | a named path missing | COVERED (inspection) |
| AC-8.5 | verifier | none | COVERED (inspection) |
| AC-8.6 | token_store; verifier | template and constant differ | COVERED (row: inspection) |
| UB-1 | boundaries | `import boto3` under `src/` | COVERED |
| UB-2 | boundaries; verifier | `runs-on` changed | COVERED |
| UB-3 | deploy | `create_secret` | COVERED |
| UB-4 | token_stack, runner_stack | OIDC provider; IAM user | COVERED |
| UB-5 | test_toolchain_integrity | a listed file edited | COVERED |
| UB-6 | verifier | none | COVERED (inspection) |

COVERED 44, GAP 0. Only partly falsifiable: AC-6.6 (C3); inspection clauses are docs or unchanged files.

Verdict: READY (A+B: 0)
