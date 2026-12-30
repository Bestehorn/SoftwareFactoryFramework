# Standards review — iteration 03, delta 60401ab..6b61a24 (issue #99, client-contract suite)

## Iteration-02 findings

- C1 RESOLVED — design.md § Deviations now carries the `pytest`/`pytest-xdist` bullet, and § The workflow points to
  it. Both claims hold: every `ci.yml` job installs `-e ".[dev]"` (checked in iteration 02), and `pyproject.toml`'s dev
  extra lists `pytest` and `pytest-xdist`.
- D1 RESOLVED — § Sessions "a `SessionRun` of `plan`, `events`, `exit_code` and `stderr_text`", § The installed clone
  "an `InstalledClone` of `repository`, `clone` and `state_base`", § Verdict lines "`Verdict` is a frozen dataclass of
  `assumption`, `signal`, `proven` and `observed`". None reads as a positional call any more.
- D2 RESOLVED — § Components "Helpers use only the standard library and the repository's `cdk` package"; § Collection
  "At run time `cdk.accounts`, `cdk.settings` and `cdk.errors` import only the standard library and each other". This
  matches the imports: `cdk/accounts.py` imports `cdk.errors` and `cdk.settings`, `cdk/settings.py` imports `re`,
  `pathlib` and `typing` (`cdk.accounts` only under `TYPE_CHECKING`), and `cdk/errors.py` imports `collections.abc` and
  `typing`.

## New findings in the delta

Checked and conforming:
- `session_problem(*, run)` is keyword-only. It turns `run.result`'s `ContractSessionError` into a problem so that
  `main` can log every problem before it exits 1. That is the problem-or-none convention iteration 02 accepted
  (`framework_installer/layout.py` `_row_problems`, `scripts/reap_agent_temp.py` `scoped_problem`). The error is still
  raised as an exception (coding-standards.md rule 5).
- The AC-1.3 and UB-3 oracles cite `test/test_forge_support.py` `OPEN_TARGETS`. It exists as written:
  `((builtins, "open"), (io, "open"), (os, "open"))`. Adding `pathlib.Path.open` restates the oracle; it adds no
  mechanism.
- AC-2.1's `fleet_installed_clone.installed_clone(...)` uses the module key that § Collection gives the by-path load.
- The red-cause bullet's `call repos/list-webhook-deliveries --path hook_id=<id>` goes through the wrapper
  (use-git-wrapper-scripts.md). Taking the id from the repository's Settings, Webhooks page is the procedure
  `docs/aws-runner.md` "Verify" documents. It is a diagnostic step, not part of a test, so always-test-e2e.md's
  no-human-step rule does not apply.
- The preconditions paragraph restatement, the `Bash`-named wait blocks, the Testing Strategy AC regrouping, the
  Components table rows, the AC-4.1/AC-4.2/AC-2.4/AC-8.6 oracle restatements and the requirements.md Residuals rewording
  add no acceptance-criterion id and break no rule. The tier-M scope freeze holds (proportionality.md).

No A, B, C or D findings.

Verdict: CLEAN
