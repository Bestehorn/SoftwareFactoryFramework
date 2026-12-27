# Security review — iteration 02 (delta) — issue-99-cdk-codebuild-runner

Lane: security. Subject: the fix sites of `review/review-latest.md` (G1 to G6, the accepted C items), DL-009, DL-010.

## Iteration-01 findings

- **B1 RESOLVED.** design.md § D7: "`run(*, command, env_names, accounts, session_factory, process_runner,
  cdk_executable, token_path) -> int` with `load_accounts()`, `TOKEN_FILE`, ..."; step `token-store`:
  "`store_token(session=..., entry=..., token_path=token_path)` returns the version id"; § Testing Strategy "Fakes":
  "Every test passes a token file under `tmp_path`, and no test reads or writes `TOKEN_FILE`."
- **B2 RESOLVED.** § Correctness Properties AC-5.4: "a full `deploy` once succeeding, and once each with
  `get_secret_value` answering `AccessDeniedException`, `put_secret_value` answering a `ClientError`, and the
  runner-stack CDK call exiting 1; with `caplog` at DEBUG neither sentinel is in any record, any raised error's text
  or `details`, or any recorded argv". AC-7.3: "sentinel `url`, `payloadUrl` and `secret` in a fake whose webhook also
  holds a wrong filter group; the raised error's text and `details` and every `caplog` record at DEBUG hold none of
  them."
- **C1 RESOLVED.** § D7: "A version id that does not full-match `[A-Za-z0-9-]{32,64}` fails the entry at its step,
  naming the key"; § Security Considerations "Process launch": "the version id Secrets Manager returned,
  pattern-checked as in D7"; AC-6.6 example: "a version id holding `&` fails the entry before any process starts".
- **C2 RESOLVED.** § Security Considerations "The token": "Every account principal allowed
  `secretsmanager:GetSecretValue` on the secret can read the token, and after a rotation the replaced token stays
  readable as `AWSPREVIOUS`"; § D10 rotate: "the new token in the file, then `deploy`, then delete the old token on
  GitHub"; § Residuals: "no resource policy limits its readers".

## Fix sites checked

- **DL-009 (no termination protection): no regression.** The protection guards against accidental deletion ("You
  can prevent a stack from being accidentally deleted by enabling termination protection") and any principal holding
  `cloudformation:UpdateTerminationProtection` lifts it (CloudFormation User Guide, using-cfn-protect-stacks.html), so
  it is no authorization boundary. Deleting either stack removes the role, the credential, the webhook or the secret
  (§ Operability "Change and rollback"): access is taken away, never granted. The effect is on availability only.
- **G6 (the run executes the deploy): no A or B.** The command's own lines hold neither the token nor the webhook's
  URL or secret (AC-5.4, AC-7.3); the templates hold only the reference (§ Security Considerations "The token");
  CloudFormation: "neither Secrets Manager nor CloudFormation logs should persist any resolved secret value"
  (dynamic-references-secretsmanager.html, Considerations). The e2e group runs with `--tb=short` and no
  `--showlocals` (`scripts/run_tests.py` `REPORT_ARGS`), so a failing verifier prints no local holding the webhook.
  The deploy runs from merged main, so the code that holds the profile is reviewed, and the operator answered "yes"
  to the run creating the role (§ User Prompts). One clarification: C1.
- **Residuals: accurate.** Security Hub's titles match: SecretsManager.1 "Secrets Manager secrets should have automatic
  rotation enabled", .3 "Remove unused Secrets Manager secrets", .4 "Secrets Manager secrets should be rotated within
  a specified number of days" (Security Hub CSPM controls for Secrets Manager); .5 ("should be tagged") is rightly
  absent, since the stack tag reaches the secret (AC-3.1 example). The bootstrap bullet discloses that a hardened
  custom bootstrap at or below the CLI's version would be replaced by the default one.

## New findings

### C1 — The run's deploy does not say the run never opens the token file
Severity: C
Location: design.md § Operability "Deploy."
Defect: G6 hands the deploy to the run "once the operator has put the token in the token file", and nothing says how
the run learns that, so a run that checks the file by reading it puts a token with repository Administration write into
its transcript.
Proposed-edit: after "(the one manual act)" insert "; the run never opens that file and learns of a missing or
placeholder token only from the command's refusal, which names the path and a reason (AC-5.1)".

### C2 — AC-6.6's `main` example names no command, so it can reach the CLI and `TOKEN_FILE`
Severity: C
Location: design.md § Correctness Properties AC-6.6 ("with `Session` replaced, `main`'s factory gets each entry's
profile and region")
Defect: the example, added by G2, replaces only `Session`; `main` passes the real `load_accounts()`, `TOKEN_FILE`,
`shutil.which("cdk")` and `subprocess.run`, so under `deploy` it would run the CLI against the file's account and read
the live token, which only the general "Fakes" sentence forbids.
Proposed-edit: replace that clause with "with `Session`, `subprocess.run` and `shutil.which` replaced and the
`TOKEN_FILE` that `main` passes pointed at a file under `tmp_path`, `main`'s factory gets each entry's profile and
region".

### C3 — The version-id example passes a length-only check
Severity: C
Location: design.md § Correctness Properties AC-6.6 ("a version id holding `&`")
Defect: an id such as `a&b` is refused for its length, so a check that tests only `{32,64}` passes the example and lets
a 36-character id holding `&` reach the `cmd.exe`-parsed argv (DL-010).
Proposed-edit: replace "a version id holding `&`" with "a 36-character version id holding `&`".

### C4 — AC-5.4's `details` check is invisible through `run`
Severity: C
Location: design.md § Correctness Properties AC-5.4
Defect: `run` catches every `RunnerAppError` and logs only its message (§ D7), so a full `deploy` never shows a test
the `details` of the `TokenStoreError` the failing get or put raises.
Proposed-edit: append "; the same failing get and put through `store_token` directly, under `pytest.raises`, give an
error whose text and `details` hold neither sentinel".

CLEAN

Verdict: READY (A+B = 0)
