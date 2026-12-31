# Best-practice review — issue #180 design, iteration 03 (delta)

No documentation MCP server covers these tools. Sources are the venv's packages (bandit 1.9.4, detect-secrets 1.5.0,
mypy, Python's `logging`) and the docs the spec cites (2026-12-30). Each case was reproduced in a scratch directory
under `tmp/`, which has since been deleted.

## Iteration-02 findings

- **B1 → DL-013: the restatement is accurate.** Probe: the target sets `[tool.mypy] follow_imports = "normal"` and
  `mypy_path = "lib"`, and `src/app.py` imports `aws_config` (hidden) and `libmod` (`lib/`, the target's own).
  `mypy src --exclude=^src/aws_config\.py/?$` reports `src\aws_config.py` and `lib\libmod.py` ("checked 1 source
  file"). With `--follow-imports=silent` added, it reports nothing. So the command-line flag overrides the target's
  `follow_imports` and silences its own followed module too, which bears out DL-013's AC-2.1 driver. The hidden file
  is not one of the sources mypy is given ("checked 1 source file"), so AC-2.3's "be run on" holds. D4's sentence and
  the Residuals line describe what mypy does under its default `follow_imports`. The one case they do not cover is
  D1 below.
- **B2 RESOLVED.** `configparser` gives `''` for `exclude =`. With that `.bandit` file,
  `--ini .bandit -r src scripts -x src/hidden.py,src/hidden_dir,scripts/hidden_s.py` reports `src\a.py` and
  `scripts\s.py` and no hidden file (exit 1). The iteration-02 form `-x ,<same>` reports nothing (exit 0). With
  `exclude = src/a.py`, `-x src/a.py,<same>` drops `src/a.py` and the hidden files, and still reports `scripts\s.py`.
- **B3 RESOLVED.** `"bandit[toml]"` is quoted in the Part 4 row, in the SKIP reason (`"<package>"`) and in
  `test_a_missing_tool_names_its_pip_command`. bandit 1.9.4's `METADATA` declares `Provides-Extra: toml` and
  `Requires-Dist: tomli>=1.1.0; python_version < "3.11" and extra == "toml"`, so the extra installed by name is the
  one D8 cites. A double-quoted argument is also taken whole by cmd and PowerShell. The parametrized packages match
  `CONSOLE_SCRIPTS`'s modules (`run_checks.py`).

## Other claims of the delta, verified

- **Exit 3 per command.** `run_check` runs every command and keeps `code = code or command_code` (`run_checks.py`
  `run_check`). Mapping 3 to 0 before that line turns the sequence 3, then 1 into exit 1, a FAIL. The committed install
  keeps 3, which is FAIL exit 3, as today. The hook returns 3 only after `new_secrets` came out empty
  (`detect_secrets/pre_commit_hook.py` `main`).
- **`KeywordDetector`, no network.** `config/app.ini` holding `password = hunter2pass` gives `Secret Keyword` only.
  A high-entropy value also gives `Base64 High Entropy String`. The value therefore has to be low-entropy, and "a secret
  only `KeywordDetector` finds" says so. `KeywordDetector` defines no `verify`. `BasePlugin.verify` returns
  `UNVERIFIED` (`plugins/base.py`). The verification filter calls `plugin.verify` (`filters/common.py`
  `is_ignored_due_to_verification_policies`) and is set unless `--no-verify` is given (`core/usage/filters.py`
  `parse_args`), so the spec's citation holds and no request is sent.
- **Baseline version and rewrite.** The upgrade modules are `v0_12`, `v1_0` and `v1_1`, and
  `_is_relevant_upgrade_module` tests `current < X.Y.0` (`core/baseline.py`), so none applies from 1.1.0 on. Probe:
  a copy of a baseline in today's shape with the entry set to `is_secret: false`, at `version` 1.1.0 and again at
  1.4.0. Each exits 3 and prints `The baseline file was updated.` and ``Please `git add reports/secrets.baseline` ``.
  The copy is rewritten at version 1.5.0 with the audited entry kept, and the tracked `.secrets.baseline` stays
  byte-identical. `hashlib.sha1(value.encode("utf-8")).hexdigest()` equals the entry's `hashed_secret`, as
  `PotentialSecret.hash_secret` computes it.
- **D1's logger.** The scripts `run_tests.py` imports call `logging.basicConfig` only under `__main__`
  (`install_mode.py`, `framework_settings.py`), so an unconfigured module logger's `warning` reaches
  `logging.lastResort`, a `sys.stderr` handler at WARNING with the bare-message format (docs.python.org/3/library/
  logging.html, `lastResort`).

## Findings

### D1 — D4 states mypy's report on a hidden module without the target's `follow_imports` condition
Severity: D
Location: design.md § D4 (the mypy bullet's last sentence)
Defect: with the target's `follow_imports = "silent"`, the probe above reports no error in `src/aws_config.py`, while
  D4 says mypy "reports its errors there" without a condition.
Material-because: wording only. No acceptance criterion depends on it.
Proposed-edit: "mypy still follows a target module's import into a hidden module and, where the target's
  `follow_imports` is mypy's default `normal`, reports its errors there, because …".

CLEAN

Verdict: READY (A+B = 0)
