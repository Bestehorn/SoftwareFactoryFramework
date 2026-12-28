# Security review — iteration 03 (delta) — issue-99-cdk-codebuild-runner

Lane: security. Subject: the iteration-02 C items, DL-011 (`find_token_file`), `store_token`'s required
`token_path`, the merged AC-6.6 `main` example, and the iteration-02 error catch of § D7.

## Iteration-02 findings

- **C1 RESOLVED.** § Operability "Deploy.": "The run never opens the token file and learns of a missing or placeholder
  token only from the command's refusal, which names the path and a reason (AC-5.1)."
- **C2 RESOLVED.** AC-6.6: "`main(argv=["verify"])`, with `cdk.deploy.load_accounts`, `subprocess.run`, `shutil.which`
  and `boto3.session.Session` replaced, gives the factory each entry's profile and region". `verify` runs "the
  verifier per entry and no process" (AC-6.4 example) and never reaches the `token-store` step, the one reader of the
  token file (§ D7 step table), so this test opens no live token file and starts no CDK CLI; § Testing Strategy
  "Fakes": "Every test passes a token file under `tmp_path` (to `main` through a replaced
  `cdk.deploy.find_token_file`), and no test reads or writes the live token file". One clarification: C1 below.
- **C3 RESOLVED.** AC-6.6: "under `synth`, a 36-character version id holding `&` fails the entry before any process
  starts"; "Fakes": "every fake `VersionId` is UUID-shaped".
- **C4 RESOLVED.** AC-5.4: "the same failing get and put through `store_token` directly, under `pytest.raises`, give
  an error whose text and `details` hold neither sentinel."

## Delta checked

- **DL-011 `find_token_file`: no regression.** It tests `is_file()` on at most two paths and returns one (§ D6); the
  file is opened only by `read_token` in `store_token`'s step 1, after `main` has called it, so neither a git failure,
  git's stderr, nor a traceback out of `main` can hold the token. The git argv is fixed (`rev-parse
  --path-format=absolute --git-common-dir`) with `checkout` as its working directory, the checkout the run already
  runs git in. The fallback's target is the parent of git's common dir, which the clone's own layout (the `.git` file
  of a linked worktree) or the operator's environment (`GIT_DIR`, `GIT_COMMON_DIR`) decides; in a submodule or a
  bare-repository layout it names a directory beside the git data. Whatever file is reached is used only when its one
  line full-matches `(github_pat_|ghp_)[A-Za-z0-9_]+`; anything else is refused naming the path and a reason, its
  content in neither (AC-5.1 property). An odd layout therefore yields a refusal, and making the deploy store a
  different token takes write access to the operator's files or environment, which already reaches the operator's AWS
  profile. The own-file preference is the pre-DL-011 path (`TOKEN_FILE` was `<root>/credentials/...`), still
  untracked under `.gitignore` `credentials/*`. DL-011 also avoids the per-worktree plaintext copy its rejected
  alternative would have left on disk.
- **DL-011's test stays off the live repository.** AC-5.1: "`find_token_file` over a real repository and a linked
  worktree under `tmp_path` (`git init`, `git worktree add`, as `test/test_forge_support.py` does)": every case runs in
  an initialised repository, so git never walks up out of `tmp_path` into the live checkout, which matters where the
  scoped temp directory (`no-environment-vars.md` clarification 2) puts `tmp_path` inside it.
- **`store_token(*, session, entry, token_path)`: an improvement.** With no default, a call that omits the path is a
  `TypeError` before any read, and the one call site passes it (§ D7 step `token-store`).
- **§ D7's `BotoCoreError`/`ClientError` catch, logged by message: no token path.** `store_token` turns a get's or
  put's `ClientError` into `TokenStoreError` naming the code (§ D6). A `ParamValidationError` on the `str`
  `SecretString` can only be the length check, which reports the length (botocore `validate.py` `_validate_string`:
  `range_check(name, len(param), shape, 'invalid length', errors)`); the value-quoting "invalid type" fires only for a
  non-`str`. Transport errors format the endpoint URL or the HTTP client's error (`exceptions.py`
  `EndpointConnectionError`, `ConnectTimeoutError`, `ConnectionClosedError`, `HTTPClientError`).
- **Residuals' bootstrap bullet: accurate.** CDK Developer Guide, "Customize AWS CDK bootstrapping": "The CDK CLI will
  only allow overwriting the bootstrap stack with templates that have the same `BootstrapVariant` and an equal or
  higher version than the template that is currently deployed."

## New findings

### C1 — AC-6.6's `main` example omits the `find_token_file` replacement "Fakes" requires
Severity: C
Location: design.md § Correctness Properties AC-6.6 (`main(argv=["verify"])`)
Defect: the example's replaced names leave the real `find_token_file` running against the live root, so on the
operator's checkout it hands `run` the live token file's path and, where the own file is absent, it starts git; only
the general "Fakes" sentence routes `main` to a path under `tmp_path`.
Proposed-edit: replace "with `cdk.deploy.load_accounts`, `subprocess.run`" with "with `cdk.deploy.load_accounts`,
`cdk.deploy.find_token_file` (returning a path under `tmp_path`), `subprocess.run`".

CLEAN

Verdict: READY (A+B = 0)
