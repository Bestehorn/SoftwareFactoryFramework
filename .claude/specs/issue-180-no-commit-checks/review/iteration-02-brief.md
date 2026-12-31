# Design review iteration 02 — delta brief (issue #180)

Iteration 01 raised 14 A/B findings across six lanes, grouped into nine root causes. The revision restated or removed
text only (scope frozen). Each delta lane re-checks its own iteration-01 A/B findings against the revised
`requirements.md` and `design.md`, and reports any defect the revision itself introduced. It does not re-review
unchanged text. The decision log's DL-010 to DL-012 record the revision.

| # | Root cause | Findings | Revision |
|---|---|---|---|
| 1 | The baseline copy broke detect-secrets' self-skip | spec-review A1, best-practice A1, security B1 | The hook scans the tracked files not named `.secrets.baseline`. The e2e target carries an audited baseline. |
| 2 | Exit 3 on the copy failed every run | spec-review A2, best-practice B1 | In the no-commit mode, exit 3 counts as a pass. The hook's own `git add` line is a residual. |
| 3 | mypy judged the framework's `src/aws_config.py` | spec-review B1 | One `--exclude=^<h>/?$` per hidden path under `src`. |
| 4 | bandit `-x` replaced the `.bandit` exclude | best-practice A2 | The target's `.bandit` `exclude` comes first in `-x`. |
| 5 | ruff `--no-fix` did not override `fix-only` | best-practice A3 | `--no-fix --no-fix-only` on the target's check. |
| 6 | The order of ruff's `--config` pairs | devops B1 | `lint.ignore` before `lint.select`; the AC-3.2 test asserts the order. |
| 7 | `tomli` was undeclared | standards B1 | The plain-text table split, as `split_tables` does it. |
| 8 | The e2e test rebuilt `child_environment()` | standards B2 | It reuses `child_environment()`, adds `HOME`/`USERPROFILE`, passes `env=`, `stdin=DEVNULL` and `timeout=`. |
| 9 | Oracle gaps | test-architect B1, B2, B3, C1 | An exact argv; the five committed states with today's command written out; absence checks; `isolate` stubs `Clone.at`. |
