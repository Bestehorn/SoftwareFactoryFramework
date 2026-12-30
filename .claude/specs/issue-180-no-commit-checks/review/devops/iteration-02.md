# Design review — devops — iteration 02 (delta)

## Iteration-01 findings

B1 (ruff `--config` pair order) — RESOLVED. design.md § D4 now puts the `lint.ignore` pair before the `lint.select`
pair, and the `test_the_framework_ruff_settings_are_the_hooks_profile` bullet asserts that order. Re-measured with
ruff 0.17.8 (project venv), `--isolated`, over the six scripts the E2E copies into `scripts/`, from a temp dir that
was then deleted. In the revised order, `check --no-fix` printed "All checks passed!" (exit 0) and `format --check`
printed "6 files already formatted" (exit 0). The control, in the file's order, still shows the defect: `PLR0913` in
`framework_settings.py` `Key.__init__` and `_add_command` and in `framework_update_check.py` `decide`, exit 1.

C1 landed: in § Test plan, End-to-end, step 4, path assertions read the tools' own lines after `\` becomes `/` and a
leading `./` is removed. C2 landed: every child gets `child_environment()` as `env=`, with `stdin=subprocess.DEVNULL`
and a `timeout=`; `test_framework_update_check_e2e.py` `child_environment` exists, and the module's own child runs
pass `timeout=`. C3 and C4 are recorded in requirements.md § Residuals.

## New in this revision

### B2 — The E2E's planted secret may be one the hook verifies over the network
Severity: B
Location: design.md § Test plan, End-to-end, step 1 (Target, `config/app.ini`)
Defect: step 1 plants "one secret detect-secrets finds" without naming its kind, but the hook verifies every secret it
finds unless `--no-verify` is given. A Slack token or an AWS key pair would therefore make every run send the value to
slack.com or sts.amazonaws.com through `requests.post` with no `timeout=`. Wherever that service answers, its
VERIFIED_FALSE verdict drops the secret before the audited baseline entry is consulted.
Evidence: detect-secrets 1.5.0 (project venv):
- `core/usage/__init__.py` `ParserBuilder.add_pre_commit_arguments` registers `filters.parse_args`. That function sets
  `is_ignored_due_to_verification_policies` to `min_level` UNVERIFIED unless `args.no_verify` is set
  (`core/usage/filters.py` `parse_args`), and D5's detect-secrets row passes no `--no-verify`.
- `plugins/base.py` `BasePlugin.analyze_line` calls `self.verify` on every match while that filter is set.
- `plugins/slack.py` `SlackDetector.verify` and `plugins/aws.py` `verify_aws_secret_access_key` call `requests.post`
  with no `timeout=`.
- `filters/common.py` `is_ignored_due_to_verification_policies` ignores a secret whose result is VERIFIED_FALSE (1),
  because that is below `min_level` 2 (`constants.py` `VerifiedResult`).
- `KeywordDetector` (`plugins/keyword.py`) does not override `verify`, and `BasePlugin.verify` returns UNVERIFIED
  without sending a request.
- Measured offline (`scan --no-verify`): an `app.ini` line `password = <value>` is reported as "Secret Keyword".
Material-because: wrong-behaviour — the check is not reproducible. With such a secret the E2E depends on a third-party
endpoint and sends it a credential-shaped value from CI on every run. On a host that reaches the service, its
`security/detect-secrets` assertion (AC-2.1) passes without the audited baseline entry deciding it.
Proposed-edit: in step 1, replace "`config/app.ini`, holding one secret detect-secrets finds" with "`config/app.ini`,
holding one `password = <value>` line, a secret `KeywordDetector` finds and no plugin with its own `verify` matches
(`BasePlugin.verify` sends no request; the hook verifies every secret it finds unless `--no-verify` is given,
`detect_secrets/core/usage/filters.py` `parse_args`)".

### C5 — A baseline `version` below 1.1.0 makes the hook refuse a current-shape fixture
Severity: C
Location: design.md § Test plan, End-to-end, step 1 (`.secrets.baseline`)
Defect: `core/baseline.py` `upgrade` runs every module of `core/upgrades/` that is newer than the named `version`
(`_is_relevant_upgrade_module`).
- Below 1.0.0, `v1_0.py` `_rename_high_entropy_string_arguments` pops `base64_limit`.
- Below 1.1.0, `v1_1.py` `_add_new_default_filters` extends `filters_used`.
A body in today's shape then raises `KeyError`. `core/usage/baseline.py` `parse_args` turns that into
"Invalid baseline." and exit 1, so `security/detect-secrets` fails where the design expects a pass on exit 3. From
1.1.0 up to the installed 1.5.0 no upgrade module runs, and `should_update_baseline` still returns True on the version
difference.
Proposed-edit: replace "naming an earlier detect-secrets `version`" with "in today's baseline shape, naming a
detect-secrets `version` from 1.1.0 on and below the installed one, so no module of `detect_secrets/core/upgrades/`
rewrites it".

### C6 — The fixture's `hashed_secret` literal is a finding of the framework's own secret scan
Severity: C
Location: design.md § Test plan, End-to-end, step 1
Defect: the framework's pre-commit hook and its `security/detect-secrets` check scan the new test module. Measured
(`scan --no-verify`): a 40-hex string literal there is reported as "Hex High Entropy String", and so is a quoted
`password = "<value>"` literal. The unquoted form `"password = <value>\n"` is not reported. The commit hook stops the
commit before CI runs.
Proposed-edit: append to step 1: "The test computes the baseline's `hashed_secret` with `hashlib.sha1` at run time; a
source line that still holds a scanned literal carries `# pragma: allowlist secret` outside the string, as
`test_run_checks.py` `DETECT_SECRETS` does."

No other new CI or operability defect: the revision adds no network call apart from B2, no new job and no new
dependency (`bandit[toml]` and `detect-secrets` are already in the dev extras of `pyproject.toml`). In CI's `verify`
`tests` leg the two fixture files add only a scan of a few tracked files.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
