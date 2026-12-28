# Security review — iteration 01 — issue-99-cdk-codebuild-runner

Lane: security. Subject: `design.md`, `requirements.md`, DL-001 to DL-007.

### B1 — The deploy command has no token-file seam, so its tests read the live token
Severity: B
Location: design.md § D7 (`run` signature, step `token-store`) and § Testing Strategy "Fakes"; requirements.md AC-5.4, AC-6.1
Defect: `run(*, command, env_names, accounts, session_factory, process_runner, cdk_executable)` takes no token path. Its
`token-store` step calls `store_token(session=..., entry=...)`, and the default `token_path=TOKEN_FILE` is bound when the
function is defined, so patching `cdk.token_store.TOKEN_FILE` changes nothing. A deploy test that does not replace
`store_token` itself (the AC-6.1 step-table example, the AC-5.4 sentinel example) therefore reads
`<root>/credentials/codebuild-github-token.txt`, or has to write it. In the checkout where the operator deploys, that
file holds the live token. The fake records it as the put's `SecretString`, and on a failed `assert` pytest prints both
sides of the comparison (the runner passes `--tb=short`, `scripts/run_tests.py` `REPORT_ARGS`, which keeps the
assertion explanation).
Material-because: security — a local `run_tests.py test/cdk` in the operator's checkout can print the live token, which
has repository Administration write, or overwrite it.
Proposed-edit: D7, replace the signature with `run(*, command, env_names, accounts, session_factory, process_runner,
cdk_executable, token_path) -> int`; after "with `load_accounts()`," insert "`TOKEN_FILE`,"; in the step table, make
`token-store` read "`store_token(session=..., entry=..., token_path=token_path)` returns the version id". Testing
Strategy "Fakes", append: "Every test passes a token file under `tmp_path`, and no test reads or writes `TOKEN_FILE`."

### B2 — The sentinel examples of AC-5.4 and AC-7.3 never reach an error path
Severity: B
Location: design.md § Correctness Properties AC-5.4, AC-7.3; requirements.md AC-5.4, AC-7.3
Defect: AC-5.4's example is a `deploy` that succeeds, and AC-7.3's example names no mismatch. So the checks "no raised
error's text or `details`" and "no error" run where no error is raised. The code paths that build messages from AWS data
run without a sentinel: `TokenStoreError` on a failed get or put (D6), the deploy's `entry '<env>' failed at step` line
(D7), and D8's mismatch strings, which carry the found value of the project's webhook checks. Also, `caplog` captures
INFO and DEBUG records only after the test sets a level.
Material-because: AC-5.4 and AC-7.3 forbid the token and the webhook secret in an exception's message or details, and
that half of each criterion is not tested.
Proposed-edit: Replace the AC-5.4 example with: "a full `deploy` with a sentinel token: once succeeding, and once each
with `get_secret_value` answering `AccessDeniedException`, `put_secret_value` answering a `ClientError`, and the
runner-stack CDK call exiting 1. With `caplog` at DEBUG, the sentinel is in no record, in no raised error's text or
`details` and in no recorded argv; it appears only in the put's `SecretString`." Replace the AC-7.3 example with:
"sentinel `url`, `payloadUrl` and `secret` in a fake whose webhook also holds a wrong filter group: the raised error's
text and `details` and every `caplog` record at DEBUG hold none of them."

### C1 — The version id reaches the `cmd.exe`-parsed argv without a pattern check
Severity: C
Location: design.md § D7 ("A version id goes as `-c`"), § Security Considerations "Process launch"; requirements.md AC-6.6
Defect: "Process launch" rests the safety of the `cdk.cmd` argv on pattern-checked values. The one value it does not
check is "the version id Secrets Manager returned". That id is the `ClientRequestToken` of whoever wrote the version.
PutSecretValue limits it to 32 to 64 characters and gives it no pattern (API reference; botocore
`secretsmanager/2017-10-17/service-2.json` `ClientRequestTokenType`: `min` 32, `max` 64, no `pattern`), unlike
`RotationToken`, which has `^[a-zA-Z0-9\-]+$`. `subprocess.list2cmdline` quotes only arguments that hold whitespace. So
a principal of the account who can write versions of the secret can place `&` or `|` in the `-c` value that `synth` and
`diff` read through `describe_secret`. `deploy` returns the same value when the stored token equals the token file.
`cmd.exe` then runs the injected command on the operator's machine.
Proposed-edit: D7, after "A version id goes as `-c`, `<context_key(env)>=<id>`.", add: "A version id that does not
full-match `[A-Za-z0-9-]{32,64}` fails the entry at its step, naming the key (the API gives `ClientRequestToken` no
pattern)." In "Process launch", replace "the version id Secrets Manager returned" with "the version id Secrets Manager
returned, pattern-checked as in D7". If the conductor rules that this check adds a guard, the alternative is to restate
"Process launch" to say the version id is trusted as far as the account's Secrets Manager writers are, and to add the
check under Residuals.

### C2 — Security Considerations omit who can read the token copy this design adds
Severity: C
Location: design.md § Security Considerations "The token"; requirements.md AC-8.4 (rotation)
Defect: Under plan §11's console route, the token was held only by CodeBuild, and `ListSourceCredentials` never returns
it (D0.9). DL-002 adds a Secrets Manager copy, which every account principal allowed `secretsmanager:GetSecretValue` on
the secret can read, including the bootstrap's AdministratorAccess execution role (DL-005). It also keeps the replaced
token after a rotation: PutSecretValue "also automatically moves the staging label `AWSPREVIOUS` to the version that
`AWSCURRENT` was removed from" (API reference). The section says where the token lives but not who can read it, and the
rotation steps in AC-8.4 do not say to revoke the old token.
Proposed-edit: "The token", append: "Every account principal allowed `secretsmanager:GetSecretValue` on the secret can
read the token, and after a rotation the replaced token stays readable as `AWSPREVIOUS`; the rotation in
`docs/aws-runner.md` therefore ends with deleting the old token on GitHub." D10's `docs/aws-runner.md` "rotate" item,
append: "then delete the old token on GitHub".

## Residuals

- C: a resource policy on the token secret that limits `GetSecretValue` to the operator's principal and the bootstrap's
  CloudFormation execution role (C2). It is a new mechanism, so it is outside this change.

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY (A+B = 2)
