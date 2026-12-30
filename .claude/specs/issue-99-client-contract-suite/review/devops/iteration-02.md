# DevOps / IaC review — iteration 02 (delta 12a8516..60401ab, design.md, requirements.md)

## Iteration-01 findings

- C1 — RESOLVED as placed (design.md § Operability, first red cause). Its text, taken from my own iteration-01 edit,
  carries B1 below.
- C2 — RESOLVED (requirements.md § Residuals, second bullet).
- C3 — RESOLVED (design.md § Residuals, first bullet).
- C4 — RESOLVED. The probe now precedes the only install, and the install is narrowed to `pytest pytest-xdist`. That is
  sufficient: `pyproject.toml` `[tool.setuptools] packages = []` makes `-e .` install nothing importable, and nothing on
  the suite path reads the generated `src/_version.py` (only `run_checks.py` exclusions name it). `scripts/run_tests.py`
  needs only `pytest` (`require_pytest`), plus `xdist` for `-n`. The forge ini's keys are core pytest. There is no root
  or `test/` conftest. `test/forge/ephemeral.py`, `write_credential.py` and `cdk.accounts`/`cdk.settings`/`cdk.errors`
  import only the standard library. `worker_id` is xdist's, and `refuse_distributed_run(*, worker_id, command=...)`
  matches the design's call.
- C5 — RESOLVED.
- C6 — RESOLVED.
- D1 — RESOLVED: `cdk/settings.py` and `cdk/accounts.py` (and `cdk/errors.py`) import only the standard library at run
  time; `cdk/__init__.py` is a docstring.

## Delta checked, no finding

`load_accounts(*, path=ACCOUNTS_FILE)`, `role_name(*, env)` and `log_group_name(*, env)` exist with those signatures.
`log_group_name` is the project's CloudWatch log group (`cdk/runner_stack.py` `CloudWatchLoggingOptions`).
`AccountEntry` carries `account_id` and `region`, and `config/aws_accounts.json` has `dev`. The runner image is
`LinuxBuildImage.STANDARD_7_0`. Its Dockerfile (aws-codebuild-docker-images ubuntu/standard/7.0) puts nothing in
`/root/.local/bin` and installs AWS CLI v2 to `/usr/local/bin`. So the `pip` that now runs after the `$GITHUB_PATH`
prepend is still setup-python's, and the probe's `aws` exists. The node20 residual is correctly a residual: runners
force node20 actions onto Node 24 and removed Node 20 on 2026-09-16 (GitHub changelog 2025-09-19 and runner
annotations), so `checkout@v4` and `setup-python@v5` still run. `.claude/rules/project-specific.md` is not among the
rules `config/toolchain.json` lists, so the first-wave edit keeps `test/test_toolchain_integrity.py` green.
`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` moves no job bound (`CHUNK_SECONDS`, `CHUNKS` and `SESSION_TIMEOUT_SECONDS` are
unchanged). The AC-8.7 `continue-on-error` oracle closes a way a red step could pass the job.

### B1 — The no-job-log diagnosis prints the webhook URL that plan §11 copies nowhere
Severity: B
Location: design.md § Operability, "Expected red causes", first bullet
Defect: the bullet sends the reader through `call repos/list-webhooks`. That call returns an array of `hook` objects
carrying `config.url` (`docs/api-reference/github/rest/repos.md` "List repository webhooks"), and `call` prints the body
unfiltered: `commands/call.py` has no output selection, and `transport.py` `render_url` redacts only userinfo, and only
in messages. That URL is the CodeBuild payload URL. Plan §11 step 8 says it "carries a secret and is copied nowhere",
`docs/aws-runner.md` "Verify" says "Never copy the webhook's URL anywhere", and `cdk/verify.py` reads it only for
presence.
Material-because: security — following the bullet writes the secret-bearing URL into the diagnosing session's
transcript and into any issue note quoted from it, against the documented rule in plan §11 step 8 and
`docs/aws-runner.md`.
Proposed-edit: replace "read the webhook's deliveries through the wrapper (`call repos/list-webhooks`, then `call
repos/list-webhook-deliveries --path hook_id=<id>`)" with "read the webhook's delivery log as `docs/aws-runner.md`
"Verify" does (`call repos/list-webhook-deliveries --path hook_id=<id>`, the id from the repository's webhook settings;
the hook list's `config.url` carries a secret)".

Verdict: NOT-CLEAN (0 A, 1 B)
